"""Archive.org scans (the DjVu XML of the OCR) read into chapters of paragraphs.

Where each chapter begins is kept by hand in data/chapters/<key>.tsv, one line
a chapter: leaf, label and, where the chapter does not open the page, the words
it opens with. `python3 scan.py draft <file>` proposes such a list.
"""
import dataclasses
import difflib
import html
import lzma
import re
import statistics
import sys
from collections import Counter
from dataclasses import dataclass

OBJECT = re.compile(r'<OBJECT\b[^>]*?(?:height="(\d+)"[^>]*width="(\d+)"|width="(\d+)"[^>]*height="(\d+)")', re.S)
TOKEN = re.compile(r'<(PARAGRAPH|LINE)\b|<WORD\b[^>]*coords="([-\d,]+)"[^>]*>([^<]*)</WORD>')
OPENING = re.compile(r"(?i)\W*(?:chapter|chapitre|kapitel|hoofdstuk)\b|\W*[\w-]+ (?:day|lesson|dag)\b\W*$")
NUMERAL = r"[IVXLCivxlc1l|]+|\d+"


@dataclass
class Line:
    text: str
    left: int
    top: int
    right: int
    bottom: int
    starts: bool             # first line of a paragraph as the OCR saw it
    words: list = None       # (word, left, top, right, bottom)


@dataclass
class Page:
    leaf: int
    width: int
    height: int
    lines: list
    head: bool = False       # it had a running head, now taken off


def pages(path):
    """Every leaf of the scan with its lines in reading order, running heads and page numbers taken off."""
    with open(path, encoding="utf-8", errors="replace") as f:
        chunks = f.read().split("<OBJECT ")[1:]
    out = []
    sizes = [(int(m[3] or m[2]), int(m[4] or m[1])) if (m := OBJECT.match("<OBJECT " + c)) else (1, 1) for c in chunks]
    # A spread scanned on its side: the words' coordinates are those of the image before it was turned.
    turned = sum(w > h and max((int(y) for y in re.findall(r'coords="\d+,(\d+)', c)), default=0) > h for (w, h), c in zip(sizes, chunks)) > len(chunks) / 2
    for leaf, chunk in enumerate(chunks, 1):
        w, h = sizes[leaf - 1]
        lines, words, first = [], [], False
        for t in TOKEN.finditer(chunk):
            if t[1]:
                if words:
                    close(lines, words, first)
                    words, first = [], False
                first = first or t[1] == "PARAGRAPH"
            elif t[3].strip():
                x = [int(v) for v in t[2].split(",")[:4]]
                if turned:
                    x = [w - max(x[1], x[3]), max(x[0], x[2]), w - min(x[1], x[3]), min(x[0], x[2])]
                words.append((html.unescape(t[3]).strip(), x[0], min(x[1], x[3]), x[2], max(x[1], x[3])))
        close(lines, words, first)
        lines = [x for x in lines if not re.search(r"(?i)^\W*(?:digitized|d?by) .{0,12}(?:google|[vl]jOO\w*|oogle)\W*$", x.text)]
        out.append(Page(leaf, w, h, lines))
    if sum(p.width > 1.15 * p.height for p in out) > 0.6 * len(out):
        out = [half for p in out for half in halves(p)]
    take_off_heads(out)
    return out


def reread(path):
    """The leaves of a scan as ocr.py read them anew."""
    out = {}
    with lzma.open(path, "rt", encoding="utf-8") as f:
        for row in f:
            leaf, w, h, left, top, right, bottom, first, text = row.rstrip("\n").split("\t", 8)
            p = out.setdefault(int(leaf), Page(int(leaf), int(w), int(h), []))
            p.lines.append(Line(text, int(left), int(top), int(right), int(bottom), first == "1"))
    book = [out.get(n) or Page(n, 1, 1, []) for n in range(1, max(out) + 1)]
    take_off_heads(book)
    return book


def halves(p):
    """A leaf that shows two facing pages, as two: leaf n gives 2n-1 and 2n."""
    middle, sides = p.width / 2, ([], [])
    for x in p.lines:
        sides[(x.left + x.right) / 2 > middle].append(x)
    return [Page(2 * p.leaf - 1 + i, p.width // 2, p.height, side) for i, side in enumerate(sides)]


def bands(book):
    """The columns of a book in two columns whose headings run across both: (leaf, page) for each column of each
    stretch between headings, in reading order; the headings stay as one-line pages, the first line of each only."""
    out = []
    for p in book:
        middle = min(range(int(p.width * 0.35), int(p.width * 0.65), 4), default=0,
                     key=lambda x: (sum(l.left < x < l.right for l in p.lines), abs(x - p.width / 2)))
        if sum(l.left < middle < l.right for l in p.lines) > len(p.lines) / 2:      # one column, in a preface
            out.append((p.leaf, p))
            continue
        across = lambda l: l.left < middle - 0.02 * p.width and l.right > middle + 0.02 * p.width
        heads, edges, rest, last = [], [0], [], None
        for l in sorted(p.lines, key=lambda l: l.top):
            if across(l) and re.match(r"(?i)\W*chapitre\W+[\w.]+\W*$", l.text):
                heads.append(l)
                edges.append(l.top)
                last = None
            elif across(l) and heads and l.top - (last or edges[-1]) < (0.02 if last else 0.06) * p.height:
                edges[-1] = last = l.top    # the title below "CHAPITRE IV."
            elif across(l) and l.top < 0.08 * p.height and not re.search(r"[a-zà-ÿ]{4}", l.text):
                continue                    # a running head
            elif across(l):                 # the lines of the two columns read as one, sometimes with the rule between them
                words = [w for w in l.words if not (len(w[0]) == 1 and w[0] in "1Ijl|!" and abs(w[1] - middle) < 0.02 * p.width)]
                for side in [w for w in words if w[1] + w[3] < 2 * middle], [w for w in words if w[1] + w[3] >= 2 * middle]:
                    close(rest, side, l.starts)
            else:
                rest.append(l)
        for n, top in enumerate(edges):
            end = edges[n + 1] if n + 1 < len(edges) else p.height
            if n:
                out.append((p.leaf, Page(p.leaf, p.width // 2, p.height, [heads[n - 1]])))
            for right in (False, True):
                side = [l for l in rest if ((l.left + l.right) / 2 > middle) == right and top <= (l.top + l.bottom) / 2 < end]
                side.sort(key=lambda l: l.top)
                shift = statistics.median(l.left for l in side) if side else 0
                for l in side:
                    l.left, l.right = int(l.left - shift + 100), int(l.right - shift + 100)
                if side:
                    out.append((p.leaf, Page(p.leaf, p.width // 2, p.height, side)))
    return out


def without_margins(book):
    """Notes in the margin off a page whose lines have no places for their words: what stands beyond the usual edge is cut by its share of the line."""
    for p in book:
        full = [l for l in p.lines if l.right - l.left > 0.5 * p.width]
        if len(full) < 8:
            continue
        slack = 0.01 * p.width
        edge = lambda of: Counter(round(of(l) / slack) for l in full)
        usual = lambda c: max(c, key=lambda k: c[k - 1] + c[k] + c[k + 1]) * slack
        left, right = usual(edge(lambda l: l.left)), usual(edge(lambda l: l.right))
        kept = []
        for l in p.lines:
            if l.left > right - 2 * slack or l.right < left + 2 * slack:
                continue
            share = max(l.right - l.left, 1) / max(len(l.text), 1)
            if l.right > right + 2.5 * slack:
                at = int((right - l.left) / share)
                near = [m.start() for m in re.finditer(r"\[|(?<= )", l.text) if abs(m.start() - at) < 9]
                cut = min(near, key=lambda i: abs(i - at) - 20 * (l.text[i] == "["), default=at)
                l.text, l.right = l.text[:cut].rstrip(), int(right)
            if l.left < left - 4 * slack:
                at = int((left - l.left) / share)
                near = [m.end() for m in re.finditer(r"\]\s*| ", l.text) if abs(m.end() - at) < 9]
                l.text, l.left = l.text[min(near, key=lambda i: abs(i - at), default=at):], int(left)
            if l.text.strip():
                kept.append(l)
        p.lines = kept


def without_asides(book, brackets=True):
    """The Parker Society's page: the notes in the margin and the editor's notes "[1 ...]" at the foot off, and their calls out of the text.
    Without `brackets` the notes have other marks, and "[" may open anything."""
    for p in book:
        full = [l for l in p.lines if l.right - l.left > 0.55 * p.width]
        if len(full) < 5:
            continue
        slack = 0.012 * p.width
        left = statistics.median(l.left for l in full)
        right = statistics.mode(round(l.right / slack) for l in full) * slack
        pitch = statistics.median(b.top - a.top for a, b in zip(full, full[1:]) if b.top > a.top)
        size = statistics.median(l.bottom - l.top for l in full)
        kept = []
        for l in p.lines:
            words = [w for w in l.words or () if (w[1] + w[3]) / 2 > left - 2 * slack and w[1] < right + 0.5 * slack]
            if l.words is None or len(words) == len(l.words):
                kept.append(l)
            elif words:
                close(kept, words, l.starts)
        kept = [l for l in kept if not ((l.bottom - l.top < 0.86 * size or len(l.text) < 8) and l.left > right - 0.3 * (right - left))]
        closeness = lambda ls: statistics.median(len(l.text) / max(l.right - l.left, 1) for l in ls)
        usual = closeness([l for l in full if len(re.findall("[A-Z]", l.text)) < 0.3 * len(l.text)][:12] or full)
        for n, l in enumerate(kept):
            if n > 1 and l.top > 0.3 * p.height and brackets and re.match(r"[\[{][\dl][ '’]", l.text) or n > 1 and l.top > 0.3 * p.height and l.top - kept[n - 1].top > 1.12 * pitch and not re.match(r"\[ ?CHAP", l.text) and (
                    brackets and re.match(r"[\[({]", l.text) or not l.text.isupper() and l.bottom - l.top < 0.92 * size and re.match(r"[<£CLtIf1]{1,2}[\W\dlISsiCo]{0,3} ?\S", l.text)
                    or closeness(kept[n:]) > 1.12 * usual and closeness([l]) > 1.06 * usual and not l.text.isupper()):
                kept = kept[:n]
                break
        if kept and re.search(r"\]\W{0,2}$", kept[-1].text):  # the end of a note whose beginning was not seen
            tail = next((n for n in range(len(kept) - 1, max(len(kept) - 15, 1), -1) if kept[n].top - kept[n - 1].top > 1.12 * pitch), None)
            if tail and not any("[" in l.text for l in kept[tail:]):
                kept = kept[:tail]
        kept = [l for l in kept if re.search(r"[A-Za-z]{3}|^\W*\w{1,2}\W*$", l.text) and not re.fullmatch(r"\W*\w?\W*", l.text) or re.search(r"[a-z0-9][.,;:?!]\W*$", l.text)]
        for l in kept[:4]:                               # running heads: "390 THE SECOND DECADE. [SERM.", "X.] THE SEVENTH PRECEPT"
            if l.top < 0.15 * p.height and re.match(r"(?i)(?:\W*\w{1,4}\W+)?the \w+ decade\b.*|\W*[IVXL]+[.,]? ?\] ?[A-Z' ]{5}|\W*\[ ?(?:s\W?erm|chap)\W*$", l.text):
                kept.remove(l)
        number = re.search(r"^\d{1,3}(?= \D)|(?<=\D )\d{1,3}$", kept[0].text) if len(kept) > 3 else None
        if number and 0 <= p.leaf - int(number[0]) < 60 and kept[1].top - kept[0].top > 1.2 * pitch:
            kept = kept[1:]
        if kept and re.match(r"\d+\W+(?!.*[a-z]{3})[A-Z].{8,}$|(?!.*[a-z]{3})[A-Z].{8,}\W\w{2,3}\W?$", kept[0].text) and re.search(r"\d|G1$|gJ$", kept[0].text):
            kept = kept[1:]
        while kept and re.fullmatch(r"\W*L?(?:BULLINGER|T[A-Z]*DALE)\W*\w{0,3}\W*J?\W*|\W*\w{1,3}\W*\d?\W*", kept[-1].text):
            kept.pop()
        for l in kept:
            l.text = re.sub(r"(?<=[A-Za-z][A-Za-z.,;:?!'’\"”)])[\d*°®™©]{1,2}(?=\W|$)|(?<=[a-z]{2})[\d*°®™©]{1,2}(?=\W|$)", "", re.sub(r"(?<=[a-z])[‘’](?=[;,.:]|$)|(?<=[a-rt-z])[‘’](?= )", "", l.text))
        p.lines = kept
    lines = [l for p in book for l in p.lines]           # words broken at the end of a line whose hyphen was not read
    known = Counter(w for l in lines for w in re.findall(r"[a-z]+", l.text.lower()))
    pairs = {(x, y) for l in lines for t in [re.findall(r"[a-z]+", l.text.lower())] for x, y in zip(t, t[1:])}
    for a, b in zip(lines, lines[1:]):
        x, y = re.search(r"(?<![\w-])([A-Za-z]+)$", a.text), re.match(r"([a-z]+)", b.text)
        if x and y and len(y[1]) > 1 and (whole := known[(x[1] + y[1]).lower()]) > 1 \
                and (min(known[x[1].lower()], known[y[1]]) < 3 or whole > 5 and (x[1].lower(), y[1]) not in pairs):
            a.text += "-"


def rejoined(columns, leaves):
    """The columns of `bands` put together again, one page a leaf."""
    book = [Page(n, 1, 1, []) for n in range(1, leaves + 1)]
    for leaf, column in columns:
        book[leaf - 1].width, book[leaf - 1].height = column.width, column.height
        book[leaf - 1].lines += column.lines
    return book


def close(lines, words, first):
    if words:
        lines.append(Line(re.sub(r" ([,.;:!?])", r"\1", " ".join(w[0] for w in words)), min(w[1] for w in words),
                          int(statistics.median(w[2] for w in words)), max(w[3] for w in words),
                          int(statistics.median(w[4] for w in words)), first, words))


def letters(s):
    return re.sub(r"[^a-zà-ÿ]", "", s.lower().replace("ſ", "s"))


def number_only(s):
    return bool(re.fullmatch(r"[\W_]*(?:\d[\dlIOo ]{0,4}|[ivxlc]{1,7}|[lIOoSJi\d]{1,3})?[\W_]*", s))


def take_off_heads(book):
    """A running head repeats, or nearly, on the pages near it, or stands beside a page number."""
    tops = [letters(next((x.text for x in p.lines if not number_only(x.text)), "")) for p in book]
    level = [statistics.median([q.lines[0].top / q.height for q in book[max(0, i - 15):i + 16] if q.lines] or [0]) for i in range(len(book))]
    for i, p in enumerate(book):
        while p.lines and number_only(p.lines[-1].text) and len(p.lines) > 1:
            p.lines.pop()
        for _ in range(3):
            if not p.lines:
                break
            line, text = p.lines[0], p.lines[0].text
            key = letters(text)
            if number_only(text):
                p.lines.pop(0)
                p.head = p.head or bool(re.search(r"\d", text)) and line.top < p.height * 0.2
                continue
            near = [tops[j] for j in range(max(0, i - 12), min(len(book), i + 13)) if j != i]
            alike = 3 < len(key) < 70 and any(abs(len(o) - len(key)) < 6 and difflib.SequenceMatcher(None, o, key).ratio() > 0.75 for o in near)
            beside = re.match(r"^\W*\d{1,3}\b\W*[^a-zà-ÿ]{4,}$|^[^a-zà-ÿ]{4,}\W+\d{1,3}\W*$", text)
            low = line.top / p.height > level[i] + 0.05
            section = re.match(r"^\W*[\dkA]{1,4}\W+(?:i )?[$§8]\W{0,3}\d+[.,]|^[^\[\]]{0,14}\]\W*[$§8S]?\W{0,3}[\dk]+\b|^.{0,40}[$§]\W{0,4}[IVXTL1Î]+\b.{0,16}\s[\djk$]{2,3}\W*$", text)      # "26 § 9. Its Relation [Gen."
            if not low and section or not low and (alike or beside) and not OPENING.match(text):
                p.lines.pop(0)
                p.head = True
                continue
            break


def take_off_numbers(book):
    """The numbers of the lines, 5, 10, 15, that critical editions print in the margin."""
    for p in book:
        full = [x for x in p.lines if x.right - x.left > 0.55 * p.width]
        if len(full) < 5:
            continue
        left, right = statistics.median(x.left for x in full), statistics.median(x.right for x in full)
        for x in p.lines:
            if x.left < left - 0.015 * p.width:
                x.text = re.sub(r"^\W*(?:[\dioIlSO]{1,2}(?=\s|[a-z]{3})|\d+)\W*", "", x.text)
            if x.right > right + 0.015 * p.width:
                x.text = re.sub(r"\s[\W\dioIlSO]{1,3}$|(?<=[a-z.,:;?-])\W?\d+$|(?<=[a-z][a-z])(?:i?o|5)$", "", x.text)
        p.lines = [x for x in p.lines if re.search(r"[^\W\d_]", x.text)]


APPARATUS = re.compile(r"\W*(?:[zæ2]u ?\d|\d{1,2}(?:/\d+)? \S.*(?:\]|\b[A-Z]{1,2}\b)|\d{1,2}\] |\d\) |[*†]\)? |[a-zA-Z] ?\] )|.{3,60}\]")


def is_reading(line):
    """Whether a line tells how other prints read: "3 ermanung GS glaubigen DET 5 gueten Z"."""
    numbers = len(re.findall(r"(?<![.,\d] )(?<!\d)\d{1,2}(?:/\d{1,2})? [^\W\d]", line))
    signs = len(re.findall(r"\b(?!HERR|GOTT|HERRE|AMEN|JCH|ICH|I\b|V\b|S\b|D\b|M\b|X)[A-Z]{1,10}\d?\b(?!\.)", line))
    small = len(re.findall(r"(?<= )[a-o]{1,2}k?(?= \d| [>&%]|$)", line))                      # prints told by small letters: "2 wöllen dk 3 yhn ed"
    return numbers > 1 and signs + (small > 1) > 0 or numbers > 0 and signs > 1 or numbers > 0 and re.search(r"\w\] |\bfehlt\b", line) is not None or signs > 3


def take_off_apparatus(book, two=False):
    """The foot of a page of a critical edition, in small type set close: readings of other prints and references. The places of the
    Bible in the margin and the leaves of the first print, "[Bl. B iij]", go too. two: another printing of the same text stands under the readings, on every page, and goes with them."""
    for p in book:
        for _ in range(3):
            if len(p.lines) < 8:
                break
            tops = [x.top for x in p.lines]
            steps = [b - a for a, b in zip(tops, tops[1:]) if 0 < b - a < 0.06 * p.height]
            if not steps:
                break
            pitch = statistics.quantiles(steps, n=10)[6]
            k = len(p.lines) - 1
            while k > 2 and tops[k] - tops[k - 1] < 0.9 * pitch:
                k -= 1
            small = statistics.median(x.bottom - x.top for x in p.lines[k:]) < 0.85 * statistics.median(x.bottom - x.top for x in p.lines[:k])
            if not (APPARATUS.match(p.lines[k].text) or len(p.lines) - k > 2 and (small or any(APPARATUS.match(x.text) for x in p.lines[k:k + 3]))):
                break
            p.lines = p.lines[:k]
        app = [is_reading(x.text) for x in p.lines]
        if two:
            keep, on = [], True
            pitch = statistics.median([b.top - a.top for a, b in zip(p.lines, p.lines[1:])] or [0])
            for i, x in enumerate(p.lines):
                if re.match(r"\W*\d+\W+\d+\. \w+ 15\d\d\W*$", x.text):                # the next sermon opens lower on the page
                    on = True
                elif on and i > 1 and (app[i] and (sum(app[i:i + 4]) > 1 or re.match(r"\W*\d", x.text)) or re.match(r"\W*\d", x.text) and x.top - p.lines[i - 1].top > 1.25 * pitch and any(app[i:i + 4])):
                    on = False
                if on and not re.fullmatch(r"\W*\d{1,2}\W*", x.text):
                    keep.append(x)
            p.lines, app = keep, [False] * len(keep)
        foot = next((i for i in range(3, len(app)) if app[i] and p.lines[i].top > 0.3 * p.height and (sum(app[i:i + 4]) > min(2, len(app) - i - 1) or i > len(app) - 4 and re.match(r"\W*\d", p.lines[i].text))), None)
        p.lines = p.lines[:foot]
        low = next((i for i, x in enumerate(p.lines) if i > 3 and x.top > 0.5 * p.height and re.match(r"\W*[zæ2]u ?\d+ [^\W\d]", x.text)), None)     # glosses of the margin, told at the foot
        p.lines = [x for x in p.lines[:low] if not re.match(r"\W*Luthers Werke\W+[\w. ]{1,14}$|\W*\d{1,2} \S+$", x.text) or x is not p.lines[-1]]
        full = [x for x in p.lines if x.right - x.left > 0.55 * p.width]
        if len(full) < 5:
            continue
        left, right = statistics.median(x.left for x in full), statistics.median(x.right for x in full)
        p.lines = [x for x in p.lines if x.right > left + 0.02 * p.width and x.left < right - 0.03 * p.width]     # glosses in the margin
        for x in p.lines:
            if x.left < left - 0.05 * p.width:
                x.text = re.sub(r"^\W*(?:\d\W? ?)?[^\W\d]\S{1,6} ?\d+\W{1,3}\d+(?:\W+\d+)?f*\.?\W* (?=\S)", "", x.text)
            if x.right > right + 0.05 * p.width:
                x.text = re.sub(r"\s\W*(?:\d\W? ?)?[^\W\d]\S{1,6} ?\d+\W{1,3}\d+(?:\W+\d+)?f*\W*$", "", x.text)
            x.text = re.sub(r"\s*[\[(][BV][li1]\W[^\])]{1,14}[\])]?[*°]?\s*|\s*[\[(][CLXVIJTYOU1il!|xcv]{1,12}[\W\dv]{0,4}[\])]\s*", " ", x.text).strip()
        p.lines = [x for x in p.lines if x.text]


def take_off_running_heads(book):
    """In a critical edition the line over the page: "8 Crucigers Sommerpostille." or "Epistel am Ostertage. 1. Kor. 5, 6-8. 203"."""
    for p in book:
        if p.lines and p.lines[0].top < 0.14 * p.height and len(p.lines[0].text) < 100 and re.match(r"\W*(?:\d{1,3}\W+\D.*[.)\]]\W*$|\D.*[.,)\]] ?[\dlOSZ!]{1,4}\W*$)", p.lines[0].text):
            del p.lines[0]


def body_width(book):
    wide = [x.right - x.left for p in book for x in p.lines]
    return statistics.quantiles(wide, n=10)[6] if len(wide) > 10 else 1


def is_heading(line, width):
    """Short and set in the middle, or in capitals."""
    t = line.text.strip()
    caps = sum(c.isupper() for c in t) > 0.6 * max(1, sum(c.isalpha() for c in t))
    return caps and len(t) < 90 or line.right - line.left < 0.62 * width


def draft(book):
    """Proposed chapters: (leaf, heading text, opening words when it is inside a page)."""
    width, found = body_width(book), []
    for p in book:
        for k, line in enumerate(p.lines):
            opens = k == 0 and not p.head and len(p.lines) > 4 and is_heading(line, width)
            named = re.match(rf"(?i)\W*(chapter|chapitre|lecture|sermon|kapitel|hoofdstuk|part|book|letter|lettre)\W+({NUMERAL})\b|[\w-]+ (?:day|lesson|dag)\W*$", line.text) \
                and line.right - line.left < 0.7 * width
            below = p.lines[k + 1] if k + 1 < len(p.lines) else None
            numbered = below and re.fullmatch(r"[^\w]*[IVXLCUilvxcTn1]{1,8}[.,•]?\W*", line.text) and is_heading(line, width) \
                and len(letters(below.text)) > 3 and sum(c.isupper() for c in below.text) > 0.7 * sum(c.isalpha() for c in below.text)
            if not (opens or named or numbered):
                continue
            head = []
            for x in p.lines[k:k + 6]:
                if not is_heading(x, width):
                    break
                head.append(x.text.strip())
            found.append((p.leaf, " / ".join(head)[:140], line.text.strip() if k else ""))
    return found


def join(parts, known=None):
    """Lines into one paragraph; a hyphen at a line's end goes, unless the word is only known with it."""
    text = ""
    for s in parts:
        s = s.strip()
        m = re.search(r"([^\W\d_]+)[-¬⸗=]$", text)
        if m and re.match(r"[a-zà-ÿſ]", s):
            tail = re.match(r"[^\W\d_]+", s)[0]
            keep = known and (m[1] + "-" + tail).lower() in known and (m[1] + tail).lower() not in known
            text = text[:-1] + ("-" if keep else "") + s
        elif text.endswith("¬"):
            text = text[:-1] + s
        else:
            text = f"{text} {s}" if text else s
    return re.sub(r"\s+", " ", text)


def foot(lines, height):
    """Where the notes at the foot of a page begin: a mark, and smaller print or closer lines from there on."""
    step = [b.top - a.top for a, b in zip(lines, lines[1:])]
    for i, x in enumerate(lines):
        if i < 2 or not re.match(r"[*†‡§•]+\)?\s?\w|[1-9¹²³]\d?\s?\)|[1-9¹²³]\s?[A-Z(]", x.text):
            continue
        rest = lines[i:]
        if i > len(lines) * 0.5 and x.bottom - x.top < 0.92 * height and all(y.bottom - y.top < height * 1.02 for y in rest):
            return i
        above, below = statistics.median(step[:i - 1] or [1]), statistics.median(step[i:] or [0])
        if (len(rest) == 1 and i > len(lines) * 0.8 or below and below < 0.94 * above) and re.match(r"[*†‡1¹]" if i > len(lines) * 0.35 else r"1\)" if len(lines) < 38 else r"1\)|1 [A-Z]", x.text):
            return i
    return len(lines)


def paragraphs(lines_by_page, width):
    """Paragraphs across page ends; a note at a page's foot is held back until the paragraph it interrupts is done."""
    out, current, held = [], [], []

    def flush():
        nonlocal current
        if current:
            out.append(join(current))
        current = []
        out.extend(held)
        held.clear()

    for lines in lines_by_page:
        if not lines:
            continue
        edge = statistics.median(x.left for x in lines)
        height = statistics.median(x.bottom - x.top for x in lines)
        note = foot(lines, height)
        for i, x in enumerate(lines[:note]):
            indented = x.left - edge > 0.025 * width
            before = lines[i - 1] if i else None
            short = before is not None and before.right < statistics.median(y.right for y in lines) - 0.12 * width
            ended = not current or re.search(r"[.!?:;'\"”’»)\]—-]\W*$", current[-1]) and not re.search(r"\w[-¬]$", current[-1])
            if current and (before is None and indented and ended and not re.match(r"[a-z]", x.text)
                            or before is not None and (indented and ended and before.left - edge < 0.025 * width or short and ended)
                            and not re.match(r"[a-z]", x.text)):
                flush()
            current.append(x.text)
        if note < len(lines):
            held.append(join([x.text for x in lines[note:]]))
    flush()
    return [p for p in out if len(letters(p)) > 1]


def stanzas(lines_by_page, width):
    """Verse: one paragraph a stanza, its lines kept."""
    out = []
    for lines in lines_by_page:
        steps = [b.top - a.top for a, b in zip(lines, lines[1:]) if b.top > a.top]
        step = statistics.median(steps) if steps else 0
        for i, x in enumerate(lines):
            if out and re.match(r"[a-z]", x.text) and not re.search(r"[.!?]$", out[-1][-1]):      # the end of a line too long for the page
                out[-1][-1] = join([out[-1][-1], x.text])
                continue
            if i == 0 and (not out or not re.search(r"[,\w]$", out[-1][-1])) or i and x.top - lines[i - 1].top > 1.35 * step:
                out.append([])
            out[-1].append(x.text)
    return ["\n".join(s) for s in out]


def chapters(book, listed, verse=False, exact=False):
    """[(label, [paragraph])] for the hand-kept list [(leaf, label, opening words)]; "-" as label skips a stretch.
    `exact`: the opening words come after the heading, which has a "-" of its own."""
    width, starts = body_width(book), []
    for leaf, label, words in listed:
        lines = book[leaf - 1].lines if leaf <= len(book) else []
        at = 0
        if words and lines:
            key = letters(words)
            ratio = lambda i: difflib.SequenceMatcher(None, letters(lines[i].text)[:len(key) + 4], key).ratio()
            after = starts[-1][1] if starts and starts[-1][0] == leaf else 0       # of two headings that read alike, the later
            at = max(range(len(lines)), key=lambda i: (ratio(i), i >= after))
            if ratio(at) < 0.85:
                at = opened(lines, key, at)
        starts.append((leaf, at, label))
    out = []
    for n, (leaf, at, label) in enumerate(starts):
        to_leaf, to = starts[n + 1][:2] if n + 1 < len(starts) else (len(book) + 1, 0)
        chunk = [p.lines[at if p.leaf == leaf else 0: to if p.leaf == to_leaf else None] for p in book[leaf - 1:to_leaf]]
        if label == "-":
            continue
        if verse:            # the heading is always one line, however it was read
            out.append((label, stanzas([chunk[0][1:]] + chunk[1:], width)))
        else:
            out.append((label, paragraphs(chunk if exact else without_heading(chunk, label, width), width)))
    return out


def opened(lines, key, otherwise):
    """The line that begins with the letters `key`; a line that has them inside is made into two."""
    found = "".join(letters(x.text) for x in lines).find(key)
    if found < 0:
        return otherwise
    for i, x in enumerate(lines):
        size = len(letters(x.text))
        if found < size:
            break
        found -= size
    if found:
        cut = next(n for n in range(len(x.text)) if len(letters(x.text[:n + 1])) > found)
        lines[i:i + 1] = [dataclasses.replace(x, text=x.text[:cut].rstrip()), dataclasses.replace(x, text=x.text[cut:], starts=True)]
        i += 1
    return i


def without_heading(chunk, label, width):
    """The heading is shown as the chapter's label, so its lines come off the text."""
    if chunk and chunk[0]:
        key, lines, off = letters(label), chunk[0], 0
        for n, line in enumerate(lines[:min(7, len(lines) - 1)], 1):
            text = re.sub(r"^\W{0,3}(?:[$§&8S]\W{1,4})?[\dIVXlk]{1,5}[.,:]\W*", "", line.text)
            numbered = n == 1 and label.startswith("§") and text != line.text and (
                letters(text)[:6] == key.lstrip("0123456789")[:6] or difflib.SequenceMatcher(None, letters(text), key.lstrip("0123456789")[:len(letters(text)) + 2]).ratio() > 0.8)
            if not is_heading(line, width) and not numbered:
                break
            t = letters(text) or letters(line.text)
            caps = sum(c.isupper() for c in line.text) > 0.7 * max(1, sum(c.isalpha() for c in line.text))
            alike = max((difflib.SequenceMatcher(None, t, key[i:i + len(t)]).ratio() for i in range(0, max(1, len(key) - len(t) + 1))), default=0)
            if len(t) <= 3 or alike >= (0.55 if caps else 0.7) or re.match(rf"(?i)\W*(?:chapter|cap[iu]t[uv]l[uv]m|{NUMERAL})\b", line.text) and n == off + 1:
                off = n
        chunk = [lines[off:]] + chunk[1:]
    return chunk


if __name__ == "__main__":
    for row in draft(pages(sys.argv[2])):
        print("\t".join(map(str, row)))
