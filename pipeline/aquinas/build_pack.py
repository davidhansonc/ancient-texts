#!/usr/bin/env python3
"""
Build the Aquinas pack: the Latin of the Paris edition of 1871-80 (Vivès), read by machine from its scans, with the English there is in the
public domain (the Summa theologiae, the Summa contra Gentiles and the Catena aurea).

    python build_pack.py --sources SRC --out dist/aquinas-pack.db [--report dist/report.json]

SRC is the folder sources.py fills.
"""
import argparse
import json
import re
import sqlite3
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), *(str(HERE.parent / p) for p in ("christian", "fathers", "packs"))]

import build_db                                                  # noqa: E402  (of pipeline/christian)
import catalogue                                                 # noqa: E402  (of pipeline/christian)
import catena                                                    # noqa: E402
import disputed                                                  # noqa: E402
import index_originals                                           # noqa: E402
import sentences                                                 # noqa: E402
import summa                                                     # noqa: E402
import vives                                                     # noqa: E402
import works                                                     # noqa: E402
from sources import CATENA, volume                                 # noqa: E402
from model import Work, attach                                   # noqa: E402

AUTHOR = "Thomas Aquinas"
INFO = ("Thomas Aquinas (about 1225–1274), Dominican friar and teacher at Paris and in Italy. The Latin is that of the Paris edition of 1871–1880, read "
        "by machine from the scans: single letters can be wrong. Works that are not his, and what others added to his, are left out. The "
        "English stands beside it where a translation is in the public domain; most other translations are still under copyright.")

DISPUTED = {
    "de-veritate": "De veritate (On Truth)",
    "de-potentia": "De potentia (On the Power of God)",
    "de-malo": "De malo (On Evil)",
    "spiritual-creatures": "De spiritualibus creaturis (On Spiritual Creatures)",
    "question-on-the-soul": "Quaestio disputata de anima (Disputed Question on the Soul)",
    "union-of-the-word": "De unione Verbi incarnati (On the Union of the Incarnate Word)",
    "virtues-in-general": "De virtutibus in communi (On the Virtues in General)",
    "charity": "De caritate (On Charity)",
    "fraternal-correction": "De correctione fraterna (On Fraternal Correction)",
    "hope": "De spe (On Hope)",
    "cardinal-virtues": "De virtutibus cardinalibus (On the Cardinal Virtues)",
}
QUODLIBETS = [365, 386, 405, 438, 469, 490, 505, 533, 553, 575, 591, 604, 622]         # the leaves of volume 15 on which they begin; the end
CONTRA_GENTILES = [(25, 130), (131, 277), (278, 492), (493, 640)]                       # the leaves of its four books in volume 12
GOSPELS = [("matthew", "Matthaeum", "Matthew", 16, 13, 511), ("mark", "Marcum", "Mark", 16, 512, 673), ("luke", "Lucam", "Luke", 17, 9, 408),
           ("john", "Ioannem", "John", 17, 409, 714)]

GROUPS = [                                                       # (key, name, about it, the last work of it); in the order of all_works()
    ("summas", "The great works", INFO, "summa"),
    ("disputed", "Disputed questions", "Debates Thomas held as a master at Paris and in Italy, article by article: objections, answer, replies.", "quodlibets"),
    ("shorter", "Shorter works", "Treatises, letters, answers to questions put to him and sermons on the Creed, the Lord's Prayer, the Hail Mary and the "
     "Ten Commandments. Those now held not to be his are left out.", "divine-names"),
    ("aristotle", "On Aristotle", "Lecture by lecture, with Aristotle's text in the edition's two Latin versions, the old one Thomas read and a later one. Where "
     "others finished what he left, only his part is given.", "de-causis"),
    ("scripture", "On Scripture", "Commentaries on books of the Bible, some of them written down by his hearers.", "hebrews"),
    ("catena", "Golden Chain", "The four Gospels explained verse by verse in the words of the Fathers, with the Oxford translation of 1841–45.", "catena-john"),
]


def grouped(path):
    """The works, which build_db.py puts under their one author, under the kinds of work."""
    con = sqlite3.connect(path)
    rows = con.execute("SELECT id, key FROM works ORDER BY sort_key").fetchall()
    con.execute("DELETE FROM groups")
    for order, (key, name, info, last) in enumerate(GROUPS):
        end = 1 + next(i for i, (_, k) in enumerate(rows) if k == f"christian.aquinas.{last}")
        gid = con.execute("INSERT INTO groups(key, name, info, sort_key, work_count) VALUES (?,?,?,?,?)", (f"aquinas.{key}", name, info, order, end)).lastrowid
        con.executemany("UPDATE works SET group_id = ?, sort_key = ? WHERE id = ?", [(gid, i, w) for i, (w, _) in enumerate(rows[:end])])
        rows = rows[end:]
    if rows:
        raise SystemExit(f"works without a group: {rows}")
    con.commit()
    con.close()


def read(path):
    return vives.rows(path)


def summa_part(args):
    path, want = args
    log = []
    return summa.read(path, want, log.append), log


def thomas(key, title, volumes, books, info=""):
    where = f"volume {volumes[0]}" if len(volumes) == 1 else f"volumes {volumes[0]}–{volumes[-1]}"
    return Work(f"christian.aquinas.{key}", AUTHOR, title, "lat", "Latin · Paris 1871–80",
                f"Doctoris angelici divi Thomae Aquinatis opera omnia, ed. S. E. Fretté and P. Maré (Paris: Vivès, 1871–1880), {where}; "
                "scans at archive.org, read again with Tesseract", "Public domain", info, books)


def contra_gentiles(rows, src):
    books = works.book_list(["caput"], [(rows, a, b, (("liber", n),)) for n, (a, b) in enumerate(CONTRA_GENTILES, 1)])
    books = [b for b in books if "." in b.ref]                     # (the heading of the first book)
    works.titled(books)
    for b in books:                                              # the heading in Latin above the text, the English in the list
        if " · " in b.label:
            b.passages[0].text = f"{b.label.split(' · ', 1)[1]}\n\n{b.passages[0].text}"
    at = {b.ref: b for b in books}
    numbers = {"First": 1, "Second": 2, "Third": 3, "Fourth": 4}
    lost = []
    for c in json.load(open(src / "book.json", encoding="utf-8"))["chapters"]:
        liber = numbers[c["part"].split()[1]]
        chapters = [int(x) for x in re.findall(r"\d+", c["subtitle"].split("Chapter")[1])]
        here = [at[r] for n in range(chapters[0], chapters[-1] + 1) if (r := f"{liber}.{n}") in at]
        if not here:
            lost.append(c["subtitle"])
            continue
        for b in here:
            b.label = f"{b.label.split(' · ')[0]} · {c['title'].rstrip('.')}"
        attach([p for b in here for p in b.passages], [((), t) for t in c["paragraphs"]])
    print(f"  Summa contra Gentiles: {len(books)} chapters, {len(lost)} English chapters without Latin {lost[:5]}")
    w = thomas("contra-gentiles", "Summa contra Gentiles", [12], books)
    w.english = ("English · Dominican Fathers 1923–29", "English Dominican Fathers (London 1923–1929), corrected by Andrew McAlorum "
                 "(github.com/ajmc/aquinas-summa-contra-gentiles, CC BY 4.0)", 0.9)
    return w


def all_works(src):
    texts = src / "summa" / "data" / "text"
    want = summa.wanted(texts)
    with ProcessPoolExecutor() as pool:
        parts = [pool.submit(summa_part, (volume(src, v), want)) for v in range(1, summa.VOLUMES + 1)]
        read_disputed = pool.submit(disputed.works, [volume(src, v) for v in (13, 14, 15)])
        rows = dict(zip(range(7, 30), pool.map(read, [volume(src, v) for v in range(7, 30)])))
        found = {}
        for part in parts:
            more, log = part.result()
            print(*log, sep="\n", end="\n" if log else "")
            for k, v in more.items():
                if k not in found or len("".join(v[1])) > len("".join(found[k][1])):
                    found[k] = v
        questions = read_disputed.result()

    out = [thomas("sentences", "Scriptum super Sententiis (Commentary on the Sentences)", [7, 8, 9, 10, 11],
                  sentences.book_list([(rows[v], *rest) for v, *rest in sentences.VOLUMES]),
                  "Each distinction opens with the text of Peter Lombard's Sentences (“textus”), which Thomas comments on."),
           contra_gentiles(rows[12], src / "contra-gentiles")]
    whole = thomas("summa", "Summa theologiae", [1, 2, 3, 4, 5, 6], summa.books(found, want),
                   "Thomas left the third part unfinished; the Supplement was put together after his death from his commentary on the Sentences.")
    summa.english(whole.books, texts, src / "summa" / "data" / "questions.json")
    whole.english = ("English · Dominican Fathers 1920", "Fathers of the English Dominican Province, 2nd ed. 1920, via "
                     "github.com/pantaleonfassbender-coder/Aquinas-summa", 1.0)
    out.append(whole)
    out += [thomas(key, title, [13] if key in ("de-potentia", "de-malo") else [14, 15] if key == "de-veritate" else [14], questions[key]) for key, title in DISPUTED.items()]
    out.append(thomas("quodlibets", "Quaestiones quodlibetales (Quodlibetal Questions)", [15],
                      works.book_list(["quaestio", "articulus"], [(rows[15], a, b - 1, (("quodlibet", n),)) for n, (a, b) in enumerate(zip(QUODLIBETS, QUODLIBETS[1:]), 1)], True)))
    out += [thomas(o[0], o[1], [o[3]], works.opusculum(o, rows.__getitem__)) for o in works.OPUSCULA]
    out += [thomas(key, title, sorted({v for _, v, *_ in places}), works.aristotle(places, last, rows.__getitem__))
            for key, title, places, last in works.ARISTOTLE]
    out += [thomas(key, title, sorted({v for v, *_ in places}), works.commentary(levels, places, rows.__getitem__))
            for key, title, levels, places in works.COMMENTARIES]
    for key, latin, name, v, a, b in GOSPELS:
        w = thomas(f"catena-{key}", f"Catena aurea in {latin} (Golden Chain: {name})", [v],
                   catena.books(rows[v], a, b, catena.english(src / "catena" / CATENA[key]), name=name))
        w.english = ("English · Oxford 1841–45", "Catena Aurea, translated under J. H. Newman (Oxford: Parker, 1841–1845), via "
                     "github.com/Geremia/AquinasOperaOmnia", 1.0)
        out.append(w)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sources", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    a = ap.parse_args(argv)
    t0, made = time.time(), all_works(a.sources)
    for w in made:                                               # specks that were read as text
        for b in w.books:
            b.passages = [p for p in b.passages if p.english or len(re.findall(r"[^\W\d_]", p.text)) > 5]
        w.books = [b for b in w.books if b.passages]
        print(f"{w.key:44} {len(w.books):5} parts {w.size():9} letters", "with English" if w.english else "")
    catalogue.AUTHORS[AUTHOR] = INFO
    build_db.write(made, a.out, "aquinas", "Thomas Aquinas, Paris 1871–80")
    grouped(a.out)
    index_originals.build(str(a.out))
    report = {"works": len(made), "originals": len(made), "with_english": sum(bool(w.english) for w in made), "authors": 1,
              "seconds": round(time.time() - t0), "size_mb": round(a.out.stat().st_size / 1e6),
              "list": [[w.author, w.title, w.language, w.key, len(w.books), w.size(), None] for w in made]}
    if a.report:
        a.report.parent.mkdir(parents=True, exist_ok=True)
        a.report.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in report.items() if k != "list"})


if __name__ == "__main__":
    main()
