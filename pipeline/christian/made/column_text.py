"""Chapters out of the readings of pipeline/scans/cropped.py, where a page is only its column of text and the notes under it."""
import csv
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import scan


HEADING = re.compile(r"(?i)\W*(?:CAP[IT]{0,2}[IU]?T?UL[UV]M|CAP\.|kap[ií]t[ou]la)")

MARK = re.compile(r"\W*[\dlI*]{1,2}\W")
HEAD = re.compile(r"[^a-z]{6,}$|.*\[?\bCAP\. ?\S{1,6}\]?\W*$")          # a page's running head that scan.py did not know


def body(page, middle=False):
    """The lines of a page without dirt, the head of the page, and the notes in smaller type, also those that stand in its middle
    (if the book has such notes)."""
    lines = [l for l in page.lines if len(re.findall(r"[^\W\d_]", l.text)) > 2 or re.search(r"\w", l.text) and l.right - l.left > 60]
    if not lines:
        return []
    tall = statistics.median(l.bottom - l.top for l in lines)
    lines = sorted((l for l in lines if l.bottom - l.top > (0.3 if re.search(r"[^\W\d_]{4}", l.text) else 0.5) * tall), key=lambda l: l.top)
    while len(lines) > 1 and lines[0].top < 0.14 * page.height and HEAD.match(lines[0].text) and not HEADING.match(lines[0].text):
        lines = lines[1:]
    steps = [b.top - a.top for a, b in zip(lines, lines[1:])]
    if len(steps) < 4:
        return lines
    step = statistics.median([s for s in steps if s > 0.8 * tall] or steps)
    step = statistics.median([s for s in steps if s > 0.9 * step])
    small = [False] * len(lines)
    for i, l in enumerate(lines):
        gaps = ([steps[i - 1]] if i else []) + ([steps[i]] if i < len(steps) else [])
        small[i] = any(0.4 * step < g < 0.89 * step for g in gaps) and l.bottom - l.top < 1.05 * tall
    def notes(i, j):
        gaps = steps[i:j - 1]
        return gaps and statistics.mean(gaps) < 0.86 * step and (j == len(lines) or middle and MARK.match(lines[i].text))

    keep, i = [], 0
    while i < len(lines):
        j = i
        while j < len(lines) and small[j]:
            j += 1
        if notes(i, j):
            i = j
        elif i and i == len(lines) - 1 and steps[i - 1] > 1.1 * step and MARK.match(lines[i].text):        # one line of notes
            i += 1
        else:
            keep.append(lines[i])
            i += 1
    return keep


def clean_edges(lines):
    """Specks at the picture's edge, read as signs at the ends of lines, taken off."""
    if not lines:
        return lines
    lefts = [l.left for l in lines if l.left > 4] or [0]
    edge = max(lefts, key=lambda x: sum(abs(x - y) < 8 for y in lefts))
    for l, after in zip(lines, [*lines[1:], None]):
        if l.left <= 4:
            l.text = re.sub(r"^(?:[^\w„»«(\[§]+|\w(?= ))\s*(?=\w|„)", "", l.text)
            l.left = edge
        l.text = re.sub(r"(?<=\w[-¬])\W+$", "", l.text)
        l.text = re.sub(r"\s+[^\w\s]{1,3}$|\s[^\w\s]+\s\w?$", "", l.text)
        if l.right >= 1694 and after and re.match(r"\W*[a-zà-žſ]", after.text):
            l.text = re.sub(r"(?<=\w)[^\w\s-]+$", "", l.text)
    return lines


def tidy_end(paragraphs):
    """A chapter's paragraphs without the dirt read after its last sentence: a few signs and no whole word."""
    if paragraphs and (m := re.search(r"(?<=[.!?])[“”\"')]?([^.!?]{1,50}[.!?\s]*|(?:[^\w]*\b\w{1,4}\b[^\w]*){1,9})$", paragraphs[-1])):
        rest = m[1]
        if not re.search(r"[^\W\d_]{4}", re.sub(r"\bLIBER\b", "", rest)) and re.search(r"\w|[^\w\s]", rest):
            paragraphs[-1] = paragraphs[-1][:m.start(1)].rstrip()
    return paragraphs


def starts(name):
    """{work: [(leaf, height in thousandths of the page, lines of heading, title)]}, and where each work ends."""
    works = {}
    with open(HERE / "data" / name, encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if row and not row[0].startswith("#"):
                works.setdefault(row[0], []).append((int(row[1]), int(row[2]), int(row[3]), row[4]))
    return works


def chapters(book, rows, clean, middle=False, trim=lambda lines: lines):
    """[(title, paragraphs, heading as read)]. The last row only says where the work ends."""
    pages = {p.leaf: p for p in book if p.height > 1}
    lines = {}
    for leaf in range(rows[0][0], rows[-1][0] + 1):
        if leaf in pages:
            lines[leaf] = clean_edges(trim(body(pages[leaf], middle)))
    place = lambda leaf, line: (leaf, line.top * 1000 / pages[leaf].height)
    out = []
    for (leaf, at, heads, title), (to_leaf, to, *_) in zip(rows, rows[1:]):
        inside = [[l for l in lines.get(n, []) if (leaf, at - 6) <= place(n, l) < (to_leaf, to - 6)] for n in range(leaf, to_leaf + 1)]
        if heads < 0:                                     # the heading and its title, up to the first line that reaches the column's edge
            heads = next((i for i, l in enumerate(inside[0]) if not (HEADING.match(l.text) or l.left > 110 and l.right < 1570)), len(inside[0]))
        heading, inside[0] = inside[0][:heads], inside[0][heads:]
        for page in inside:
            for l in page:
                l.text = clean(l.text)
        out.append((title, tidy_end(scan.paragraphs([[l for l in page if l.text.strip()] for page in inside], 1700)), " / ".join(l.text for l in heading)))
    return out
