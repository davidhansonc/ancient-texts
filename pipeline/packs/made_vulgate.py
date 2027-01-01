#!/usr/bin/env python3
"""
Readings of the Latin Bible out of two printed collations, scanned at archive.org. Run by hand; the result is kept in
data/vulgate-readings.tsv.xz, which load_readings.py puts into the pack.

    python made_vulgate.py ane.db SCANS --bede bedes-bible data/vulgate-readings.tsv.xz

  Heyse and Tischendorf, Biblia sacra latina Veteris Testamenti (1873): the Codex Amiatinus (about 700) against the
  Clementine text, for the whole Old Testament. The notes at the foot of each page: "22. mixtum 29. om. enim".
  Vercellone, Variae lectiones Vulgatae latinae (1860, 1864): manuscripts and old printed Bibles, Genesis to 4 Kings,
  in Latin sentences: "28. ut desinant — Codd. A, E ... et desinant".
A note is taken only where its words fit the verse it names.
"""
from __future__ import annotations

import argparse
import bisect
import difflib
import html
import lzma
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import words as plain_words        # noqa: E402

HEYSE, VERCELLONE = "gtu_32400003922881", ("variaelectionesv0001caro", "variaelectionesv0002caro")
AMIATINUS = "Codex Amiatinus (about 700), from Heyse and Tischendorf, 1873"
VARIAE = "Vercellone, Variae lectiones, 1860–64"
BOOKS = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH TOB JDT EST JOB PSA PRO ECC SNG WIS SIR ISA JER LAM BAR EZK DAN "
         "HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL 1MA 2MA").split()


def words(s: str) -> list[str]:
    return plain_words(s.replace("æ", "ae").replace("œ", "oe").replace("Æ", "Ae"))


def pages(path: Path):
    """Each page's lines: [(left, top, height, text)]"""
    s = path.read_text(encoding="utf-8", errors="replace")
    for page in s.split("<OBJECT ")[1:]:
        out = []
        for line in re.findall(r"<LINE>(.*?)</LINE>", page, re.S):
            ws = re.findall(r'<WORD coords="(\d+),(\d+),(\d+),(\d+)[^>]*>([^<]*)', line)
            if ws:
                out.append([(int(x), int(top), int(right), int(bottom), html.unescape(t).strip()) for x, bottom, right, top, t in ws if t.strip()])
        yield [x for x in out if x]


@lru_cache(maxsize=None)
def near(a: str, b: str) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) < 3 or abs(len(a) - len(b)) > 3 or len(set(a) & set(b)) < 0.5 * len(set(a)):
        return False
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.72


class Bible:
    def __init__(self, db: str):
        con = sqlite3.connect(db)
        self.verses, self.text = [], []
        for book in BOOKS:
            for chapter, ref, text in con.execute(
                    "SELECT b.ref, p.ref, p.text FROM passages p JOIN versions v ON v.id = p.version_id JOIN books b ON b.id = p.book_id "
                    "JOIN works w ON w.id = b.work_id WHERE w.key = ? AND v.key = 'vulgate' ORDER BY b.ord, p.ord", ("bible." + book,)):
                if re.fullmatch(r"\d+", ref):
                    self.verses.append((book, chapter, int(ref)))
                    self.text.append(text)
        self.words = [words(t) for t in self.text]
        self.sets = [set(ws) for ws in self.words]
        self.of = defaultdict(list)                       # verse number -> places
        for i, (_, _, v) in enumerate(self.verses):
            self.of[v].append(i)
        self.runs = {}
        for i, ws in enumerate(self.words):
            line = ws + (self.words[i + 1][:3] if i + 1 < len(self.words) else [])
            for k in range(len(line) - 3):
                key = tuple(line[k:k + 4])
                self.runs[key] = -1 if key in self.runs and self.runs[key] != i else i

    def has(self, i: int, lemma: list[str]) -> float:
        """How much of the lemma stands in verse i."""
        if not lemma:
            return 0.0
        here = self.words[i]
        return sum(any(near(w, x) for x in here) for w in lemma) / len(lemma)

    def rising(self, notes, span=None):
        """[(verse number, lemma words)] -> the place of each, or None: the longest run that goes forward through the Bible."""
        options = []
        for k, (v, lemma) in enumerate(notes):
            lo, hi = span[k] if span else (0, len(self.verses))
            places = self.of.get(v, [])
            for i in places[bisect.bisect_left(places, lo):bisect.bisect_left(places, hi)]:
                if not span and not any(w in self.sets[i] for w in lemma if len(w) > 2):
                    continue
                score = self.has(i, lemma)
                if score >= 0.6:
                    options.append((k, i, score))
        # longest rising run by weight, with a Fenwick tree over the places
        size = len(self.verses) + 2
        tree = [(0.0, -1)] * (size + 1)
        back, total = [-1] * len(options), [0.0] * len(options)

        def best(i):
            r = (0.0, -1)
            while i > 0:
                r = max(r, tree[i])
                i -= i & -i
            return r

        x = 0
        while x < len(options):
            y = x
            while y < len(options) and options[y][0] == options[x][0]:
                before, at = best(options[y][1] + 1)
                total[y], back[y] = before + options[y][2] * min(3, len(notes[options[y][0]][1])), at
                y += 1
            for z in range(x, y):
                i = options[z][1] + 1
                while i <= size:
                    tree[i] = max(tree[i], (total[z], z))
                    i += i & -i
            x = y
        out = [None] * len(notes)
        at = max(range(len(options)), key=lambda z: total[z], default=-1)
        while at >= 0:
            out[options[at][0]] = options[at][1]
            at = back[at]
        return out


def joined(lines: list[str]) -> str:
    out = ""
    for line in lines:
        line = line.strip()
        out = out[:-1] + line if re.search(r"[a-zæ]-$", out) else f"{out} {line}"
    return re.sub(r"\s+", " ", out).strip()


# ---------------------------------------------------------------- Vercellone

def vercellone(path: Path, bible: Bible, count: Counter):
    notes = []                                             # [verse or None for "Ibid.", [lines]]
    for page in pages(path):
        if not page:
            continue
        right = max(w[2] for line in page for w in line)
        for column in (0, 1):
            lines = [l for l in page if (l[0][0] > right * 0.5) == bool(column) and l[0][1] > 250]
            if not lines:
                continue
            edge = sorted(l[0][0] for l in lines)[len(lines) // 3]
            for l in lines:
                text = " ".join(w[4] for w in l)
                m = re.match(r"(?:C[aA][pP]\.? ?[\w' ]{1,10}[,.] ?)?(\d{1,2}|[Il1]b[il1]d)[.,]+ ?(?=\S)", text)
                if m and l[0][0] > edge + 22:
                    v = int(m[1]) if m[1].isdigit() else None
                    notes.append([v, [text[m.end():]]])
                elif notes:
                    notes[-1][1].append(text)
    ready = []
    for v, lines in notes:
        text = joined(lines)
        m = re.match(r"(.{2,90}?) ?(?:—|–| -{1,2} ?|-{2}|—-) ?(?=[A-Z\[(])", text)
        if m:
            ready.append((v, m[1].strip(" .,"), text[m.end():]))
        elif ready and v is None:
            ready.append((None, "", text))
    numbered = [(v, words(lemma)) for v, lemma, _ in ready if v is not None]
    found = iter(bible.rising(numbered))
    out, here = defaultdict(list), None
    for v, lemma, text in ready:
        if v is not None:
            here = next(found)
            count["vercellone notes"] += 1
        if here is None or (lemma and bible.has(here, words(lemma)) < 0.6):
            count["vercellone without a verse"] += 1
            continue
        parts = re.split(r"(?<=[a-zæ»)\d]\.) (?=(?:Pro|Mox|Post|Ante|Deinde|Demum|Item post|Paulo post|Dein) )", text)
        out[here].append(f"{lemma}] {parts[0]}" if lemma else parts[0])
        out[here].extend(parts[1:])
    return out


# ---------------------------------------------------------------- the Codex Amiatinus

def foot(page) -> tuple[list[str], str]:
    """(words of the text, the notes at the foot in reading order)"""
    ws = [w for line in page for w in line]
    start = None
    for line in page:
        text = " ".join(w[4] for w in line)
        if re.match(r"^[\W_]*[IVXLC1l]{1,8}[.,] ?\d{1,3}[.,]", text) and line[0][1] > 1500:
            start = min(start or 10 ** 6, line[0][1] - 12)
    if start is None:
        return words(" ".join(w[4] for w in ws)), ""
    body = [" ".join(w[4] for w in line) for line in page if line[0][1] < start]
    rows = []
    for w in sorted((w for w in ws if w[1] >= start), key=lambda w: w[3]):
        if rows and w[3] - rows[-1][-1][3] < 16:
            rows[-1].append(w)
        else:
            rows.append([w])
    return words(joined(body)), joined([" ".join(w[4] for w in sorted(r)) for r in rows])


ITEM = re.compile(r"(?:(?<=\s)|^)(?:[IVXLC]{1,8}[.,] ?)?(\d{1,3})[.,] ?(?=[^\d\s])")
ADDED = re.compile(r"\b(?:add|adduntur|addit)\b\.?", re.I)


def tidy(text: str) -> str:
    text = re.sub(r"\((?:pl|plur|[^()]{0,60}(?:Verc|Hebr|Gr|cf|cod|Cod|Sixt|item)[^()]{0,60})[^()]*\)", "", text)
    text = re.sub(r"[|*^_\\—»«„“”\[{}]|\.(?: ?\.)+|(?<=\s)[.,:;'’]+(?=\s)", " ", text)
    return re.sub(r"\s+", " ", text).strip(" .,;:—-'’")


def amiatinus(path: Path, bible: Bible, count: Counter):
    notes, span = [], []
    last = 0
    for page in pages(path):
        body, apparatus = foot(page)
        hits = sorted(i for k in range(len(body) - 3) if (i := bible.runs.get(tuple(body[k:k + 4]), -1)) >= 0)
        if len(hits) < 8:
            continue
        middle = hits[len(hits) // 2]
        hits = [i for i in hits if abs(i - middle) < 90]
        lo, hi = max(0, hits[0] - 12), hits[-1] + 12
        last = hi
        marks = list(ITEM.finditer(apparatus))
        for a, b in zip(marks, marks[1:] + [None]):
            text = apparatus[a.end():b.start() if b else None]
            for piece in re.split(r"(?:\. ?){2,}|…", text):
                if piece.strip():
                    notes.append((int(a[1]), piece.strip()))
                    span.append((lo, hi))
    del last
    lemmas, shown = [], []
    for v, piece in notes:
        before, bracket, after = piece.partition("]")
        after = after.partition("]")[0] if bracket else ""
        om = re.match(r"\W*om[.,] ?", piece)
        added = ADDED.search(piece)
        if bracket:
            lemma, reading = tidy(before), tidy(after)
            lemmas.append(words(lemma))
            om2 = re.match(r"om\b[.,]? ?(.*)", reading)
            shown.append(None if not lemma or not reading or len(words(reading)) > 9 or len(words(lemma)) > 8 else
                         f"{lemma}] omitted" if om2 and len(words(om2[1])) == 0 else f"{lemma}] {reading}")
        elif om:
            lemma = tidy(piece[om.end():])
            lemmas.append(words(lemma))
            shown.append(f"{lemma}] omitted" if 0 < len(words(lemma)) <= 8 else None)
        elif added:
            lemmas.append([])
            shown.append(None)
        else:
            reading = tidy(piece)
            ws = words(reading)
            lemmas.append(ws if len(ws) <= 7 else [])
            shown.append(("?", reading) if 0 < len(ws) <= 7 else None)
    places = bible.rising([(v, l) for (v, _), l in zip(notes, lemmas)], span)
    out = defaultdict(list)
    for place, lemma, what in zip(places, lemmas, shown):
        count["amiatinus notes"] += 1
        if place is None or what is None:
            count["amiatinus not used"] += 1
            continue
        if isinstance(what, tuple):
            what = beside(bible, place, lemma, what[1])
            if not what:
                count["amiatinus same as the text"] += 1
                continue
        out[place].append(what)
    return out


def beside(bible: Bible, place: int, ws: list[str], reading: str) -> str | None:
    """"mixtum" -> "mistum] mixtum": the words of the verse that the reading stands for."""
    raw = [w for w in re.findall(r"[^\W\d_]+", bible.text[place])]
    here = [words(w)[0] if words(w) else "" for w in raw]
    if len(here) < len(ws):
        return None
    best = max(range(len(here) - len(ws) + 1),
               key=lambda i: sum(difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() for a, b in zip(ws, here[i:i + len(ws)])))
    old = here[best:best + len(ws)]
    pairs = [(a, b) for a, b in zip(ws, old)]
    if all(a == b for a, b in pairs) or sum(near(a, b) for a, b in pairs) < max(1, 0.6 * len(ws)):
        if sorted(ws) != sorted(old) or ws == old:
            return None
    return f"{' '.join(raw[best:best + len(ws)])}] {reading}"


# ---------------------------------------------------------------- Genesis in the Codex Amiatinus, from a transcription

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("scans", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args(argv)
    bible, count = Bible(a.db), Counter()
    rows = []
    for source, found in [(AMIATINUS, amiatinus(a.scans / f"{HEYSE}.xml", bible, count))] + \
                         [(VARIAE, vercellone(a.scans / f"{v}.xml", bible, count)) for v in VERCELLONE]:
        for i, lines in sorted(found.items()):
            book, chapter, verse = bible.verses[i]
            rows.append(("bible." + book, chapter, str(verse), "var-lat", source, "\\n".join(dict.fromkeys(lines))))
        count[source] += len(found)
    with lzma.open(a.out, "wt", encoding="utf-8", preset=9) as f:
        for r in rows:
            f.write("\t".join(x.replace("\t", " ") for x in r) + "\n")
    print(dict(count), len(rows))


if __name__ == "__main__":
    main()
