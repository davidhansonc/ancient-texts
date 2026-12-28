"""
The Latin of Anselm, Bernard of Clairvaux and Hugh of St. Victor out of the typed volumes of Migne's Patrologia Latina (PL 158, 175, 176, 182,
183; Fabio3rs/BibliothecaPatristica): data/medieval-latin.txt.xz, one work after another.

    python made/migne_works.py BibliothecaPatristica/teste words.pkl [KEY]

words.pkl: (one, two), how often words and pairs of words occur in clean Latin texts.
"""
import lzma
import pickle
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import migne                                                             # noqa: E402
import migne_pages as pages                                              # noqa: E402
from latin import Latin, plain                                           # noqa: E402

ROMAN = "I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII".split()
CAP = r"CAP(?:UT\b|\.)"


def sacraments(book, *starts):
    """The parts of a book of Hugh's De sacramentis; starts: their pages, and the page of the end."""
    numbers = "PRIMA SECUNDA TERTIA QUARTA QUINTA SEXTA SEPTIMA OCTAVA NONA DECIMA UNDECIMA DUODECIMA TERTIA.DECIMA QUARTA.DECIMA QUINTA.DECIMA SEXTA.DECIMA SEPTIMA.DECIMA (?:DUODEVIGESIMA|OCTAVA.DECIMA)".split()
    ends = [rf"^PARS {n}" for n in numbers[1:len(starts) - 1]] + ["^Explicit liber primus|^INCIPIT PROLOGUS SEC|^DE ARCA NOE MORALI"]
    return [(f"Liber {book} · Pars {roman}", a, b, rf"^PARS {n}", end, CAP) for roman, n, a, b, end in zip(ROMAN + ["XVIII"], numbers, starts, starts[1:], ends)]


# (key, volume, parts), a part: (name, first page, last page, the heading it begins after, the line it ends at, the word of its chapters)
TREATISES = [
    ("anselm.monologion", 158, [("", 81, 122, "MONOLOGIUM", "^PROSLOGION", "CAPUT")]),
    ("anselm.proslogion", 158, [("", 122, 131, "^PROSLOGION$", "^LIBER PRO INSIPIENTE", "CAPUT")]),
    ("anselm.gaunilo", 158, [("Liber pro insipiente", 131, 134, "^LIBER PRO INSIPIENTE", "^LIBER APOLOGETICUS", ""), ("Liber apologeticus", 134, 140, "^LIBER APOLOGETICUS", "^LIBER$|^MONITUM|DE FIDE TRINITATIS", "CAPUT")]),
    ("anselm.trinitate", 158, [("", 140, 153, "^41 PR", "^LIBER$", "CAPUT")]),
    ("anselm.processione", 158, [("", 153, 173, "PROLOGUS", "^DIALOGUS", "CAPUT")]),
    ("anselm.casu", 158, [("", 173, 190, "DE CASU DIABOLI", "^PRÆFATIO", "CAPUT")]),
    ("anselm.cur-deus-homo", 158, [("Præfatio", 190, 191, "^PRÆFATIO", "^LIBER PRIMUS", ""), ("Liber I", 191, 210, "^LIBER PRIMUS", "^LIBER SECUNDUS", "CAPUT"), ("Liber II", 210, 226, "^LIBER SECUNDUS", "^LIBER$", "CAPUT")]),
    ("anselm.conceptu", 158, [("", 226, 244, "^97 PR", "^DIALOGUS DE VER", "CAPUT")]),
    ("anselm.veritate", 158, [("", 244, 254, "^100 PR", "^LIBER$", "CAPUT")]),
    ("anselm.arbitrio", 158, [("", 254, 264, "^LIBER$", "^TRACTATUS", "CAPUT")]),
    ("anselm.concordia", 158, [("Quæstio I", 264, 270, r"^123 QU", r"^QUÆSTIO II\.", "CAPUT"), ("Quæstio II", 270, 271, r"^QUÆSTIO II\.", r"^QUAESTIO III\.", "CAPUT"),
                               ("Quæstio III", 271, 281, r"^QUAESTIO III\.", r"^S\. ANSELMUS$", "CAPUT")]),
    ("anselm.grammatico", 158, [("", 291, 301, "^DIALOGUS", "^LIBER$", "CAPUT")]),
    ("anselm.meditations", 158, [("", 365, 421, "^202 PROLOGUS", r"^MEDITATIO\W*$", "MEDITATIO")]),
    ("bernard.consideratione", 182, [("Prologus", 369, 369, "PROLOGUS", "^LIBER PRIMUS", ""), ("Liber I", 369, 376, "^LIBER PRIMUS", "^LIBER SECUNDUS", "CAPUT"), ("Liber II", 374, 384, "^LIBER SECUNDUS", "^LIBER TERTIUS", "CAPUT"),
                                     ("Liber III", 384, 392, "^LIBER TERTIUS", "^LIBER QUARTUS", "CAPUT"), ("Liber IV", 390, 399, "^LIBER QUARTUS", "^LIBER QUINTUS", "CAPUT"), ("Liber V", 399, 410, "^LIBER QUINTUS", "^461 PROL", "CAPUT")]),
    ("bernard.moribus", 182, [("", 410, 422, "^461 PROL", "^478 CAPUT", "CAPUT")]),
    ("bernard.clericos", 182, [("", 422, 435, "^478 CAPUT", "^500 EPIST", "CAPUT")]),
    ("bernard.praecepto", 182, [("", 435, 454, "^500 EPIST", "MONITUM|^527 CAPUT", "CAPUT")]),
    ("bernard.apologia", 182, [("", 453, 466, "", "^544 PROL", "CAPUT")]),
    ("bernard.laude", 182, [("", 466, 476, "^544 PROL", "^559 PR", "CAPUT")]),
    ("bernard.gradibus", 182, [("", 476, 492, "^559 PR", "^584 PR", "CAPUT")]),
    ("bernard.diligendo", 182, [("", 492, 506, "^584 PR", "^S. BERNARDI ABBATIS$", "CAPUT")]),
    ("bernard.gratia", 182, [("", 506, 521, "^603 PR", "^625 PR", "CAPUT")]),
    ("bernard.baptismo", 182, [("", 521, 532, "^625 PR", "^644 PR", "CAPUT")]),
    ("bernard.abaelardi", 182, [("", 532, 542, "^644 PR", "^LIBER$", "CAPUT")]),
    ("bernard.malachias", 182, [("", 542, 571, "^658 PR", "^APPENDIX", "CAPUT")]),
    ("bernard.epistolae", 182, [("", 50, 345, "", "^NOMINUM", "EPISTOLA")]),
    ("hugh.sacramentis", 176, [("Liber I · Prologus", 97, 99, "^PROLOGUS$", "^INCIPIT LIBER PRIMUS", "")] + sacraments("I", 99, 108, 114, 122, 128, 137, 149, 158, 164, 169, 177, 179, 187)
     + [("Liber II · Prologus", 187, 188, "^INCIPIT PROLOGUS SEC", "PARTES SUNT", "")] + sacraments("II", 191, 213, 216, 222, 225, 226, 235, 236, 241, 244, 245, 265, 268, 280, 294, 295, 304, 308, 314)),
    ("hugh.arca-morali", 176, [("Prologus", 314, 315, "^PROLOGUS", "^LIBER PRIMUS", ""), ("Liber I", 315, 323, "^LIBER PRIMUS", "^LIBER SECUNDUS", CAP), ("Liber II", 323, 328, "^LIBER SECUNDUS", "^LIBER TERTIUS", CAP),
                               ("Liber III", 328, 337, "^LIBER TERTIUS", "^LIBER QUARTUS", CAP), ("Liber IV", 337, 346, "^LIBER QUARTUS", r"^DE ARCA NOE MYSTICA\.$", CAP)]),
    ("hugh.arca-mystica", 176, [("", 346, 357, r"^DE ARCA NOE MYSTICA\.$", "^DE VANITATE", CAP)]),
    ("hugh.vanitate", 176, [("Liber I", 357, 361, "^LIBER PRIMUS", "^LIBER SECUNDUS", ""), ("Liber II", 361, 366, "^LIBER SECUNDUS", "^LIBER TERTIUS", ""),
                            ("Liber III", 366, 370, "^LIBER TERTIUS", "^LIBER QUARTUS", ""), ("Liber IV", 370, 375, "^LIBER QUARTUS", "^ERUDITIONIS", "")]),
    ("hugh.virginitate", 176, [("", 434, 443, "LIBELLUS EPISTOLARIS", "^DE MODO DICENDI", CAP)]),
    ("hugh.dicendi", 176, [("De modo dicendi et meditandi", 443, 446, "^LIBELLUS", "ALCUINUS", "")]),
    ("hugh.novitiorum", 176, [("", 468, 481, "^PROLOGUS", "^PROLOGUS", CAP)]),
    ("hugh.laude-charitatis", 176, [("De laude charitatis", 491, 494, "^DE LAUDE CHARITATIS", "^DE MODO ORANDI", "")]),
    ("hugh.modo-orandi", 176, [("", 494, 499, "^PROLOGUS", "^DE AMORE SPONSI", CAP)]),
    ("hugh.amore-sponsi", 176, [("De amore sponsi ad sponsam", 499, 504, "^DE AMORE SPONSI", "^DE FRUCTIBUS CARNIS", "")]),
    ("hugh.ecclesiasten", 175, [("", 145, 220, "^PRAEFATIO", "ADNOTATI|^EXPLANATIO|IN THRENOS", "HOMILIA")]),
    ("bernard.cantica", 183, [("", 396, 615, "NUMERO", "^INDEX", "SERMO")]),
    ("bernard.diversis", 183, [("", 275, 385, "SERMONES DE DIVERSIS", "PARABOLA I", "SERMO")]),
]


def occasions():
    """Bernard's sermons on the seasons and on the saints: [(page, pattern of the heading, label)]."""
    out = []

    def add(name, *at, first=1):
        out.extend((page, rf"^\W*(\d+\S*\s+)?S\s*ERMO\s+{ROMAN[n - 1]}\b", f"{name}, sermo {ROMAN[n - 1]}:") for n, page in enumerate(at, first) if page)

    def one(page, name, pattern=r"^\W*(\d+\s+)?(IN .*|DE S.*)?SERMO\W*(UNICUS)?\W*(\(\d+\)\W*)?($|De )"):
        out.append((page, pattern, name + ":"))
    add("In Adventu Domini", 24, 26, 28, 30, 31, 32, 33)
    out.append((34, "^PRÆFATIO", "Super Missus est: Præfatio"))
    out.extend((page, rf"HOMILIA {n}\b", f"Super Missus est, homilia {n}") for page, n in zip((34, 37, 42, 45), ROMAN))
    add("In vigilia Nativitatis Domini", 50, 51, 53, 56, 59, 61)
    add("In Nativitate Domini", 64, 66, 67, 69, 70)
    one(71, "In nativitate SS. Innocentium")
    add("In Circumcisione Domini", 72, 74, 75)
    add("In Epiphania Domini", 77, 80, 81)
    one(83, "In octava Epiphaniæ")
    add("Dominica I post octavam Epiphaniæ", 84, 85)
    add("In Septuagesima", 87, 89)
    add("In capite jejunii et Quadragesima", 90, 92, 93, 94, 95, 97, 98)
    out.append((99, "^PRÆFATIO", "In psalmum Qui habitat: Præfatio"))
    add("In psalmum Qui habitat", 99, 101, 101, 103, 104, 105, 106)
    out.append((111, r"^SERMO VII\b", "In psalmum Qui habitat, sermo VIII:"))
    add("In psalmum Qui habitat", 114, 117, 119, 122, 124, 125, 128, 130, first=9)
    add("In dominica Palmarum", 133, 134, 136)
    one(138, "In feria IV hebdomadæ sanctæ")
    one(143, "In die sancto Paschæ")
    add("In tempore Resurrectionis", 148, 150, first=2)
    add("In octava Paschæ", 152, 154)
    out.append((155, "^IN ROGATIONIBUS", "In Rogationibus, de tribus panibus"))
    add("In Ascensione Domini", 156, 157, 158, 161, 164)
    add("In die Pentecostes", 168, 169, 171)
    out.append((173, r"^SERMO \(50", "Dominica IV post Pentecosten:"))
    add("Dominica VI post Pentecosten", 175, 176, 177)
    add("Dominica prima Novembris", 178, 179, 181, 182, 183)
    add("In conversione S. Pauli", 186, 189)
    add("In Purificatione B. Mariæ", 189, 190, 191)
    add("In natali S. Victoris", 192, 193)
    one(194, "In natali S. Benedicti")
    add("In Annuntiatione B. Mariæ", 198, 201, 202)
    one(205, "In nativitate S. Joannis Baptistæ")
    one(208, "In vigilia SS. Petri et Pauli")
    add("In festo SS. Petri et Pauli", 209, 210, 212)
    add("In Assumptione B. V. Mariæ", 214, 215, 217, 219)
    add("In festo S. Michaelis", 230, 232)
    add("In festo Omnium Sanctorum", 233, 237, 240, 242, 244)
    add("In transitu S. Malachiæ", 246, 249)
    one(251, "In festo S. Martini")
    one(256, "De S. Clemente")
    out.append((257, "^IN VIGILIA S. ANDR", "In vigilia S. Andreæ apostoli"))
    add("In festo S. Andreæ", 258, 261)
    add("In dedicatione ecclesiæ", 265, 267, 268, 269, 271, 274)
    return out


def treatise(volume, parts):
    chapters = []
    for name, first, last, start, end, word in parts:
        lines = pages.flow(volume, first, last)
        if start:
            at = next((i for i, (_, x) in enumerate(lines) if re.search(start, x)), None)
            if at is None:
                raise SystemExit(f"no line {start!r} on pages {first}-{last}")
            lines = lines[at + 1:]
        stop = next((i for i, (_, x) in enumerate(lines) if i and re.search(end, x)), None)
        if stop is None:
            print(f"  no line {end!r} on pages {first}-{last}")
            stop = len(lines)
        starts = [s for s in pages.series(lines[:stop], word, label="Caput" if word == CAP else None)] if word else []
        before = pages.bodies(lines, [(-1, "Prologus" if word else name)], starts[0][0] if starts else stop)
        contents = any(re.search("(?i)hæc sunt capit|capitula", x) for _, x in lines[:starts[0][0] if starts else 0][:4])
        if sum(map(len, before[0][1])) > (150 if word else 0) and not contents:
            chapters += [(f"{name} · {before[0][0]}" if name and word else before[0][0], before[0][1])]
        chapters += [(f"{name} · {label}" if name else label, ps) for label, ps in pages.bodies(lines, starts, stop)]
        gaps = pages.missing(chapters[-len(starts):] if starts else [], "Caput" if word == CAP else word.capitalize())
        if gaps:
            print("  not found:", name, word.lower(), gaps)
    return chapters


def names(texts):
    """How a word of a heading in capitals is written: with a capital only if it nearly always has one within a sentence."""
    great, small = Counter(), Counter()
    for t in texts:
        for w in re.findall(r"(?<=[a-zæœ,;] )[A-Za-zÆŒæœ]+", t):
            (great if w[0].isupper() else small)[plain(w)] += 1
    return lambda w: great[plain(w)] > 1.5 * small[plain(w)]


def heading(label, proper):
    """Titles stood in capitals: "Ad brunonem coloniensem" becomes "Ad Brunonem Coloniensem"."""
    head, colon, title = label.partition(": ")
    if not colon:
        return label
    if pages.upper(title):
        title = title[0] + title[1:].lower()
    words = re.sub(r"\s*\(\d+\)|(?<=\w)- (?=[a-z])", "", title).split(" ")
    return head + ": " + " ".join(w if i and not proper(re.sub(r"\W", "", w)) or not w else w[0].upper() + w[1:] for i, w in enumerate(words)).strip(" .")


def tidied(p):
    """Without the calls of notes that are left ("7b", "(1090)") and hyphens at the ends of lines."""
    p = re.sub(r"\s*\(\d{4}\)|(?<=[a-zæœ,;.]) \d{1,4}[a-z](?=[\s,.;:?])|\?{2,}", "", p)
    p = re.sub(r"\s*[\[(](?:al|alias|alii)\b[^\])]{0,90}[\])]", "", p)                 # other readings
    p = re.sub(r"(?<=[a-zæœ])- (?=[a-zæœ])", "", p)
    return re.sub(r"\s+([,.])", r"\1", " ".join(p.split()))


def main(root, words, only=""):
    one, two = pickle.load(open(words, "rb"))
    volumes, texts, out = {}, {}, []
    for number in (158, 175, 176, 182, 183):
        volumes[number] = pages.typed(Path(root) / f"PL{number}/text")
        texts[number] = [" ".join(x) for x in volumes[number].values()]
    page = volumes[158][118]                                                    # Monologion 70, misprinted
    at = next(i for i, x in enumerate(page) if x.startswith("CAPUT LXXI"))
    page[at] = "CAPUT LXX."
    # a page of which half was left out in the typing, from the scan
    volumes[183][504] = (Path(__file__).parent / "pl183-504.txt").read_text("utf-8").splitlines()
    for page, words in re.findall(r"@(\d+)\n(.*)", (Path(__file__).parent / "pl158.txt").read_text("utf-8")):      # and the heads of two pages
        volumes[158][int(page)][:0] = [words, ""]
    for page in volumes[183].values():
        page[:] = [x for x in page if x != "SERMONES IN CANTICA"]
    proper = names(t for v in texts.values() for t in v)
    own = Counter(w for v in texts.values() for t in v for w in re.findall(r"[^\W\d_]{3,}", t))
    latin = Latin(one, two, {w: n // 2 for w, n in own.items() if n > 7})
    for key, number, parts in TREATISES:
        if only and only not in key:
            continue
        print(key)
        chapters = treatise(volumes[number], parts)
        if key == "anselm.meditations":                                         # the prologue goes with the first, as in the English
            chapters[:2] = [(chapters[1][0], chapters[0][1] + chapters[1][1])]
        out.append((key, number, chapters))
    if only in "bernard.sermones":
        out.append(("bernard.sermones", 183, pages.cuts(pages.flow(volumes[183], 23, 275), occasions(), "SERMONES DE DIVERSIS")))
    with lzma.open(Path(__file__).resolve().parents[1] / "data/medieval-latin.txt.xz" if not only else "/tmp/medieval.xz", "wt", encoding="utf-8") as f:
        for key, number, chapters in out:
            f.write(f"## {key}\tPatrologia Latina {number}, ed. J.-P. Migne\n")
            chapters = [c for c in chapters if c[1]]
            print(key, len(chapters), sum(len(p) for _, ps in chapters for p in ps), "shortest", min((sum(map(len, ps)), label[:20]) for label, ps in chapters))
            for label, ps in chapters:
                f.write("# " + heading(latin.text(label), proper) + "\n")
                f.writelines(latin.text(tidied(p)) + "\n" for p in ps)


if __name__ == "__main__":
    main(*sys.argv[1:])
