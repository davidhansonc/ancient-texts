"""
Luther as the Weimar edition prints him, in the spelling of his day.

    python weimar.py SCANS          SCANS holds the readings <item>.tsv.xz of the volumes

The machine reads this Fraktur well but for a few letters: a ch without its c ("sprah", "niht"), k as f, long s as f or j. No
dictionary knows words like "vleissig" or "yhn"; the volumes themselves do: a word that the whole edition writes many times more
often, and that differs by just such a letter, is the word meant. This writes data/weimar-words.txt.xz, the words and how often
they stand, which `Reader` uses.
"""
import lzma
import re
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from math import log
from pathlib import Path

import scan
from repair import ligatures

FILE = Path(__file__).resolve().parent / "data" / "weimar-words.txt.xz"
WORD = re.compile(r"[^\W\d_]+")
# (read, printed, how unlikely)
SHAPES = [("h", "ch", .5), ("f", "k", 1.3), ("j", "s", 1.3), ("f", "s", 1.2), ("s", "f", 1.8), ("dck", "ck", .3), ("d", "ck", 1.9), ("ß", "tz", .8), ("b", "h", 1.8), ("h", "b", 1.8), ("n", "u", 1.6), ("u", "n", 1.6), ("e", "c", 1.8),
          ("c", "e", 1.6), ("x", "r", 1), ("r", "x", 2), ("v", "r", 1.8), ("r", "v", 1.8), ("i", "l", 1.8), ("l", "i", 1.8), ("t", "k", 1.7), ("k", "t", 1.9), ("l", "t", 1.8), ("t", "l", 2), ("ii", "ü", 1.2), ("m", "w", 2), ("w", "m", 2),
          ("in", "m", 1.7), ("m", "in", 1.9), ("rn", "m", 1.7), ("ni", "m", 1.8), ("b", "d", 1.9), ("d", "b", 1.9), ("y", "h", 1.8), ("o", "e", 1.8), ("e", "o", 2), ("a", "u", 2.2), ("u", "a", 2.2), ("g", "tz", 1.8), ("z", "tz", 2),
          ("p", "tz", 1.6), ("z", "j", 1.8), ("q", "g", 1.5), ("sch", "s", 1.8), ("s", "sch", 1.8), ("ck", "ch", 1.8), ("ch", "ck", 2), ("chch", "ch", .2), ("ú", "ü", .1), ("uü", "ü", .1), ("üu", "ü", .1), ("öo", "ö", .1), ("oö", "ö", .1), ("b", "tz", 1.6), ("nn", "un", 1.8), ("un", "nn", 1.9), ("t", "tt", 2.2), ("cch", "ch", .8)]

LOST_C = {w.replace("ch", "h"): w for w in "ich dich mich sich euch auch doch noch nach nicht nichts durch recht solch solchs solche solchen solcher solches sprach sprich spricht reich gleich hoch etlich etliche welch welche welchen welcher welches macht rechte rechten rechter "
          "iglich iglicher christlich göttlich geistlich leiblich endlich lachen sache sachen fleisch menschlich".split()} | {"ex": "er", "dex": "der", "wix": "wir", "mix": "mir", "vox": "vor", "fux": "fur", "dix": "dir", "nux": "nur", "iſ": "ist"}

KEPT = set("dein alte altes ader schein scheinen kamen wert wachen wehr ans aufs sand lieder vorn weihen zeihen tob baden weinen luft bann wogen sahe bette lage geschieht wirft hut leid zagen loben "
           "sahen fegen lage feder feind feld fest fall fallen fehl hub fund sund bar bald halt recht recke tage tag tagen hang rang mund wund rede reden".split())
FINE = r"(?i)\b(gar|so|ein|eine|einen|einer|gantz|ganß|seer|h[uü]bsch|wol|das|ist|auch|und|es|sich|viel|zu)(\W+)(fein(?:e[nrsm]?)?)\b"      # "fein" is a word, but more often "sein" misread


def plain(text):
    """One line as it was read, with the ligatures written out and without marks that this print does not have."""
    text = "".join(c for c in unicodedata.normalize("NFD", ligatures(text)) if c not in "\u0300\u0301\u0302\u0303\u030a" or c == "\u030a")
    return unicodedata.normalize("NFC", text).replace("ſ", "s")


LATIN = set("et est non quod ut ad qui quae cum sed de sunt hoc esse per ex si nec enim vel quia autem nos eum eius deus dei christus fides fidem omnia sic ergo ab aut quam".split())
GERMAN = set("und die das der den dem ist ynn nicht nit zu wyr wir er es eyn ein des sich auch so wie sie als von auff mit yhr hat denn da mus sein seyn".split())


def without_latin(book):
    """Where notes taken in Latin stand over the German print of the same sermon, only the German."""
    for p in book:
        marks = [sum((w in GERMAN) - (w in LATIN) for w in WORD.findall(plain(x.text).lower())) for x in p.lines]
        best = min(range(len(marks) + 1), key=lambda k: sum(marks[:k]) - sum(marks[k:]))
        if sum(marks[:best]) < 0:
            p.lines = p.lines[best:]


STRAY = [(r"\s?/s0\]", ""), (r"(?<= )\[(?=[a-z]{2,}(?![^\[\]]{0,60}\]))", "l"),
         (r"\s*\[[^\]a-zäöü]{0,3}[CLXVIJTYO][^\]a-zäöü]{0,12}\]\W?\s*", " "),                                    # leaves of the first print
         (r"(?:Epistel|E[vu]angelium) am [^.]{5,60}\. \d?[^\d]{0,12}[\d\W]{4,24}\d(?= )", ""),                    # the line over the page
         (r"(?:\b[ry7] )?\bzu \d+(?:/\d+)? [A-Z][^.?!]{3,90}[.?!](?: [ry71]{1,2}\b)?", ""),                       # glosses of the margin, told at the foot
         (r"(\w)- (?:[A-Z\d]{1,2} )?(?=[a-zäöü])(?!(?:und|oder)\b)", r"\1"),
         (r"(?<=[a-zäöüß,;]) (?:5|10|15|20|25|30|35|40)(?= [a-zäöü])", ""),
         (r"\s*[|\\®°*©]+\s*(?=\w)", " "), (r"\s*[|\\®°©]+", ""), (r"  +", " ")]


def tidy(p):
    for pattern, new in STRAY:
        p = re.sub(pattern, new, p)
    return p.strip()


class Reader:
    def __init__(self):
        with lzma.open(FILE, "rt", encoding="utf-8") as f:
            self.count = {w: int(n) for w, n in (row.split() for row in f)}

    def weight(self, w):
        return log(self.count.get(w, 0) + .2)

    @lru_cache(None)
    def word(self, w):
        low = w.lower()
        if len(low) < 2 or w.isupper() or low in KEPT:
            return w
        if low in LOST_C:
            return LOST_C[low].capitalize() if w[0].isupper() else LOST_C[low]
        have, found = self.weight(low), {}
        edge = {low: 0}
        for _ in range(2):
            more = {}
            for x, cost in edge.items():
                for bad, good, price in SHAPES:
                    at = x.find(bad)
                    while at >= 0:
                        if not (bad == "h" and (at == 0 or x[at - 1] in "c" or good == "ch" and x[at - 1] in "stp")):
                            y = x[:at] + good + x[at + len(bad):]
                            if cost + price < min(more.get(y, 9), found.get(y, 9)):
                                more[y] = cost + price
                        at = x.find(bad, at + 1)
            for y, cost in more.items():
                if y != low and y in self.count:
                    found[y] = min(cost, found.get(y, 9))
            edge = more
        if not found:
            return w
        best = max(found, key=lambda y: self.weight(y) - 1.4 * found[y])
        if self.weight(best) - 1.4 * found[best] <= max(have, 0) + (0 if len(low) > 3 else .8):
            return w
        return best[0].upper() + best[1:] if w[0].isupper() else best

    def text(self, p):
        p = re.sub(FINE, lambda m: f"{m[1]}{m[2]}{m[3][0]}\ue000{m[3][1:]}", tidy(p))
        return WORD.sub(lambda m: self.word(m[0]), p).replace("\ue000", "")


def words(path):
    """How often each word stands in a volume."""
    book = scan.reread(path)
    scan.take_off_apparatus(book)
    scan.take_off_numbers(book)
    count = Counter()
    for p in book[20:]:
        text = "\n".join(plain(x.text) for x in p.lines)
        count.update(w.lower() for w in WORD.findall(re.sub(r"(\w)[-¬]\n(?=[a-zäöü])", r"\1", text)))
    return count


def main():
    volumes = sorted(Path(sys.argv[1]).glob("*werke*.tsv.xz")) + sorted(Path(sys.argv[1]).glob("dmartinlutherswe*.tsv.xz"))
    with ProcessPoolExecutor(3) as pool:
        count = sum(pool.map(words, volumes), Counter())
    with lzma.open(FILE, "wt", encoding="utf-8", preset=9) as f:
        f.writelines(f"{w} {n}\n" for w, n in sorted(count.items()) if n > 2)


if __name__ == "__main__":
    main()
