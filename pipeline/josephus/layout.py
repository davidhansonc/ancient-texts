"""
What is printed where on a page of Niese's Josephus, from the words read_scan.py found: the lines of the text, and the
readings under it as entries, each word with every way it was read.
"""
import csv
import lzma
import re
from collections import defaultdict
from dataclasses import dataclass, field

TEXT = ("Greek@1", "grc@1")
NOTES = ("Greek+lat@1.5", "Greek+lat@1", "Greek+lat@2", "grc+lat@1.5")
GAP = 72        # between two entries; words of one entry stand about 30 apart, or 65 where an asterisk was


@dataclass
class Word:
    left: int
    top: int
    right: int
    bottom: int
    text: str


@dataclass
class Cluster:
    """A word of the notes (or a few, where the readings divide them differently): what each reading made of it."""
    left: int
    right: int
    reads: dict = field(default_factory=dict)       # reading -> text
    star: bool = False


@dataclass
class Page:
    leaf: int
    rule: int | None
    header: str = ""
    text: dict = field(default_factory=dict)        # reading -> [(top, [Word])]
    entries: list = field(default_factory=list)     # [[Cluster]]


def load(path):
    """leaf -> {reading: [Word]}, each reading in the order of the page, and the place of the rule."""
    leaves = defaultdict(lambda: defaultdict(list))
    with lzma.open(path, "rt", encoding="utf-8") as f:
        for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            leaves[int(r[0])][r[1]].append(Word(*map(int, r[3:7]), r[8]))
    return leaves


def rows(words, apart):
    """Words grouped in lines of print by their height on the page."""
    lines = []
    for w in sorted(words, key=lambda w: (w.top + w.bottom) / 2):
        middle = (w.top + w.bottom) / 2
        for line in lines[-3:]:
            if abs(line[0] - middle) < apart:
                line[1].append(w)
                line[0] = sum((x.top + x.bottom) / 2 for x in line[1]) / len(line[1])
                break
        else:
            lines.append([middle, [w]])
    return [(y, sorted(ws, key=lambda w: w.left)) for y, ws in sorted(lines, key=lambda line: line[0])]


def most(places):
    """Where most lines begin, or end."""
    places = sorted(places)
    return max(places, key=lambda x: sum(abs(x - y) < 15 for y in places))


def clusters(lines_by_reading):
    """The words of one line, put together from its readings by where they stand."""
    spans = sorted(((w.left, w.right, name, w) for name, ws in lines_by_reading.items() for w in ws
                   if not re.fullmatch(r"[|_.,'‘’`´~:;·-]+", w.text)), key=lambda x: x[:3])
    found, sides = [], []
    for left, right, name, w in spans:
        # the same place: overlapping by more than a sliver
        if found and left < found[-1].right - 10:
            c = found[-1]
            c.right = max(c.right, right)
            sides[-1].append((left, right))
        else:
            c = Cluster(left, right)
            found.append(c)
            sides.append([(left, right)])
        c.reads[name] = (c.reads[name] + " " if name in c.reads else "") + w.text
    for c, at in zip(found, sides):
        c.left, c.right = sorted(x for x, _ in at)[len(at) // 4], sorted(x for _, x in at)[len(at) * 3 // 4]
    return [c for c in found if len(c.reads) > 1 or len(lines_by_reading) < 3]


def entries(words, stars, rule):
    """The notes as printed: first the lines about the whole page, then entry by entry."""
    words = {name: [w for w in words.get(name, []) if re.search(r"\w|—", w.text)] for name in NOTES}
    lines = {name: rows(words[name], 30) for name in NOTES if words[name]}
    if not lines:
        return []
    edge = most(ws[0].left for ls in lines.values() for _, ws in ls)
    wide = most(ws[-1].right for ls in lines.values() for _, ws in ls)
    for name in lines:          # the edges of the page and its shadow are read as letters too
        inside = [w for w in words[name] if edge - 25 < w.left and w.right < wide + 45]
        lines[name] = rows(inside, 30)
    lines = {name: ls for name, ls in lines.items() if ls}
    if not lines:
        return []
    base = lines[max(lines, key=lambda n: len(words[n]))]
    out, last_right = [], None
    for y, ws in base:
        if ws[-1].right - ws[0].left < 300 and len(ws) <= 2 and max(w.bottom - w.top for w in ws) < 60 and ws[0].left > edge + 150:
            continue        # letters written above a word of the next line
        same = {}
        for name, other in lines.items():
            near = min(other, key=lambda line: abs(line[0] - y))
            if abs(near[0] - y) < 25:
                same[name] = near[1]
        row = clusters(same)
        row = [c for i, c in enumerate(row) if not (set("".join(c.reads.values())) <= set("—-–| .") and
                                                    ((i and c.left - row[i - 1].right > 50) or (i + 1 < len(row) and row[i + 1].left - c.right > 50)))]
        if not row:
            continue
        for x, sy in stars:
            if abs(sy + 19 - y) < 45:
                after = min((c for c in row if c.left > x), key=lambda c: c.left, default=None)
                if after and after.left - x < 60:
                    after.star = True
        number = any(re.match(r"\d{1,2}\b", t) for t in row[0].reads.values())
        fresh = row[0].left - edge > 45 or last_right is None or last_right < wide - 32 or (number and row[0].left - edge < 30)
        for i, c in enumerate(row):
            space = c.left - row[i - 1].right if i else 0
            new = any(re.fullmatch(r"\d{1,2}[.\]]?", t.split()[0]) for t in c.reads.values())
            if (fresh if i == 0 else space > (50 if new else GAP)) or not out:
                out.append([])
            out[-1].append(c)
        last_right = row[-1].right
    return out


def pages(path):
    for leaf, words in sorted(load(path).items()):
        rule = words["rule"][0].top if words.get("rule") else None
        page = Page(leaf, rule)
        for name in TEXT:
            lines = rows(words.get(name, []), 32)
            page.text[name] = lines[1:]
            if lines and name == TEXT[0]:
                page.header = " ".join(w.text for w in lines[0][1])
        if rule:
            page.entries = entries(words, [(w.left, w.top) for w in words.get("star", [])], rule)
        yield page
