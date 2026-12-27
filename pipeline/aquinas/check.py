#!/usr/bin/env python3
"""Check a finished Aquinas pack before it is published: known sentences stand where they belong, the works are whole.

    python check.py dist/aquinas-pack.db
"""
import re
import sqlite3
import sys

# work, part, words of the Latin, words of the English in the same part
PASSAGES = [
    ("summa", "I.2", "Utrum Deum esse", "exist"),
    ("summa", "I-II.94", "bonum est faciendum", "good is to be done"),
    ("summa", "III.75", "corpus Christi", "body of Christ"),
    ("contra-gentiles", "1.13", "movetur", "moved"),
    ("de-veritate", "1", "adæquatio", None),
    ("being-and-essence", None, "essentia", None),
    ("on-the-soul", "3.7", "intellectus", None),
    ("ethics", "1.1", "Philosoph", None),
    ("kingship", "1.1", "animal sociale", None),
    ("john", "1.1", "In principio erat Verbum", None),
    ("romans", None, "Evangelium", None),
    ("sentences", "4.49", "beatitudo", None),
    ("catena-matthew", "5", "Beati pauperes", "Blessed"),
    ("creed", None, "Credo", None),
]
# work: how many parts it has at least
PARTS = {"summa": 600, "contra-gentiles": 463, "sentences": 180, "de-veritate": 29, "de-potentia": 10, "de-malo": 16, "quodlibets": 130, "compendium": 240,
         "john": 130, "matthew": 28, "psalms": 50, "metaphysics": 120, "ethics": 150, "physics": 115, "divine-names": 60, "catena-matthew": 28, "catena-mark": 16,
         "catena-luke": 24, "catena-john": 21}
WORKS = 87


def main(path):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    problems = []
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND rootpage > 0").fetchall():
        problems += [f"{table}: {m}" for (m,) in db.execute(f'PRAGMA integrity_check("{table}")') if m != "ok"]
    for work, part, *wanted in PASSAGES:
        for kind, words in zip(("original", "english"), wanted):
            if words and not db.execute("SELECT 1 FROM passages p JOIN books b ON b.id = p.book_id JOIN works w ON w.id = b.work_id JOIN versions v ON v.id = p.version_id "
                                        "WHERE w.key = ? AND (? IS NULL OR b.ref = ? OR b.ref LIKE ? || '-part%') AND v.kind = ? AND p.text LIKE '%' || ? || '%'",
                                        (f"christian.aquinas.{work}", part, part, part, kind, words)).fetchone():
                problems.append(f"{work} {part or ''}: no {kind} with “{words}”")
    parts = dict(db.execute("SELECT w.key, count(*) FROM works w JOIN books b ON b.work_id = w.id GROUP BY w.id"))
    problems += [f"{w}: {parts.get(f'christian.aquinas.{w}', 0)} parts instead of {n} or more" for w, n in PARTS.items() if parts.get(f"christian.aquinas.{w}", 0) < n]
    if len(parts) < WORKS:
        problems.append(f"{len(parts)} works instead of {WORKS} or more")
    for key, label in db.execute("SELECT w.key, b.label FROM books b JOIN works w ON w.id = b.work_id WHERE NOT EXISTS (SELECT 1 FROM passages p WHERE p.book_id = b.id)"):
        problems.append(f"{key}, {label}: no text")
    if not db.execute("SELECT 1 FROM orig_fts WHERE orig_fts MATCH 'beatitudo' LIMIT 1").fetchone():
        problems.append("orig_fts finds nothing")
    count, junk = 0, 0
    for (t,) in db.execute("SELECT text FROM passages"):
        count += 1
        junk += len(re.findall(r"[\^~|\\{}<>=]", t)) > 3
    print(f"{len(parts)} works, {sum(parts.values())} parts, {count} passages, {junk} with stray signs")
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
