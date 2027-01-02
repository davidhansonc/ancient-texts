#!/usr/bin/env python3
"""
Put readings kept in data/ into a finished pack. They were taken out of scans by hand-run scripts (made_*.py); a row has the key
of the work, the book, the section, the language, the source, and the readings, with \\n between them.

    python load_readings.py aquinas-pack.db data/aquinas-readings.tsv.xz
"""
from __future__ import annotations

import lzma
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import add        # noqa: E402


def main(db, data):
    con = sqlite3.connect(db)
    books = {(k, r or ""): b for k, r, b in con.execute("SELECT w.key, b.ref, b.id FROM books b JOIN works w ON w.id = b.work_id")}
    refs = set(con.execute("SELECT DISTINCT book_id, ref FROM passages"))
    rows, lost = [], 0
    with lzma.open(data, "rt", encoding="utf-8") as f:
        for line in f:
            work, chapter, ref, language, source, text = line.rstrip("\n").split("\t")
            book = books.get((work, chapter))
            if (book, ref) in refs:
                rows.append((book, ref, language, source, text.replace("\\n", "\n")))
            else:
                lost += 1
    add(con, rows)
    con.commit()
    print(Path(data).name, len(rows), "sections,", lost, "no longer in the pack")
    if lost > len(rows) / 10:
        raise SystemExit("the pack's sections have changed: make the readings again")


if __name__ == "__main__":
    main(*sys.argv[1:])
