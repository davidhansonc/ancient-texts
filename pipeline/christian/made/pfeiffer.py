"""
Writes data/eckhart-german.txt.xz: Meister Eckhart in Middle High German, out of the reading of Franz Pfeiffer's edition of 1857.

    python3 pfeiffer.py SCANS

SCANS: the folder with deutschemystiker02pfei.tsv.xz. The reading takes the circumflex of the edition for one of a dozen other signs, and the
numbers of the lines get in between the words.
"""
import collections
import lzma
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
import catalogue  # noqa: E402

LONG = {"â": "âåàáãāă", "ê": "êèéëēĕ", "î": "îìíïīĩıĭ", "ô": "ôòóõðōŏ", "û": "ûùúůūŭũ"}
SIGNS = {c: k for k, cs in LONG.items() for c in cs} | {c.upper(): k.upper() for k, cs in LONG.items() for c in cs if c != "ı"}
SIGNS["ı"] = "i"
LATIN = [(r"^\W*(?:Mum|Dum) medium sit?l?entium", "Dum medium silentium"), (r"^\W*Flt cum", "Et cum"), (r"^\W*feus char", "Deus char"), (r"^\W*Tntravit", "Intravit"), (r"^10 v idete, quatem", "Videte, qualem"), (r"^Mogses", "Moyses"), (r"^Mutier", "Mulier"),
         (r"^fn ", "In "), (r"^Surrezit", "Surrexit"), (r"^Ft ", "Et "), (r"^JMis", "Mis"), (r"dizit", "dixit"), (r"^Fxivi", "Exivi"), (r"^F ?[ae]pedit", "Expedit"), (r"^F xpedit", "Expedit"), (r"^IVotite", "Nolite"), (r"^Fuge", "Euge"), (r"^Fgredietur", "Egredietur"), (r"^uis puer", "Quis puer"),
         (r"^Manette", "Manete"), (r"^gitur", "Igitur"), (r"^I \}itectus|^Titectus", "Dilectus"), (r"^Jn occ", "In occ"), (r"^\W*[ËE]n diebus", "In diebus"), (r"^Ftizabeth impt", "Elizabeth impl"), (r"^FE zhibite", "Exhibite"), (r"^Err?atis enim", "Eratis enim"), (r"^ui audit", "Qui audit"),
         (r"^ARenov", "Renov"), (r"^Fa ipso et per ipsum ei in ipso suni", "Ex ipso et per ipsum et in ipso sunt"), (r"^Bin ", "Ein "), (r"^[fF]ch ", "Ich "), (r"^Piem", "Dem"), (r"^Want Johannes", "Sant Johannes"), (r"^Heæc|^Hac est vita", "Haec est vita"), (r"^Sint [ûu]f", "Stant ûf"), (r"^d+[oô] ", "Dô "), (r"^Swer", "Swer")]


def signs(t):
    t = "".join(SIGNS.get(c, c) for c in t)
    t = re.sub(r"([âêîôû])[aeiou](?=\1)|([âêîôû])\2+", lambda m: m[1] or m[2], t)
    for long, short in zip("âêîôû", "aeiou"):                                  # one vowel read twice
        t = re.sub(rf"{long}{short}(?![eiou])|(?<![aeioug]){short}{long}", long, t)
    return t


def main(root):
    out, count = {}, collections.Counter()
    for key, chapters in (("predigten", "eckhart-predigten"), ("traktate", "eckhart-traktate")):
        text = catalogue.Text("deutschemystiker02pfei", chapters=chapters, language="lat", reread=True, numbered=True, file="x")
        out[key] = [(c.label, [signs(p) for p in c.paragraphs]) for c in catalogue.read(text, Path(root))]
        count.update(w for _, ps in out[key] for p in ps for w in re.findall(r"[^\W\d_]+", p))
    bare = collections.defaultdict(collections.Counter)                       # the spellings that differ in their signs only
    plain = str.maketrans("âêîôû", "aeiou")
    for w, n in count.items():
        bare[w.translate(plain)][w] += n

    # letters that are taken for each other, and how a rare word becomes a common one
    pairs = [("y", "v"), ("y", "u"), ("bb", "hh"), ("scb", "sch"), ("si", "st"), ("eu", "en"), ("rt", "ri"), ("ti", "tt"), ("jn", "in"), ("cb", "ch"), ("zz", "zz"), ("j", "i"), ("rc", "re"), ("fl", "ft"), ("li", "ti"), ("yv", "v"), ("ce", "œ"), ("æœ", "œ"), ("ææ", "æ"), ("hœh", "hœh"), ("ii", "u"), ("f", "t"), ("i", "t"), ("t", "l"), ("l", "t"), ("il", "ll"), ("n", "u"), ("u", "n"), ("e", "c"), ("c", "e"), ("ò", "ô"), ("h", "b"), ("b", "h"), ("uů", "u"), ("ì", "î"), ("i", "l"), ("hħ", "h"), ("m", "in"), ("d", "cl"),
             ("yy", "w"), ("w", "vv"), ("hæœ", "hœ"), ("œæ", "œ"), ("ft", "ff"), ("rn", "m"), ("bh", "h"), ("bh", "b"), ("ei", "et"), ("ai", "al"), ("k", "h"), ("s", "f"), ("f", "s"), ("ui", "ni"), ("ü", "ii"), ("miü", "mü"), ("ą", "a"), ("ł", "ì")]

    def word(m):
        w = m[0]
        best = bare[w.translate(plain)].most_common(1)
        if best and best[0][1] > 8 * count[w] and best[0][1] > 4:
            return best[0][0]
        if len(w) < 3 or count[w] > 60:
            return w
        found = []
        for a, b in pairs:
            for i in (x.start() for x in re.finditer(re.escape(a), w)):
                n = w[:i] + b + w[i + len(a):]
                if count[n] >= (12 if count[w] < 3 and len(w) > 3 else 30 * count[w]) and count[n] >= 6:
                    found.append((count[n], n))
        if not found and not w.isupper() and re.search("[a-z][A-Z]", w) and count[w.lower()] > 5:
            return w.lower()
        return max(found)[1] if found else w

    lines, changed = [], 0
    for key, chapters in out.items():
        lines.append(f"## {key}\ted. Franz Pfeiffer, Leipzig 1857")
        for label, ps in chapters:
            lines.append(f"# {label}")
            for i, p in enumerate(ps):
                p = re.sub(r"^\W?\d{1,2} (?=\W?[A-ZÂÊÎÔÛ])(?!\d)", "", p) if i == 0 else p
                p = re.sub(r"(?<=[a-zâêîôû,]) \d0?5?(?= [a-zâêîôû])|(?<=[a-z,]) [135]?[05](?= [a-z])", "", p)
                if i == 0:
                    for a, b in LATIN:
                        p = re.sub(a, b, p)
                p = re.sub(r"^\W+(?=[A-ZÂÊÎÔÛ])| [*|\\~](?= )", "", p)
                q = re.sub(r"[^\W\d_]+", word, p)
                changed += sum(a != b for a, b in zip(p.split(), q.split()))
                lines.append(q)
        print(key, len(chapters), sum(len(p) for _, ps in chapters for p in ps))
    print("words put right:", changed)
    (HERE.parent / "data/eckhart-german.txt.xz").write_bytes(lzma.compress("\n".join(lines).encode() + b"\n", preset=9))


if __name__ == "__main__":
    main(*sys.argv[1:])
