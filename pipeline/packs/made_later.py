#!/usr/bin/env python3
"""
Readings of medieval and later Christian writers, out of the printed editions whose scans pipeline/scans has read again. Run by
hand on the readings in the "scans" release; the results are kept in data/, and load_readings.py puts them into the packs.

    python made_later.py reformers-pack.db SCANS data/reformers-readings.tsv.xz --set luther
    python made_later.py medieval-pack.db SCANS data/medieval-readings.tsv.xz --set medieval

  Luther      the Weimar edition: other printings (A, B, C ...) by the number of the line: "4 dem wortt gottis M 5 selbst D"
  Wyclif      the Wyclif Society's editions, the same way: "24. D: sanctificatur", and Lechler's Trialogus: "constat] constet, ed. pr."
  Bonaventure the notes of the Quaracchi edition that speak of manuscripts or earlier editions
"""
from __future__ import annotations

import argparse
import lzma
import re
import sqlite3
import statistics
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import Aligned, words as plain_words        # noqa: E402
from made_vulgate import near        # noqa: E402

SETS = {
    "luther": [(r"(werkekrit|dmartinlutherswe)", "christian.luther.", "lined", "Weimar edition (other printings)")],
    "medieval": [(r"iohannisw", "christian.wycliffe.", "lined", "Wyclif Society's edition"), (r"trialoguscumsupp00wycluoft", "christian.wycliffe.", "lemma", "Lechler's edition, 1869"),
                 (r"tractatusdeoffi00saylgoog\.k", "christian.wycliffe.", "lined", "Wyclif Society's edition"),
                 (r"doctorisseraphic\d+bona\.c", "christian.bonaventure.", "notes", "Quaracchi edition")],
}


def words(s: str) -> list[str]:
    s = s.replace("ſ", "s").replace("<", "ch").replace(">", "ck").replace("ß", "ss").replace("æ", "ae").replace("œ", "oe").replace("ů", "u")
    return plain_words(s)


def pages(path: Path):
    """[(left, top, height, text)] of each page, from a table of lines: page, width, height, left, top, right, bottom, new paragraph, text"""
    here, number = [], None
    for line in open(path, encoding="utf-8"):
        r = line.rstrip("\n").split("\t")
        if len(r) < 9:
            continue
        if r[0] != number and here:
            yield number, here
            here = []
        number = r[0]
        if len(r[8].strip()) > 2:
            here.append((int(r[3]), int(r[4]), int(r[6]) - int(r[4]), r[8].strip()))
    if here:
        yield number, here


def foot(lines, kind):
    """Where the notes of a page begin."""
    tall = statistics.median(h for _, _, h, _ in lines)
    for i in range(len(lines) // 5, len(lines)):
        text = lines[i][3]
        if kind == "lemma":
            if re.match(r"^\W*[\d?!*$&'\"]{0,3} ?[^\]]{2,60}\]", text):
                return i
        elif kind == "notes":
            if re.match(r"^\W*[\d?!*`']{1,3} ?\W?[A-Z]", text) and statistics.median(h for _, _, h, _ in lines[i:]) < 0.86 * tall:
                return i
        elif re.match(r"^\W*[\dIlr]{1,2}[. ,]+ ?\S", text):
            rest = [h for _, _, h, _ in lines[i:]]
            if statistics.median(rest) < 0.83 * tall and lines[i][2] < 0.9 * tall:
                return i
    return len(lines)


def joined(lines) -> str:
    out = ""
    for t in lines:
        out = out[:-1] + t if re.search(r"[a-zſ]-$", out) else f"{out} {t}"
    return re.sub(r"\s+", " ", out).strip()


SIGLA = re.compile(r"(?<![A-Za-zſ])[A-Z]{1,12}[a-z]?(?![a-zſ])")


def lined(text: str):
    """"4 dem wortt gottis M 5 selbst D" -> (4, "dem wortt gottis M"), (5, "selbst D")"""
    text = re.sub(r"(?<!\S)[Ilr](\d)(?=[. ])", r"1\1", text).split(" 1) ")[0]
    marks, last = [], 0
    for m in re.finditer(r"(?:^|(?<=\s))(\d{1,2})(?:[/—-]\d{1,2})?[.,]? (?=\S)", text):
        n = int(m[1])
        if last <= n <= last + 25 and n <= 60:
            marks.append((n, m.start(), m.end()))
            last = n
    for (n, _, a), after in zip(marks, marks[1:] + [(0, len(text), 0)]):
        for part in re.split(r"\bib(?:\.|id\.) ?", text[a:after[1]]):
            part = part.strip(" ;,")
            if 3 < len(part) < 300 and SIGLA.search(part) and len(words(SIGLA.sub(" ", part))):
                yield n, part


OF_MANUSCRIPTS = re.compile(r"\b(?:[Cc]odd?\.|[Cc]odices|[Cc]odex|[Ee]dd\.|[Ee]d\. \d|Vat\.|Vatican\w+|omitt\w*|legunt|legit)")


def read(job):
    path, prefix, kind, heading, db = job
    con = sqlite3.connect(db)
    pack_words, where = [], []
    for work, chapter, ref, language, text in con.execute(
            "SELECT w.key, b.ref, p.ref, v.language, p.text FROM passages p JOIN versions v ON v.id = p.version_id JOIN books b ON b.id = p.book_id "
            "JOIN works w ON w.id = b.work_id WHERE w.key LIKE ? AND v.language IN ('de', 'lat') ORDER BY w.id, v.ord, b.ord, p.ord", (prefix + "%",)):
        ws = words(text)
        pack_words += ws
        where += [(work, chapter or "", ref, language)] * len(ws)
    stream, notes = [], []
    for _, lines in pages(path):
        if len(lines) < 8:
            continue
        i = foot(lines, kind)
        body, at = lines[:i], []
        if re.match(r"^\W*\d+ |.*\d+\W*$", body[0][3]) or body[0][1] < body[min(3, len(body) - 1)][1] * 0.5:
            body = body[1:]                                  # the page's heading
        start = len(stream)
        held = ""
        for _, _, _, t in body:
            t = held + t
            held = ""
            if re.search(r"[a-zſ]-$", t):                     # a word broken at the end of the line goes to this line
                t, _, held = t[:-1].rpartition(" ")
                held = held
            at.append(len(stream))
            stream += words(t)
        at.append(len(stream))
        text = joined([t for _, _, _, t in lines[i:]])
        here = stream[start:]
        if kind == "lined":
            for n, part in lined(text):
                lo, hi = (at[max(0, min(len(at) - 1, n + d))] - start for d in (-3, 2))
                shown = [w for w in words(SIGLA.sub(" ", part)) if len(w) > 1]
                spot = next((k for k in range(lo, hi) if any(near(w, here[k]) for w in shown[:4])), None)
                notes.append((start + (spot if spot is not None else at[min(len(at) - 1, max(0, n - 1))] - start), here[spot] if spot is not None else None, part, shown))
        elif kind == "lemma":
            last = 0
            for m in re.finditer(r"(?:^|(?<=[.\s]))[^\w\s]?[\d?!*$&'\"]{0,2} ?([^\].]{2,70}?)\] ?([^\]]+?)(?=(?: [\d?!*$&'\"]{1,2})? [^\].]{2,70}\]|$)", text):
                ws = words(m[1])
                k = next((k for k in range(last, len(here) - len(ws) + 1) if ws and all(near(a, b) for a, b in zip(ws, here[k:k + len(ws)]))), None)
                if k is not None:
                    last = k
                    notes.append((start + k, None, f"{re.sub(r'^[^a-zA-Z(]+', '', m[1]).strip(' |')}] {m[2].strip(' *!?')}", ws))
        else:
            for part in re.split(r"(?:(?<=[.\s])|^)\W?\d{1,2} (?=[A-Z])", text):
                if not OF_MANUSCRIPTS.search(part) or len(part) > 600:
                    continue
                shown = {w for w in words(part) if len(w) > 5 and w not in ("codices", "editio", "omittit", "omittunt", "vaticana", "legunt")}
                hits = [k for k, w in enumerate(here) if w in shown]
                if hits:
                    best = max(hits, key=lambda k: sum(0 <= j - k < 15 for j in hits))
                    notes.append((start + best, None, part.strip(), []))
    line = Aligned(stream, pack_words)
    found, count = defaultdict(list), Counter(notes=len(notes))
    if line.share < 0.03:
        return []                                            # a volume with nothing of the pack
    for at, word, part, shown in notes:
        j = line(at)
        if j is None:
            continue
        place = where[min(j, len(where) - 1)]
        if ".bibel-" in place[0]:
            continue                                         # the German Bible's notes use signs the scans do not show
        part = part.replace("ſ", "s").replace("<", "ch").strip(" ;,—")
        if kind == "lined":
            part = re.sub(r"(?:^| )\d{1,3}[.,] ?(?:[IVX]+ )?(?:[A-Z][a-z]+\b|Cf)[^:]*$", "", part)     # the next note, a reference
            part = re.sub(r"[\s|=*^:;,]+$", "", part)
            if re.search(r"[@{}|=\\<>!~]|\d{3}", part) or not SIGLA.search(part):
                continue                                     # misread
            if not word and "marg" not in part:
                continue                                     # not clear which word is meant
            if word:
                ws = words(part)
                part = f"{word}] {part}"
                if not [w for w in shown if w != word] and not re.search(r"fehl|deest|om\b", part):
                    continue
        found[place].append(part)
        count["placed"] += 1
    print(path.name, f"{line.share:.2f}", dict(count), flush=True)
    return [(w, c, r, "var-" + lang, heading, "\\n".join(dict.fromkeys(x))) for (w, c, r, lang), x in found.items()]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("scans", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--set", required=True, choices=SETS)
    a = ap.parse_args(argv)
    jobs = [(p, prefix, kind, heading, a.db) for pattern, prefix, kind, heading in SETS[a.set]
            for p in sorted(a.scans.glob("*.tsv")) if re.match(pattern, p.name) and (p.name.count(".") > 1 or not p.with_suffix(".k.tsv").exists())]
    rows = []
    with ProcessPoolExecutor(4) as pool:
        for got in pool.map(read, jobs):
            rows += got
    with lzma.open(a.out, "wt", encoding="utf-8", preset=9) as f:
        for r in rows:
            f.write("\t".join(re.sub(r"\s", " ", x) for x in r) + "\n")
    print(len(rows), sum(r[5].count("\\n") + 1 for r in rows))


if __name__ == "__main__":
    main()
