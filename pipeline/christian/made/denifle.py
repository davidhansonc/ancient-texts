"""
Writes data/geistliche-armuth.txt.xz: Das Buch von geistlicher Armuth, out of the reading of H. S. Denifle's edition (Munich 1877).

    python3 denifle.py SCANS

SCANS: the folder with 11359304bsb.tsv.xz.
"""
import lzma
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import catalogue  # noqa: E402
from frequent import Frequent  # noqa: E402

PAIRS = [("ú", "ü"), ("cin", "ein"), ("c", "e"), ("e", "c"), ("f", "s"), ("i", "t"), ("iu", "in"), ("n", "u"), ("u", "n"), ("0", "o"), ("h", "ch"), ("ih", "ich"), ("oh", "och"), ("ah", "ach"), ("lh", "lch"), ("a", "u"), ("rt", "ri"), ("t", "i"), ("l", "t"), ("t", "l"), ("v", "b"), ("b", "h"), ("h", "b"), ("ghe", "gne")]


def tidy(p):
    p = p.replace("ſ", "s").replace("ı", "i")
    p = re.sub(r"\S*(?:MUENCHEN|LIOTHMEK|BIBLIOTHEK|STAATS|CRISCH)\S*", "", p)
    p = re.sub(r"(?:^| )[a-zA-Z£|¡]{0,2}\.? ?i{1,2}[.,] \d+(?:[—.-]+(?:I|\d)+)?[.,]*(?= )", " ", p)      # the head of the page
    p = re.sub(r"^\W*(?:[a-zA-Z£C]\W? )?(?=\(?\d+\) )", "", p)
    p = re.sub(r"^(\d+\))", r"(\1", p)
    p = re.sub(r"üú|úü|üü|úú", "ü", re.sub(r"ôö|öô|méö|môh", lambda m: "môh" if m[0] == "môh" else "ô", p))
    p = re.sub(r"\b[AQU][uü]u?\b\.?(?= m[oôöüé]+[hß]?te)", "Nu", re.sub(r"\bUu\.", "Nu", p))
    p = re.sub(r" [|_~°©*»«>]+(?= )| \d0?\d?(?= [a-zäöüúûôâé])|(?<=[a-z]) [b-hj-np-z](?= [a-zäöüúûô])", "", p)
    for a, b in ((r" ?2(?=[“”\"/+])[/+]?|2[/+](?= )| \+(?=“)", "?"), (r"(?:#|\b[sSß])0(?= )", "so"), (r"\b0b\b", "ob"), (r"\bcin(?=e?[rnms]?\b)", "ein"), (r"\bZie(?=r? )", "Hie"), (r"\bFin(?=e?[rn]? )", "Ein"), (r"\b(?:LE|L|£|LL)s(?= )", "Es"), (r"\bAu(?= m)", "Nu"),
                 (r"\bsri(?=e?s?\b)", "fri"), (r"\bfomen\b", "komen"), (r"(?<=[a-zü,] )Z(?=[üûùúŸo]\w*\b)|\bZ[zZ](?=[üûùúŸ])", "z"), (r"zŸ", "zü"), (r" (?:ZO|\(z\)|-|ß)(?= [a-z])", ""), (r"’(?= )", ""), (r"\)(?=er\b)", "")):
        p = re.sub(a, b, p)
    p = re.sub(r"(?<=[a-züúûô])- (?=[a-zü])", "", p)
    p = re.sub(r"\s+(?=[,.;:?])", "", p)
    return " ".join(p.split())


def main(root):
    text = catalogue.Text("11359304bsb", chapters="tauler-armuth", language="de", reread=True, early=True, numbered=True, file="x")
    chapters = [(c.label, [tidy(p) for p in c.paragraphs]) for c in catalogue.read(text, Path(root))]
    signs = str.maketrans("úûùüôöòóâäáàéèêîíìÚÛÜÔÖ", "uuuuooooaaaaeeeiiiUUUOO")
    own = Frequent([p for _, ps in chapters for p in ps], PAIRS, signs)
    lines = ["## armuth\ted. H. S. Denifle, Munich 1877"]
    for label, ps in chapters:
        lines += [f"# {label}", *(own.text(p) for p in ps if re.search(r"\w{3}", p))]
    lines[2] = re.sub(r"^E RS", "Dis", lines[2])
    print(len(chapters), sum(map(len, lines)), "words put right:", own.changed)
    (HERE.parent / "data/geistliche-armuth.txt.xz").write_bytes(lzma.compress("\n".join(lines).encode() + b"\n", preset=9))


if __name__ == "__main__":
    main(*sys.argv[1:])
