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
    ("fathers.irenaeus.adversus-haereses", "3", "quod enim alligavit virgo Eva", "Eve"),
    ("fathers.irenaeus.adversus-haereses", "3", "quatuor regiones mundi", "four zones of the world"),
    ("fathers.irenaeus.adversus-haereses", "4", "Gloria enim Dei vivens homo", "the glory of God is a living man"),
    ("fathers.irenaeus.adversus-haereses", "5", "", "become what we are, that He might bring us to be even what He is Himself"),
    ("fathers.pg.gregory-of-nazianzus-pg037-epistolae", "101-106", "ἀπρόσληπτον", "has not assumed He has not healed"),
    ("fathers.pl.augustine-of-hippo-sermones", "192", "", None),
    ("fathers.csel.stoa0040.stoa001", "1", "inquietum est cor nostrum", "our hearts are restless"),
    ("fathers.pta.pta0022.pta002", None, "ἐνηνθρώπησεν", "He was made man that we might be made God"),
    ("fathers.pl.leo-the-great-epistolae", "28", "", None),
    ("fathers.edited.eusebius-historia-ecclesiastica", None, "", "Constantine"),
    ("fathers.edited.tertullian-apologeticum", None, "semen est sanguis", "blood of Christians is seed"),
    ("fathers.nestorius.bazaar", "1.1", "ܬܐܓܘܪܬܐ ܕܗܪܩܠܝܕܘܣ", "heathen"),
    ("fathers.nestorius.bazaar", "2.1", "ܐܦܣܩܘܦܐ ܕܐܠܟܣܢܕܪܝܐ", "the living bread which came down from Heaven"),
    ("fathers.nestorius.syriac-fragments", "209", "", ""),
    ("fathers.nestorius.letters-greek", "5", "", None),
    ("fathers.nestorius.letters-latin", "1", "Fraternas nobis invicem", None),
    ("fathers.nestorius.sermons-latin", "O4", "", "Emmanuel"),
    ("fathers.nestorius.sermons-greek", "17", "", None),
    ("fathers.scan.apophthegmata-patrum", "1", "ἀββᾶς Ἀντώνιος", None),
    ("fathers.scan.palladius-historia-lausiaca", "4", "Δίδυμος", None),
]

# (book, section, words) of the Greek of Irenaeus, which is in footnotes
NOTES = [("1", "10.1", "ἐκκλησία"), ("3", "3.4", "Πολύκαρπος"), ("5", "30.3", "Ἀντιχρίστου")]

# (word index, words as the app sends them, work key they must find)
SEARCHES = [
    ("passage_fts", '"not assumed" healed', "fathers.pg.gregory-of-nazianzus-pg037-epistolae"),
    ("orig_fts", "απροσληπτον", "fathers.pg.gregory-of-nazianzus-pg037-epistolae"),
    ("orig_fts", "recapitulationem", "fathers.irenaeus.adversus-haereses"),
]


def main(path):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    problems = []
    # Only ordinary tables: SQLite cannot validate the word indexes, since orig_fts keeps no text and passage_fts covers
    # only the English of the table it names. Real searches test those instead.
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND rootpage > 0").fetchall():
        problems += [f"{table}: {m}" for (m,) in db.execute(f'PRAGMA integrity_check("{table}")') if m != "ok"]
    for index, words, key in SEARCHES:
        found = db.execute(
            f"SELECT 1 FROM passages p JOIN books b ON b.id = p.book_id JOIN works w ON w.id = b.work_id "
            f"WHERE w.key = ? AND p.id IN (SELECT docid FROM {index} WHERE {index} MATCH ?)", (key, words)).fetchone()
        if not found:
            problems.append(f"{index}: “{words}” does not find {key}")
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
    notes = db.execute("SELECT count(*) FROM notes").fetchone()[0]
    if notes != 212:
        problems.append(f"{notes} footnotes instead of 212")
    for book, ref, words in NOTES:
        if not db.execute("SELECT 1 FROM notes n JOIN books b ON b.id = n.book_id WHERE b.ref = ? AND n.ref = ? "
                          "AND n.text LIKE '%' || ? || '%'", (book, ref, words)).fetchone():
            problems.append(f"footnote {book}.{ref}: no “{words}”")
    print(f"{works} works, {originals} originals, {notes} footnotes")
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
