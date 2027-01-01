"""
Russian writers from the reading pages of azbyka.ru, whose robots.txt and terms allow it: only the authors' own words, from editions printed
before 1918 (some in the modern spelling of a reprint). Editors' notes and introductions are left out; notes that only name a place
in Scripture go into the text in brackets.

    python made/azbyka.py PAGES [AUTHOR~WORK]      (PAGES has the saved pages, AUTHOR~WORK.html and AUTHOR~WORK~PART.html;
                                                   with a work it only prints that work's chapters)

The works are listed in data/azbyka-works.tsv.
"""
import lzma
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REF = re.compile(r"^(см\.? ?)?(\d ?)?[А-Яа-яЁёІіѲѳѢѣ]{1,12}\.? ?\d{1,3}[:,. ] ?\d[\d\s,:;.–\-и]*\.?$", re.I)


class Page(HTMLParser):
    def __init__(self, notes):
        super().__init__(convert_charrefs=True)
        self.notes, self.out, self.text, self.heading, self.skip, self.sup = notes, [], "", 0, 0, None

    def flush(self, heading=0):
        text = re.sub(r"\s+", " ", self.text).strip()
        text = re.sub(r"\s+([,.;:!?)»])", r"\1", text)
        if text:
            self.out.append((heading, text))
        self.text = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.skip:
            self.skip += tag in ("script", "style", "svg")
        elif tag in ("script", "style", "svg"):
            self.skip = 1
        elif tag in ("h1", "h2", "h3", "h4", "h5"):
            self.flush()
            self.heading = int(tag[1])
        elif tag in ("p", "div", "li", "tr", "blockquote", "table") and not self.heading:
            self.flush()
        elif tag == "br":
            self.text += " "
        elif tag == "a" and re.match(r"#(foot)?note\d+$", a.get("href") or ""):
            self.sup = a["href"][1:]

    def handle_endtag(self, tag):
        if self.skip:
            self.skip -= tag in ("script", "style", "svg")
        elif tag in ("h1", "h2", "h3", "h4", "h5"):
            self.flush(self.heading or 1)
            self.heading = 0
        elif tag in ("p", "div", "li", "tr", "blockquote", "table") and not self.heading:
            self.flush()
        elif tag == "a" and self.sup:
            note = self.notes.get(self.sup, "")
            if not self.heading and len(note) < 90 and all(REF.match(x.strip()) for x in note.rstrip(".").split(";")):
                self.text += f" ({note.rstrip('.')})"
            self.sup = None

    def handle_data(self, data):
        if not self.skip and not self.sup:
            self.text += data


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).replace("&nbsp;", " ").strip()


def page(html):
    start = html.find('<div class="book">', html.find('id="selectable-content"'))
    end = min(x for x in (html.find('class="after-text-vignette"', start), html.find('<p class="h2">Примечания', start), html.find('id="book-chapters"', start), len(html)) if x > 0)
    notes = {m[1]: plain(re.sub(r"(?s)<a href=\"#\w+_return\">.*?</a>", "", m[2])) for m in re.finditer(r'(?s)<a id="((?:foot)?note\d+)"></a>\s*<div class="note">(.*?)</div>', html[end:])}
    p = Page(notes)
    p.feed(html[start:html.rfind("<", 0, end + 1)])
    p.flush()
    return p.out


def parts(pages, work):
    """The pages of a work in the order of its contents, without those that repeat an earlier one."""
    index = (pages / f"{work}.html").read_text("utf-8", "replace")
    names = list(dict.fromkeys(re.findall(r'href="\./(\d[\d_]*)"', index)))
    seen, out = set(), []
    for name in names:
        f = pages / f"{work}~{name}.html"
        if f.exists():
            blocks = page(f.read_text("utf-8", "replace"))
            if str(blocks) not in seen:
                seen.add(str(blocks))
                out.append((name, blocks))
    return out or [("", page(index))]


def chapters(blocks):
    """[(title, paragraphs)], a run of headings with nothing between them making one title."""
    out, run = [], []
    for heading, text in blocks:
        if heading:
            run.append(text)
        else:
            if run or not out:
                out.append((run, []))
                run = []
            out[-1][1].append(text)
    return out


def read(pages, work, skip=""):
    """[(title, paragraphs)] of a work."""
    found = []
    for _, blocks in parts(pages, work):
        for titles, paragraphs in chapters(blocks):
            titles = [t for t in titles if not re.fullmatch(r"[\W_]*", t)]
            paragraphs = [p for p in paragraphs if re.search(r"\w", p)]
            if len(paragraphs) < 2 and len("".join(paragraphs)) < 20 or skip and re.match(skip, titles[0] if titles else paragraphs[0], re.I):
                continue
            years = [t for t in titles if re.fullmatch(r"1[78]\d\d( год.?)?", t)]
            aside = [t for t in titles[1:] if t[0] == "(" and t not in years]            # where a sermon was given
            title = " · ".join(t.rstrip(".") for t in titles if t not in years and t not in aside) + (f" ({years[0][:4]})" if years else "")
            if found and not title:                                                    # a page that goes on with the chapter before
                found[-1][1].extend(paragraphs)
            else:
                found.append((title, aside + paragraphs))
    return found


def works():
    for row in (HERE / "data/azbyka-works.tsv").read_text("utf-8").splitlines():
        if not row.startswith("#"):
            yield row.split("\t")


if __name__ == "__main__":
    pages = Path(sys.argv[1])
    if len(sys.argv) > 2:
        skip = next((w[6] for w in works() if w[2].replace("/", "~") == sys.argv[2]), "")
        for title, paragraphs in read(pages, sys.argv[2], skip):
            print(len(" ".join(paragraphs)), title, "::", paragraphs[0][:60])
    else:
        with lzma.open(HERE / "data/orthodox-azbyka.txt.xz", "wt", encoding="utf-8") as f:
            for author, key, work, title, edition, info, skip in works():
                f.write(f"## {key}\t{edition}\n")
                found = read(pages, work.replace("/", "~"), skip)
                for n, (name, paragraphs) in enumerate(found, 1):
                    f.write(f"# {name or ('Введение' if n == 1 and len(found) > 1 else title.split(' (')[0])}\n" + "".join(p + "\n" for p in paragraphs))
                print(key, len(found), sum(len(p) for _, ps in found for p in ps))
