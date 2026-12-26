"""Corrections of the Migne OCR, found by greek_corrections/ and kept in data/greek-corrections.tsv.xz.

The file lists, under "# PG025/slug", one correction to a line: how many Greek words after the last corrected one,
the word as the OCR has it, the word it should be, and how that was found (W another scan of the page reads so,
F its letters without accents, C a letter the machine often confuses, A only the accents were wrong, R a real word
that the other scans agree against).
"""
import lzma
import re
import unicodedata
from functools import cache
from pathlib import Path

FILE = Path(__file__).resolve().parent / "data" / "greek-corrections.tsv.xz"
GREEK = r"[\u0370-\u037d\u0386-\u03ff\u1f00-\u1fbc\u1fc2-\u1fcc\u1fd0-\u1fdb\u1fe0-\u1fec\u1ff2-\u1ffc\u0300-\u036f]"
WORD = re.compile(rf"{GREEK}+(?:-\s+{GREEK}+)*['’᾽ʼ´]?")


@cache
def corrections():
    """{file: [(word number, old, new)]}"""
    out, current, at = {}, None, 0
    for line in lzma.open(FILE, "rt", encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("# "):
            current, at = out.setdefault(line[2:], []), 0
            continue
        step, old, new, _ = line.split("\t")
        at += int(step)
        current.append((at, old, new))
    return out


def corrected(name, text):
    """The text of one file ("PG025/slug") with its corrections made."""
    wanted = corrections().get(name)
    if not wanted:
        return text
    words = list(WORD.finditer(text))
    out, last = [], 0
    for number, old, new in wanted:
        m = words[number]
        if unicodedata.normalize("NFC", re.sub(r"-\s+", "", m[0])) != old:
            raise SystemExit(f"{name}: word {number} is {m[0]}, not {old}: the corrections are for another version of the text")
        out += [text[last:m.start()], new]
        last = m.end()
    return "".join(out) + text[last:]
