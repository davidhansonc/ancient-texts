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
          ("p", "tz", 1.6), ("z", "j", 1.8), ("q", "g", 1.5), ("sch", "s", 1.8), ("s", "sch", 1.8), ("ck", "ch", 1.8), ("ch", "ck", 2), ("chch", "ch", .2), ("ú", "ü", .1), ("nn", "un", 1.8), ("un", "nn", 1.9), ("t", "tt", 2.2), ("cch", "ch", .8)]


def plain(text):
    """One line as it was read, with the ligatures written out and without marks that this print does not have."""
    text = "".join(c for c in unicodedata.normalize("NFD", ligatures(text)) if c not in "\u0300\u0301\u0302\u0303\u030a" or c == "\u030a")
    return unicodedata.normalize("NFC", text).replace("ſ", "s")


class Reader:
    def __init__(self):
        with lzma.open(FILE, "rt", encoding="utf-8") as f:
            self.count = {w: int(n) for w, n in (row.split() for row in f)}

    def weight(self, w):
        return log(self.count.get(w, 0) + .2)

    @lru_cache(None)
    def word(self, w):
        low = w.lower()
        if len(low) < 2 or w.isupper():
            return w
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
        return WORD.sub(lambda m: self.word(m[0]), p)


def main():
    count = Counter()
    for path in sorted(Path(sys.argv[1]).glob("*werke*.tsv.xz")) + sorted(Path(sys.argv[1]).glob("dmartinlutherswe*.tsv.xz")):
        book = scan.reread(path)
        scan.take_off_apparatus(book)
        scan.take_off_numbers(book)
        for p in book[20:]:
            text = "\n".join(plain(x.text) for x in p.lines)
            text = re.sub(r"(\w)[-¬]\n(?=[a-zäöü])", r"\1", text)
            count.update(w.lower() for w in WORD.findall(text))
        print(path.name, len(count), flush=True)
    with lzma.open(FILE, "wt", encoding="utf-8", preset=9) as f:
        f.writelines(f"{w} {n}\n" for w, n in sorted(count.items()) if n > 2)


if __name__ == "__main__":
    main()
