#!/usr/bin/env python3
"""
Readings of the early manuscripts of the New Testament, as footnotes to the Greek text of the Greek pack.

    python nt_readings.py greek-pack.db --cntr transcriptions [--only tlg004]

The pack's text is Westcott and Hort's. Against it, verse by verse and word by word, go the transcriptions of the
Center for New Testament Restoration (github.com/Center-for-New-Testament-Restoration/transcriptions, CC BY-SA 4.0):
every manuscript up to about the year 400, and two printed texts for what later manuscripts have: the Byzantine majority
text (Robinson and Pierpont) and the Textus Receptus (Stephanus 1550).
Letters the transcription marks as lost count neither for nor against a reading, and sacred names, which the
manuscripts abbreviate, count as the full word. Mere spellings (ει for ι, αι for ε, the movable ν) stand together in
one last line.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import add, fold        # noqa: E402

SOURCE = "Early manuscripts, Center for New Testament Restoration"
NAMES = {"01": "Sinaiticus", "02": "Alexandrinus", "03": "Vaticanus", "04": "Ephraemi", "05": "Bezae", "032": "Washingtonianus"}
PRINTED = {"RP": "Byzantine text", "ST": "Textus Receptus"}
BOOKS = {f"tlg{n:03d}": 39 + n for n in range(1, 28)}            # Matthew = 40 ... Revelation = 66

FULL = {
    "θσ": "θεοσ", "θυ": "θεου", "θω": "θεω", "θν": "θεον", "κσ": "κυριοσ", "κυ": "κυριου", "κω": "κυριω", "κν": "κυριον", "κε": "κυριε",
    "ισ": "ιησουσ", "ιησ": "ιησουσ", "ιυ": "ιησου", "ιηυ": "ιησου", "ιη": "ιησου", "ιν": "ιησουν", "ιην": "ιησουν",
    "χσ": "χριστοσ", "χρσ": "χριστοσ", "χυ": "χριστου", "χρυ": "χριστου", "χω": "χριστω", "χρω": "χριστω", "χν": "χριστον", "χρν": "χριστον",
    "υσ": "υιοσ", "υυ": "υιου", "υω": "υιω", "υν": "υιον", "υε": "υιε",
    "πνα": "πνευμα", "πνσ": "πνευματοσ", "πνοσ": "πνευματοσ", "πνατοσ": "πνευματοσ", "πνι": "πνευματι", "πνατι": "πνευματι", "πνατα": "πνευματα",
    "πνατων": "πνευματων", "πνικον": "πνευματικον", "πνικοσ": "πνευματικοσ", "πνικα": "πνευματικα", "πνικη": "πνευματικη",
    "πηρ": "πατηρ", "πρσ": "πατροσ", "προσ": "πατροσ", "πρι": "πατρι", "πρα": "πατερα", "περ": "πατερ", "πρεσ": "πατερεσ", "πρων": "πατερων",
    "πρασ": "πατερασ", "μηρ": "μητηρ", "μρσ": "μητροσ", "μρι": "μητρι", "μρα": "μητερα",
    "ανοσ": "ανθρωποσ", "ανου": "ανθρωπου", "ανω": "ανθρωπω", "ανον": "ανθρωπον", "ανε": "ανθρωπε", "ανοι": "ανθρωποι", "ανων": "ανθρωπων",
    "ανοισ": "ανθρωποισ", "ανουσ": "ανθρωπουσ", "ουνοσ": "ουρανοσ", "ουνου": "ουρανου", "ουνω": "ουρανω", "ουνον": "ουρανον", "ουνοι": "ουρανοι",
    "ουνων": "ουρανων", "ουνοισ": "ουρανοισ", "ουνουσ": "ουρανουσ", "ιηλ": "ισραηλ", "ισλ": "ισραηλ", "ιλημ": "ιερουσαλημ", "ιηλμ": "ιερουσαλημ",
    "ιημ": "ιερουσαλημ", "δαδ": "δαυειδ", "σηρ": "σωτηρ", "σρσ": "σωτηροσ", "σρα": "σωτηρα", "σρι": "σωτηρι", "στρον": "σταυρον", "στρου": "σταυρου",
    "στρω": "σταυρω", "στροσ": "σταυροσ"}
NUMERALS = {"α": "εισ μια εν ενα ενοσ μιαν", "β": "δυο δυσιν δυσι δευτερον", "γ": "τρεισ τρια τριων τρισιν τρισι", "δ": "τεσσαρεσ τεσσαρα τεσσερα τεσσαρασ τεσσαρων",
            "ε": "πεντε", "ϛ": "εξ", "ζ": "επτα", "η": "οκτω", "θ": "εννεα", "ι": "δεκα", "ια": "ενδεκα", "ιβ": "δωδεκα", "ιδ": "δεκατεσσαρεσ",
            "κ": "εικοσι", "λ": "τριακοντα", "μ": "τεσσερακοντα τεσσαρακοντα", "ν": "πεντηκοντα", "ξ": "εξηκοντα", "ο": "εβδομηκοντα", "ρ": "εκατον"}


ORDINALS = ("first", "second", "third", "fourth", "fifth", "later")


class Word:
    """A word of a manuscript: its letters, which of them can be read, and whether it stands there at all."""
    __slots__ = ("text", "seen", "supplied", "numeral")

    def __init__(self, raw: str):
        self.supplied = raw[:1] in "~+"
        raw = raw.lstrip("~+")
        sacred, self.numeral = "=" in raw, "$" in raw
        letters, seen = [], []
        for c in raw:
            if c == "^" and seen:
                seen[-1] = False
            elif c == "¯":
                letters.append("ν"), seen.append(True)
            elif c.isalpha():
                for f in fold(c):
                    letters.append(f), seen.append(True)
        self.text, self.seen = "".join(letters), seen
        if sacred:
            self.text = FULL.get(self.text, self.text)
            self.seen = [True] * len(self.text)
        if self.supplied or not any(self.seen):
            self.supplied = True

    def fits(self, base: str) -> bool:
        """Whether what can be read agrees with [base]."""
        if self.text == base or self.numeral and base in NUMERALS.get(self.text, "").split():
            return True
        if self.supplied or all(self.seen):
            return False
        pattern = re.sub(r"\.+", lambda m: ".{%d,%d}" % (max(0, len(m[0]) - 1), len(m[0]) + 1),
                         "".join(c if s else "." for c, s in zip(self.text, self.seen)))
        return bool(re.fullmatch(pattern, base))


def spelling(w: str) -> str:
    """What is left of a word when the usual misspellings are taken out."""
    w = w.replace("ει", "ι").replace("αι", "ε")
    w = re.sub(r"(.)\1", r"\1", w)
    w = re.sub(r"(?<=[ειο])ν$", "", w) if len(w) > 3 else w
    w = re.sub(r"^(συ|ε|σ)[νγμλκ](?=[κγχπβφμλσ])", r"\1ν", w)
    return w.replace("λημψ", "ληψ").replace("λημφ", "ληφ")


def hands(text: str) -> dict[str, str]:
    """{'' : the text} or, where it was corrected, {'*': first hand, 'c': as corrected}."""
    if "{" not in text:
        return {"": text}
    def first(m):
        return m[2] if m[1] == "0" else ""
    pattern = re.compile(r"([0-9a-z])\{([^{}]*)\}")
    original = pattern.sub(first, text)
    out, last = [], 0
    groups = list(pattern.finditer(text))
    for k, m in enumerate(groups):                     # of a run 0{} 1{} a{} the last hand is the corrected text
        out.append(text[last:m.start()])
        following = k + 1 < len(groups) and not text[m.end():groups[k + 1].start()].strip() and groups[k + 1][1] != "0"
        if not following:
            out.append(m[2])
        last = m.end()
    return {"*": original, "c": "".join(out) + text[last:]}


def tokens(text: str) -> list[Word]:
    text = re.sub(r"[/|\\&*\[\]_⋄¶]", "", text)
    return [w for w in (Word(t) for t in text.split()) if w.text]


def cost(base: str, w: Word) -> float:
    if w.fits(base):
        return 0
    if w.supplied:
        return 0.4
    if spelling(w.text) == spelling(base):
        return 0.2
    k = 0
    while k < min(len(base), len(w.text)) and base[k] == w.text[k]:
        k += 1
    return 0.7 if k >= 3 and k >= 0.5 * max(len(base), len(w.text)) else 1.3


def differences(base: list[str], ws: list[Word]):
    """[(from, to, words)]: the stretches of the base text that a witness has otherwise."""
    n, m = len(base), len(ws)
    gap = 0.8
    d = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        d[i][0] = i * gap
    for j in range(1, m + 1):
        d[0][j] = j * gap
    c = [[cost(b, w) for w in ws] for b in base]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j - 1] + c[i - 1][j - 1], d[i - 1][j] + gap, d[i][j - 1] + gap)
    ops, i, j = [], n, m
    while i or j:
        if i and j and abs(d[i][j] - d[i - 1][j - 1] - c[i - 1][j - 1]) < 1e-9:
            i, j = i - 1, j - 1
            ops.append((i, j, c[i][j]))
        elif i and abs(d[i][j] - d[i - 1][j] - gap) < 1e-9:
            i -= 1
            ops.append((i, None, 1))
        else:
            j -= 1
            ops.append((None, j, 1))
    ops.reverse()
    out, run, at = [], None, 0
    for bi, wj, cst in ops + [(n, None, 0)]:
        same = cst == 0 or (bi is not None and wj is not None and ws[wj].supplied)
        small = cst == 0.2
        if same or small:
            if run:
                out.append(run)
                run = None
            if small and not same:
                out.append([bi, bi + 1, [ws[wj]], True])
        else:
            run = run or [at if bi is None else bi, at, [], False]
            if bi is not None:
                run[1] = bi + 1
            run[1] = max(run[1], run[0])
            if wj is not None:
                run[2].append(ws[wj])
        if bi is not None:
            at = bi + 1
    return out


def solid(run, base, ws) -> bool:
    """False for a difference that only the transcriber's filling of a hole makes."""
    lo, hi, found, _ = run
    if found:
        return not all(w.supplied for w in found)
    return sum(w.supplied for w in ws) < 0.3 * len(ws)


def label(ga: str, hand: str) -> str:
    name = PRINTED.get(ga) or NAMES.get(ga) or (f"papyrus TM {ga}" if len(ga) > 4 else f"uncial {ga}" if ga.isdigit() else ga)
    return name + {"": "", "*": " (first hand)", "c": " (corrected)"}[hand]


def rank(ga: str):
    kind = 3 if ga in PRINTED else 1 if ga in NAMES else 0 if ga.startswith("P") else 2
    return kind, int(re.sub(r"\D", "", ga) or 0), ga


def load(folder: Path):
    verses = defaultdict(dict)
    accents = defaultdict(Counter)
    for p in sorted((folder / "critical texts").glob("*.txt")):
        for line in open(p, encoding="utf-8-sig"):
            v, _, t = line.rstrip("\n").partition("\t")
            for w in re.findall(r"[^\W\d_’]+’?", t):
                w = w.replace("\u1f71", "ά")
                low = w if p.stem != "ST" else w
                accents[fold(w).strip("’")][low[0].lower() + low[1:]] += 1
            if p.stem in PRINTED and t.strip():
                verses[v][p.stem] = re.sub(r"[^\w\s]", "", fold(t.replace("’", "")))
    for p in sorted((folder / "manuscripts").glob("*.txt")):
        for line in open(p, encoding="utf-8-sig"):
            v, _, t = line.rstrip("\n").partition("\t")
            if re.fullmatch(r"\d{8}", v) and t.strip():
                verses[v][p.stem] = t
    return verses, {k: c.most_common(1)[0][0] for k, c in accents.items()}


def sort_out(base_words: list[str], witnesses: dict[str, str], accents: dict) -> str:
    """The readings of one verse, a line each."""
    base = [fold(w).strip("’") for w in base_words]
    show = lambda ws: " ".join(accents.get(w, w) for w in ws)
    found, spellings, lacking = defaultdict(list), defaultdict(list), []
    for ga in sorted(witnesses, key=rank):
        text = witnesses[ga].strip()
        if text == "-":
            lacking.append(label(ga, ""))
            continue
        seen = {}
        for hand, t in hands(text).items():
            ws = tokens(t)
            if not ws:
                if hand and not t.strip():
                    seen[hand] = {("lack",): False}
                continue
            seen[hand] = {(r[0], r[1], tuple(w.text for w in r[2]), r[3]): any(not all(w.seen) or w.supplied for w in r[2])
                          for r in differences(base, ws) if solid(r, base, ws)}
        both = set(seen.get("*", {})) & set(seen.get("c", {}))
        for hand, runs in seen.items():
            for run, torn in runs.items():
                if run in both and hand == "c":
                    continue
                who = label(ga, "" if run in both else hand) + (" (damaged)" if torn else "")
                if run == ("lack",):
                    lacking.append(who)
                else:
                    (spellings if run[3] else found)[run[:3]].append(who)
    lines = []
    if lacking:
        lines.append(f"whole verse] omitted {', '.join(lacking)}")
    for (i, j, ws), who in sorted(found.items(), key=lambda x: (x[0][0], x[0][1], -len(x[1]))):
        lemma = " ".join(w.strip(".,·;[]()⟦⟧—“”") for w in base_words[i:j])
        if len(base_words[i:j]) > 7:
            lemma = f"{' '.join(lemma.split()[:2])} … {' '.join(lemma.split()[-2:])}"
        if i == j:
            head = f"after {base_words[i - 1].strip('.,·;[]()⟦⟧—')}" if i else "at the beginning"
            lines.append(f"{head}] added {show(ws)} {', '.join(who)}")
        else:
            if j == i + 1 and base.count(base[i]) > 1:
                lemma += f" ({ORDINALS[min(base[:i].count(base[i]), 5)]})"
            lines.append(f"{lemma}] {show(ws) if ws else 'omitted'} {', '.join(who)}")
    if spellings:
        lines.append("Spelling only: " + "; ".join(
            f"{base_words[i].strip('.,·;[]()⟦⟧—')}] {' '.join(ws)} {', '.join(who)}" for (i, j, ws), who in sorted(spellings.items(), key=lambda x: x[0][0])))
    return "\n".join(lines)


def needed(here: dict) -> set:
    """The words whose accents a verse may want."""
    return {w.text for t in here.values() for part in hands(t).values() for w in tokens(part)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack", type=Path)
    ap.add_argument("--cntr", type=Path, required=True)
    ap.add_argument("--only")
    a = ap.parse_args(argv)
    verses, accents = load(a.cntr)
    con = sqlite3.connect(a.pack)
    con.execute("PRAGMA synchronous=OFF")
    todo = []
    for wid, key in con.execute("SELECT id, key FROM works WHERE key LIKE '%tlg0031.%'").fetchall():
        number = BOOKS.get(key.split("tlg0031.")[1].split(".")[0])
        if not number or a.only and a.only not in key:
            continue
        for book, chapter, ref, text in con.execute(
                "SELECT b.id, b.ref, p.ref, p.text FROM passages p JOIN books b ON b.id = p.book_id JOIN versions v ON v.id = p.version_id "
                "WHERE b.work_id = ? AND v.language = 'grc' ORDER BY b.ord, p.ord", (wid,)).fetchall():
            m = re.fullmatch(r"(?:(\d+)\.)?(\d+)", ref)
            if not m or not (m[1] or chapter or "1").isdigit():
                continue
            here = verses.get(f"{number:02d}{int(m[1] or chapter or 1):03d}{int(m[2]):03d}")
            base = [w for w in text.split() if fold(re.sub(r"[^\w]", "", w))]
            if here and base:
                todo.append((book, ref, [re.sub(r"[^\w’]+", "", w) for w in base], here))
    with ProcessPoolExecutor(4) as pool:
        found = pool.map(sort_out, *zip(*[(base, here, {f: accents[f] for f in accents.keys() & needed(here)}) for *_, base, here in todo]), chunksize=100)
        rows = [(book, ref, "var-grc", SOURCE, lines) for (book, ref, *_), lines in zip(todo, found) if lines]
    add(con, rows)
    con.commit()
    print(json.dumps({"verses": len(rows), "readings": sum(r[4].count("\n") + 1 for r in rows)}))


if __name__ == "__main__":
    main()
