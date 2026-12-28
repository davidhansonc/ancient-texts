"""Letters the OCR of an old print took for one another, put right where only one common word fits.

A word that is in use as it stands is never changed, nor is one the book itself has often. "fehr" becomes "sehr", "tbe"
"the", "bave" "have"; "Kybele" and "Simeon Stylites" stay.
"""
import itertools
import lzma
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from wordfreq import zipf_frequency

DATA = Path(__file__).resolve().parent / "data"
COMMON = [("rn", "m"), ("m", "rn"), ("li", "h"), ("tb", "th"), ("tli", "th"), ("ii", "n"), ("ii", "u"), ("vv", "w"), ("cl", "d"), ("c", "e"), ("e", "c"),
          ("b", "h"), ("h", "b"), ("u", "n"), ("n", "u"), ("l", "i"), ("i", "l"), ("l", "t"), ("t", "l"), ("o", "e"), ("ri", "n"), ("in", "m"), ("m", "in"), ("nn", "m"),
          ("iu", "in"), ("o", "c"), ("f", "t"), ("a", "s"), ("ni", "m"), ("1", "l"), ("v", "y"), ("j", "i")]
LONG_S = [("f", "s")]
FRAKTUR = [("h", "ch"), ("ß", "tz"), ("ß", "ss"), ("ii", "ü"), ("u", "ü"), ("o", "ö"), ("a", "ä"), ("v", "r"), ("r", "v"), ("c", "e"), ("e", "c"), ("n", "u"), ("u", "n"), ("b", "d"), ("d", "b"),
           ("t", "k"), ("k", "t"), ("f", "k"), ("f", "s"), ("y", "h"), ("b", "h"), ("h", "b"), ("m", "w"), ("w", "m"), ("l", "k"), ("i", "l"), ("l", "i"), ("t", "l"), ("l", "t"), ("r", "x"), ("j", "i"), ("rn", "m")]
FRENCH = LONG_S + [("ff", "ss"), ("ll", "ss"), ("fl", "st"), ("ft", "st"), ("lt", "st"), ("lf", "ss"), ("û", "st"), ("ç", "c"), ("e", "é"), ("é", "e"), ("è", "é"), ("é", "è"), ("à", "a"), ("c", "e"), ("e", "c"), ("n", "u"), ("u", "n"),
                   ("i", "l"), ("l", "i"), ("t", "l"), ("l", "t"), ("j", "i"), ("rn", "m"), ("tn", "m"), ("ni", "m"), ("v", "y"), ("h", "b"), ("b", "h"), ("fi", "si"), ("a", "à"), ("ï", "i"), ("ii", "u"), ("iJ", "il")]
TABLES = {"en": COMMON, "nl": COMMON, "de": FRAKTUR, "fr": FRENCH, "es": COMMON + LONG_S, "it": COMMON + LONG_S, "lat": COMMON + LONG_S}
# Spelling of the time, as today's: what the frequencies of today are asked for.
OLD = {
    "de": [(r"ct", "kt"), (r"^ue", "ü"), (r"^ae", "ä"), (r"mählig", "mählich"), (r"th(?!eo|em|es)", "t"), (r"iren$", "ieren"), (r"irt", "iert"), (r"irung", "ierung"), (r"ey", "ei"), (r"ß(?=t|$)", "ss"), (r"niß", "nis"), (r"c(?=[aourlt])", "k"), (r"c(?=[eiäö])", "z"), (r"ae", "ä")],
    "fr": [(r"oi(t|s|ent)$", r"ai\1"), (r"([ae])ns$", r"\1nts"), (r"oître", "aître"), (r"y$", "i"), (r"é[sz]$", "ez"), (r"ez$", "és"), (r"^sç", "s"), (r"oib", "aib")],
    "en": [(r"our", "or"), (r"or", "our")],
}
# What the frequencies cannot tell: both readings are words, but in these books it is nearly always the one with s.
CERTAIN = {
    "it": dict(erocifisso="crocifisso", crocitisso="crocifisso", eroce="croce", serivo="scrivo", serive="scrive", seriva="scriva", serissi="scrissi", serivere="scrivere",
               serittura="scrittura", dolee="dolce", eristiano="cristiano", eristiani="cristiani", ereatura="creatura", ereature="creature", ereatore="creatore", ereò="creò",
               erudeltà="crudeltà", peroechè="perocchè", siechè="sicchè", aneo="anco", oechio="occhio", eosì="così", cognoseimento="cognoscimento", eagione="cagione", aeciò="acciò",
               eoscienzia="coscienzia", easa="casa", eura="cura", aeciocchè="acciocchè", cognosee="cognosce", eognoscimento="cognoscimento", acciocehè="acciocchè",
               perocehè="perocchè", nutriea="nutrica", eognosciamo="cognosciamo", eonsolazioni="consolazioni", eonfitto="confitto", eognosce="cognosce", convienei="convienci",
               cerea="cerca", euore="cuore", inearnati="incarnati", eotali="cotali", eolpa="colpa", eognoscere="cognoscere", earitativamente="caritativamente", sieurtà="sicurtà",
               dolei="dolci", cognoseere="cognoscere", cognosea="cognosca", seala="scala", giudieio="giudicio", sollieito="sollicito", cognoseiamo="cognosciamo",
               affoeato="affocato", raequistare="racquistare", paeificare="pacificare", eecellenzia="eccellenzia", eognosciuti="cognosciuti", peecato="peccato", eavelle="cavelle",
               eostà="costà", aequisteremo="acquisteremo", eostanzia="costanzia", eognoscerete="cognoscerete", coneeputo="conceputo", cognoseiate="cognosciate", eagioni="cagioni",
               eognosciuto="cognosciuto", uecidere="uccidere", cognoseendo="cognoscendo", eognoscete="cognoscete", cerocifisso="crocifisso", accioechè="acciocchè", aleuna="alcuna",
               aleuno="alcuno", aleuni="alcuni", aleune="alcune", ciaseuno="ciascuno"),
    "fr": dict(fe="se", fa="sa", fi="si", fes="ses", fon="son", fans="sans", fous="sous", foit="soit", foient="soient", font="sont", fera="sera", feront="seront", feroit="seroit",
               feroient="seroient", fent="sent", fainte="sainte", faint="saint", fuis="suis", fur="sur", feul="seul", fens="sens", elt="est", elft="est", eft="est", ef="est", ainfi="ainsi", cft="est", fut="fut",
               fût="fût", ferveurs="ferveurs", ferveur="ferveur", aufli="aussi", juites="suites", flle="elle", flles="elles", laifent="laissent", laifant="laissant", déhors="dehors", fueur="sueur"),
    "de": dict(ih="ich", si="sich", au="an", iu="in", zn="zu", ju="in", jun="in", mih="mich", dih="dich", sih="sich", auh="auch", noh="noch", doh="doch", dur="dur", durh="durch", nah="nach", wax="war", ex="er", fich="sich", uach="nach", vou="von", uud="und", ohue="ohne", niht="nicht", iſt="ist", find="sind", fih="sich", fi="sich", fie="sie", isck="ist", fo="so", saepe="saepe"),
}

FRAKTUR = (("[gzypß]", "tz"), (r"(?<!^)(?<![ctps])h", "ch"), ("ô", "ö"), ("â", "ä"), ("ffinn", "fsinn"), ("(?<!f)finn", "sinn"))

MISREAD = (*FRAKTUR, *(("^" + a if a in "nb" else a, b) for a, b in ("nr", "sf", "fs", "fk", "un", "nu", "ce", "ec", "be", "bh", "hb", "ea", "oö", "aä", "uü", "il", "li", "vr", "rv", "xr", "bv", "vb", "tr", "ij", "ri", "do",
                                                                                           "zt", "qg", "gq", "eo", "td", "mn", "nm", "lt", "ts", "st", "jf", "db", "bd", "íi")),
           ("ff", "ss"), ("rn", "m"), ("in", "m"), ("ni", "m"), ("m", "in"), ("tt", "t"), ("fi", "si"), ("ii", "i"), ("(?<=[aeiou])ﬁ", "si"))
MISREAD_TZ = re.compile(r"((?:gegens|grunds)[aä]|(?:zus|aufs)[aä](?=[pyzß]|g$)|(?:(?:ue|ü)ber|voraus|ab|ein|fort|auseinander|entgegen|nieder)(?:ge)?se|\bgese|\ble(?=[pyzß]te|gtere|gtem))[gpyzß](?=$|e|u|t|l)")


def ligatures(s):
    """Tesseract's way of writing the ch and ck of Fraktur: "lateiniſ<hen", "griechiſ{", "zurü>"."""
    # the sch and s that open a word: "\\{<on", "\\hnell", "\\o", "\\pät"
    s = re.sub(r"(?<![^\W\d_])\\?[{<]+h?(?!h?(?:ri|or|ar))(?=[a-zäöü])|(?<![^\W\d_])\\[{<]*c?h(?=[a-zäöü])|(?<=[^\W\d_])\\c?h?(?=l)|(?<![^\W\d_])\\(?=[wlmnr])", "sch", s)
    s = re.sub(r"(?<!\S)\\i(?!\w)", "ſich", s)
    s = re.sub(r"(?<![^\W\d_])\\(?=ſ)", "", re.sub(r"(?<![^\W\d_])\\(?=[aeiouäöüpt])", "s", s))
    s = re.sub(r"ſ[<{\\](?:h\b|h(?=[a-zäöüß])|)", "sch", s)
    s = re.sub(r"(?<=[^\W\d_])[<{\\]h?|(?<!\S)[<{\\]h?(?=[a-zäöüß])", "ch", s)
    s = re.sub(r"(?<=[^\W\d_])[>}]", "ck", s).replace("ﬅ", "st")
    s = re.sub(r"ſh(?!of)", "sch", s)
    s = re.sub(r"[sſ]ch(?=[sſ]ch)", "", s)
    s = re.sub(r"ckk", "ck", re.sub(r"chch", "ch", re.sub(r"\bſi(?:ch|h)ch\b", "ſich", s)))
    s = re.sub(r"lih(?=\b|e[nmrs]?\b)|(?<=l)ih(?=[eks]\w*keit)", "lich", s)
    s = re.sub(r"\b([iI])ſ\b", r"\1st", s)
    s = re.sub(r"\bJ(?=[bcdfghklmnpqrstvwxz])", "I", s)
    return re.sub(r"[ﬀﬄ]+", "", re.sub(r"\bGu(?=oſti|osti|ade)", "Gn", re.sub(r"\bh?riſtli?(?=[ck])", "chriſtli", s)))


def ligatures_1520(s):
    """The same for a reprint in the spelling of Luther's day, where Tesseract leaves the c of ch out: "ih", "eyglih", "gebraht"."""
    s = re.sub(r"\bwil(?:<|ch)?s\b", "wilchs", re.sub(r"(?<=\w)[<{]h?", "ch", re.sub(r"ſ[{<\\]+(?:<|h)?", "ſch", s)))
    s = re.sub(r"(?<=\w)>", "ck", s)
    s = re.sub(r"[ſs]h(?=[a-zäöüúß])|(?<=[a-zäöüúß])ſh\b", "ſch", s)
    s = re.sub(r"(?<![a-zäöüß])([iIJj]|[mdſs]i|au|do|no|dur|na|eu|wil|ſol|ſul|wel|ettli|etli)h(?=s?(?![a-zäöüß]))", r"\1ch", s)
    s = re.sub(r"(?<=[ln]i)h(?=(?:s|en|e|er|em|es|enn|ſt|er[ens]?|te?n?|keyt|eyt|ns?)?(?![a-zäöüß]))", "ch", s)
    s = re.sub(r"(?<=[aeiouúü])h(?=t(?:en|enn|e|er|et|em|ig|igen|is|i?gkeyt|s|fertig\\w*)?(?![a-zäöüß]))(?<!ge(?=h))(?<!ſte(?=h))", "ch", s)
    s = re.sub(r"(?<![a-zäöüß])([sſ]pr[aeoi]|[mM]a|[bB]u|bre|ma|ſu|[gG]lei|[gG]ley|ley|rei|rey|ſwa|ſchwa|ra|bruſta|wo|bi[ſs]|ge[bm]a|ſto|ſti|[sſ]tri|brau|zei|zey|weiſſa)h(?=(?:en|enn|e|er|et|t|ſt|s|em|es)?(?![a-zäöüß]))", r"\1ch", s)
    s = re.sub(r"(?<![a-zäöüſß])[\\{<]+h?(?=[a-zäöü])", "ſch", s.replace("ﬀ", "ff"))
    for old, new in ((r"iſ}", "iſt"), (r"\bi}", "iſt"), (r"(?<=ſchma)<", "ch"), (r"(?<=f)\\(?=r)", ""), (r"\biſ\b", "iſt"), (r"\\hri}t", "ſchrift"), (r"(?<=[vV]rſ)ah|(?<=\bſ)ah\b|(?<=vorſ)ah\b", "ach"), (r"(?<=ere)h(?=t)|(?<=ley)h(?=t)|(?<=[wſ][io]l)h(?=e)|(?<=darna)h\b|(?<=\bho)h\b", "ch"),
                     (r"\bſtecht\b", "ſteht"), (r"\bgecht\b", "geht"), (r"<riſt", "chriſt"), (r"ſchtr", "ſtr"), (r"(?<=\w)}+", "f"), (r"fff", "ff"), (r"bottſchafff?", "bottſchafft"), (r"[{\\]\|", ""), (r"\bſchtu", "ſtu"), (r"\bfolch", "ſolch")):
        s = re.sub(old, new, s)
    return re.sub(r"cch", "ch", re.sub(r"\b([Kk])ne(?:<|h)t", r"\1necht", s))


FOREIGN = str.maketrans("íìîïéèêëàáãôòóûùúŸÿ", "iiiieeeeaaaöooüuuÜü")


class Mender:
    def __init__(self, language, text, long_s=False, words=""):
        self.old = set(lzma.open(DATA / f"{words}.txt.xz", "rt", encoding="utf-8").read().split()) if words else ()
        self.language = language
        self.table = TABLES[language] + (LONG_S if long_s and LONG_S[0] not in TABLES[language] else [])
        self.book = Counter(re.findall(r"[^\W\d_]+", text))
        self.changed = Counter()

    @lru_cache(None)
    def known(self, low):
        n = max(zipf_frequency(low, self.language), 3.3 if low in self.old else 0)
        for pattern, now in OLD.get(self.language, []):
            if n < 2.5 and re.search(pattern, low):
                n = max(n, zipf_frequency(re.sub(pattern, now, low), self.language) - 0.5)
        return n

    @lru_cache(None)
    def use(self, word):
        """How common a word is, from 0 to 8, counting its old spelling and, in German, compounds."""
        if self.language == "lat":
            return min(5.0, self.book[word] ** 0.5)
        low = word.lower()
        n = self.known(low)
        if n < 1.5 and self.language in ("de", "nl") and len(low) > 8:
            for i in range(4, len(low) - 3):
                a, b = low[:i], low[i:]
                parts = min(max(zipf_frequency(a, self.language), zipf_frequency(a[:-1], self.language) if a[-1] in "sn" else 0), zipf_frequency(b, self.language))
                n = max(n, parts - 1.6 if parts >= 3 else 0)
        return n

    def variants(self, word):
        """What the word may have been, with the number of misread letters."""
        seen, edge = {word: 0}, {word}
        for depth in range(1, 3 if self.language == "de" else 4):
            nxt = set()
            for w in edge:
                for bad, good in self.table:
                    at = w.find(bad)
                    while at >= 0:
                        if at == 0 and bad == "h":
                            at = w.find(bad, 1)
                            continue
                        v = w[:at] + good + w[at + len(bad):]
                        if v not in seen:
                            seen[v] = depth
                            nxt.add(v)
                        at = w.find(bad, at + 1)
            edge = nxt if len(nxt) < 1500 else set(itertools.islice(sorted(nxt), 1500))
        return seen

    @lru_cache(None)
    def word(self, word):
        core = word.replace("ſ", "s")
        low = core.lower()
        sure = CERTAIN.get(self.language, {}).get(low)
        if sure and not core.isupper():
            return sure.capitalize() if core[0].isupper() else sure
        if len(low) < 3 or not re.fullmatch(r"[^\W\d_]+", low) or core.isupper() and len(core) > 1:
            return core
        have = self.use(low)
        names = core[0].isupper() and self.language != "de"
        if self.language == "de" and have < 4.6:               # deu for den, seiuer for seiner: words too, but rare ones
            for bad, good in (("u", "n"), ("n", "u"), ("x", "r"), ("f", "s")):
                for at in (m.start() for m in re.finditer(bad, low)):
                    v = low[:at] + good + low[at + 1:]
                    if self.use(v) > max(have + 2.2, 4.2):
                        self.changed[(word, v)] += 1
                        return v[0].upper() + v[1:] if core[0].isupper() else v
        if self.language == "de" and (made := MISREAD_TZ.sub(lambda m: m[1] + "tz", low)) != low:
            self.changed[(word, made)] += 1
            return made.capitalize() if core[0].isupper() else made
        if self.language == "de" and have < 2 and len(low) > 3:  # the tz of Fraktur, a ch without its c, an umlaut
            found = max(((self.known(v), v) for bad, good in FRAKTUR for m in re.finditer(bad, low) for v in [low[:m.start()] + good + low[m.end():]]), default=(0, low))
            if found[0] >= 2.4:
                self.changed[(word, found[1])] += 1
                return found[1].capitalize() if core[0].isupper() else found[1]
        if have >= (1.5 if self.language != "de" else 1.8) and not ("f" in low and self.table[0] == LONG_S[0]) or self.book[word] >= (3 if names else 12) and self.language != "de" and not ("f" in low and self.table[0] == LONG_S[0]):
            return core
        best, score = low, have + (0.6 if have else 0)
        for v, depth in self.variants(low).items():
            if depth:
                s = self.use(v) - (0.9 if self.language == "de" else 0.75) * depth - (0.6 if names else 0)
                plain = have == 0 and v == low.replace("f", "s")            # rare, but only the long s stands in its way
                if self.use(v) >= (1.4 if plain else 2.6) and s > score + (1.2 if have else 0.2):
                    best, score = v, s
        if best == low and have < 1.5 and self.language in ("fr", "de"):          # no such word: at least no f where only a long s can stand
            best = re.sub(r"f(?=[tpqcmngbvd])", "s", re.sub(r"(?<=[aeiouyéèêî])(?:ff|fl|fj)(?=[aeiouyéèê])", "ss", low)) if self.language == "fr" else low
        if best == low and self.old and have < 1:
            best = self.near(low)
        if best == low:
            return core
        out = best[0].upper() + best[1:] if core[0].isupper() else best
        self.changed[(word, out)] += 1
        return out

    def near(self, low):
        """For a book with a list of words of its time: the word that one misread letter hides, though it is a rare one."""
        found = {v for bad, good in MISREAD for m in re.finditer(bad, low) for v in [low[:m.start()] + good + low[m.end():]]}
        value = {v: self.known(v) + min(self.book[v], 20) / 10 for v in found if self.known(v) >= 1.5}
        return max(value, key=value.get, default=low)

    @lru_cache(None)
    def torn(self, a, b):
        return not a.isupper() and self.use(a + b) >= 2.6 and min(self.use(a), self.use(b)) < 2.4

    def text(self, s):
        if self.language in ("en", "nl"):                  # "abso lutely": the hyphen of a line's end was not read
            s = re.sub(r"\b([^\W\d_]{2,}) (?=([a-zà-ÿ]{2,})\b)", lambda m: m[1] if self.torn(m[1], m[2]) else m[0], s)
        if self.language == "fr":                           # an italic "&"
            s = re.sub(r"[€Ç©](?:[\dZS&?]|(?=\s))\??", "&", s)
        if self.language == "nl":
            s = re.sub(r"(?<=[A-Za-z])\\+j|(?<=[a-z])\\+(?=[nk]\b)|(?<=[a-z])\^j?(?=\b|[nk]\b)|(?<=h)\\+i\b", "ij", s)
        if self.language == "de":
            s = ligatures(s)
            if self.old:
                s = s.translate(FOREIGN)
            s = re.sub(r"(?i)\b(de[nrms]|die|das|dieser?|diesen|ihren?|seinen?|[iaz]m|zum|zur|beiden|unseren) legte(?=[nr]?\b)", r"\1 letzte", s)
        if self.language == "fr":
            s = re.sub(r"\bfoi[ -]+(?=même)", "soi-", s)
        return re.sub(r"[^\W\d_]+", lambda m: self.word(m[0]) if len(m[0]) > 5 or s[m.end():m.end() + 1] != "." or m[0].lower() in CERTAIN.get(self.language, {}) else m[0].replace("ſ", "s"), s)


def umlauts(text):
    """German typed with ae, oe and ue, as it is written."""
    def word(m):
        w = made = m[0]
        for a, b in (("ae", "ä"), ("oe", "ö"), ("ue", "ü"), ("Ae", "Ä"), ("Oe", "Ö"), ("Ue", "Ü")):
            for _ in range(made.count(a)):
                made = re.sub(rf"(?<![qQ{'aeäAE' if b in 'üÜ' else ''}]){a}", b, made)
        return made if zipf_frequency(made, "de") >= zipf_frequency(w, "de") else w
    return re.sub(r"\b\w*[aouAOU]e\w*", word, text)


# The large first letter of a chapter is often lost or misread: what the rest of the word most likely belonged to.
INITIALS = {"HE": "THE", "HEN": "WHEN", "HIS": "THIS", "HERE": "THERE", "HAT": "WHAT", "HO": "WHO", "HY": "WHY", "N": "IN", "T": "IT", "F": "IF", "S": "AS", "E": "WE", "ND": "AND", "O": "SO",
            "ET": "LET", "OW": "HOW", "VERY": "EVERY", "HILE": "WHILE", "HESE": "THESE", "HOSE": "THOSE", "OD": "GOD", "UT": "BUT", "UR": "OUR"}


# "THE" in small capitals, as it was read
SMALL_CAPITALS = {**dict.fromkeys(("Tue", "Tre", "Tux", "Tur", "Tne", "Tus"), "The"), "Tuis": "This", "Turs": "This", "Tuere": "There", "Tuat": "That", "Tuey": "They",
                  "Wuen": "When", "Wuat": "What", "Wuo": "Who", "Wuile": "While", "Tuose": "Those", "Tuese": "These"}


def initial(paragraph):
    """The opening of an English chapter with its first word made whole."""
    if (m := re.match(r"(\w+) (?=[a-z])", paragraph)) and m[1] in SMALL_CAPITALS:
        return f"{SMALL_CAPITALS[m[1]]} {paragraph[m.end():]}"
    p = re.sub(r"(?:(?<=\s)|^)[\^*=~■|<>\\_©-]+\s", "", paragraph)
    m = re.match(r"\W*(?:[^\W\d_]{0,2}[\W_]*)??([^\W\d_][^\s\w,.;:!?'’]*(?:[^\W\d_][\^*=~]*)*)(?=\s+(\S+))", p) if not re.match(r"[\W_]*[\"“‘'(]", p) else None
    if not m or m.end() > 20:
        return paragraph
    whole = re.sub(r"[\W_]", "", p[:m.end()])
    tail = re.search(r"[A-ZÀ-Þ]+$", whole)
    if not tail or whole in ("I", "A") or re.match(r"[A-Z]\.", p):
        return paragraph
    after, tail = m[2], tail[0]
    for n in range(0, min(3, len(tail))):
        w = tail[n:]
        full = INITIALS.get(w)
        if w == "HE" and re.match(r"(?i)(who|is|was|has|had|that|will|shall|did|does|came|said)\b", after):
            full = w
        if not full and len(w) > 1 and zipf_frequency(w.lower(), "en") >= 3.3:
            full = w if n == 0 else None
        if not full and len(w) > 2:
            full = max((c + w for c in "ABCDEFGHIJKLMNOPQRSTUVWY"), key=lambda v: zipf_frequency(v.lower(), "en"))
            full = full if zipf_frequency(full.lower(), "en") >= 4 else None
        if full:
            return (full if len(after) > 1 and after.isupper() else full.capitalize()) + p[m.end():]
    return paragraph
