"""Dead Sea Scrolls from ETCBC/dss (Martin Abegg's transcriptions in Text-Fabric, CC BY-NC 4.0)."""
from __future__ import annotations

import re
from pathlib import Path

import bible
from db import ANCIENT, ORIGINAL, Writer

LICENSE = "CC BY-NC 4.0"
SOURCE = "https://github.com/ETCBC/dss"
HEBREW = re.compile(r"[א-ת]")

# DSS biblical book names -> USFM ids
DSS_BOOKS = {
    "Gen": "GEN", "Exod": "EXO", "Lev": "LEV", "Num": "NUM", "Deut": "DEU", "Josh": "JOS", "Judg": "JDG",
    "1Sam": "1SA", "2Sam": "2SA", "1Kgs": "1KI", "2Kgs": "2KI", "Isa": "ISA", "Jer": "JER", "Ezek": "EZK",
    "Hos": "HOS", "Joel": "JOL", "Amos": "AMO", "Obad": "OBA", "Jonah": "JON", "Mic": "MIC", "Nah": "NAM",
    "Hab": "HAB", "Zeph": "ZEP", "Hag": "HAG", "Zech": "ZEC", "Mal": "MAL", "Ps": "PSA", "Prov": "PRO",
    "Job": "JOB", "Song": "SNG", "Ruth": "RUT", "Lam": "LAM", "Qoh": "ECC", "Eccl": "ECC", "Esth": "EST",
    "Dan": "DAN", "Ezra": "EZR", "Neh": "NEH", "1Chr": "1CH", "2Chr": "2CH", "Sam": "1SA",
}


def load(w: Writer, corpora: Path):
    from tf.fabric import Fabric

    root = corpora / "dss" / "tf"
    if not root.exists():
        print("  missing dss")
        return
    version = sorted((p for p in root.iterdir() if p.is_dir()), key=lambda p: [int(x) if x.isdigit() else x for x in re.split(r"[.]", p.name)])[-1]
    TF = Fabric(locations=str(version), silent="deep")
    api = TF.loadAll(silent="deep")
    F, L, T, Fs = api.F, api.L, api.T, api.Fs

    def has(name):
        try:
            return Fs(name) is not None
        except Exception:  # noqa: BLE001
            return False

    # Pick the text format that renders Hebrew letters.
    sample_line = next(iter(F.otype.s("line")), None)
    fmt = None
    for f in sorted(T.formats):
        try:
            if sample_line and HEBREW.search(T.text(sample_line, fmt=f)):
                fmt = f
                break
        except Exception:  # noqa: BLE001
            continue
    print(f"  dss: {version.name}, format {fmt}")

    def line_text(ln):
        t = T.text(ln, fmt=fmt) if fmt else T.text(ln)
        return t.strip()

    for scroll in F.otype.s("scroll"):
        name = F.scroll.v(scroll)
        biblical = has("biblical") and any(F.biblical.v(wd) for wd in L.d(scroll, "word")[:50])
        group = ("Dead Sea Scrolls", "Biblical manuscripts" if biblical else "Non-biblical scrolls")
        gid = w.group(group)
        work = w.work(gid, f"dss.{name}", name, citation="fragment.line",
                      info="Transcription by Martin G. Abegg Jr., via ETCBC/dss.")
        vid = w.version(work, "dss", "Hebrew/Aramaic · Abegg transcription", "hbo", ORIGINAL,
                        license=LICENSE, source=SOURCE)
        for frag in L.d(scroll, "fragment"):
            fname = F.fragment.v(frag) or "?"
            for ln in L.d(frag, "line"):
                t = line_text(ln)
                if t:
                    w.passage(work, vid, fname, f"Fragment {fname}", str(F.line.v(ln) or "?"), t, "dss")

        # Biblical scrolls also become a parallel version of the Bible book, verse by verse.
        if biblical and has("book") and has("chapter") and has("verse"):
            verses: dict[tuple, list[str]] = {}
            order: list[tuple] = []
            for wd in L.d(scroll, "word"):
                b, c, v = F.book.v(wd), F.chapter.v(wd), F.verse.v(wd)
                if not (b and c and v):
                    continue
                key = (b, str(c), str(v))
                if key not in verses:
                    verses[key] = []
                    order.append(key)
                verses[key].append(T.text(wd, fmt=fmt) if fmt else T.text(wd))
            for (b, c, v) in order:
                book_id = DSS_BOOKS.get(b)
                if not book_id:
                    continue
                bgid = w.group(bible.group_path(book_id), native=bible.SECTION_NATIVE)
                native = next((x[2] for x in bible.TANAKH if x[0] == book_id), None)
                bwork = w.work(bgid, bible.work_key(book_id), bible.NAMES[book_id], title_native=native)
                bvid = w.version(bwork, f"dss.{name}", f"Hebrew · {name} (Dead Sea Scroll)", "hbo", ANCIENT,
                                 license=LICENSE, source=SOURCE)
                w.passage(bwork, bvid, c, f"Chapter {c}", v, "".join(verses[(b, c, v)]).strip(), "dss-bible")
