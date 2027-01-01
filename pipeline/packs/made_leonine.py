#!/usr/bin/env python3
"""
The readings in the Leonine edition of Thomas Aquinas (Rome, 1882-1918, volumes 1 to 13), from its scans at archive.org. Run by
hand; the result is kept in data/aquinas-readings.tsv.xz, which load_readings.py puts into the pack.

    python made_leonine.py aquinas-pack.db SCANS data/aquinas-readings.tsv.xz

At the foot of its page a note says "a) diversas species. - diversa D.": the words of the text, then what other manuscripts
and editions have. The text above it is lined up with the pack's (the Paris edition of 1871-80) by runs of four words.
"""
from __future__ import annotations

import argparse
import lzma
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import Aligned        # noqa: E402
from made_vulgate import joined, near, pages, words        # noqa: E402

VOLUMES = {
    "operaomniaiussui01thom": ("1882", "on-interpretation posterior-analytics"), "operaomniaiussui02thom": ("1884", "physics"),
    "operaomniaiussui03thom": ("1886", "on-the-heavens generation-and-corruption meteorology"),
    **{f"operaomniaiussui{n:02}thom": (y, "summa") for n, y in ((4, "1888"), (6, "1891"), (7, "1892"), (8, "1895"), (9, "1897"), (10, "1899"), (11, "1903"), (12, "1906"))},
    "sanctithomaeaqui0005unse": ("1889", "summa"), "operaomniaiussui13thom": ("1918", "contra-gentiles"),
}
START = re.compile(r"^\W*[^\s()]{1,3}\) ?(?=\S)")
NOTE = re.compile(r"(?:^|(?<=[.\s]))[^\s()\w]?[^\s()]{1,3}\) ?(?=[^\s\d])")
COMMENTARY = re.compile(r"Commentaria\b|Cardinalis\b|Caietani|Ferrariensis|Synopsis|Textus\b")


def split_page(page):
    """(text lines, note lines) of a page; each note column is read to its end."""
    first = [l[0][1] for l in page if START.match(" ".join(w[4] for w in l)) and re.search(r"\.? ?[-–—] ", " ".join(w[4] for w in l))]
    if not first:
        return [" ".join(w[4] for w in l) for l in page], []
    top = min(first) - 12
    below = sorted((l for l in page if l[0][1] >= top), key=lambda l: l[0][1])
    end = next((l[0][1] for l in below if COMMENTARY.search(" ".join(w[4] for w in l))), 10 ** 6)
    wide = max(w[2] for l in page for w in l)
    notes = [l for l in below if l[0][1] < end - 8]
    left, right = [l for l in notes if l[0][0] < wide * 0.47], [l for l in notes if l[0][0] >= wide * 0.47]
    return ([" ".join(w[4] for w in l) for l in page if l[0][1] < top],
            [" ".join(w[4] for w in l) for l in left] + [" ".join(w[4] for w in l) for l in right])


NUMBERED = re.compile(r"(?:^|(?<=[.\s]))[l1-9][\dloO]? (?=[^\s\d][^\]]{0,70}(?:\]| om\b))")


def split_gentiles(page):
    """The Summa contra Gentiles: two columns read as one line, and notes that begin with the number of their line."""
    if not page:
        return [], []
    flat = lambda l: " ".join(w[4] for w in l)
    end = next((l[0][1] for l in sorted(page, key=lambda l: l[0][1]) if re.search(r"Commentaria|Ferrariensis", flat(l))), 10 ** 6)
    first = [l[0][1] for l in page if l[0][1] < end and re.match(r"^\W*[l1-9][\dloO]? [^\d\W][^\]]{0,70}(?:\]| om\b)", flat(l))]
    top = min(first, default=end) - 12
    text, notes = [l for l in page if l[0][1] < top], [l for l in page if top <= l[0][1] < end - 8]
    middle = (min(w[0] for l in page for w in l) + max(w[2] for l in page for w in l)) / 2
    halves = [[], []]
    for l in sorted(text, key=lambda l: l[0][1]):
        for side in (0, 1):
            part = [w for w in l if (w[0] + w[2] > 2 * middle) == bool(side)]
            if part:
                halves[side].append(flat(part))
    return halves[0] + halves[1], [flat(l) for l in sorted(notes, key=lambda l: (l[0][0] > middle, l[0][1]))]


def one_volume(path: Path, pack_words: list[str], count: Counter, gentiles=False):
    stream, notes = [], []                        # the volume's words; (from, to, lemma, reading)
    for page in pages(path):
        text, foot = split_gentiles(page) if gentiles else split_page(page)
        a = len(stream)
        stream += words(joined(text))
        whole = joined(foot)
        marks = list((NUMBERED if gentiles else NOTE).finditer(whole))
        for m, n in zip(marks, marks[1:] + [None]):
            lemma, dash, reading = whole[m.end():n.start() if n else None].partition(" - ") if " - " in whole[m.end():n.start() if n else None] else \
                re.sub(r" ?[—–] ?", " — ", whole[m.end():n.start() if n else None]).partition(" — ")
            if gentiles:
                lemma, dash, reading = re.sub(r" om\b\.?", "] om.", whole[m.end():n.start() if n else None], count=1).partition("]")
            lemma, reading = re.sub(r"\s+", " ", lemma).strip(" .,"), re.sub(r"\s+", " ", reading).strip()
            if not dash or not lemma or not reading or len(words(lemma)) > 14 or len(reading) > 700 or not re.search(r"[A-Za-z]", reading):
                continue
            notes.append((a, len(stream), lemma, reading))
    line = Aligned(stream, pack_words)
    count["notes"] += len(notes)
    out, last, page = [], 0, None
    for a, b, lemma, reading in notes:
        if (a, b) != page:
            page, last = (a, b), a
        ws = words(lemma)
        if not ws:
            continue
        n = len(ws)
        at = next((i for i in range(last, b - n + 1) if all(near(x, y) for x, y in zip(ws, stream[i:i + n]))), None)
        if at is None:
            at = next((i for i in range(a, b - n + 1) if all(near(x, y) for x, y in zip(ws, stream[i:i + n]))), None)
        else:
            last = at
        if at is None:
            count["lemma not on its page"] += 1
            continue
        j = line(at)
        if j is None:
            count["page not in the pack"] += 1
            continue
        out.append((j, lemma, reading))
    print(path.stem, f"{line.share:.2f}", len(notes), len(out), flush=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("scans", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args(argv)
    con, count, rows = sqlite3.connect(a.db), Counter(), []
    texts = {}
    for name, (year, works) in VOLUMES.items():
        if works not in texts:
            pack_words, where = [], []
            for work in works.split():
                for chapter, ref, text in con.execute(
                        "SELECT b.ref, p.ref, p.text FROM passages p JOIN versions v ON v.id = p.version_id JOIN books b ON b.id = p.book_id "
                        "JOIN works w ON w.id = b.work_id WHERE w.key = ? AND v.language = 'lat' ORDER BY b.ord, p.ord", ("christian.aquinas." + work,)):
                    ws = words(text)
                    pack_words += ws
                    where += [("christian.aquinas." + work, chapter or "", ref)] * len(ws)
            texts[works] = pack_words, where
        pack_words, where = texts[works]
        if not pack_words:
            print("nothing in the pack for", works)
            continue
        found = defaultdict(list)
        for j, lemma, reading in one_volume(a.scans / f"{name}.xml", pack_words, count, works == "contra-gentiles"):
            found[where[min(j, len(where) - 1)]].append(f"{lemma}] {reading}")
        for place, lines in found.items():
            rows.append((*place, "var-lat", f"Leonine edition, {year}", "\\n".join(dict.fromkeys(lines))))
            count["readings"] += len(lines)
    with lzma.open(a.out, "wt", encoding="utf-8", preset=9) as f:
        for r in rows:
            f.write("\t".join(x.replace("\t", " ") for x in r) + "\n")
    print(dict(count), len(rows))


if __name__ == "__main__":
    main()
