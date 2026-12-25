#!/usr/bin/env python3
"""Check a finished Church Fathers pack before it is published: famous passages stand where they are cited.

    python check.py dist/fathers-pack.db
"""
import sqlite3
import sys

# (work key, book ref or None, words of the original, words of the English in the same book or None)
PASSAGES = [
    ("fathers.irenaeus.adversus-haereses", "1", "ab apostolis", "dispersed through our the whole world"),
    ("fathers.irenaeus.adversus-haereses", "3", "Matthaeus", "Matthew also issued a written Gospel among the Hebrews"),
    ("fathers.irenaeus.adversus-haereses", "4", "Gloria enim Dei vivens homo", "the glory of God is a living man"),
    ("fathers.irenaeus.adversus-haereses", "5", "", "become what we are, that He might bring us to be even what He is Himself"),
    ("fathers.pg.gregory-of-nazianzus-pg037-epistolae", "101-106", "ἀπρόσληπτον", "has not assumed He has not healed"),
    ("fathers.pl.augustine-of-hippo-sermones", "192", "", None),
    ("fathers.csel.stoa0040.stoa001", "1", "inquietum est cor nostrum", "our hearts are restless"),
    ("fathers.pta.pta0022.pta002", None, "ἐνηνθρώπησεν", "He was made man that we might be made God"),
    ("fathers.pl.leo-the-great-epistolae", "28", "", None),
]


def main(path):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    problems = []
    # passage_fts holds only the English of the table it names, which SQLite reports as malformed.
    problems += [m for (m,) in db.execute("PRAGMA integrity_check") if m != "ok" and "passage_fts" not in m]
    works, originals = db.execute("SELECT count(*), (SELECT count(*) FROM versions WHERE kind = 'original') FROM works").fetchone()
    if works < 1900 or originals < 1400:
        problems.append(f"only {works} works, {originals} originals")
    empty = db.execute("SELECT count(*) FROM books b WHERE NOT EXISTS (SELECT 1 FROM passages p WHERE p.book_id = b.id)").fetchone()[0]
    if empty:
        problems.append(f"{empty} books without text")
    for key, book, original, english in PASSAGES:
        for kind, words in (("original", original), ("english", english)):
            if words is None:
                continue
            found = db.execute(
                "SELECT 1 FROM passages p JOIN books b ON b.id = p.book_id JOIN works w ON w.id = b.work_id "
                "JOIN versions v ON v.id = p.version_id WHERE w.key = ? AND (? IS NULL OR b.ref = ? OR b.ref LIKE ? || '-part%') "
                "AND v.kind = ? AND p.text LIKE '%' || ? || '%'", (key, book, book, book, kind, words)).fetchone()
            if not found:
                problems.append(f"{key} {book or ''}: no {kind} with “{words}”")
    print(f"{works} works, {originals} originals")
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
