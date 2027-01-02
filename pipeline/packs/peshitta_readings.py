#!/usr/bin/env python3
"""
The second Syriac text of books that the Leiden Peshitta (github.com/ETCBC/peshitta) prints in two forms, A and B, because the
manuscripts differ too much for one: Tobit, 1 Maccabees and the Prayer of Manasseh. Whichever form a pack does not show becomes
footnotes. The variants in the edition's own apparatus are not in the files.

    python peshitta_readings.py ane.db --peshitta peshitta
"""
from __future__ import annotations

import argparse
import difflib
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import add        # noqa: E402

BOOKS = {"bible.TOB": "Tobit", "bible.1MA": "Maccabees_1", "bible.MAN": "Prayer_of_Manasseh"}
bare = lambda w: re.sub(r"[^\u0710-\u072f]", "", w)          # noqa: E731 - letters without points


def verses(path: Path) -> dict:
    out, chapter, verse = {}, "1", None
    for line in path.read_text(encoding="utf-8").splitlines():
        if m := re.match(r"Chapter (\d+)", line):
            chapter = m[1]
        elif m := re.match(r"(\d+) (.*)", line):
            verse = (chapter, m[1])
            out[verse] = m[2].strip()
        elif line.strip() and verse:
            out[verse] += " " + line.strip()
    return out


def differences(ours: str, other: str, name: str) -> list[str]:
    a, b = ([w for w in s.split() if bare(w)] for s in (ours, other))
    match = difflib.SequenceMatcher(None, [bare(w) for w in a], [bare(w) for w in b], autojunk=False)
    if match.ratio() < 0.5:
        return [f"{name}: {other}"]
    out = []
    for tag, i, j, k, l in match.get_opcodes():
        if tag == "insert":                                  # say after which word
            i, k = (i - 1, k - 1) if i else (i, k)
            j, l = (j, l) if i or k else (j + 1, l + 1)
            if i == j:
                j = i + 1
        if tag != "equal":
            out.append(f"{' '.join(a[i:j])}] {' '.join(b[k:l]) or 'omitted'} ({name})")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("--peshitta", type=Path, required=True)
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db)
    rows = []
    for key, name in BOOKS.items():
        ours = {(c, r): (b, t) for b, c, r, t in con.execute(
            "SELECT b.id, b.ref, p.ref, p.text FROM passages p JOIN books b ON b.id = p.book_id JOIN works w ON w.id = b.work_id "
            "JOIN versions v ON v.id = p.version_id WHERE w.key = ? AND v.key = 'peshitta'", (key,))}
        forms = {f: verses(a.peshitta / "plain/0.2" / f"{name}_{f}.txt") for f in "AB"}
        if not ours:
            continue
        same = {f: sum(bare(t) == bare(v.get(k, "")) for k, (_, t) in ours.items()) for f, v in forms.items()}
        other = min(same, key=same.get)
        n = len(rows)
        for place, text in forms[other].items():
            if place in ours and (lines := differences(ours[place][1], text, f"form {other}")):
                rows.append((ours[place][0], place[1], "var-syc", "the other Syriac form in the Leiden Peshitta", "\n".join(lines)))
        print(key, same, len(rows) - n)
    add(con, rows)
    con.commit()


if __name__ == "__main__":
    main()
