"""Build scrolls.db: every verse of the Hebrew Bible that survives in a Dead Sea Scroll, lined up word by word
with the Masoretic text, for the reader's margin marks, "Compare scrolls" sheet and single-scroll reading.

    python build_scrolls.py --dss dss/tf --morphhb morphhb/wlc --out ../../app/src/main/assets/scrolls.db

Sources: ETCBC/dss (Martin Abegg's transcriptions, CC BY-NC 4.0) and the Open Scriptures Hebrew Bible
(openscriptures/morphhb, the Westminster Leningrad Codex; CC BY 4.0). scroll_info.tsv holds the background
facts: dates mostly after Wikipedia's "List of the Dead Sea Scrolls" (CC BY-SA), short notes written for the app.
The result is small and committed with the app, so comparing works offline and without a download.

Tables
  scrolls (id, key, siglum, number, kind, site, date, ...)   one row per manuscript; see write_info
  books (book, ord)                                      the order of the Hebrew Bible
  verses (scroll, book, ch, v, n, seen, words)           one row per verse of a scroll (n: 1, or 2.. for a repeat)
  mt (book, ch, v, words)                                the Masoretic words of those verses, space-separated
  meta (key, value)

verses.words: tokens joined by "\t", each  <code><first MT word>,<count>:<text>  where code is
  =  same as the Masoretic text, as far as it is preserved      o  only the spelling differs
  d  a different word or form                                   u  differs only in damaged, uncertain letters
  +  a word the Masoretic text doesn't have                     r  wholly restored by the editors: no evidence
  -  Masoretic words the scroll doesn't have (its text runs on)  .  Masoretic words lost in a gap
  ~  a gap or illegible traces                                 k  same as the ketiv (written, not read)
Text marks: [..] restored letters, a letter followed by U+05AF is damaged, {..} erased by the scribe,
<..> added above the line, U+25E6 an illegible letter.
"""
from __future__ import annotations

import argparse
import collections
import csv
import functools
import hashlib
import re
import sqlite3
import sys
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ane"))
import bible  # noqa: E402
from sources import dss_names  # noqa: E402
from sources.dss import DSS_BOOKS  # noqa: E402

NS = "{http://www.bibletechnologies.net/2003/OSIS/namespace}"
OSIS = {"Gen": "GEN", "Exod": "EXO", "Lev": "LEV", "Num": "NUM", "Deut": "DEU", "Josh": "JOS", "Judg": "JDG",
        "1Sam": "1SA", "2Sam": "2SA", "1Kgs": "1KI", "2Kgs": "2KI", "Isa": "ISA", "Jer": "JER", "Ezek": "EZK",
        "Hos": "HOS", "Joel": "JOL", "Amos": "AMO", "Obad": "OBA", "Jonah": "JON", "Mic": "MIC", "Nah": "NAM",
        "Hab": "HAB", "Zeph": "ZEP", "Hag": "HAG", "Zech": "ZEC", "Mal": "MAL", "Ps": "PSA", "Prov": "PRO",
        "Job": "JOB", "Song": "SNG", "Ruth": "RUT", "Lam": "LAM", "Eccl": "ECC", "Esth": "EST", "Dan": "DAN",
        "Ezra": "EZR", "Neh": "NEH", "1Chr": "1CH", "2Chr": "2CH"}
FINALS = str.maketrans("ךםןףץ", "כמנפצ")
LETTER = re.compile("[א-ת]")
DAMAGED = "\u05af"
TRACE = "\u25e6"
# Collections of excerpts: verses missing from them were never meant to be there.
EXCERPTS = {"4Q15", "4Q37", "4Q38", "4Q38a", "4Q41", "4Q44", "4Q88", "4Q106", "4Q107", "5Q1", "11Q5", "11Q6"}


def cons(s: str) -> str:
    """Consonants only, final letters as ordinary ones."""
    return "".join(LETTER.findall(s)).translate(FINALS)


@functools.lru_cache(maxsize=None)
def skeleton(c: str) -> str:
    """What is left of a word without the letters that Hebrew spelling adds or drops freely."""
    c = re.sub("א$", "", c) if len(c) > 2 and c[-2] in "יו" else c       # כיא, הואא
    c = re.sub("(?<=[כתמנ])ה$", "", c) if len(c) > 2 else c               # -כה, -תה, -המה, -הנה
    return c[:1] + re.sub("[ויא]", "", c[1:])


def same_but_vowels(a: str, b: str) -> bool:
    """Whether two words differ only in vowel letters added or left out (not exchanged, nor at the end)."""
    if skeleton(a) != skeleton(b):
        return False
    if a.replace("ו", "י") == b.replace("ו", "י"):
        return a == b                                    # ידו / ידי, הוא / היא
    x, y = (re.sub("(?<=[וי])א$", "", w)[-1:] for w in (a, b))
    return (x if x in "וי" else "") == (y if y in "וי" else "")


# ---------------------------------------------------------------- Masoretic text

class MtWord:
    __slots__ = ("text", "forms", "lemma", "morph", "licensed")

    def __init__(self, text, lemma, morph):
        self.text, self.lemma, self.morph = text, lemma, morph
        self.forms = [cons(text)]
        self.licensed = None


def load_mt(wlc: Path) -> dict[tuple, list[MtWord]]:
    out = {}
    for osis, bid in OSIS.items():
        for verse in etree.parse(str(wlc / f"{osis}.xml")).iter(f"{NS}verse"):
            _, c, v = verse.get("osisID").split(".")
            words: list[MtWord] = []
            pending: list[MtWord] = []       # ketiv words waiting for their qere
            for el in verse:
                tag = etree.QName(el).localname
                if tag == "w":
                    w = MtWord((el.text or "").replace("/", ""), el.get("lemma") or "", el.get("morph") or "")
                    words.append(w)
                    if el.get("type") == "x-ketiv":
                        pending.append(w)
                    else:
                        pending = []
                elif tag == "note" and el.get("type") == "variant":
                    q = [((x.text or "").replace("/", ""), x.get("lemma") or "", x.get("morph") or "")
                         for r in el.iter(f"{NS}rdg") if r.get("type") == "x-qere" for x in r.iter(f"{NS}w")]
                    if len(q) == len(pending):
                        # The qere is what is read; the scroll may agree with either.
                        for w, (t, lem, mor) in zip(pending, q):
                            w.forms = [cons(t), w.forms[0]]
                            w.text, w.lemma, w.morph = t, lem, mor
                    elif q and not pending:
                        words.extend(MtWord(*x) for x in q)
                    elif not q:
                        pass                  # written but not read: the ketiv stays
                    else:
                        joined = cons("".join(t for t, _, _ in q))
                        pending[0].forms.append(joined)
                    pending = []
                elif tag == "seg" and el.get("type") == "x-maqqef" and words:
                    words[-1].text += "־"
            if words:
                out[(bid, int(c), int(v))] = words
    return out


# ---------------------------------------------------------------- the scrolls

class Tok:
    """One written word of a scroll (prefixes joined), or a gap (text "")."""
    __slots__ = ("ref", "frag", "line", "col", "signs", "lex", "feats", "code", "at", "n", "script")

    def __init__(self, ref, frag, line, col):
        self.ref, self.frag, self.line, self.col = ref, frag, line, col
        self.signs: list[tuple[str, bool, bool, bool, bool]] = []     # letter, restored, damaged, erased, above
        self.lex, self.feats, self.script = None, {}, None
        self.code, self.at, self.n = "", 0, 0

    @property
    def letters(self):
        return [s for s in self.signs if not s[3]]

    @property
    def full(self):
        return "".join(s[0] for s in self.letters if s[0] != TRACE).translate(FINALS)

    @property
    def seen(self):
        return any(not s[1] and s[0] != TRACE for s in self.letters)

    @property
    def gap(self):
        return not any(s[0] != TRACE for s in self.signs)

    def render(self) -> str:
        out, state = [], ""
        close = {"r": "]", "x": "}", "a": ">"}
        opened = {"r": "[", "x": "{", "a": "<"}
        for ch, rec, dam, era, above in self.signs:
            s = "r" if rec else "x" if era else "a" if above else ""
            if s != state:
                out.append(close.get(state, "") + opened.get(s, ""))
                state = s
            out.append(ch + (DAMAGED if dam and not rec and ch != TRACE else ""))
        out.append(close.get(state, ""))
        return "".join(out)


FEATS = ["sp", "ps", "nu", "gn", "vt", "ps2", "nu2", "gn2"]


def load_scrolls(tf_root: Path):
    from tf.fabric import Fabric
    version = sorted((p for p in tf_root.iterdir() if p.is_dir()),
                     key=lambda p: [int(x) if x.isdigit() else 0 for x in p.name.split(".")])[-1]
    api = Fabric(locations=str(version), silent="deep").load(
        "scroll fragment line book chapter verse biblical glyph after rec unc cor rem type lex script intl "
        + " ".join(FEATS), silent="deep")
    F, L = api.F, api.L
    feats = {f: api.Fs(f).v for f in FEATS}
    for scroll in F.otype.s("scroll"):
        if not F.biblical.v(scroll):
            continue
        toks: list[Tok] = []
        for frag in L.d(scroll, "fragment"):
            for li, line in enumerate(L.d(frag, "line")):
                cur: Tok | None = None
                for wd in L.d(line, "word"):
                    if not F.biblical.v(wd):
                        cur = None
                        continue
                    b, c, v = DSS_BOOKS.get(F.book.v(wd) or ""), F.chapter.v(wd), F.verse.v(wd)
                    ref = (b, int(c), int(v)) if b and str(c).isdigit() and str(v).isdigit() else None
                    if cur is None or cur.ref != ref:
                        cur = Tok(ref, frag, li, len(toks))
                    script = F.script.v(wd)
                    signs = []
                    for g in L.d(wd, "sign"):
                        t, ch = F.type.v(g), F.glyph.v(g) or ""
                        if t in ("cons", "numr"):
                            signs.append((ch[:1], bool(F.rec.v(g)), bool(F.unc.v(g)), F.rem.v(g) == 2,
                                          F.cor.v(g) == 3 or bool(F.intl.v(wd))))
                        elif t in ("missing", "unc"):
                            signs.append((TRACE, bool(F.rec.v(g)) or t == "missing", False, False, False))
                    if signs:
                        cur.signs += signs
                        if any(s[0] != TRACE for s in signs):
                            cur.lex = F.lex.v(wd)
                            cur.feats = {f: feats[f](wd) for f in FEATS}
                            cur.script = script
                    if F.after.v(wd) or not signs:
                        if cur.signs:
                            toks.append(cur)
                        cur = None
                if cur is not None and cur.signs:
                    toks.append(cur)
        for i, t in enumerate(toks):
            t.col = i
        yield F.scroll.v(scroll), toks
    print(f"dss {version.name}")


# ---------------------------------------------------------------- comparing a word

POINTED = re.compile("([א-ת])([^א-ת]*)")


def licensed(w: MtWord) -> re.Pattern:
    """The ways the Masoretic word could be spelled with more or fewer vowel letters, going by its own vowels."""
    if w.licensed is None:
        out = ""
        parts = POINTED.findall(w.text)
        for i, (c, marks) in enumerate(parts):
            c = c.translate(FINALS)
            last = i == len(parts) - 1
            vowel = re.search("[\u05b0-\u05bb\u05c7]", marks)
            silent = c in "וי" and (not vowel or c == "ו" and set(marks) & set("\u05b9\u05ba"))
            out += c + "?" if i and not last and silent else c
            if set(marks) & set("\u05b9\u05ba\u05bb") and c != "ו":      # o, u
                out += "" if i + 1 < len(parts) and parts[i + 1][0] == "ו" else "ו?"
            elif set(marks) & set("\u05b4\u05b5\u05b6") and not last:    # i, e
                out += "" if parts[i + 1][0] == "י" else "י?"
            elif last and c in "כת" and "\u05b8" in marks:                # -ka, -ta
                out += "ה?"
        if len(parts) == 3 and re.match("ה[^א-ת]*\u05b4", w.text) and cons(w.text) == "הוא":
            out = "היא"                                                   # the Pentateuch's הִוא, read as she
        w.licensed = re.compile(out)
    return w.licensed

SAME_LEX: set[tuple[str, str]] = set()             # (Abegg's lexeme, Strong's number) seen on a word written alike
KNOWN_LEX: tuple[set[str], set[str]] = (set(), set())


def strong(lemma: str) -> str:
    return re.sub(r"[^0-9]", "", lemma.split("/")[-1])


def oshb(morph: str) -> dict:
    """Person, gender, number and tense of an OSHB code's main word, and of its suffix."""
    out: dict[str, str] = {}
    for part in morph[1:].split("/"):
        if part[:1] == "V" and len(part) > 2:
            t = {"p": "perf", "q": "perf", "i": "impf", "w": "impf", "h": "impf", "j": "impf", "v": "impv",
                 "r": "ptc", "s": "ptc", "a": "inf", "c": "inf"}[part[2]]
            out = {"sp": "verb", "vt": t}
            rest = part[3:]
            if t in ("perf", "impf", "impv"):
                out.update(zip(("ps", "gn", "nu"), rest))
            elif t == "ptc":
                out.update(zip(("gn", "nu"), rest))
        elif part[:1] in "NA" and part:
            out = {"sp": "subs"}
            if part[1:2] != "p":
                out.update(zip(("gn", "nu"), part[2:4]))
        elif part[:2] == "Sp":
            out.update(zip(("ps2", "gn2", "nu2"), part[2:5]))
    return out


VT = {"perf": "perf", "impf": "impf", "wayy": "impf", "impv": "impv", "infc": "inf", "infa": "inf",
      "ptca": "ptc", "ptcp": "ptc"}


def conflict(tok: Tok, w: MtWord) -> str:
    """The first grammatical feature in which the scroll's word and the Masoretic one are parsed differently, or ""."""
    a, b = tok.feats, oshb(w.morph)
    if b.get("sp") == "verb" and a.get("sp") == "verb":
        x, y = VT.get(a.get("vt") or ""), b.get("vt")
        if x and y and x != y:
            return "vt"
        keys = ("ps", "nu") if y in ("perf", "impf") else ("nu",)
    elif b.get("sp") == "subs" and a.get("sp") == "subs":
        keys = ("nu",)
    else:
        keys = ()
    for k in keys:
        if a.get(k) and b.get(k) and a[k] in "123spd" and b[k] in "123spd" and a[k] != b[k]:
            return k
    for k in ("ps2", "nu2", "gn2"):
        if a.get(k) and b.get(k) and a[k] != b[k] and "c" not in (a[k], b[k]) and "b" not in (a[k], b[k]):
            return k
    return ""


def pattern(tok: Tok, loose: bool) -> re.Pattern:
    """The preserved letters as a pattern; [loose]: damaged letters may be anything too."""
    out = ""
    for ch, rec, dam, _, _ in tok.letters:
        out += ".*" if rec or ch == TRACE else "." if loose and dam else re.escape(ch.translate(FINALS))
    return re.compile(out)


def judge(tok: Tok, words: list[MtWord]) -> str:
    """The code of a scroll word (or several joined, see align) set against Masoretic word(s)."""
    if not tok.seen:
        return "r"
    if len(words) == 1:
        forms = words[0].forms
    else:
        forms = ["".join(w.forms[0] for w in words)]
    full = tok.full
    strict = pattern(tok, False)
    if full == forms[0] or strict.fullmatch(forms[0]):
        return "="
    if any(full == f or strict.fullmatch(f) for f in forms[1:]):
        return "k"
    if len(words) == 1 and licensed(words[0]).fullmatch(full):
        return "o"
    if any(same_but_vowels(full, f) for f in forms):
        if len(words) > 1 or not conflict(tok, words[0]):
            pair = (tok.lex, strong(words[0].lemma)) if len(words) == 1 else None
            if not pair or pair in SAME_LEX or pair[0] not in KNOWN_LEX[0] or pair[1] not in KNOWN_LEX[1]:
                return "o"
    if any(pattern(tok, True).fullmatch(f) for f in forms):
        return "u"
    return "d"


@functools.lru_cache(maxsize=None)
def distance(a: str, b: str) -> float:
    """0 (equal) to 1 (nothing in common): edit distance over the longer length."""
    if a == b:
        return 0.0
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1] / max(len(a), len(b))


def cost(tok: Tok, w: MtWord, full: str) -> float:
    best = min(distance(full, f) for f in w.forms)
    if best and skeleton(full) == skeleton(w.forms[0]):
        best = min(best, 0.15)
    if best and tok.seen and any(s[1] or s[0] == TRACE for s in tok.letters) and \
            sum(1 for s in tok.letters if not s[1] and s[0] != TRACE) >= 2 and any(pattern(tok, False).fullmatch(f) for f in w.forms):
        best = min(best, 0.2)
    return best


SKIP = 0.62       # leaving a word unmatched on one side


def align(toks: list[Tok], words: list[MtWord]) -> list[tuple[list[Tok], int, int]]:
    """Pair scroll words with Masoretic words: a list of (scroll words, first MT word, MT words), in order."""
    n, m = len(toks), len(words)
    inf = float("inf")
    best = [[inf] * (m + 1) for _ in range(n + 1)]
    back: list[list] = [[None] * (m + 1) for _ in range(n + 1)]
    best[0][0] = 0.0
    full = [t.full for t in toks]
    for i in range(n + 1):
        for j in range(m + 1):
            b = best[i][j]
            if b == inf:
                continue

            def go(di, dj, c):
                if b + c < best[i + di][j + dj] - 1e-9:
                    best[i + di][j + dj] = b + c
                    back[i + di][j + dj] = (di, dj)
            if i < n:
                go(1, 0, 0.0 if toks[i].gap else SKIP)
            if j < m:
                go(0, 1, SKIP)
            if i < n and j < m and not toks[i].gap:
                c = cost(toks[i], words[j], full[i])
                go(1, 1, c * 1.2 if c < 0.75 else 1.15 + c * 0.05)
                # one word written as two, or two as one (word division is loose in the scrolls)
                if i + 1 < n and full[i] and full[i + 1] and full[i] + full[i + 1] in words[j].forms:
                    go(2, 1, 0.1)
                if j + 1 < m and full[i] == words[j].forms[0] + words[j + 1].forms[0]:
                    go(1, 2, 0.1)
    out = []
    i, j = n, m
    while i or j:
        di, dj = back[i][j]
        out.append((toks[i - di:i], j - dj, dj))
        i, j = i - di, j - dj
    return out[::-1]


def runs_on(a: Tok | None, b: Tok | None) -> bool:
    """Whether the scroll's text demonstrably runs on from [a] to [b]: both preserved, nothing lost between."""
    if a is None or b is None or b.col != a.col + 1 or a.frag != b.frag or not 0 <= b.line - a.line <= 1:
        return False
    x, y = a.letters, b.letters
    return bool(x and y) and not x[-1][1] and x[-1][0] != TRACE and not y[0][1] and y[0][0] != TRACE


def encode(rows) -> str:
    return "\t".join(f"{c}{a},{n}:{t}" for c, a, n, t in rows)


def compare(toks: list[Tok], path, words: list[MtWord], prev: Tok | None, nxt: Tok | None, ref, skip: int) -> tuple[str, int]:
    """The verse's tokens (see the module's docstring) and how many of its letters are preserved.
    [skip]: how many verses the scroll may leave out between this one and the one its text runs on to."""
    def near(t: Tok | None, way: int) -> Tok | None:
        ok = t is not None and t.ref and t.ref[:2] == ref[:2] and 1 <= (t.ref[2] - ref[2]) * way <= 1 + skip
        return t if ok else None

    rows: list[tuple[str, int, int, str]] = []
    flat = [t for ts, _, _ in path for t in ts]
    index = {id(t): k for k, t in enumerate(flat)}
    last: Tok | None = None
    for k, (ts, at, n) in enumerate(path):
        if not ts:
            before = last
            after = next((x for tt, _, _ in path[k + 1:] for x in tt), None)
            if before is None:
                # Words missing at the verse's start: only a minus if the verse before runs straight on.
                before = near(prev, -1)
            if after is None:
                after = near(nxt, 1)
            code = "-" if runs_on(before, after) else "."
            if rows and rows[-1][0] == code and rows[-1][1] + rows[-1][2] == at:
                rows[-1] = (code, rows[-1][1], rows[-1][2] + n, "")
            else:
                rows.append((code, at, n, ""))
            continue
        last = ts[-1]
        if n == 0:
            t = ts[0]
            rows.append(("~" if t.gap else "+" if t.seen else "r", at, 0, t.render()))
        elif len(ts) == 2:
            seen = any(t.seen for t in ts)
            rows.append(("=" if seen else "r", at, n, " ".join(t.render() for t in ts)))
        else:
            rows.append((judge(ts[0], words[at:at + n]), at, n, ts[0].render()))
    seen = sum(1 for t in toks for s in t.letters if not s[1] and s[0] != TRACE)
    return encode(rows), seen


def occurrences(toks: list[Tok]) -> list[tuple[tuple, list[Tok]]]:
    """The scroll's verses in order. A verse interrupted by another and then continued is one; a repeat is two."""
    runs: list[tuple[tuple, list[Tok]]] = []
    for t in toks:
        if t.ref is None:
            continue
        if runs and runs[-1][0] == t.ref:
            runs[-1][1].append(t)
        else:
            runs.append((t.ref, [t]))
    return runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dss", type=Path, required=True)
    ap.add_argument("--morphhb", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    mt = load_mt(a.morphhb)
    print(f"mt: {len(mt)} verses")
    merged = {}                               # 4Q483 is two entries in the source, one per fragment
    for sid, toks in load_scrolls(a.dss):
        if sid in merged:
            have = merged[sid][1]
            for t in toks:
                t.col += len(have)
            toks = have + toks
        merged[sid] = (sid, toks)
    scrolls = list(merged.values())

    # Which dictionary entries of the two sources are the same word: learned from the words written alike.
    paired = []
    for sid, toks in scrolls:
        runs = []
        for ref, ts in occurrences(toks):
            words = mt.get(ref)
            if not words:
                continue
            path = align(ts, words)
            # Continue an earlier run of the same verse when this one starts after it ended.
            first = next((at for x, at, n in path if n and any(t.seen or t.full for t in x)), 0)
            old = next((r for r in reversed(runs) if r[0] == ref), None)
            if old and first >= old[2]:
                old[1].extend(ts)
                old[3] = None                 # to be lined up again as one
                old[2] = max((at + n for x, at, n in path if x and n), default=old[2])
            else:
                runs.append([ref, list(ts), max((at + n for x, at, n in path if x and n), default=0), path])
            for x, at, n in path:
                if len(x) == 1 and n == 1 and x[0].full == words[at].forms[0] and x[0].lex:
                    pair = (x[0].lex, strong(words[at].lemma))
                    SAME_LEX.add(pair)
                    KNOWN_LEX[0].add(pair[0])
                    KNOWN_LEX[1].add(pair[1])
        paired.append(runs)

    a.out.unlink(missing_ok=True)
    con = sqlite3.connect(a.out)
    con.executescript("""
        CREATE TABLE verses (scroll INTEGER NOT NULL, book TEXT NOT NULL, ch INTEGER NOT NULL, v INTEGER NOT NULL,
            n INTEGER NOT NULL, seen INTEGER NOT NULL, words TEXT NOT NULL,
            PRIMARY KEY (book, ch, v, scroll, n)) WITHOUT ROWID;
        CREATE TABLE mt (book TEXT NOT NULL, ch INTEGER NOT NULL, v INTEGER NOT NULL, words TEXT NOT NULL,
            PRIMARY KEY (book, ch, v)) WITHOUT ROWID;
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
    """)
    used = set()
    infos = []
    for k, ((sid, toks), runs) in enumerate(zip(scrolls, paired), 1):
        times = collections.Counter()
        skip = 0 if sid in EXCERPTS or is_tefillin(sid) else 5
        kept = []
        for ref, ts, _, path in runs:
            prev = toks[ts[0].col - 1] if ts[0].col else None
            nxt = toks[ts[-1].col + 1] if ts[-1].col + 1 < len(toks) else None
            text, seen = compare(ts, path or align(ts, mt[ref]), mt[ref], prev, nxt, ref, skip)
            if not seen:
                continue                      # wholly restored: no evidence for this verse
            times[ref] += 1
            kept.append((ref, times[ref], seen, text, ts))
        rows = [(k, *ref, n, seen, text) for ref, n, seen, text, _ in kept]
        # Whole verses the scroll skips although its text runs on.
        if skip:
            have = {r[0] for r in kept}
            for (r1, _, _, _, t1), (r2, _, _, _, t2) in zip(kept, kept[1:]):
                if r1[:2] == r2[:2] and 1 < r2[2] - r1[2] <= 1 + skip and runs_on(t1[-1], t2[0]):
                    for v in range(r1[2] + 1, r2[2]):
                        ref = (r1[0], r1[1], v)
                        if ref in mt and ref not in have:
                            rows.append((k, *ref, 1, 0, f"-0,{len(mt[ref])}:"))
                            print(f"  minus: {sid} {ref}")
        con.executemany("INSERT INTO verses VALUES (?,?,?,?,?,?,?)", rows)
        used.update(r[1:4] for r in rows)
        infos.append((k, sid, [r[1:4] for r in rows]))
    con.executemany("INSERT INTO mt VALUES (?,?,?,?)", [(*r, " ".join(w.text for w in mt[r])) for r in sorted(used)])
    write_info(con, infos)
    con.execute("INSERT INTO meta VALUES ('schema_version', '1')")
    con.commit()
    con.execute("VACUUM")
    con.close()
    # The app copies the database out again when this changes.
    a.out.with_suffix(".version").write_text(hashlib.sha256(a.out.read_bytes()).hexdigest()[:16] + "\n")
    print(f"wrote {a.out} ({a.out.stat().st_size / 1e6:.1f} MB), {len(used)} verses")


def is_tefillin(sid: str) -> bool:
    m = re.fullmatch(r"4Q(\d+)", sid)
    return bool(m and 128 <= int(m[1]) <= 155) or sid in {"1Q13", "8Q3", "8Q4", "Mur4", "Xq1", "Xq2", "Xq3", "Xhev/se5", "34Se1"}


BOOKS = ("GEN EXO LEV NUM DEU JOS JDG 1SA 2SA 1KI 2KI ISA JER EZK HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL "
         "PSA JOB PRO RUT SNG ECC LAM EST DAN EZR NEH 1CH 2CH").split()
BOOK_NAMES = dict(zip(BOOKS, (
    "Genesis,Exodus,Leviticus,Numbers,Deuteronomy,Joshua,Judges,1 Samuel,2 Samuel,1 Kings,2 Kings,Isaiah,Jeremiah,"
    "Ezekiel,Hosea,Joel,Amos,Obadiah,Jonah,Micah,Nahum,Habakkuk,Zephaniah,Haggai,Zechariah,Malachi,Psalms,Job,"
    "Proverbs,Ruth,Song of Songs,Ecclesiastes,Lamentations,Esther,Daniel,Ezra,Nehemiah,1 Chronicles,2 Chronicles"
).split(",")))
SOURCE = "Dates mostly after Wikipedia, “List of the Dead Sea Scrolls” (CC BY-SA)."

QUMRAN = "Qumran, on the north-west shore of the Dead Sea. "
# How the scroll ids begin, where those scrolls were found, and what is told about the place.
SITES = [
    (r"1Q", "Qumran Cave 1", QUMRAN + "Ta‘amireh Bedouin shepherds came upon this cave in the winter of 1946–47 and took out "
        "the first scrolls, some of them still in their jars. Archaeologists dug it in February and March 1949."),
    (r"2Q", "Qumran Cave 2", QUMRAN + "Found by Bedouin in February 1952. It held some 300 fragments of 33 scrolls."),
    (r"3Q", "Qumran Cave 3", QUMRAN + "Found by archaeologists in March 1952, during a search of the cliffs. The Copper Scroll "
        "comes from the same cave."),
    (r"4Q|Pam", "Qumran Cave 4", QUMRAN + "Two chambers cut into the marl terrace beside the settlement, found in 1952. "
        "About 15,000 fragments of some 500 scrolls lay in the dust of the floor, more than in all the other caves together. "
        "Sorting them took decades."),
    (r"5Q", "Qumran Cave 5", QUMRAN + "Found in 1952, close to Cave 4, just after it."),
    (r"6Q", "Qumran Cave 6", QUMRAN + "Found by Bedouin in 1952. It held about 31 scrolls, many of them on papyrus."),
    (r"8Q", "Qumran Cave 8", QUMRAN + "Found in 1955 at the edge of the terrace on which the settlement stands. "
        "Cases for tefillin and many leather straps lay there as well."),
    (r"11Q", "Qumran Cave 11", QUMRAN + "Found by Bedouin early in 1956. Like Cave 1 it held some long, well kept scrolls, "
        "among them the Great Psalms Scroll and the Temple Scroll."),
    (r"Xq", "Qumran, cave not known", "Bought from a dealer, so the cave is not known for certain."),
    (r"Mur", "Wadi Murabba‘at", "Caves in a ravine about 18 km south of Qumran, found in 1951 and dug early in 1952. Jews took "
        "refuge there during the Bar Kokhba revolt against Rome (132–135 CE)."),
    (r"5/6hev", "Naḥal Ḥever, Cave of Letters", "A cave high in a cliff south of En-Gedi, where Jewish families hid at the end "
        "of the Bar Kokhba revolt (132–135 CE). Yigael Yadin explored it in 1960 and 1961."),
    (r"Xhev/se", "Naḥal Ḥever or Naḥal Ṣe’elim", "Brought in by Bedouin, so the exact cave is not known. The caves of these "
        "ravines south of En-Gedi were hiding places in the Bar Kokhba revolt (132–135 CE)."),
    (r"34Se", "Naḥal Ṣe’elim, Cave 34", "A cave in a ravine between En-Gedi and Masada, explored in 1960. It was a hiding "
        "place in the Bar Kokhba revolt (132–135 CE)."),
    (r"Sdeir", "Wadi Sdeir", "A ravine beside En-Gedi, also called Naḥal David."),
    (r"Arug", "Naḥal ‘Arugot", "A ravine beside En-Gedi, with caves where Jews hid from the Romans in the second century CE."),
    (r"Mas", "Masada", "The fortress above the Dead Sea that the Romans took in 73 or 74 CE. Yigael Yadin’s excavation of "
        "1963–65 found the scrolls, so each of them is older than the fall of the fortress."),
    (r"X", "Place not known", "Bought from dealers. Where it was found was not recorded."),
]


def contents(refs) -> str:
    """The chapters a scroll has something of, e.g. "Exodus 12–13, Deuteronomy 5, 8"."""
    out = []
    for book in BOOKS:
        chs = sorted({ch for b, ch, _ in refs if b == book})
        if not chs:
            continue
        if book == "OBA":
            out.append(BOOK_NAMES[book])
            continue
        runs = []
        for ch in chs:
            if runs and ch == runs[-1][1] + 1:
                runs[-1][1] = ch
            else:
                runs.append([ch, ch])
        name = "Psalm" if book == "PSA" and len(chs) == 1 else BOOK_NAMES[book]
        out.append(name + " " + ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in runs))
    return "; ".join(out)


def write_info(con, infos):
    """What is known about each scroll: scroll_info.tsv for what was collected by hand, the rest from the text itself."""
    with open(HERE / "scroll_info.tsv", encoding="utf-8") as f:
        known = {row["key"]: row for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
    con.executescript("""
        CREATE TABLE scrolls (id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, siglum TEXT NOT NULL, number TEXT,
            kind TEXT NOT NULL, site TEXT, site_info TEXT, date TEXT, script TEXT, material TEXT, about TEXT,
            photo TEXT, source TEXT, contents TEXT NOT NULL, verses INTEGER NOT NULL);
        CREATE TABLE books (book TEXT PRIMARY KEY, ord INTEGER NOT NULL) WITHOUT ROWID;
    """)
    con.executemany("INSERT INTO books VALUES (?,?)", [(b, i) for i, b in enumerate(BOOKS)])
    for k, sid, refs in infos:
        if not refs:
            continue                          # only unidentified scraps
        info = known.get(sid)
        if not info:
            print(f"  no background for {sid}")
            info = collections.defaultdict(str)
        number, _, siglum = dss_names.designation(sid).partition(" · ")
        siglum = info["siglum"] or siglum or number
        if sid.lower().startswith(("x", "sdeir", "arug", "murx", "5/6hev")) or number == siglum:
            number = None
        site = next((s for s in SITES if re.match(s[0], sid)), (None, None, None))
        kind = "scroll"
        if is_tefillin(sid):
            kind = "mezuzah" if re.fullmatch(r"4Q(149|15[0-5])|8Q4", sid) else "tefillin"
        con.execute("INSERT INTO scrolls VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            k, sid, siglum, number, kind, site[1], site[2], info["date"] or None,
            "Old Hebrew (paleo-Hebrew) letters" if "paleo" in siglum else None, info["material"] or None, info["about"] or None,
            info["photo"] or None, SOURCE if info["date"] else None, contents(refs), len(set(refs))))


if __name__ == "__main__":
    main()
