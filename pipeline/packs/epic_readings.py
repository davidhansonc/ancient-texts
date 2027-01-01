#!/usr/bin/env python3
"""
Readings of the Sanskrit texts, as footnotes in the finished wrr.db.

    python epic_readings.py wrr.db --gretil GRETIL-mirror

  Mahabharata     the lines that only some manuscripts have and the critical edition (Pune) leaves out of its text
  Bhagavad Gita   the critical edition's wording, and the same extra lines
  Ramayana        the critical edition (Baroda) against the southern text in the pack, half-verse by half-verse
  Atharvaveda     the Paippalada recension against the Shaunaka in the pack, where a verse stands in both
  Yajurveda       the Madhyandina and the Kanva recension of the Vajasaneyi Samhita, each against the other
All from GRETIL (gretil.sub.uni-goettingen.de, in github.com/INDOLOGY/GRETIL-mirror), but the last, which are both in the pack.
"""
from __future__ import annotations

import argparse
import difflib
import html
import re
import sqlite3
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import add        # noqa: E402

ROOT = "gretil.sub.uni-goettingen.de/gretil/"
EXTRA = "Lines found in some manuscripts only, critical edition (Pune)"
PUNE, BARODA = "Critical edition (Pune)", "Critical edition (Baroda)"
PAIPPALADA = "Paippalada recension"
OTHER = {"yajurveda.vsm": "Kanva recension", "yajurveda.vsk": "Madhyandina recension"}

VOWELS = {"अ": "a", "आ": "ā", "इ": "i", "ई": "ī", "उ": "u", "ऊ": "ū", "ऋ": "ṛ", "ॠ": "ṝ", "ऌ": "ḷ", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au"}
SIGNS = {"ा": "ā", "ि": "i", "ी": "ī", "ु": "u", "ू": "ū", "ृ": "ṛ", "ॄ": "ṝ", "ॢ": "ḷ", "े": "e", "ै": "ai", "ो": "o", "ौ": "au"}
CONSONANTS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ",
                      "k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r l v ś ṣ s h ḻ".split()))
ROMAN_V = {v: k for k, v in VOWELS.items()}
ROMAN_S = {v: k for k, v in SIGNS.items()}
ROMAN_C = {v: k for k, v in CONSONANTS.items()}


def iast(text: str) -> str:
    """Devanagari in Roman letters, without the accents."""
    out = ""
    for c in unicodedata.normalize("NFC", text):
        if c in CONSONANTS:
            out += CONSONANTS[c] + "a"
        elif c in SIGNS:
            out = out[:-1] + SIGNS[c]
        elif c == "्":
            out = out[:-1]
        elif c in VOWELS:
            out += VOWELS[c]
        else:
            out += {"ं": "ṃ", "ँ": "ṃ", "ः": "ḥ", ":": "ḥ", "ऽ": "'", "ॐ": "oṃ", "ᳪ": "ṃ", "ꣳ": "ṃ", "ꣳ": "ṃ"}.get(c, " " if c.isspace() or c in "।॥,;" else "")
    return re.sub(r" +", " ", out).strip()


TOKEN = re.compile(r"ai|au|[kgcjṭḍtdpb]h|.", re.S)


def deva(text: str) -> str:
    """Roman letters (IAST) in Devanagari."""
    out, open_ = "", False                     # open_: a consonant that still waits for its vowel
    for t in TOKEN.findall(unicodedata.normalize("NFC", text)):
        if t in ROMAN_C:
            out += ("्" if open_ else "") + ROMAN_C[t]
            open_ = True
            continue
        if t in ROMAN_V:
            out += ("" if t == "a" else ROMAN_S[t]) if open_ else ROMAN_V[t]
        else:
            out += ("्" if open_ else "") + {"ṃ": "ं", "ḥ": "ः", "'": "ऽ", "’": "ऽ"}.get(t, t)
        open_ = False
    return out + ("्" if open_ else "")


def roman(text: str) -> str:
    """One way of writing for the sources' several."""
    text = unicodedata.normalize("NFD", text.lower()).replace("s\u0301", "\uffff")
    text = text.replace("r\u0325", "r\u0323").replace("l\u0325", "l\u0323").replace("m\u0307", "m\u0323").replace("m\u0310", "m\u0323").replace("\u0310", "")
    text = re.sub("[\u0300\u0301\u030d\u0331\u0952\u0951]", "", text)
    return unicodedata.normalize("NFC", text.replace("\uffff", "s\u0301"))


class Line:
    """A verse, or half of one, as letters alone with the word each letter belongs to."""

    def __init__(self, text: str, shown: str | None = None):
        self.words = roman(text).split()
        self.shown = (shown if shown is not None else text).split()
        if len(self.shown) != len(self.words):
            self.shown = self.words
        self.letters, self.starts = "", {0}
        for w in self.words:
            w = re.sub(r"[^a-zāīūṛṝḷṅñṭḍṇśṣṃḥḻ]", "", w)
            self.letters += w
            self.starts.add(len(self.letters))
        self.at = []                                  # letters before each word
        n = 0
        for w in self.words:
            self.at.append(n)
            n += len(re.sub(r"[^a-zāīūṛṝḷṅñṭḍṇśṣṃḥḻ]", "", w))
        self.at.append(n)
        self.grams = {self.letters[i:i + 4] for i in range(len(self.letters) - 3)}

    def plain(self, a: int, b: int) -> str:
        return " ".join(w for w, i in zip(self.words, self.at) if a <= i < b)

    def part(self, a: int, b: int) -> str:
        return " ".join(w for w, i in zip(self.shown, self.at) if a <= i < b)


NASAL = re.compile(r"[mṅñṇn](?=[kgcjṭḍtdpbśṣs])|m$|n$")
LOOSE = [(NASAL, "ṃ"), (re.compile(r"[ḥsśṣr]$|ḥ"), "ḥ"), (re.compile(r"cch"), "ch"), (re.compile(r"(.)\1"), r"\1"), (re.compile("'"), "")]


def skeleton(s: str) -> str:
    """Blind to sandhi: the pack's Ramayana has its words apart, each in its own form, the critical edition has them joined."""
    s = " ".join(re.sub(r"[sśrḥtdnl]$|'", "", re.sub(r"o$", "a", w)) for w in roman(s).split())
    s = re.sub(r"[^a-zāīūṛṝḷṅñṭḍṇśṣṃḻ]", "", s)
    s = re.sub(r"[sśr](?=[cṭt])", "", re.sub(r"(?<=[aā])v(?=[aiueoāīū])|(?<=a)y(?=[aāiueo])", "", s))
    s = s.translate(str.maketrans("āīūdḍvyogjṅñṇnmṃśḻ", "aiutṭuiakcMMMMMMsṭ")).replace("ae", "e").replace("aa", "a").replace("ai", "e").replace("ao", "a").replace("au", "a").replace("ch", "c").replace("h", "").replace("e", "i")
    return re.sub(r"(.)\1+", r"\1", s)


def loose(s: str) -> str:
    """Without what is only a manner of writing: nasals, endings before the next word, doubled letters."""
    s = re.sub(r"[^a-zāīūṛṝḷṅñṭḍṇśṣṃḥḻ]", "", roman(s)).replace("ḻ", "ḍ").replace("ḍh", "ḍ").replace("rṛ", "ṛ")
    for p, r in LOOSE:
        s = p.sub(r, s)
    return s


def differences(ours: Line, theirs: Line, same=None) -> list[str]:
    """"words of ours] words of theirs", cut where a word begins in both."""
    same = same or (lambda x, y: loose(x) == loose(y))
    cuts = [(0, 0)]
    for block in difflib.SequenceMatcher(None, ours.letters, theirs.letters, autojunk=False).get_matching_blocks():
        for k in range(block.size + 1):
            i, j = block.a + k, block.b + k
            if i in ours.starts and j in theirs.starts and i > cuts[-1][0] and j > cuts[-1][1] and (0 < k < block.size or block.size > 2):
                cuts.append((i, j))
    end = (len(ours.letters), len(theirs.letters))
    if cuts[-1] != end:
        cuts.append(end)
    out, run = [], None
    for (a, b), (c, d) in zip(cuts, cuts[1:]):
        if same(ours.plain(a, c), theirs.plain(b, d)):
            if run:
                out.append(run)
            run = None
        else:
            run = [run[0], run[1], c, d] if run else [a, b, c, d]
    if run:
        out.append(run)
    return [f"{ours.part(a, c) or 'between the words] added'}{'] ' if ours.part(a, c) else ' '}{theirs.part(b, d) or 'omitted'}" for a, b, c, d in out]


class Index:
    def __init__(self, lines: list[Line]):
        self.lines = lines
        self.where = defaultdict(list)
        for k, line in enumerate(lines):
            for g in line.grams:
                self.where[g].append(k)

    def best(self, line: Line) -> tuple[int, float]:
        seen = Counter()
        for g in line.grams:
            at = self.where.get(g, ())
            if len(at) < 400:
                seen.update(at)
        top, score = -1, 0.0
        for k, n in seen.most_common(5):
            s = 2 * len(line.grams & self.lines[k].grams) / max(1, len(line.grams) + len(self.lines[k].grams))
            if s > score:
                top, score = k, s
        return top, score


def passages(con, work: str, version: str):
    return con.execute("SELECT b.id, b.ref, p.ref, p.text FROM passages p JOIN versions v ON v.id = p.version_id JOIN books b ON b.id = p.book_id "
                       "JOIN works w ON w.id = b.work_id WHERE w.key = ? AND v.key = ? ORDER BY b.ord, p.ord", (work, version)).fetchall()


class Gretil:
    def __init__(self, folder: Path):
        self.folder = folder

    def __call__(self, path: str) -> str:
        p = self.folder / ROOT / path
        s = p.read_text(encoding="utf-8") if p.exists() else subprocess.run(
            ["git", "-C", str(self.folder), "show", f"HEAD:{ROOT}{path}"], capture_output=True, check=True).stdout.decode()
        return s


def text_lines(s: str) -> list[str]:
    return [html.unescape(re.sub(r"<[^>]*>", "", x)).strip() for x in s.split("\n")]


def epic(gretil: Gretil, number: int):
    """(the edition's lines {(chapter, verse): [line]}, the extra ones {(chapter, verse): [(passage, line)]})"""
    main, extra = defaultdict(list), defaultdict(list)
    for line in text_lines(gretil(f"1_sanskr/2_epic/mbh/mbh_{number:02}_u.htm")):
        m = re.match(r"\d\d,(\d{3})\.(\d{3})([A-Za-z]*)(?:\*(\d+)_\d+)?\s+(.+)", line)
        if m:
            place = (str(int(m[1])), str(int(m[2])))
            if m[4]:
                extra[place].append((m[4], m[5].strip(" |")))
            elif m[3]:
                main[place].append(m[5])
    return main, extra


def extra_lines(found) -> str:
    out, last = [], None
    for number, line in found:
        if number != last:
            out.append(f"after this verse] added {line}")
        else:
            out[-1] += f" / {line}"
        last = number
    return "\n".join(out)


def mahabharata(con, gretil, count):
    rows = []
    for (work,) in con.execute("SELECT key FROM works WHERE key LIKE 'mbh.%'").fetchall():
        number = int(work.split(".")[1])
        main, extra = epic(gretil, number)
        here = {(b, r): book for book, b, r, _ in passages(con, work, "iast")}
        for place, found in extra.items():
            chapter, verse = place
            if verse == "0":                         # before the first verse of a chapter
                place, head = (chapter, "1"), "before this verse"
            else:
                head = "after this verse"
            if place in here:
                rows.append((here[place], place[1], "var-sa", EXTRA, extra_lines(found).replace("after this verse", head)))
                count["Mahabharata"] += 1
            else:
                count["Mahabharata, no such verse"] += 1
        if number == 6:
            gita(con, main, extra, rows, count)
    return rows


def gita(con, main, extra, rows, count):
    for book, chapter, ref, text in passages(con, "gita", "sa"):
        # the Gita is chapters 23 to 40 of book 6; its verses are numbered alike but for the additions of some editions
        text = re.sub(r"(?<=वाच)(?=\S)", "\n", text)
        words = text.replace("।", " ").replace("॥", " ").split()
        ours = Line(" ".join(iast(w) or "-" for w in words), " ".join(words))
        options = [(ours_, k) for k in range(max(1, int(ref) - 2), int(ref) + 3) if (ours_ := main.get((str(int(chapter) + 22), str(k))))]
        best = max(options, key=lambda o: difflib.SequenceMatcher(None, ours.letters, Line(" ".join(o[0])).letters, autojunk=False).ratio(), default=None)
        if not best:
            continue
        other = [x for x in best[0] if "uvāca" not in x or len(x) > 30]
        ratio = difflib.SequenceMatcher(None, ours.letters, Line(" ".join(best[0])).letters, autojunk=False).ratio()
        if ratio < 0.6:
            rows.append((book, ref, "var-sa", PUNE, "the whole verse] not in the critical edition"))
            continue
        speaker = [x for x in text.split("\n") if "उवाच" in x or "वाच" in x and len(x) < 25]
        for s in speaker:
            words = words[len(s.split()):]
        ours = Line(" ".join(iast(w) or "-" for w in words), " ".join(words))
        other = [x.replace(";", "") for x in other]
        theirs = Line(" ".join(other), " ".join(deva(roman(w)) for x in other for w in x.split()))
        # the pack's Gita has some letters typed in the wrong order, which are no readings
        lines = differences(ours, theirs, lambda x, y: sorted(loose(x)) == sorted(loose(y)))
        if lines and len(lines) < 7:
            rows.append((book, ref, "var-sa", PUNE, "\n".join(lines)))
            count["Gita"] += 1
        found = extra.get((str(int(chapter) + 22), str(best[1])))
        if found:
            rows.append((book, ref, "var-sa", EXTRA, extra_lines([(n, deva(roman(x))) for n, x in found])))
            count["Gita, extra lines"] += 1


def ramayana(con, gretil, count):
    halves = defaultdict(list)
    for line in text_lines(gretil("1_sanskr/2_epic/ramayana/ram_1-7u.htm")):
        m = re.match(r"(\d)\.(\d{3})\.(\d{3})([a-z])\s+(.+)", line)
        if m:
            halves[m[1]].append((f"{m[1]}.{int(m[2])}.{int(m[3])}", m[5]))
    index = {k: Index([Line(t, " ".join(deva(roman(w)) for w in t.split())) for _, t in v]) for k, v in halves.items()}
    rows = []
    for book, chapter, ref, text in passages(con, "ramayana", "sa"):
        kanda = index.get(chapter.split(".")[0])
        if text.startswith("इत्यार्षे"):
            continue                                     # the title at the end of a canto
        parts = [p.strip() for p in re.split(r"[।॥|\n]+", text) if len(iast(p)) > 12]
        if not kanda or not parts:
            continue
        lines, missing = [], 0
        for p in parts:
            words = [w for w in p.split() if iast(w)]
            ours = Line(" ".join(iast(w) for w in words), " ".join(words))
            k, score = kanda.best(ours)
            if score < 0.42:
                missing += 1
                lines.append(f"{p}] not in the critical edition")
                continue
            got = differences(ours, kanda.lines[k], lambda x, y: skeleton(x).lstrip("a") == skeleton(y).lstrip("a"))
            lines += got if len(got) < 4 else [f"{p}] {' '.join(kanda.lines[k].shown)}"]
        if missing == len(parts):
            lines = ["the whole verse] not in the critical edition"]
            count["Ramayana, whole verse missing"] += 1
        if lines:
            rows.append((book, ref, "var-sa", BARODA, "\n".join(lines)))
            count["Ramayana"] += 1
    return rows


def side_by_side(verses, index: Index, name: str, count: Counter, low: float, blind):
    rows = []
    for book, _, ref, text in verses:
        words = [w for w in re.sub(r"[।॥|]", " ", re.sub(r"[१-९०\d]", "", text)).split() if iast(w)]
        ours = Line(" ".join(iast(w) for w in words), " ".join(words))
        k, score = index.best(ours)
        if score < low:
            continue
        lines = differences(ours, index.lines[k], lambda x, y: blind(x) == blind(y))
        if lines:
            if len(lines) > 6 or sum(len(x.split("] ")[0]) for x in lines) > 0.7 * sum(map(len, words)):
                lines = [f"the whole verse] {' '.join(index.lines[k].shown)}"]
            rows.append((book, ref, "var-sa", name, "\n".join(lines)))
            count[name] += 1
    return rows


def atharvaveda(con, gretil, count):
    verses = defaultdict(list)
    for place, line in re.findall(r'<l xml:id="PS_(\d+\.\d+\.\d+)[a-z]*">(.*?)</l>', gretil("corpustei/sa_paippalAdasaMhitA.xml"), re.S):
        line = re.sub(r"<(sic|note)\b.*?</\1>(?=\s*<corr)|<note\b.*?</note>", "", line, flags=re.S)
        verses[place].append(re.sub(r"[|†*+;]+", " ", html.unescape(re.sub(r"<[^>]*>", "", line))))
    lines = []
    for v in verses.values():
        ws = " ".join(v).split()
        lines.append(Line(" ".join(ws), " ".join(deva(roman(w)) for w in ws)))
    count["Paippalada verses read"] = len(lines)
    return side_by_side([p for p in passages(con, "atharvaveda", "sa") if p[2] != "0"], Index(lines), PAIPPALADA, count, 0.5, loose)


def yajurveda(con, count):
    rows = []
    texts = {k: passages(con, k, "sa") for k in OTHER}
    for work, name in OTHER.items():
        other = next(k for k in OTHER if k != work)
        lines = []
        for _, _, _, text in texts[other]:
            ws = [w for w in re.sub(r"[।॥|]", " ", re.sub(r"[१-९०\d]", "", text)).split() if iast(w)]
            lines.append(Line(" ".join(iast(w) for w in ws), " ".join(ws)))
        rows += side_by_side(texts[work], Index(lines), name, count, 0.5, lambda x: loose(x).replace("ṃ", ""))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("--gretil", type=Path, required=True)
    a = ap.parse_args(argv)
    con, gretil, count = sqlite3.connect(a.db), Gretil(a.gretil), Counter()
    rows = mahabharata(con, gretil, count) + ramayana(con, gretil, count) + atharvaveda(con, gretil, count) + yajurveda(con, count)
    add(con, rows)
    con.commit()
    print(dict(count))


if __name__ == "__main__":
    main()
