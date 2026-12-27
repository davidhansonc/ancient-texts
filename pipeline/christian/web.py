"""Project Gutenberg's web pages read into chapters of paragraphs, by their headings, with the footnotes."""
import re
from html.parser import HTMLParser

import texts

BLOCK = {"p", "div", "li", "blockquote", "td", "th", "tr", "table", "ul", "ol", "dl", "dt", "dd", "section", "hr", "pre", "figcaption"}
LINE = 2                         # in Reader.boxes: a line of a poem
SKIP = {"style", "script", "title", "figure", "figcaption"}
LEFT_OUT = r"(?i)\W*(?:contents|table of contents|index|foot-?notes?|transcriber.?s.? notes?|list of illustrations|the full project gutenberg.*|advertisements?|the project gutenberg.*|(?:the )?end)\W*$"


class Reader(HTMLParser):
    """The page as a list of [kind, text, notes]: kind 0 is a paragraph, 1 to 6 a heading."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.text, self.kind, self.off = [], [], 0, 0
        self.link, self.foot, self.feet = None, None, {}
        self.line = 0                # how deep in poems, where the ends of the lines are kept
        self.cap = ""                # the first letter of a chapter, given as a picture
        self.boxes = []              # of every open <div>: whether it is a poem

    def close_block(self):
        t = re.sub(r"[ \t\r\n]+", " ", "".join(self.text)).replace("\u00ad", "").strip()
        t = re.sub(r"\s*\v\s*", "\n" if self.line else " ", t).strip()
        self.text = []
        if t:
            if self.foot is not None and not self.kind:
                self.feet.setdefault(self.foot, []).append(t)
            else:
                self.out.append([self.kind, t])

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        kind = a.get("class") or ""
        if tag in SKIP or self.off and tag == self.skipping:
            self.off += 1
            self.skipping = tag if self.off == 1 else self.skipping
            return
        if self.off:
            return
        if tag == "span" and re.search(r"pagenum|pageno|page-?number|\bpn\b|x-ebookmaker-pageno|lineno?\b", kind) or tag == "a" and re.search(r"pagenum|pageno", kind):
            self.off, self.skipping = 1, tag
            return
        name = a.get("id") or a.get("name") or ""
        if re.search(r"(?i)foot-?note|^fn", name) and not re.search(r"(?i)anchor|ref|^fna|^fnr", name) or re.fullmatch(r"f\d+", name) and "footnote" in kind:
            if self.text and self.foot is None and "".join(self.text).strip():
                self.close_block()
            self.foot = name
        if tag == "div" and any(self.boxes) and re.fullmatch(r"(?:verse|line)(?: \w+)*", kind):          # a line of a stanza
            self.boxes.append(LINE)
            self.text.append(" \v ")
        elif tag in BLOCK or re.fullmatch(r"h[1-6]", tag):
            self.close_block()
            if re.fullmatch(r"h[1-6]", tag):
                self.kind, self.foot = int(tag[1]), None
            elif tag == "div":
                self.boxes.append(bool(re.search(r"poem|poetry|stanza|verse", kind)))
                self.line = sum(self.boxes)
        elif tag == "img" and re.search(r"drop-?cap", kind) and len(a.get("alt") or "") == 1:
            self.cap = a["alt"]
        elif tag == "br":
            self.text.append(" \v ")
        elif tag == "a" and a.get("href", "").startswith("#"):
            self.link = a["href"][1:]

    def handle_endtag(self, tag):
        if self.off:
            self.off -= tag == self.skipping
            return
        if tag == "div" and self.boxes and self.boxes[-1] == LINE:
            self.boxes.pop()
        elif tag in BLOCK or re.fullmatch(r"h[1-6]", tag):
            self.close_block()
            if re.fullmatch(r"h[1-6]", tag):
                self.kind = 0
            if tag == "div":
                self.foot = None
                self.boxes = self.boxes[:-1]
                self.line = sum(self.boxes)
        elif tag == "a":
            self.link = None

    def handle_data(self, data):
        if self.off:
            return
        if self.link and re.fullmatch(r"\W*(?:\d{1,3}|[A-Z]{1,2}|[*†‡§]+)\W*", data) and re.search(r"(?i)note|^fn|^f\d+$", self.link):
            if self.foot is None:
                self.text.append(f"\x01{self.link}\x02{data.strip(' []()')}\x03")
            return
        if self.cap and data.strip():
            data, self.cap = self.cap + data.lstrip(), ""
        self.text.append(data)


def put_feet(found, feet):
    """Gives footnotes their places: the first "[1]" of the chapters above them that is still free, in a heading or a paragraph."""
    at = [(c, i) for c in found for i in range(-1, len(c[1]))]
    for number, words in feet:
        mark = f"[{number}]"
        for k, ((titles, paragraphs, notes), i) in enumerate(at):
            level = next((k for k, (_, t) in titles.items() if mark in t), None) if i < 0 else None
            if level:
                for other, _, _ in found:            # the title stands over the sections under it too
                    if level in other and mark in other[level][1]:
                        other[level] = (other[level][0], other[level][1].replace(mark, ""))
            elif i >= 0 and mark in paragraphs[i]:
                paragraphs[i] = paragraphs[i].replace(mark, "", 1)
            else:
                continue
            notes.append((max(i, 0) + 1, number, words))
            at = at[k:]
            break
    for _, paragraphs, _ in found if feet else ():           # the same footnote again
        paragraphs[:] = [re.sub(r"\[\d+\]", "", p) for p in paragraphs]


def chapters(path, depth=6, heads=None, skip=None, start=None):
    """[(label, [paragraph], [(number of the paragraph, mark, words)])]; headings deeper than `depth` stay in the text."""
    r = Reader()
    page = path.read_text("utf-8", errors="replace").replace("MUeLLER", "MÜLLER")
    a = re.search(r"\*\*\*\s*START OF.*?\*\*\*", page, re.S)
    b = re.search(r"\*\*\*\s*END OF", page)
    r.feed(page[a.end() if a else 0:b.start() if b else None])
    r.close_block()
    found, titles, fresh, out_of = [], {}, False, None          # titles: {level: (where it stands, words)}
    since, feet = 0, []                                         # the footnotes of the chapters from `since` on, where they are printed below them as "[1] ..."
    for at, (kind, text) in enumerate(r.out):
        plain = re.sub(r"\x01.*?\x03", "", text).replace("\n", " ").strip()
        if kind and kind <= depth and (not heads or re.match(heads, plain)):
            if out_of is not None and kind <= out_of:
                out_of = None
            if feet and not re.match(r"(?i)foot-?notes", plain):
                put_feet(found[since:], feet)
                since, feet = len(found), []
            if re.match(LEFT_OUT, plain) or skip and re.match(skip, plain):
                titles = {k: v for k, v in titles.items() if k < kind}
                out_of, fresh = kind, False
                continue
            if not fresh:
                titles = {k: v for k, v in titles.items() if k < kind}
            if fresh and kind in titles:       # headings that follow each other make one title: "THOUGHTS / ON / THE LORD'S SUPPER"
                between = sorted((k for k in titles if k > kind and titles[k][0] > titles[kind][0]), key=lambda k: titles[k][0])
                words = [titles[kind][1], *(titles.pop(k)[1] for k in between), plain]
                titles[kind] = (titles[kind][0], " ".join(words))
            else:
                titles[kind] = (at, plain)
            fresh = True
            continue
        if out_of is not None and (foot := re.match(r"\[(\d+)\]\s*(.+)", plain)):
            feet.append((foot[1], foot[2]))
        if out_of is not None or re.match(r"\W*$", plain) and "\x01" not in text:
            continue
        if fresh or not found:
            found.append((dict(titles), [], []))
        fresh = False
        _, paragraphs, notes = found[-1]
        for m in re.finditer(r"\x01(.*?)\x02(.*?)\x03", text):
            words = r.feet.get(m[1])
            if words:
                words = re.sub(r"^\W{0,2}(?:Footnote )?(?:\d{1,3}|[A-Z]{1,2}|[*†‡§]+)[\]):.]*\s+", "", " ".join(words)).strip()
                notes.append((len(paragraphs) + 1, m[2], re.sub(r"\s+", " ", words)))
        paragraphs.append(re.sub(r"\s*\x01.*?\x03", "", text))
    put_feet(found[since:], feet)
    out = []
    for titles, paragraphs, notes in found:
        notes.sort(key=lambda n: n[0])
        shown = [t for _, t in sorted(v for k, v in titles.items() if k > 1 or len(titles) == 1)]          # the first level is the book's own title
        out.append((" · ".join(texts.tidy(t) for t in shown), paragraphs, notes))
    if start:
        out = out[next(i for i, c in enumerate(out) if re.match(start, c[0])):]
    return [c for c in out if sum(map(len, c[1])) > 60]


if __name__ == "__main__":
    import sys
    from pathlib import Path
    for i, (label, ps, notes) in enumerate(chapters(Path(sys.argv[1]), *(int(x) for x in sys.argv[2:3])), 1):
        print(i, label[:110], "|", len(ps), sum(map(len, ps)), len(notes), "|", ps[0][:50])
