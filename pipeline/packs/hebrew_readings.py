#!/usr/bin/env python3
"""
Manuscript readings for the Hebrew Bible and the Sumerian literature, as footnotes in the finished ane.db.

    python hebrew_readings.py ane.db --morphhb morphhb --samaritan sp

  Masoretic margin     what is read (qere) where the Leningrad codex has something else written (ketiv), from
                       openscriptures/morphhb (CC BY 4.0)
  Samaritan Pentateuch every word in which MS Dublin Chester Beatty 751 differs from the Masoretic text, with the readings of
                       MS Nablus 6, from DT-UCPH/sp (CC BY-NC 4.0). Full and short spellings stand together in a last line.
  Sumerian             the other manuscripts' wording, which ETCSL prints inside its lines: "{ A } {(1 ms. has instead:) B}"
Swete's readings of the Septuagint are added by pipeline/packs/apparatus.py.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sqlite3
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import add        # noqa: E402

OSIS = dict(zip(
    "Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan "
    "Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal".split(),
    "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN "
    "HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL".split()))
MARGIN = "Masoretic margin (ketiv and qere)"
SAMARITAN = "Samaritan Pentateuch"
FINALS = str.maketrans("ךםןףץ", "כמנפצ")


def bare(w: str) -> str:
    """The consonants alone."""
    return "".join(c for c in unicodedata.normalize("NFKD", w) if "א" <= c <= "ת")


def letters(w: str) -> str:
    """Without the dots of shin, which the other Hebrew here does not have."""
    return unicodedata.normalize("NFD", w).replace("\u05c1", "")


def split_words(text: str) -> list[str]:
    text = re.sub(r"(?:\s+[פס])+\s*$", "", re.sub(r"[\[\]{}()]", "", text))        # the marks of open and closed paragraphs
    return [w for w in re.split(r"[\s\u05be\u05c0\u05c3]+", text) if bare(w)]


def margin(folder: Path):
    """{(book, chapter, verse): [line]}"""
    out = defaultdict(list)
    for p in sorted((folder / "wlc").glob("*.xml")):
        if p.stem not in OSIS:
            continue
        for verse in (e for e in etree.parse(str(p)).iter() if isinstance(e.tag, str) and e.tag.endswith("}verse")):
            _, chapter, number = verse.get("osisID").split(".")
            written = []
            for el in verse:
                tag = el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""
                if tag == "w" and el.get("type") == "x-ketiv":
                    written.append("".join(el.itertext()).replace("/", ""))
                elif tag == "note" and el.get("type") == "variant":
                    read = " ".join("".join(w.itertext()).replace("/", "") for w in el.iter() if isinstance(w.tag, str) and w.tag.endswith("}w"))
                    key = (OSIS[p.stem], chapter, number)
                    if written and read:
                        out[key].append(f"{' '.join(written)}] read {read}")
                    elif read:
                        out[key].append(f"(not written)] read {read}")
                    elif written:
                        out[key].append(f"{' '.join(written)}] not read")
                    written = []
                elif tag == "w" and written:
                    out[(OSIS[p.stem], chapter, number)].append(f"{' '.join(written)}] not read")
                    written = []
    return out


class Features:
    """The few Text-Fabric features needed: {node: value}."""

    def __init__(self, folder: Path):
        self.folder = folder

    def __call__(self, name: str) -> dict:
        out, node, header = {}, 0, True
        for line in open(self.folder / f"{name}.tf", encoding="utf-8"):
            line = line.rstrip("\n")
            if header:
                header = line.startswith("@")
                continue
            where, tab, value = line.rpartition("\t")
            if tab:
                first, _, last = where.partition("-")
                nodes = range(int(first), int(last or first) + 1)
            else:
                nodes = (node + 1,)
            for node in nodes:
                out[node] = value.replace("\\n", "\n").replace("\\t", "\t")
        return out


def first_slot(spec: str) -> int:
    return int(re.match(r"\d+", spec)[0])


def samaritan(folder: Path):
    """{(book, chapter, verse): (words, {word number: (how many, reading of Nablus 6)})}"""
    version = max((p for p in (folder / "tf").iterdir() if p.is_dir()), key=lambda p: [int(x) for x in p.name.split(".")])
    f = Features(version)
    text, trailer, slots = f("g_cons_utf8"), f("trailer"), f("oslots")
    books, chapters, verses = f("book"), f("chapter"), f("verse")
    nablus, span = f("var_ft_utf8"), f("var_ft_span")
    types = {"Genesis": "GEN", "Exodus": "EXO", "Leviticus": "LEV", "Numbers": "NUM", "Deuteronomy": "DEU"}
    kinds = {}
    for line in open(version / "otype.tf", encoding="utf-8"):
        if "\t" in line:
            where, kind = line.rstrip("\n").split("\t")
            first, _, last = where.partition("-")
            kinds[kind] = range(int(first), int(last or first) + 1)
    at = lambda node: first_slot(slots[node])
    marks = sorted([(at(n), 0, "book", books[n]) for n in kinds["book"]] + [(at(n), 1, "chapter", chapters[n]) for n in kinds["chapter"]] +
                   [(at(n), 2, "verse", verses[n]) for n in kinds["verse"]] + [(at(n), 3, "word", n) for n in kinds["word"]], key=lambda x: x[:2])
    out, here, joined = {}, {}, False
    for _, _, kind, value in marks:
        if kind != "word":
            here[kind] = value
            joined = False
            continue
        book = types.get(here["book"])
        if not book:
            continue
        ws, other, place = out.setdefault((book, here["chapter"], here["verse"]), ([], {}, {}))
        if joined:
            ws[-1] += letters(text.get(value, ""))
        else:
            ws.append(letters(text.get(value, "")))
        place[value] = len(ws) - 1
        joined = not trailer.get(value, "").strip("\u05be") and trailer.get(value, "") == ""
        if value in nablus:
            n = int(span.get(value, 1))
            other[len(ws) - 1] = (value, n, letters(nablus[value]))
    final = {}
    for key, (ws, other, place) in out.items():
        final[key] = (ws, {i: (0 if n == 0 else place.get(node + n - 1, i) - i + 1, r) for i, (node, n, r) in other.items()})
    return final


def defective(w: str) -> str:
    return re.sub(r"(?<=.)[וי](?=.)", "", bare(w).translate(FINALS))


def compare(text: str, ws: list[str], nablus: dict) -> list[str]:
    """The Samaritan words against the Masoretic verse."""
    mine = split_words(text)
    a = [bare(w).translate(FINALS) for w in mine]
    b = [bare(w).translate(FINALS) for w in ws]
    lines, spelled = [], []
    other = dict(nablus)

    def nablus_of(lo, hi, said):
        """What Nablus 6 has for these words, if something else."""
        got = []
        for i in list(other):
            if lo <= i < max(hi, lo + 1):
                n, r = other.pop(i)
                if n <= hi - lo:
                    whole = ws[lo:i] + ([ws[i], r] if n == 0 else [] if r == "-" else [r]) + ws[i + max(n, 1):hi]
                    got.append(" ".join(whole) or "omitted")
        if not got or got[0] == said:
            return ""
        if len(said.split()) > 8:                                # a long addition: only the words that differ
            x, y = said.split(), got[0].split()
            return "; MS Nablus 6: " + ", ".join(
                f"{' '.join(y[j0:j1]) or 'omitted'} for {' '.join(x[i0:i1]) or 'nothing'}"
                for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes() if op != "equal")
        return f"; {got[0]} MS Nablus 6"

    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        pairs = [(i0 + k, i0 + k + 1, j0 + k, j0 + k + 1) for k in range(i1 - i0)] if i1 - i0 == j1 - j0 else [(i0, i1, j0, j1)]
        for p0, p1, q0, q1 in pairs:
            reading = " ".join(ws[q0:q1])
            lemma = " ".join(mine[p0:p1])
            if p0 == p1:
                lines.append(f"{'after ' + mine[p0 - 1] if p0 else 'at the beginning'}] added {reading} Samaritan{nablus_of(q0, q1, reading)}")
            elif q0 == q1:
                lines.append(f"{lemma}] omitted Samaritan")
            elif p1 - p0 == 1 == q1 - q0 and defective(mine[p0]) == defective(ws[q0]):
                spelled.append(f"{lemma}] {reading}{nablus_of(q0, q1, reading)}")
            else:
                lines.append(f"{lemma}] {reading} Samaritan{nablus_of(q0, q1, reading)}")
    for i, (n, r) in sorted(other.items()):                       # Nablus 6 alone
        said = " ".join(ws[i:i + n])
        if n == 1 and r != "-" and defective(r) == defective(said):
            spelled.append(f"{said}] {r} MS Nablus 6")
        elif n == 0:
            lines.append(f"after {ws[i]}] added {r} MS Nablus 6")
        else:
            lines.append(f"{said}] {'omitted' if r == '-' else r} MS Nablus 6")
    return lines + (["Spelling only: " + "; ".join(spelled)] if spelled else [])


def sumerian(text: str) -> list[str]:
    """ETCSL's own words for other manuscripts, out of its lines."""
    out = []
    for m in re.finditer(r"\((?=[^()]*\bmss?\b)([^()]+?):?\)", text):
        line = text[text.rfind("\n", 0, m.start()) + 1:]
        line = line[:line.find("\n")] if "\n" in line else line
        start = m.end()
        depth, end = 1, start
        while end < len(text) and depth and text[end] != "\n":
            depth += {"{": 1, "}": -1}.get(text[end], 0)
            end += 1
        if depth or text[m.start() - 1:m.start()] != "{":
            continue
        reading = text[start:end - 1].strip()
        before = text[:m.start() - 1].rstrip()
        lemma = ""
        if before.endswith("}"):
            depth, k = 0, len(before)
            while k:
                k -= 1
                depth += {"}": 1, "{": -1}.get(before[k], 0)
                if not depth:
                    break
            lemma = before[k + 1:-1].strip()
        out.append(f"{lemma + '] ' if lemma else 'after ' + ' '.join(before.split()[-1:]) + '] '}{m[1].strip()}{': ' + reading if reading else ''}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("db", type=Path)
    ap.add_argument("--morphhb", type=Path, required=True)
    ap.add_argument("--samaritan", type=Path, required=True)
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db)
    con.execute("PRAGMA synchronous=OFF")
    qere, sam = margin(a.morphhb), samaritan(a.samaritan)
    rows, count = [], Counter()
    for key, chapter, book, ref, text in con.execute(
            "SELECT w.key, b.ref, b.id, p.ref, p.text FROM versions v JOIN works w ON w.id = v.work_id JOIN books b ON b.work_id = w.id "
            "JOIN passages p ON p.book_id = b.id AND p.version_id = v.id WHERE v.key = 'wlc' ORDER BY v.id, b.ord, p.ord").fetchall():
        where = (key.removeprefix("bible."), chapter or "1", ref)
        if where in qere:
            rows.append((book, ref, "var-hbo", MARGIN, "\n".join(qere[where])))
            count["margin"] += len(qere[where])
        if where in sam:
            lines = compare(text, *sam[where])
            if lines:
                rows.append((book, ref, "var-hbo", SAMARITAN, "\n".join(lines)))
                count["samaritan"] += len(lines)
        elif where[0] in ("GEN", "EXO", "LEV", "NUM", "DEU"):
            count["verses without samaritan"] += 1
    for book, ref, text in con.execute(
            "SELECT p.book_id, p.ref, p.text FROM versions v JOIN works w ON w.id = v.work_id JOIN passages p ON p.version_id = v.id "
            "WHERE v.key = 'sux' AND w.key LIKE 'etcsl.%' AND p.text LIKE '% ms%' ORDER BY p.id").fetchall():
        lines = list(dict.fromkeys(sumerian(text)))
        if lines:
            rows.append((book, ref, "var-sux", "Other manuscripts, ETCSL", "\n".join(lines)))
            count["sumerian"] += len(lines)
    add(con, rows)
    con.commit()
    print(json.dumps({"notes": len(rows), **count}))


if __name__ == "__main__":
    main()
