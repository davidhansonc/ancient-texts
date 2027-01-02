#!/usr/bin/env python3
"""
Readings of the Targums to the Pentateuch, as footnotes in the finished ane.db.

    python targum_readings.py ane.db --targum targum

From ETCBC/targum (CC BY-NC 4.0):
  Onkelos             the variants that the edition takes from Sperber
  Pseudo-Jonathan     the variants noted in the one manuscript
  Neofiti             the whole verse, which the pack does not have as a text of its own, with the readings of its margins
  Fragment Targums, Cairo Genizah   the verse in each manuscript that has it
"""
from __future__ import annotations

import argparse
import html
import re
import sqlite3
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import add        # noqa: E402

BOOKS = {"Genesis": "GEN", "Exodus": "EXO", "Leviticus": "LEV", "Numbers": "NUM", "Deuteronomy": "DEU"}
ONKELOS, JONATHAN = "Targum Onkelos (Sperber's variants)", "Targum Pseudo-Jonathan"
NEOFITI, FRAGMENTS, GENIZAH = "Targum Neofiti and its margins", "Fragment Targums", "Targums from the Cairo Genizah"
ORDER = [ONKELOS, JONATHAN, NEOFITI, FRAGMENTS, GENIZAH]
FRAGMENT = {"p": "Paris 110", "pa": "Paris 110 (additional)", "v": "Vatican 440", "n": "Nuremberg"}
NOT_TEXT = {"variant", "marginal", "interlinear", "verse_variant", "editorial_deletion", "source"}


def letters(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFD", html.unescape(s)).replace("\u05c1", "")).strip()


def source_of(name: str) -> tuple[str, str]:
    """(heading, short name of the manuscript)"""
    if name == "onqelos":
        return ONKELOS, ""
    if name == "pseudo_jonathan":
        return JONATHAN, ""
    if name.startswith("neofiti"):
        return NEOFITI, "Neofiti"
    kind, _, letter = name.rpartition("_")
    if kind == "fragment_targum":
        return FRAGMENTS, FRAGMENT.get(letter, letter.upper())
    letter = re.sub(r"\(\d+\)", "", letter)
    return GENIZAH, "Genizah " + (letter[0].upper() + letter[1:] if letter == "br" else letter.upper())


def attribute(tag: str, name: str) -> str:
    m = re.search(rf'\b{name}="([^"]*)"', tag)
    return m[1] if m else ""


def verses(folder: Path):
    """(manuscript, book, chapter, verse, [(type, text)])"""
    day = max(p for p in (folder / "xml").iterdir() if p.is_dir())
    for p in sorted(day.glob("*/*.xml"), key=lambda p: int(p.stem.split("_")[0])):
        name = book = chapter = ""
        here = None
        for line in open(p, encoding="utf-8"):
            tag = line.strip()
            if tag.startswith("<text "):
                name = attribute(tag, "text")
            elif tag.startswith("<book "):
                book = attribute(tag, "book")
            elif tag.startswith("<chapter "):
                chapter = attribute(tag, "chapter")
            elif tag.startswith("<verse "):
                here = (name, BOOKS.get(book), chapter, attribute(tag, "verse"), attribute(tag, "line_utf8"), [])
            elif tag.startswith("<segment "):
                here[5].append((attribute(tag, "type"), attribute(tag, "segment_utf8")))
            elif tag.startswith("</verse"):
                yield here


def running(line: str, segments) -> str:
    """The verse as the manuscript has it: its line without variants, margins and the letters an editor struck out."""
    out, at = "", 0
    for kind, text in segments:
        i = line.find(text, at)
        if i < 0 or not text:
            continue
        out += line[at:i]
        if kind in NOT_TEXT:
            if kind != "editorial_deletion" and out and not out.endswith(" "):
                out += " "
        else:
            out += text
        at = i + len(text)
    return letters(out + line[at:])


def variants(segments) -> list[str]:
    out, before, marked = [], "", ""
    for i, (kind, text) in enumerate(segments):
        text = letters(text)
        if kind in ("variant", "verse_variant", "marginal", "interlinear"):
            where = {"marginal": " (long note in the margin)", "interlinear": " (between the lines)"}.get(kind, "")
            lemma = marked or (before.split()[-1] if before.split() else "")
            if kind == "verse_variant":
                out.append(f"the whole verse] {text}")
            elif lemma and text != lemma:
                out.append(f"{'after ' if kind == 'marginal' else ''}{lemma}] {text}{where}")
            elif text != lemma:
                out.append(f"at the beginning] {text}{where}")
        elif kind != "editorial_deletion":
            marked = text if kind == "marked_text" else ""
            before = text or before
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("--targum", type=Path, required=True)
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db)
    books = {(k.split(".")[1], c): b for k, c, b in con.execute(
        "SELECT w.key, b.ref, b.id FROM books b JOIN works w ON w.id = b.work_id WHERE w.key IN ('bible.GEN','bible.EXO','bible.LEV','bible.NUM','bible.DEU')")}
    refs = set(con.execute("SELECT DISTINCT book_id, ref FROM passages WHERE book_id IN (%s)" % ",".join(map(str, books.values()))))
    found, count = defaultdict(lambda: defaultdict(list)), Counter()
    for name, book, chapter, verse, line, segments in verses(a.targum):
        place = (books.get((book, chapter)), verse)
        if place not in refs:
            count["verse not in the pack"] += 1
            continue
        heading, short = source_of(name)
        lines = found[place][heading]
        if short:
            text = running(line, segments)
            if text:
                lines.append(f"{short}: {text}" if short != "Neofiti" else text)
        for v in variants(segments):
            lines.append(v + (f" ({short})" if short and short != "Neofiti" else ""))
        count[heading] += 1
    rows = [(b, ref, "var-arc", h, "\n".join(dict.fromkeys(found[b, ref][h])))
            for b, ref in found for h in ORDER if found[b, ref].get(h)]
    add(con, rows)
    con.commit()
    count["footnotes"] = len(rows)
    print(dict(count))


if __name__ == "__main__":
    main()
