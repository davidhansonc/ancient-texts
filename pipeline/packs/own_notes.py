#!/usr/bin/env python3
"""
The footnotes of some editions are in the pack already, each at its place, because the Christian writers build lifts them off the
scanned pages. Those of them that tell what manuscripts or earlier printings have become "Manuscript readings" here; the rest stay
ordinary footnotes. Nothing is added or taken away.

    python own_notes.py medieval-pack.db
"""
from __future__ import annotations

import re
import sqlite3
import sys

SPANISH = (r"[Ee]scrib(?:e|ió) la Santa|La Santa (?:repite|escrib)|aut[óo]grafo|c[óo]dices?\b|\bcopias?\b|\bMss?\b|[Mm]anuscritos?\b|\b[Ee]dici[óo]n|\b[Ee]dic\b|\beditores|borr[aóo]|tachad|al margen|[Aa]ñadid|se lee|El original|original:|traslada|"
           r"entre l[íi]neas|corrector|\b[A-D]\. ?y|\b[A-D]\. ?[B-DP]\b")
ITALIAN = r"[Ss]tampa\b|\bMss?\.|[Cc]odice (?:legge|ha|dice|porta)|manoscritt|[Aa]ltri legg|\b[Aa]ldo (?:legge|ha|porta)"
GERMAN = r"[Ff]ehlt in|ausgefallen|^(?:[ABC0©]|A und B): ?[a-z]|^C \(Ausg"
# work, language, what marks a reading, how long a note may be (a longer one is a discussion), the edition
OWN = [
    ("christian.teresa.%", "es", SPANISH, 500, "Silverio's edition, 1915-1919"),
    ("christian.john-of-the-cross.%", "es", SPANISH, 700, "Gerardo's edition, 1912-1914"),
    ("christian.catherine.%", "it", ITALIAN, 450, "Misciattelli's edition"),
    ("christian.melanchthon.loci", "lat", GERMAN, 450, "Plitt and Kolde's edition (early printings)"),
]


def main(db):
    con = sqlite3.connect(db)
    for work, language, pattern, longest, heading in OWN:
        rows = con.execute("SELECT n.id, n.text FROM notes n JOIN books b ON b.id = n.book_id JOIN works w ON w.id = b.work_id WHERE w.key LIKE ? AND n.language = ?", (work, language)).fetchall()
        kept = [(i, t) for i, t in rows if re.search(pattern, t) and len(t) <= longest]
        for i, text in kept:
            if heading.startswith("Gerardo"):                # his abbreviations, explained in vol. 1, p. 221: "c." corrected from, "a." added from these manuscripts
                text = re.sub(r"^\W*[Cc]{1,2}\. ?(?=[A-D]\b)", "Corrección: ", text)
                text = re.sub(r"^\W*a\.? ?(?:y )?c\. ?(?=[A-D]\b)", "Adición y corrección: ", text)
                text = re.sub(r"^\W*a[.:] ?(?=[A-D]\b)", "Adición: ", text)
                text = re.sub(r"^\W*(?:[a\d]{1,2}[-.:] ?)?4?(?=[A-D][.,] ?(?:y|[B-DP]\b))", "Según ", text)   # "a." or "c." misread
                text = re.sub(r"(?<=[A-D])\.? ?y\.? ?(?=[A-DP]\b)", ". y ", text)
            con.execute("UPDATE notes SET language = ?, source = ?, text = ? WHERE id = ?", ("var-" + language, heading, text.strip(), i))
        if rows:
            print(work, len(kept), "of", len(rows), "footnotes are readings")
    con.commit()


if __name__ == "__main__":
    main(sys.argv[1])
