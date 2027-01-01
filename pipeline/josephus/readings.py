#!/usr/bin/env python3
"""
Manuscript readings of Josephus from Niese's edition, as footnotes for the packs.

    python readings.py SCANS GREEK.DB WORDS OUT.tsv [--volume N] [--report FILE]

SCANS holds josephus-niese-1.tsv.xz ... -6.tsv.xz (read_scan.py); GREEK.DB is the Greek pipeline's database, whose text is
what the readings are tied to; WORDS holds grc.words and lat.words, lists of the words in the Greek and Latin texts of
Perseus and First1KGreek ("word<tab>count").

Under each page Niese prints entries such as "10 *ὑβρίζειν MW" or "15 ἐπέταξεν] ἐπέπληττε M": the line of print, sometimes
the word of his text, what other witnesses have, and their letters. For each entry this picks the best of the four ways a
word was read, finds the words of the text it is about (in the line it names, or near it), takes them from the text itself,
and puts Niese's Latin abbreviations into English. An entry that stays too doubtful is left out and counted.
"""
import argparse
import re
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from rapidfuzz.distance import Indel

import align
import layout
from align import key

# Every witness Niese names by a letter, for each volume, as he explains them in its preface
A11 = {"P": "Vatican, Pal. gr. 14 (9th–10th c.)", "A": "Milan, Ambros. F 128 (11th c.)", "M": "Florence, Laur. 69.10 (15th c.)", "W": "Vat. gr. 984 (1354)",
       "E": "the Epitome"}
SIGLA = {
    1: {"R": "Paris gr. 1421 (14th c.)", "O": "Oxford, Bodl. misc. gr. 186 (15th c.)", "M": "Venice, Marc. gr. 381 (13th c.)", "S": "Vienna, hist. gr. 20 (11th c.)",
        "P": "Paris gr. 1419 (11th c.)", "L": "Florence, Laur. 69.20 (14th c.)", "V": "Vat. gr. 147 (14th c.)", "E": "the Epitome"},
    3: {**A11, "F": "Florence, Laur. 69.20 (14th c.)", "L": "Leiden, F 13 (11th c.)", "V": "Vat. gr. 147 (14th c.)", "R": "Paris gr. 1423 (14th c.)"},
    4: {**A11, "R": "Paris gr. 1423 (14th c.)"},
    5: {"L": "Florence, Laur. 69.22 (11th c.)", "C": "Bodl. Canon. 148 (Latin)", "B": "Eusebius, Paris gr. 465", "G": "Eusebius, Laur. 6.9 (14th c.)", "J": "Eusebius, Venice gr. 341 (15th c.)"},
    6: {"P": "Paris gr. 1425", "A": "Milan, Ambros. D 50 sup.", "M": "Venice, Marc. gr. 383", "L": "Florence, Laur. 69.19", "V": "Vat. gr. 148", "R": "Vatican, Pal. gr. 284",
        "C": "Vatican, Urb. gr. 84", "N": "Florence, Laur. 69.17", "T": "the Phillipps manuscript"},
}
SIGLA[2] = SIGLA[1]
DATE = {1: 1887, 2: 1885, 3: 1892, 4: 1890, 5: 1889, 6: 1894}
NAMED = {"Lat": "the old Latin version", "Heg": "“Hegesippus”, the Latin adaptation", "Zon": "Zonaras", "Eus": "Eusebius",
         "Syr": "the Syriac version", "Exc": "the Byzantine Excerpts",
         "Suid": "the Suda", "Sync": "Syncellus"}
# Niese's own words about the readings, in English. The longer come first. "#" stands before what is only put into English
# when it does not stand in a quotation from the Latin version.
ENGLISH = [
    (r"i\.? ?ras\.? ?maiore", "over a larger erasure"), (r"i\.? ?ras\.? ?angustiore", "over a narrower erasure"), (r"in spatio uacuo", "in an empty space"), (r"seclusit", "bracketed by"),
    (r"expunctum", "struck out"), (r"deletum", "deleted"), (r"suspectum", "suspect"), (r"spurium", "spurious"), (r"iterat", "repeats"), (r"iterauit", "repeats"), (r"uertit", "translates"),
    (r"haud male", "not badly"), (r"finale", "at the end"), (r"putat", "thinks"), (r"correxit", "corrected by"), (r"damnat", "rejected by"), (r"ponit", "puts"), (r"legit", "reads"),
    (r"i\.? ?marg\.?", "in the margin"), (r"[il1]\.? ?ras\.?", "over an erasure"), (r"bell\. ?[Il]ud\.?", "Jewish War"), (r"Ant\. ?[Il]ud\.?", "Antiquities"),
    (r"ed\. ?pr(inc)?\.?", "first printed edition"), (r"(m|man)\. ?1", "first hand"), (r"(m|man)\. ?2", "second hand"), (r"(m|man)\. ?3", "third hand"),
    (r"(m|man)\. ?rec\.?", "a late hand"), (r"(m|man)\. ?pr\.?", "first hand"), (r"(ex|e) corr\.?", "by correction"), (r"h\. ?e\.", "that is"), (r"i\. ?e\.", "that is"),
    (r"uir doctus", "a scholar"), (r"ut uid\.?", "apparently"), (r"(et|#aut) fort\.?", "and perhaps"), (r"cod\.", "manuscript"), (r"codd\.?", "the manuscripts"),
    (r"coni\.?", "(editor’s conjecture)"), (r"corr\.?", "corrected"), (r"[oO]m\.?", "omitted in"), (r"omisit", "omitted in"), (r"tr\.?", "(in a different order)"), (r"add\.?", "added in"),
    (r"addit", "adds"), (r"addunt", "add"), (r"uid\.?", "apparently"), (r"fort\.?", "perhaps"), (r"litt\.?", "letters"), (r"lit\.", "letters"), (r"eras\.?", "erased"), (r"euan\.?", "faded"),
    (r"suppl\.?", "supplied"), (r"sim\.?", "similarly"), (r"cf\.?", "compare"), (r"del\.?", "deleted by"), (r"rec\.", "late"), (r"fin\.", "ends here"), (r"incip\.", "begins here"),
    (r"(Euseb|Eus)\. ?(hist\. ?eccl|h\. ?e)\.?", "Eusebius, Church History"), (r"(Euseb|Eus)\. ?praep\.?", "Eusebius, Preparation for the Gospel"),
    (r"(Euseb|Eus)\. ?dem\.?", "Eusebius, Proof of the Gospel"), (r"(Euseb|Eus)\.?", "Eusebius"), (r"Zon\.?", "Zonaras"), (r"pro", "instead of"),
    (r"deest", "is missing"), (r"desunt", "are missing"), (r"#ante", "before"), (r"#post", "after"), (r"#et", "and"), (r"#uel", "or"), (r"#aut", "or"), (r"#siue", "or"), (r"#ex", "from"), (r"#ut", "as"),
    (r"#in", "in"), (r"#apud", "in"), (r"#cum", "with"), (r"#habet", "has"), (r"#habent", "have"), (r"#unde", "whence"), (r"#supra", "above"), (r"#infra", "below"), (r"#recte", "rightly"), (r"#sed", "but"),
    (r"#non", "not"), (r"#bis", "twice"), (r"#spurium", "spurious"), (r"#circiter", "about"), (r"#alii", "others"), (r"#ceteri", "the others"), (r"#reliqui", "the others"), (r"#quidam", "some"),
    (r"#omnes", "all"), (r"s\.", "written above"), (r"#lac(una|\.)", "gap"), (r"#lacunam", "gap"), (r"#uerba", "the words"), (r"#scribendum", "should be written"), (r"#omittendum", "should be left out"),
    (r"#delendum", "should be deleted"), (r"#addendum", "should be added"), (r"#nisi", "unless"), (r"#idem", "the same"), (r"#item", "likewise"), (r"#solus", "alone"), (r"#spatium", "space"),
]
SCHOLARS = """Niese Naber Destinon Dindorf Bekker Hudson Cocceji Coccei Holwerda Herwerden Gutschmid Gutschmidt Ernesti Krebs Schmidt Hauercamp Hauerkamp Havercamp Gelenius Bernard Bernardus
 Mendelssohn Viereck Gronouius Gronovius Casaubonus Spanheim Reland Lowth Aldrich Ottius Boysen Richter Cardwell Schotti Monac Ambros Vat Berol Bodl Lips Rehd Rost Voss Bigot Henn Spon Zonaras
 Cedrenus Eusebius Eusebii Syncellus Suidas Photius Suid Exc Lat Heg Syr Zon Eus Euseb Eust Arm Hieronymus Theophilus Porphyrius Antiq Ant Iud Gen Ex Reg Maccab apud Iosephus van Hebr Hegesippus LXX
 Steph Byz Strabo Dio Peiresc Vrs Urs Cramer Basil Neapol Coislin Buttmann Müller Mueller Schürer Cors Wilamowitz Diels Nauck Iust Iustin Clem Tat Chron exc gr""".split()
ABBREVIATIONS = set("""om tr add corr i ras marg m man uid fort litt lit eras euan suppl sim cf del rec fin incip coni ed pr cod codd s h e p bell dem praep hist eccl ex et uel aut ante post in sic
 recte legit unde ut pro dittogr inc sqq sq euang chron princ""".split())
LATIN_LETTERS = str.maketrans("ΑΒΕΖΗΙΚΜΝΟΡΤΥΧϹΟΔÀÁÅΣЕ€", "ABEZHIKMNOPTYXCOAAAAECC")
GREEK = re.compile(r"[\u0370-\u03ff\u1f00-\u1fff]")
LIGATURE = str.maketrans("ϑϰφϕʼ’'᾿´", "θκφφ᾽᾽᾽᾽᾽")


UNSURE = "\ue000"       # stands after a word that is not sure, until the end


class Words:
    def __init__(self, folder):
        def read(name):
            with open(folder / name, encoding="utf-8") as f:
                return {w: int(n) for w, n in (line.split("\t") for line in f)}
        self.greek, self.latin = Counter(), {w.lower().replace("v", "u").replace("j", "i"): n for w, n in read("lat.words").items()}
        for w, n in read("grc.words").items():
            self.greek[plain(w)] += n
        self.keys = Counter()
        for w, n in self.greek.items():
            self.keys[key(w)] += n


@lru_cache(None)
def plain(w):
    """A Greek word as the lists have it: small letters, final sigma, a grave accent made acute."""
    w = unicodedata.normalize("NFD", w.translate(LIGATURE)).replace("\u0300", "\u0301").lower()
    return re.sub(r"[σς](?![\w\u0300-\u0345])", "ς", unicodedata.normalize("NFC", w))


def siglum(token, known, first):
    token = re.sub("Υ\u0342?Σ|ὟΝ|ΥΝ", "W", token.replace(UNSURE, ""))
    if "T" in known and "LTR" in token:     # the War: T is seldom cited, and never between L and R
        token = token.replace("LTR", "LVR")
    """The witnesses in a run such as "MSP!LatExc", or None. "!" and "?" are how the small 1 and 2 (the hands) are read."""
    t = "".join(c for c in unicodedata.normalize("NFD", token.strip(".,;:()—-")) if not 0x300 <= ord(c) <= 0x345).translate(LATIN_LETTERS) if not re.search(r"[α-ωά-ώ]", token) else token
    t = {"Oi": "O!", "Οἱ": "O!"}.get(token.strip(".,;"), t)
    t = re.sub(r"\((\w+)$", r"\1", t).replace("Ex0", "Exc").replace("Exe", "Exc").replace("Exoc", "Exc").replace("Ταί", "Lat")
    out, i = [], 0
    while i < len(t):
        for name in NAMED:
            if t.startswith(name, i):
                out.append(name)
                i += len(name)
                break
        else:
            c = t[i]
            if c not in known and first:
                c = {"O": "C", "0": "C", "G": "C", "Q": "C", "D": "O", "0": "O", "N": "M", "H": "M", "Δ": "A", "1": "L", "I": "L", "B": "R", "K": "R", "Y": "V", "E": "R"}.get(c, c)
                if c not in known and c == "O":
                    c = "C"
            if c not in known:
                return None
            i += 1
            hand = ""
            if i < len(t) and t[i] in "!¹?²'’*°":
                hand = {"!": "¹", "¹": "¹", "'": "¹", "’": "¹"}.get(t[i], "²")
                i += 1
            out.append(c + hand)
    letters = [x for x in out if x not in NAMED]
    if len({x for x in letters}) != len(letters):
        return None
    return out or None


def known_letters(volume, entries):
    return set(SIGLA[volume])


class Reader:
    def __init__(self, volume, words):
        self.volume, self.words, self.known = volume, words, set(SIGLA[volume])

    def worth(self, token, near):
        """How good a word this is: 2 for one of the line, 1 for a known word or witness, 0 for a possible one, less for rubbish."""
        bare = token.strip(".,;:·()[]!?—-«»“”\"")
        if not bare:
            return 0.5 if token in ("—", "(", ")") else -0.5
        if re.fullmatch(r"\d+", bare):
            return 0.5
        greek, latin = len(GREEK.findall(bare)), len(re.findall(r"[A-Za-z]", bare))
        if re.search(r"\d", bare) and not (latin and siglum(bare, self.known, False)):
            return -1.5
        if not re.search(r"[α-ωά-ώ]", bare) and siglum(token, self.known, False):
            return 1.3
        if greek and not latin:
            p = plain(bare)
            if p in near:
                return 2
            if self.words.greek.get(p, 0) > 1:
                return 1.2
            if key(bare) in self.words.keys:
                return 0.7
            return 0 if re.search(r"[α-ωά-ώ]", bare) else (0.8 if siglum(token, self.known, True) else -1)
        if latin and not greek:
            if bare in SCHOLARS or bare in ABBREVIATIONS:
                return 1.3
            if re.fullmatch(r"[IVXLC]+", bare):
                return 0.6
            if siglum(token, self.known, True) and bare.upper() == bare:
                return 0.9
            n = self.words.latin.get(bare.lower().replace("v", "u"), 0)
            if re.search(r"[^a-zA-Z.,;'-]", bare):
                return -1
            return 1 if n > 20 and len(bare) > 2 else 0.6 if n > 3 and len(bare) > 3 else -0.7
        return -1.5

    def choose(self, cluster, near):
        """The best reading of a cluster, and whether it is to be trusted."""
        votes = defaultdict(float)
        for name, text in cluster.reads.items():
            votes[text.translate(LIGATURE)] += 0.6 if name.startswith("grc") else 1.1 if name.endswith("1.5") else 1
        best, top = None, -9
        for text, n in votes.items():
            marks = [self.worth(t, near) for t in text.split()]
            score = n + 1.3 * sum(marks) / len(marks)
            if re.match(r"[Α-Ω]", text) and len(text) < 4 and any(not GREEK.search(x) and siglum(x, self.known, False) for x in votes):
                score -= 1.5
            if re.search(r"\w[)}!ὶ|]$", text) and any(x == text[:-1] + "]" for x in votes):
                score -= 1
            if score > top:
                best, top, sure = text, score, min(marks) + n / 2
        agreed = max(votes.values()) / sum(votes.values())
        known = all(x > 0.55 for x in map(lambda t: self.worth(t, near), best.split()))
        return best, sure >= 1, known or agreed > 0.72

    def number(self, cluster):
        """The lines of print this may name, or nothing when it is no number."""
        out = set()
        for text in cluster.reads.values():
            t = text.split()[0].strip(".,;:[]()|")
            t = {"ὃ": "3", "ὅ": "3", "Ὁ": "3", "S": "8", "Τ": "7", "Ὧ": "22", "O": "9", "δ": "5"}.get(t, t) if any(re.match(r"\[?\d{1,3}\b", x) for x in cluster.reads.values()) else t
            if re.fullmatch(r"\d{1,3}", t):
                out |= {int(t[:2])} | ({int(t[0] + t[2]), int(t[1:])} if len(t) == 3 else set())
        return {n for n in out if 0 < n < 46}


def strip(token):
    return token.replace(UNSURE, "").strip(".,;:·()[]!?—-–«»“”\"*†")


def english(words):
    """Niese's Latin terms in English, leaving alone what he quotes from the Latin version."""
    text = " ".join(words)
    text = re.sub(r"(?<![\w.])L?[1iIl|ἱἹἸΙ]\.? ?(ras|marg)\b", r"i. \1", text)
    text = re.sub(r"(?<!\w)(?:π[ιϊ]|ΠΙ|mn|rn)\. ?(?=[12]\b)", "m. ", text)
    text = re.sub(r"(?<=[a-z.]) m\.(?= [A-Z]|$)", "", text)            # the figure of the hand was not read
    text = re.sub(r"(?<![\w.])([ovaei])(?= (?:i\. ras|ex|corr|finale|eras|s\.))|(?<= ex )([ovaei])(?= corr)", lambda m: dict(zip("ovaei", "οναει"))[m.group()], text)
    quote = set()       # places in the text that are in a run of Latin that is not his own
    for m in re.finditer(r"(?:(?<=\s)|^)[a-zA-Z(][a-z,.()-]*(?:(?: —)? [a-zA-Z(][a-z,.()-]*)*", text):
        own = [w for w in re.findall(r"[A-Za-z]+", m.group())]
        if any(len(w) > 2 and w[0].islower() and w not in ABBREVIATIONS and not any(re.fullmatch(p.lstrip("#"), w) for p, _ in ENGLISH) for w in own):
            quote |= set(range(*m.span()))
    out, i = [], 0
    while i < len(text):
        if i == 0 or not text[i - 1].isalnum():
            for pattern, word in ENGLISH:
                m = re.compile(pattern.lstrip("#") + r"(?![\w])").match(text, i)
                if m and not (i in quote and (pattern[0] == "#" or not m.group().endswith(".") and m.group() not in ("om", "tr", "add", "corr", "uid"))):
                    out.append(word)
                    i = m.end()
                    break
            else:
                out.append(text[i])
                i += 1
            continue
        out.append(text[i])
        i += 1
    return re.sub(r"\s+", " ", "".join(out)).strip()


class Matcher:
    """Finds the words of the text that an entry is about."""
    def __init__(self, tokens, spans):
        self.tokens, self.spans = tokens, spans        # spans: line number -> (first, after)

    @lru_cache(None)
    def best(self, phrase, count, line, free=False):
        """(how like, first word, after) for the words of a line most like the phrase."""
        a, b = self.spans[line]
        found = (0, a, a + 1)
        for n in range(max(1, count - 1), count + 2):
            for i in range(a, b):
                j = i + n
                if j > len(self.tokens):
                    break
                if free:        # the same words in another order
                    like = Indel.normalized_similarity("".join(sorted(phrase.split())), "".join(sorted(t.key for t in self.tokens[i:j]))) - 0.07 * abs(n - count)
                else:
                    here = "".join(t.key for t in self.tokens[i:j])
                    like = Indel.normalized_similarity(phrase, here) - 0.07 * abs(n - count)
                    if n == count == 1 and min(len(phrase), len(here)) < 3 and (phrase.startswith(here) or here.startswith(phrase)) and abs(len(phrase) - len(here)) < 2:
                        like = max(like, 0.75)      # δ᾽ and δὲ
                if like > found[0]:
                    found = (like, i, j)
        return found


def entry(reader, clusters, near):
    """An entry as words: its possible lines, lemma, the rest, and how many of its words are doubtful."""
    numbers, words, lemma, doubt = reader.number(clusters[0]), [], [], 0
    if numbers:
        first = clusters[0]
        rest = {n: " ".join(t.split()[1:]) for n, t in first.reads.items()}
        clusters = ([layout.Cluster(first.left, first.right, {n: t for n, t in rest.items() if t})] if any(rest.values()) else []) + clusters[1:]
    whole = []
    for c in clusters:          # a word divided at the end of a line
        if whole and sum(bool(re.search(r"\w-$", t)) for t in whole[-1].reads.values()) * 2 > len(whole[-1].reads):
            before = whole[-1].reads
            whole[-1] = layout.Cluster(c.left, c.right, {n: before[n].rstrip("-") + c.reads[n] for n in before if n in c.reads} or {n: t.rstrip("-") for n, t in before.items()})
        else:
            whole.append(c)
    clusters = whole
    for i, c in enumerate(clusters):
        text, sure, clear = reader.choose(c, near)
        doubt += not sure
        for w in text.split():      # witnesses printed close to the word
            w = w.replace("Ῥ", "P") if w.endswith("Ῥ") else {"Ὁ": "O", "Ὁ.": "O", "Βα": "R"}.get(w, w) if len(words) or lemma else w
            m = re.fullmatch(r"([(]?[ἀ-ῼά-ώα-ω᾽]{2,}[,.]?)((?:[A-ZΑ-Ω][!?¹²]?)+(?:Lat|Exc|Heg|Zon)*[.,]?)", w)
            words += m.groups() if m and siglum(m.group(2), reader.known, True) else [w]
        if not clear and (GREEK.search(words[-1]) or len(words[-1]) > 2) and words[-1][-1] not in "])}|":
            words[-1] += UNSURE
    if not numbers and len(words) > 2 and words[0].strip(".") in ("ὃ", "ὅ", "S", "Τ") and GREEK.search(words[1]):       # a figure read as a letter
        words, numbers = words[1:], {3, 8} if words[0][0] in "ὃὅ" else {8} if words[0][0] == "S" else {7}
    lemma = []
    for i, w in enumerate(words):
        if re.search(r"[\])}!|]$", w) and "(" not in " ".join(words[:i + 1]) and not reader_siglum(reader, w) and (w[-1] == "]" or i + 1 < len(words)) and i < 14:
            if w[-1] in "])}|" or GREEK.search(w):
                lemma, words = words[:i] + [w.rstrip("])}!|")], words[i + 1:]
                break
    return numbers, [w for w in lemma if w], words, doubt


def reader_siglum(reader, w):
    return not re.search(r"[α-ωά-ώ]", w) and siglum(w.rstrip("])}|"), reader.known, False) is not None


def finish(reader, words):
    """The readings and their witnesses as they are to be shown."""
    out, before = [], ""
    for i, w in enumerate(words):
        after = words[i + 1] if i + 1 < len(words) else ""
        if re.fullmatch(r"[ΟοOo0](π|Π|π[ιϊ]|Ἱ|Ἰ|Ι|ἱ|ι|m|ΠΙ|ΠῚ)[.,]", w):
            w = "om."
        elif GREEK.search(before) and (not after or GREEK.search(after)) and strip(w) in ("1", "5", "0"):      # a witness read as a figure
            w = next((c for c in {"1": "L", "5": "S", "0": "OC"}[strip(w)] if c in reader.known), w)
        elif w == "S." and "S" not in reader.known:
            w = "s."
        before = w
        bare = strip(w)
        if GREEK.search(w) and re.search(r"[α-ω]", unicodedata.normalize("NFD", w)) and w.strip(".,;") != "Οἱ":
            w = re.sub(r"σ(?![\w᾽-])", "ς", unicodedata.normalize("NFC", w.translate(LIGATURE)))
            out.append(w)
            continue
        found = siglum(w, reader.known, True) if bare and not (bare in SCHOLARS and bare not in NAMED) and not re.fullmatch(r"\d+|[a-zéú]+\.?|[IVXLC]{2,}|Eus", bare) else None
        if found and not (len(bare) == 1 and bare == "I"):
            letters, names = "".join(x for x in found if x not in NAMED), " ".join(x for x in found if x in NAMED)
            tail = re.search(r"[,;:)]*$", w).group().replace(";", "")
            out.append(("(" if w.startswith("(") else "") + " ".join(x for x in (letters, names) if x) + tail)
        else:
            out.append(w)
    text = english(out)
    text = re.sub(r"\bfrom ([^;,]{1,40}?) corrected\b", r"corrected from \1", text)
    text = re.sub(r"(?:^|(?<=; ))has ((?:%s))$" % "|".join(NAMED), r"\1 has it", text)
    # a new reading after a witness
    witness = r"(?:(?<=\s)|^)(?:[A-Z][¹²]?){1,9}(?: (?:%s))*|(?:%s)" % ("|".join(NAMED), "|".join([*NAMED, "first printed edition", "the manuscripts", "conjecture\\)", "Gospel", "Church History", "Jewish War"] + [x for x in SCHOLARS if len(x) > 4]))
    text = re.sub(r"((?:%s))\.? (?=[α-ωά-ώἀ-ῼ᾿᾽(]*[α-ωά-ώἀ-ῼ])" % witness, r"\1; ", text)
    text = re.sub(r"((?:%s))[.,]?(?: [—–-])+ (?=[α-ωά-ώἀ-ῼA-Z])" % witness, r"\1; ", text)
    text = re.sub(r"[.,;]?" + UNSURE, " (?)", text).replace("--", "–").replace("-–", "–")
    # "from ... to 98, 1 ...": page and line of print mean nothing here
    text = re.sub(r"([\u0370-\u03ff\u1f00-\u1fff᾽]) (?:— )?\d{1,3}(?:, ?\d{1,2})? (?=[\u0370-\u03ff\u1f00-\u1fff]{2})", r"\1 — ", text)
    return re.sub(r"\s+([,.;])", r"\1", re.sub(r" *[—–-]+ *$|^ *[—–-]+ *", "", text)).strip(" .;")


def page_notes(reader, page, tokens, spans, report):
    near = {plain(strip(t.text)) for a, b in spans.values() for t in tokens[a:b]}
    parsed, begun, whole = [], False, []
    for clusters in page.entries:       # what was torn from its entry at the end of a line
        first = reader.choose(clusters[0], near)[0]
        if whole and (not re.search(r"[α-ωά-ώἀ-ῼ]", first)) and not reader.number(clusters[0]) and not first.startswith(("post", "ante", "§")):
            last = reader.choose(whole[-1][-1], near)[0]
            if strip(first) in ("uid", "corr", "om", "tr", "add", "litt", "sim") or strip(last) in ("ex", "et", "uel", "aut", "ante", "post", "corr", "om") or re.search(r"[α-ωά-ώἀ-ῼ\]-]$", last) or re.match("[—–]", first):
                whole[-1] = whole[-1] + clusters
                continue
        whole.append(clusters)
    pieces, last = [], 0
    for clusters in whole:              # "R 11 γαλλιλαιασ P": the next line's entry, printed without a space before it
        begin = 0
        last = min(reader.number(clusters[0]), default=last)
        for i in range(2, len(clusters) - 1):
            number = all(re.fullmatch(r"\d{1,2}[.,]?", t) for t in clusters[i].reads.values()) and min(reader.number(clusters[i]), default=0)
            before = i - 2 if i > 2 and set("".join(clusters[i - 1].reads.values())) <= set("—-–— ") else i - 1
            if number and last < number < last + 7 and siglum(reader.choose(clusters[before], near)[0], reader.known, False) \
                    and re.search(r"[α-ωά-ώἀ-ῼ]{2}", reader.choose(clusters[i + 1], near)[0]):
                pieces.append(clusters[begin:before + 1])
                begin, last = i, number
        pieces.append(clusters[begin:])
    for clusters in pieces:
        everything = " ".join(max(c.reads.values(), key=len) for c in clusters)
        numbers = reader.number(clusters[0])
        about = re.search(r"Zonaras|Hegesippus|Peiresc|Titulus", everything) and re.match(r"[A-Z]{3}", everything) or re.match(r"[I]?osephus [IV]", everything)
        parallel = re.match(r"\W*\w{0,3}\W* ?\d+", everything) and re.search(r"Ant\.|Gen\.|Ex\.|Reg\.|Par\.|Maccab|Iud\.|Deut|Num\.|Leu", everything) and not re.search(r"[α-ω]{2}", everything)
        alone = re.fullmatch(r"[A-Z]{2,}(Lat|Exc|Heg|Zon|Eus)*[A-Za-z.]*( [A-Z][a-z]+\.?)*", everything.strip())
        if about or parallel or alone or not begun and not numbers:
            continue
        begun = True
        numbers, lemma, words, doubt = entry(reader, clusters, near)
        if not lemma and not words or len(clusters) == 1 and not lemma:
            continue
        parsed.append((numbers, lemma, words, doubt, clusters))
    if not parsed or not spans:
        report["pages without readings"] += 1
        return []
    matcher, order, table = Matcher(tokens, spans), sorted(spans), []
    for numbers, lemma, words, doubt, clusters in parsed:
        # what to look for: the lemma up to a dash, or the first reading
        phrase = []
        for w in lemma or words:
            if strip(w) == "" and "—" in w or re.fullmatch(r"\d+", strip(w)):
                break
            if not lemma and not re.search(r"[α-ωά-ώἀ-ῼ]", w):
                break
            if key(strip(w)):
                phrase.append(strip(w))
        free = not lemma and len(phrase) > 1 and any(strip(w) == "tr" for w in words)
        found = {n: matcher.best((" " if free else "").join(map(key, phrase)), len(phrase), n, free) if phrase else (0, spans[n][0], spans[n][0] + 1) for n in order}
        table.append((phrase, found))
    # which line each entry belongs to: they go down the page
    score, back = {n: 0 if n == order[0] else -0.2 for n in order}, []
    for (numbers, lemma, words, doubt, clusters), (phrase, found) in zip(parsed, table):
        new, came = {}, {}
        for n in order:
            def step(m):
                if numbers:
                    return 0 if n >= m else -4
                return 1.2 if n == m else -0.6 if n > m else -4
            m = max(order, key=lambda m: score[m] + step(m))
            new[n] = score[m] + step(m) + 3 * found[n][0] + (2 if n in numbers else 0)
            came[n] = m
        score = new
        back.append(came)
    n, lines = max(order, key=lambda n: score[n]), []
    for came in reversed(back):
        lines.append(n)
        n = came[n]
    lines.reverse()
    out = []
    for (numbers, lemma, words, doubt, clusters), (phrase, found), n in zip(parsed, table, lines):
        like, a, b = found[n]
        if like < 0.8 and phrase:       # a line off: the count of the lines or the figure is wrong
            beside = max((found[m] for m in (n - 1, n + 1) if m in found), key=lambda f: f[0], default=(0,))
            if beside[0] >= 0.95 and len("".join(phrase)) > 3:
                like, a, b = beside
        raw = "  ".join(next(iter(c.reads.values())) for c in clusters)
        size = len(clusters)
        report["entries"] += 1
        said = n in numbers or not numbers
        if lemma:
            good = like >= 0.7 or like >= 0.5 and n in numbers
        else:
            good = like >= 0.6 or n in numbers
        if not good or doubt > max(1, size // 4) or doubt and size < 4 and doubt * 2 >= size:
            report["left out: " + ("place" if not good else "doubtful words")] += 1
            report.setdefault("lost", []).append((page.leaf, n, round(like, 2), doubt, raw))
            continue
        head = ""
        if not lemma and len(phrase) > 1 and like < 0.8 and not {strip(w) for w in words} & {"om", "tr", "ex", "corr", "add", "ante", "post"} and "," not in "".join(words[:len(phrase)]):
            one = matcher.best(key(phrase[0]), 1, n)        # "περὶ πρὸς P": the bracket after the lemma was not read
            if one[0] == 1 and matcher.best(key(phrase[1]), 1, n)[0] < 0.6:
                lemma, words, a, b = words[:1], words[1:], one[1], one[2]
        if lemma:
            head = " ".join(t.text for t in tokens[a:b])
            if "—" in " ".join(lemma):       # from ... to
                last = [strip(w) for w in lemma[max(i for i, w in enumerate(lemma) if "—" in w):] if key(strip(w))]
                if last:
                    ends = [matcher.best("".join(map(key, last)), len(last), m) + (m,) for m in order if m >= n]
                    at = {m for w in lemma if re.fullmatch(r"\d+", strip(w)) for m in [int(strip(w))]} or {n}
                    end = max((e for e in ends if e[1] >= a), key=lambda e: e[0] + (0.3 if e[3] in at else 0), default=None)
                    if end and end[0] > 0.6:
                        head += " — " + " ".join(t.text for t in tokens[end[1]:end[2]])
        elif like >= 0.6 and phrase and [key(w) for w in phrase] != [t.key for t in tokens[a:b]]:
            head = " ".join(t.text for t in tokens[a:b])
        if any(re.search(r"[A-Za-z]", strip(w)) and GREEK.search(strip(w)) or re.search(r"[a-z]\d|\d[a-z]|[^\W\d][&£«»$][^\W\d]", w) for w in words):
            report["left out: letters mixed"] += 1
            report.setdefault("lost", []).append((page.leaf, n, round(like, 2), doubt, raw))
            continue
        body = finish(reader, words)
        if not body or re.search(r"(omitted in|order\)|in the margin|erasure)$", body):
            report["left out: nothing said"] += 1
            continue
        if re.fullmatch(r"[α-ωά-ώἀ-ῼ᾽ς ,?()]+|[^α-ωά-ώἀ-ῼ]{0,2}\d? ?[A-Z]+[¹²]?", body):
            report["left out: no witness"] += 1
            report.setdefault("lost", []).append((page.leaf, n, round(like, 2), doubt, raw))
            continue
        head = re.sub(r"[.,;·:!“”„\"«»\[\]()<>†*]", "", head).strip()
        body = body.replace("᾽", "ʼ").replace("$", "§").replace("Eusebii", "Eusebius")
        if not head:
            body = re.sub(r"^([\u0370-\u03ff\u1f00-\u1fffʼ —]+?) (omitted in|supplied|added in)", r"\1] \2", body)
        out.append((tokens[a].place, n, a, f"{head}] {body}" if head else body, raw))
    return out


def key_to(volume, text):
    """What the letters in these readings stand for, as the last line of the note."""
    letters, names, hands = [], [], ""
    for w in re.findall(r"[^\s,;()\]]+", re.sub(r", [A-Z] (?=over|corrected|by)", ", ", text)):
        if w in NAMED and w not in names:
            names.append(w)
        elif re.fullmatch(r"(?:[A-Z][¹²]?)+", w) and all(c in SIGLA[volume] for c in w if c not in "¹²"):
            letters += [c for c in w if c not in letters and c not in "¹²"]
            hands += "".join(c for c in w if c in "¹²" and c not in hands)
    order = list(SIGLA[volume])
    out = [f"{c} = {SIGLA[volume][c]}" for c in sorted(letters, key=order.index)] + [f"{w} = {NAMED[w]}" for w in names]
    if "¹" in hands:
        out.append("¹ = as first written")
    if "²" in hands:
        out.append("² = as corrected")
    return "; ".join(out + ["read by computer from a scan of the printed edition, so expect some errors" + ("; (?) = unclear" if "(?)" in text else "")]) + "."


def notes(rows, skip):
    """Rows for pipeline/packs/notes: every section's readings as one footnote."""
    sections = defaultdict(list)
    for volume, leaf, place, line, at, text, raw in rows:
        if place not in skip and text not in sections[volume, place]:
            sections[volume, place].append(text)
    for (volume, (work, book, ref)), lines in sections.items():
        last = key_to(volume, "\n".join(lines))
        yield "\t".join((align.URN % work, book, ref, "var-grc", f"Niese, {DATE[volume]}", "\\n".join([*lines, last[0].upper() + last[1:]])))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("scans", type=Path), p.add_argument("db"), p.add_argument("words", type=Path), p.add_argument("out", type=Path)
    p.add_argument("--check", type=Path, help="also write every reading with the place and the words it is from")
    p.add_argument("--volume", type=int, action="append"), p.add_argument("--report", type=Path)
    a = p.parse_args()
    words, rows = Words(a.words), []
    for volume in a.volume or sorted(SIGLA):
        report, tokens = Counter(), align.volume(a.db, volume)
        pages = list(layout.pages(a.scans / f"josephus-niese-{volume}.tsv.xz"))
        places, share = align.lines(pages, tokens)
        reader, spans = Reader(volume, words), defaultdict(dict)
        for (leaf, line), span in places.items():
            spans[leaf][line] = span
        for page in pages:
            if spans.get(page.leaf):
                rows += [(volume, page.leaf, *r) for r in page_notes(reader, page, tokens, spans[page.leaf], report)]
        lost = report.pop("lost", [])
        print(volume, f"{share:.0%} of the printed words found in the text;", dict(report))
        if a.report:
            with open(a.report, "a", encoding="utf-8") as f:
                f.writelines(f"{volume}\t" + "\t".join(map(str, r)) + "\n" for r in lost)
    if a.check:
        with open(a.check, "w", encoding="utf-8") as f:
            f.writelines("\t".join(map(str, r)) + "\n" for r in rows)
    # Antiquities 18.63-64 is done by hand, in josephus-jesus.tsv
    a.out.write_text("# Made by pipeline/josephus/readings.py from Niese's edition; corrections by hand are welcome, but making it again loses them\n"
                     + "\n".join(notes(rows, {(1, "18", "63"), (1, "18", "64")})) + "\n", "utf-8")


if __name__ == "__main__":
    main()
