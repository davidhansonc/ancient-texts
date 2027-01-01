"""Fulton J. Sheen, The Divine Romance: seven addresses delivered in the Catholic Radio Hour from March 9, 1930 (Our Sunday
Visitor, Huntington, Indiana, no copyright notice). From the words of the PDF at
https://distantreader.org/stacks/pamphlets/pdf/005195434.pdf, put back into lines by where they stand.

    pdftotext -bbox 005195434.pdf words.html
    python made/sheen.py words.html      # writes data/sheen-romance.txt.xz
"""
import html
import lzma
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHAPTERS = [(5, "Author's Introduction", "INTRODUCTION"), (7, "I. Man's Quest for God", "GOD"), (17, "II. The Blessed Trinity", "TRINITY"), (26, "III. Love's Overflow", "OVERFLOW"),
            (37, "IV. God's Quest for Man", "MAN"), (47, "V. The Divine Equation", "EQUATION"), (59, "VI. The Pulpit of the Cross", "CROSS"), (68, "VII. Dying and Behold We Live", "LIVE")]
LAST = 78
FIXES = [line.replace("\\n", "\n").split("\t") for line in (HERE.parent / "data/sheen-fixes.tsv").read_text("utf-8").splitlines() if line]


def lines_of(page):
    """[(left, right, top, text)]: words whose middles are at the same height make a line."""
    words = sorted(((float(b) + float(d)) / 2, float(a), float(c), html.unescape(w)) for a, b, c, d, w in
                   re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', page))
    rows = []
    for y, a, c, w in words:
        if rows and y - rows[-1][0] < 5.5:
            rows[-1][1].append((a, c, w))
        else:
            rows.append((y, [(a, c, w)]))
    return [(min(r)[0], max(x[1] for x in r), y, " ".join(x[2] for x in sorted(r))) for y, r in rows]


def main(path):
    pages = Path(path).read_text("utf-8").split("<page ")[1:]
    starts, chapters = {leaf: (label, end) for leaf, label, end in CHAPTERS}, []
    for n, page in enumerate(pages, 1):
        if n < CHAPTERS[0][0] or n == 6 or n > LAST:
            continue
        rows = lines_of(page)
        head = next((i for i, r in enumerate(rows[:4]) if "ROMANCE" in r[3]), None)
        if head is not None:
            rows = rows[head + 1:]
        while rows and len(re.findall("[A-Za-z]{2}", rows[0][3])) == 0:
            rows.pop(0)
        if n in starts:
            label, end = starts[n]
            chapters.append((label, [""]))
            at = next(i for i, r in enumerate(rows[:5]) if r[3].strip().upper() == r[3].strip() and end in r[3])
            rows = rows[at + 1:]
        body = [r for r in rows if r[1] - r[0] > 0.5 * max(x[1] - x[0] for x in rows)]
        for left, right, _, text in rows:
            if len(re.findall("[A-Za-z]", text)) < 2:
                continue
            paragraphs, margin = chapters[-1][1], sorted(r[0] for r in body)[len(body) // 3]
            if paragraphs[-1] and 8 < left - margin < 60 and not paragraphs[-1].endswith("-"):
                paragraphs.append("")
            joined = paragraphs[-1]
            paragraphs[-1] = joined[:-1] + text if re.search("[a-z]-$", joined) else f"{joined} {text}".strip()
    out = ["## romance\tThe Divine Romance, 1930"]
    for label, paragraphs in chapters:
        out += [f"# {label}", *(clean(p) for p in paragraphs if p)]
    text = re.sub(r"['’](?=i)", "", "\n".join(out)) + "\n"          # a speck before the dot of an i
    for old, new in FIXES:
        if old not in text:
            print("not found:", old)
        text = text.replace(old, new)
    (HERE.parent / "data/sheen-romance.txt.xz").write_bytes(lzma.compress(text.encode(), preset=9))
    print(len(chapters), len(text))


def clean(p):
    p = re.sub(r"\s+([,.;:?!])(?=\s|$)", r"\1", re.sub(r"\s+—\s*|\s*—\s+", "—", p))
    return re.sub(r"\s{2,}", " ", p).strip()


if __name__ == "__main__":
    main(*sys.argv[1:])
