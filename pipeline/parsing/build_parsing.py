#!/usr/bin/env python3
"""
Build parsing.db: word form -> dictionary form (lemma) + parsing, for the app's Lexicon tab and its Parse panel,
without AI. One download for every language that has open, word-level data:

  grc   Greek: the parse tables of Greek Reader's greek.db (Morpheus over every form in its library, plus the
        MorphGNT / CATSS parsings for Koine forms Morpheus does not know). Copied as they are.
  lat   Latin: Morpheus (perseids-tools/morpheus, MPL 2.0) run with -L over every word form of the Latin pack.
  heb   Hebrew and Biblical Aramaic: the Open Scriptures Hebrew Bible (openscriptures/morphhb, CC BY 4.0), every
        word of the Westminster Leningrad Codex with its Strong's lemma and morphology code; lemmas written as in
        Strong's Hebrew dictionary (openscriptures/HebrewLexicon). Keyed by the pointed form (accents dropped);
  heb0  the same, keyed by the consonants alone (unpointed texts such as the Dead Sea Scrolls).

  python build_parsing.py --out parsing.db --greek greek.db --latin latin-pack.db --morpheus morpheus \
      --greek-reader greek-reader/pipeline --morphhb morphhb --hebrew-lexicon HebrewLexicon

Tables:
  lexicons (...)                    the app opens this file beside the lexicon databases
  parse_lemmas (id, lemma, ref, n)  ref: Strong's number (H7225) for Hebrew, else null; n: certain occurrences
  parse_codes (id, code)            grc/lat: as Greek Reader (POS "-" person tense voice mood case number gender
                                    degree; Latin adds case B ablative, L locative, mood G gerundive, U supine,
                                    R gerund); heb: the OSHB morph code (e.g. HC/Td/Ncbsa)
  parse_dial (id, dial)             dialect note (Greek), 0 = none
  parse_forms (lang, form, n, a)    a = "lemma.code.dial,...", most likely first
  para_breaks (work, book, ref, kind)  Hebrew Bible paragraph marks: a paragraph ends after this verse (p / s)
  lexicons / entries / forms        short definitions, one line per dictionary form, for the quick gloss and Anki cards:
                                    Greek and Latin from Logeion (helmadik/shortdefs, based on Perseus's short
                                    definitions), Hebrew and Aramaic from STEPBible's TBESH (one gloss per Strong's
                                    number, written in the body as "Strong's H1<")
  meta (key, value)
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import re
import sqlite3
import sys
import time
import unicodedata
from pathlib import Path

from lxml import etree


class Out:
    def __init__(self, path: Path):
        path.unlink(missing_ok=True)
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE lexicons (id INTEGER PRIMARY KEY, key TEXT, name TEXT, languages TEXT, license TEXT,
                source TEXT, info TEXT, entries INTEGER, ord INTEGER);
            CREATE TABLE entries (id INTEGER PRIMARY KEY, lexicon_id INTEGER, headword TEXT, gloss TEXT, body TEXT);
            CREATE TABLE forms (key TEXT, entry_id INTEGER);
            CREATE TABLE parse_lemmas (id INTEGER PRIMARY KEY, lemma TEXT NOT NULL, ref TEXT, n INTEGER NOT NULL);
            CREATE TABLE parse_codes (id INTEGER PRIMARY KEY, code TEXT NOT NULL);
            CREATE TABLE parse_dial (id INTEGER PRIMARY KEY, dial TEXT NOT NULL);
            CREATE TABLE parse_forms (lang TEXT NOT NULL, form TEXT NOT NULL, n INTEGER NOT NULL, a TEXT NOT NULL,
                PRIMARY KEY (lang, form)) WITHOUT ROWID;
            CREATE TABLE para_breaks (work TEXT NOT NULL, book TEXT NOT NULL, ref TEXT NOT NULL, kind TEXT NOT NULL,
                PRIMARY KEY (work, book, ref)) WITHOUT ROWID;
            CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
        """)
        self.lemmas: dict[tuple[str, str | None], int] = {}
        self.lemma_n = collections.Counter()
        self.codes: dict[str, int] = {}
        self.dials: dict[str, int] = {"": 0}
        self.counts = collections.Counter()

    def lemma(self, text: str, ref: str | None = None) -> int:
        return self.lemmas.setdefault((text, ref), len(self.lemmas))

    def code(self, c: str) -> int:
        return self.codes.setdefault(c, len(self.codes))

    def dial(self, d: str) -> int:
        return self.dials.setdefault(d or "", len(self.dials))

    def forms(self, lang: str, rows: dict[str, tuple[int, list[tuple[int, int, int]]]]):
        """rows: form -> (occurrences, [(lemma id, code id, dial id), ...] most likely first)."""
        self.db.executemany("INSERT INTO parse_forms VALUES (?,?,?,?)",
                            [(lang, f, n, ",".join(f"{l}.{c}.{d}" for l, c, d in a)) for f, (n, a) in rows.items() if a])
        self.counts[lang] = len(rows)

    def finish(self, meta: dict):
        self.db.executemany("INSERT INTO parse_lemmas VALUES (?,?,?,?)",
                            [(i, t, r, self.lemma_n[i]) for (t, r), i in self.lemmas.items()])
        self.db.executemany("INSERT INTO parse_codes VALUES (?,?)", [(i, c) for c, i in self.codes.items()])
        self.db.executemany("INSERT INTO parse_dial VALUES (?,?)", [(i, d) for d, i in self.dials.items()])
        meta = {"schema_version": "1", "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                **{f"forms_{k}": str(v) for k, v in self.counts.items()}, **meta}
        self.db.executemany("INSERT INTO meta VALUES (?,?)", list(meta.items()))
        self.db.commit()
        self.db.execute("VACUUM")
        self.db.close()


# ---------------------------------------------------------------- short definitions

def _fold(s: str) -> str:
    """Same as build_lexicon.fold and LexiconDb.fold in the app."""
    s = unicodedata.normalize("NFD", s or "").lower().translate(str.maketrans("ךםןףץς", "כמנפצσ"))
    return "".join(c for c in s if unicodedata.category(c)[0] == "L" or unicodedata.category(c) == "Nd")


def _squash(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def add_shortdefs(out: Out, shortdefs: Path | None, stepbible: Path | None):
    db = out.db
    n_lex = [0]

    def lexicon(key, name, langs, license, source, info):
        n_lex[0] += 1
        db.execute("INSERT INTO lexicons VALUES (?,?,?,?,?,?,?,?,?)", (n_lex[0], key, name, langs, license, source, info, 0, n_lex[0]))
        return n_lex[0]

    def entry(lid, head, gloss, body, keys):
        cur = db.execute("INSERT INTO entries (lexicon_id, headword, gloss, body) VALUES (?,?,?,?)", (lid, head, gloss, body))
        db.executemany("INSERT INTO forms VALUES (?,?)", [(k, cur.lastrowid) for k in {k for k in keys if k}])

    def tsv(lid, path: Path, label: str):
        # lemma<TAB>definition; homographs are numbered (dico, dico2): one entry per lemma, numbered senses joined
        groups: dict[str, list[tuple[int, str]]] = collections.defaultdict(list)
        for line in path.read_text(encoding="utf-8").splitlines():
            if "\t" not in line: continue
            lemma, d = line.split("\t", 1)
            lemma, d = unicodedata.normalize("NFC", lemma.strip()), _squash(d)
            if not lemma or not d or lemma == "lemma": continue
            m = re.match(r"^(.*?)(\d*)$", lemma)
            base, num = (m.group(1) or lemma), int(m.group(2) or 1)
            groups[base].append((num, d))
        n = 0
        for base, defs in groups.items():
            defs = sorted(set(defs))
            gloss = defs[0][1] if len(defs) == 1 else "; ".join(f"({i}) {d}" for i, (_, d) in enumerate(defs[:4], 1))
            body = "<br>".join(_esc(d) for _, d in defs)
            entry(lid, base, gloss[:240], body, [_fold(base)])
            n += 1
        db.execute("UPDATE lexicons SET entries = ? WHERE id = ?", (n, lid))
        out.counts[label] = n
        print(f"  {label}: {n} lemmas", flush=True)

    if shortdefs:
        credit = ("Short definitions from Logeion (University of Chicago), based on the Perseus Digital Library's "
                  "short definitions (Tufts). github.com/helmadik/shortdefs")
        tsv(lexicon("shortdef-grc", "Short definitions (Logeion)", "grc", "Credit Perseus and Logeion (CC BY-SA, Perseus)",
                    "github.com/helmadik/shortdefs", credit), shortdefs / "shortdefsGreekEnglishLogeion", "shortdefs_grc")
        tsv(lexicon("shortdef-lat", "Short definitions (Logeion)", "lat", "Credit Perseus and Logeion (CC BY-SA, Perseus)",
                    "github.com/helmadik/shortdefs", credit), shortdefs / "LogeionLatinshortdefs.txt", "shortdefs_lat")
    tbesh = next(iter(sorted(stepbible.glob("TBESH*.txt"))), None) if stepbible else None
    if tbesh:
        # STEPBible's Translators Brief lexicon (TBESH, CC BY 4.0): a translator's one-line gloss per Strong's number
        # ("to be", "to create", "God"); the first line of each number is its main sense.
        lid = lexicon("shortdef-heb", "Short definitions (STEPBible)", "hbo arc", "CC BY 4.0 (STEPBible.org, Tyndale House)",
                      "github.com/STEPBible/STEPBible-Data",
                      "Glosses from STEPBible's Translators Brief lexicon of Extended Strongs for Hebrew (TBESH), "
                      "based on Brown-Driver-Briggs via Online Bible.")
        groups: dict[str, list] = {}
        for line in tbesh.read_text(encoding="utf-8").splitlines():
            c = line.split("\t")
            if len(c) < 8 or not re.match(r"^H\d{4}[A-Za-z]?$", c[0]): continue
            ref = f"H{int(c[0][1:5])}"
            head, gloss, pos = unicodedata.normalize("NFC", _squash(c[3])), _squash(re.sub(r"<[^>]+>", "", c[6])), _squash(c[5])
            if not head or not gloss: continue
            g = groups.setdefault(ref, [head, gloss, pos, {head}])
            g[3].add(head)
        n = 0
        for ref, (head, gloss, pos, heads) in groups.items():
            body = _esc(gloss) + (f"<br><i>{_esc(pos)}</i>" if pos else "") + f"<br>Strong's {ref}<br>"
            entry(lid, head, gloss[:240], body, [_fold(h) for h in heads])
            n += 1
        db.execute("UPDATE lexicons SET entries = ? WHERE id = ?", (n, lid))
        out.counts["shortdefs_heb"] = n
        print(f"  shortdefs_heb: {n} entries", flush=True)
    db.execute("CREATE INDEX IF NOT EXISTS forms_key ON forms(key)")
    db.execute("CREATE INDEX IF NOT EXISTS entries_lexicon ON entries(lexicon_id)")


# ---------------------------------------------------------------- Greek

def add_greek(out: Out, greek_db: Path):
    """From Greek Reader's parse tables: greek.db, greek-parse.db (the Greek pack's), or a previous parsing.db."""
    src = sqlite3.connect(greek_db)
    have = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "parse_forms" not in have:
        print("  greek.db has no parse tables", flush=True)
        return
    cols = [r[1] for r in src.execute("PRAGMA table_info(parse_forms)")]
    if "lang" in cols:                                   # a previous parsing.db: keep its Greek rows
        src.execute("CREATE TEMP VIEW pf AS SELECT form, n, a FROM parse_forms WHERE lang = 'grc'")
    else:
        src.execute("CREATE TEMP VIEW pf AS SELECT form, n, a FROM parse_forms")
    lem = {i: (l, n) for i, l, n in src.execute("SELECT id, lemma, n FROM parse_lemmas")}
    codes = dict(src.execute("SELECT id, code FROM parse_codes"))
    dials = dict(src.execute("SELECT id, dial FROM parse_dial"))
    lemma_map, code_map, dial_map = {}, {}, {}
    rows = {}
    for form, n, a in src.execute("SELECT form, n, a FROM pf"):
        lst = []
        for part in a.split(","):
            l, c, d = (int(x) for x in part.split("."))
            if l not in lemma_map:
                lemma_map[l] = out.lemma(lem[l][0])
                out.lemma_n[lemma_map[l]] += lem[l][1]
            if c not in code_map: code_map[c] = out.code(codes[c])
            if d not in dial_map: dial_map[d] = out.dial(dials.get(d, ""))
            lst.append((lemma_map[l], code_map[c], dial_map[d]))
        rows[form] = (n, lst)
    out.forms("grc", rows)
    print(f"  Greek: {len(rows)} forms, {len(lemma_map)} lemmas", flush=True)


# ---------------------------------------------------------------- Latin

LAT_WORD = re.compile(r"[A-Za-zÀ-ɏ̀-ͯ]+")


def lat_key(w: str) -> str:
    """Lower case, no diacritics (macrons, diaereses), æ œ as ae oe. Same as Parsing.latKey in the app."""
    s = unicodedata.normalize("NFD", w.lower()).replace("æ", "ae").replace("œ", "oe")
    return "".join(c for c in s if "a" <= c <= "z")


def add_latin(out: Out, latin_db: Path, morpheus: Path, gr_pipeline: Path, jobs: int):
    spec = importlib.util.spec_from_file_location("gr_parses", gr_pipeline / "build_parses.py")
    gp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gp)
    gp.CASE.update({"abl": "B", "loc": "L"})
    gp.MOOD.update({"gerundive": "G", "supine": "U", "gerund": "R"})
    # Latin lemmas: "qui#1" -> "qui", "a_mo" -> "amo" (vowel quantities and homograph numbers dropped)
    gp.from_beta = lambda b: re.sub(r"[#\d_^]", "", b)

    db = sqlite3.connect(latin_db)
    forms, caps = collections.Counter(), collections.Counter()
    for (text,) in db.execute("SELECT p.text FROM passages p JOIN versions v ON v.id = p.version_id "
                              "WHERE v.language = 'lat'"):
        for w in LAT_WORD.findall(text):
            k = lat_key(w)
            if len(k) >= 1:
                forms[k] += 1
                if w[:1].isupper(): caps[k] += 1
    db.close()
    print(f"  Latin: {len(forms)} forms, {sum(forms.values())} words", flush=True)

    def run(words):
        import os
        import subprocess
        from concurrent.futures import ThreadPoolExecutor
        exe, lib = morpheus / "bin" / "cruncher", morpheus / "stemlib"
        chunks = [words[i::jobs] for i in range(jobs)]

        def one(chunk):
            r = subprocess.run([str(exe), "-S", "-L"], input="\n".join(chunk) + "\n", capture_output=True, text=True,
                               env={**os.environ, "MORPHLIB": str(lib)})
            res, last = {}, None
            for line in r.stdout.split("\n"):
                if line.startswith("<NL>"):
                    if last is not None: res.setdefault(last, []).extend(re.findall(r"<NL>(.*?)</NL>", line))
                elif line.strip() and not line.startswith(":"):
                    last = line.strip()
            return res
        res = {}
        with ThreadPoolExecutor(jobs) as ex:
            for r in ex.map(one, chunks): res.update(r)
        return res

    raw = run(sorted(forms))
    # names written with a capital: also ask in capitals (Morpheus -S accepts both)
    named = [f for f in forms if caps[f] * 2 >= forms[f] or f not in raw]
    raw_cap = run(sorted(f.capitalize() for f in named))
    # u for v, i for j (texts spell both ways)
    miss = [f for f in forms if f not in raw and f.capitalize() not in raw_cap and re.search("[vj]", f)]
    alt = {f: f.replace("v", "u").replace("j", "i") for f in miss}
    raw_alt = run(sorted(set(alt.values())))

    found = {}
    for f in forms:
        rs = raw.get(f, []) + raw_cap.get(f.capitalize(), []) if (caps[f] * 2 >= forms[f]) else \
            (raw.get(f) or raw_cap.get(f.capitalize()) or raw_alt.get(alt.get(f, "")) or [])
        seen, lst = set(), []
        for r in rs:
            for lemma, code, dial in gp.analyses(r):
                if lemma and (lemma, code) not in seen:
                    seen.add((lemma, code)); lst.append((lemma, code, dial))
        if lst: found[f] = lst
    print(f"  Latin: parsed {len(found)} of {len(forms)} forms, "
          f"{sum(forms[f] for f in found) / max(1, sum(forms.values())):.1%} of words", flush=True)

    certain = collections.Counter()
    for f, lst in found.items():
        ls = {x[0] for x in lst}
        if len(ls) == 1: certain[next(iter(ls))] += forms[f]
    rows = {}
    for f, lst in found.items():
        lst.sort(key=lambda x: -certain[x[0]])
        a = []
        for l, c, d in lst:
            if c.startswith("V-") and c[4] == "E":       # Latin has no middle: Greek Reader's rule makes perfect
                c = c[:4] + "P" + c[5:]                  # passives "middle/passive"
            li = out.lemma(l)
            a.append((li, out.code(c), out.dial(d)))
        rows[f] = (forms[f], a)
    for l, n in certain.items(): out.lemma_n[out.lemma(l)] += n
    out.forms("lat", rows)


# ---------------------------------------------------------------- Hebrew and Aramaic

OSIS = "{http://www.bibletechnologies.net/2003/OSIS/namespace}"
OSHB = "{http://openscriptures.github.com/morphhb/namespace}"
HEB_KEEP = set(range(0x05B0, 0x05BD)) | {0x05C1, 0x05C2, 0x05C7}


def heb_key(w: str, points: bool = True) -> str:
    """Hebrew letters and (if [points]) vowel points, dagesh and shin/sin dots; accents, meteg, maqaf and the
    morpheme slashes dropped. Same as Parsing.hebKey in the app."""
    s = unicodedata.normalize("NFD", w)
    s = "".join(c for c in s if 0x05D0 <= ord(c) <= 0x05EA or (points and ord(c) in HEB_KEEP))
    return unicodedata.normalize("NFC", s)


def add_hebrew(out: Out, morphhb: Path, hebrew_lexicon: Path):
    strong = {}
    for e in etree.parse(str(hebrew_lexicon / "HebrewStrong.xml")).iter(OSHB + "entry"):
        w = e.find(OSHB + "w")
        if w is not None and e.get("id"):
            strong[e.get("id")] = "".join(w.itertext()).strip()
    print(f"  Strong's Hebrew: {len(strong)} lemmas", flush=True)

    occ = {"heb": collections.Counter(), "heb0": collections.Counter()}
    an = {"heb": collections.defaultdict(collections.Counter), "heb0": collections.defaultdict(collections.Counter)}
    words = 0
    for f in sorted((morphhb / "wlc").glob("*.xml")):
        if f.name.startswith("VerseMap"): continue
        for w in etree.parse(str(f)).iter(OSIS + "w"):
            lemma, morph = w.get("lemma") or "", w.get("morph") or ""
            text = "".join(w.itertext())
            if not lemma or not morph or not text: continue
            nums = [re.match(r"\d+", p.strip()) for p in lemma.split("/")]
            nums = [m.group(0) for m in nums if m]
            if not nums: continue
            ref = "H" + str(int(nums[-1]))
            head = strong.get(ref, "")
            if not head: continue
            words += 1
            for lang, k in (("heb", heb_key(text)), ("heb0", heb_key(text, False))):
                if not k: continue
                occ[lang][k] += 1
                an[lang][k][(head, ref, morph)] += 1
    print(f"  Hebrew Bible: {words} words, {len(occ['heb'])} pointed forms, {len(occ['heb0'])} consonantal", flush=True)
    for (head, ref, _), n in ((x, n) for c in an["heb"].values() for x, n in c.items()):
        out.lemma_n[out.lemma(head, ref)] += n
    for lang in ("heb", "heb0"):
        rows = {}
        for k, c in an[lang].items():
            rows[k] = (occ[lang][k], [(out.lemma(h, r), out.code(m), 0) for (h, r, m), _ in c.most_common(12)])
        out.forms(lang, rows)


OSIS_USFM = dict(zip(
    "Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer "
    "Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal".split(),
    "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER "
    "LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL".split()))


def add_paragraphs(out: Out, morphhb: Path):
    """The Masoretic paragraph marks (petuchah פ, setumah ס) after a verse: the Hebrew Bible's paragraphs, for the
    reader's paragraph layout of every version of a Bible book (work bible.<USFM id>, book = chapter, ref = verse)."""
    rows = []
    for f in sorted((morphhb / "wlc").glob("*.xml")):
        for v in etree.parse(str(f)).iter(OSIS + "verse"):
            kinds = [s.get("type") for s in v.iter(OSIS + "seg") if s.get("type") in ("x-pe", "x-samekh")]
            if not kinds: continue
            book, ch, vs = (v.get("osisID") or "..").split(".")[:3]
            usfm = OSIS_USFM.get(book)
            if usfm:
                rows.append((f"bible.{usfm}", ch, vs, "p" if kinds[-1] == "x-pe" else "s"))
    out.db.executemany("INSERT OR REPLACE INTO para_breaks VALUES (?,?,?,?)", rows)
    out.counts["para_breaks"] = len(rows)
    print(f"  Hebrew Bible paragraphs: {len(rows)} marks", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--greek", type=Path)
    ap.add_argument("--latin", type=Path)
    ap.add_argument("--morpheus", type=Path)
    ap.add_argument("--greek-reader", type=Path, help="greek-reader/pipeline (for build_parses.py)")
    ap.add_argument("--morphhb", type=Path)
    ap.add_argument("--hebrew-lexicon", type=Path)
    ap.add_argument("--shortdefs", type=Path, help="helmadik/shortdefs (Logeion short definitions)")
    ap.add_argument("--stepbible", type=Path, help="STEPBible-Data/Lexicons (TBESH)")
    ap.add_argument("--versions", default="")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    out = Out(a.out)
    if a.greek: add_greek(out, a.greek)
    if a.latin: add_latin(out, a.latin, a.morpheus, a.greek_reader, a.jobs)
    if a.morphhb:
        add_hebrew(out, a.morphhb, a.hebrew_lexicon)
        add_paragraphs(out, a.morphhb)
    add_shortdefs(out, a.shortdefs, a.stepbible)
    out.finish({"corpus_versions": a.versions})
    print({k: v for k, v in out.counts.items()}, f"{len(out.lemmas)} lemmas, {len(out.codes)} codes")


if __name__ == "__main__":
    sys.exit(main())
