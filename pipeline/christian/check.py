#!/usr/bin/env python3
"""Check a finished pack of Christian writers before it is published: known sentences stand where they belong.

    python check.py dist/writers-pack.db
"""
import re
import sqlite3
import sys

# (work, words of the original or None, words of the English in the same book or None)
PASSAGES = [
    ("christian.schaff.history-1", None, "The religion of the gospel"),
    ("christian.schaff.history-7", None, "Here I stand"),
    ("christian.schaff.apostolische-kirche", "Kirchengeschichte", "church history"),
    ("christian.murray.abide-in-christ", None, "Abide in me"),
    ("christian.murray.humility", None, "Humility"),
    ("christian.murray.tafel", "drinkbeker", "cup"),
    ("christian.simpson.fourfold-gospel", None, "Christ our Healer"),
    ("christian.guyon.moyen-court", "oraison", "prayer"),
    ("christian.guyon.torrens", "torrent", "torrent"),
    ("christian.penn-lewis.war-on-the-saints", None, "deception"),
    ("christian.taylor.retrospect", None, "Ningpo"),
    ("christian.barber.verses", None, "If the path I travel"),
]
SEARCHES = [("passage_fts", '"path I travel"', "christian.barber.verses"), ("orig_fts", "oraison", "christian.guyon.moyen-court"),
            ("orig_fts", "kirchengeschichte", "christian.schaff.apostolische-kirche")]
AUTHORS = {"Philip Schaff": 15, "A. B. Simpson": 25, "Andrew Murray": 25, "Madame Guyon": 7, "Jessie Penn-Lewis": 6, "T. Austin-Sparks": 20,
           "Hudson Taylor": 5, "M. E. Barber": 3}
SHARE = "word for word, we ask if you choose to share these messages"


def main(path):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    problems = []
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND rootpage > 0").fetchall():
        problems += [f"{table}: {m}" for (m,) in db.execute(f'PRAGMA integrity_check("{table}")') if m != "ok"]
    counts = dict(db.execute("SELECT g.name, count(*) FROM works w JOIN groups g ON g.id = w.group_id GROUP BY g.id"))
    problems += [f"{a}: {counts.get(a, 0)} works instead of {n} or more" for a, n in AUTHORS.items() if counts.get(a, 0) < n]
    for index, words, key in SEARCHES:
        if not db.execute(f"SELECT 1 FROM passages p JOIN books b ON b.id = p.book_id JOIN works w ON w.id = b.work_id WHERE w.key = ? "
                          f"AND p.id IN (SELECT docid FROM {index} WHERE {index} MATCH ?)", (key, words)).fetchone():
            problems.append(f"{index}: {words} does not find {key}")
    for key, original, english in PASSAGES:
        for kind, words in (("original", original), ("english", english)):
            if words and not db.execute("SELECT 1 FROM passages p JOIN books b ON b.id = p.book_id JOIN works w ON w.id = b.work_id JOIN versions v "
                                        "ON v.id = p.version_id WHERE w.key = ? AND v.kind = ? AND p.text LIKE '%' || ? || '%'", (key, kind, words)).fetchone():
                problems.append(f"{key}: no {kind} with “{words}”")
    for key, label in db.execute("SELECT w.key, b.label FROM books b JOIN works w ON w.id = b.work_id WHERE NOT EXISTS (SELECT 1 FROM passages p WHERE p.book_id = b.id)"):
        problems.append(f"{key}, {label}: no text")
    # T. Austin-Sparks may only be passed on with this statement.
    for (key,) in db.execute("SELECT key FROM works WHERE key LIKE 'christian.austin-sparks.%'"):
        if not db.execute("SELECT 1 FROM works w JOIN books b ON b.work_id = w.id JOIN passages p ON p.book_id = b.id WHERE w.key = ? "
                          "AND w.info LIKE '%' || ? || '%' AND p.text LIKE '%' || ? || '%'", (key, SHARE, SHARE)).fetchone():
            problems.append(f"{key}: without the statement that must go with it")
    junk = sum(1 for (t,) in db.execute("SELECT text FROM passages") if len(re.findall(r"[\^~|\\{}<>=]", t)) > 5)
    notes = db.execute("SELECT count(*) FROM notes").fetchone()[0]
    if notes < 11000:
        problems.append(f"only {notes} footnotes")
    print(f"{sum(counts.values())} works, {db.execute('SELECT count(*) FROM passages').fetchone()[0]} passages, {notes} footnotes, {junk} passages with stray signs")
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
