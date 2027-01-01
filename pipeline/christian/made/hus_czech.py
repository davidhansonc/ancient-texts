"""
Hus's Czech works (Mistra Jana Husi Sebrané spisy české, ed. Karel Jaromír Erben, Prague 1865-1868, archive.org sebranespisyesk01husjuoft to
03husjuoft), from the readings of pipeline/scans/cropped.py into data/hus-czech.txt.xz.

    python made/hus_czech.py DIR [WORK]        (DIR holds ITEM.k.tsv.xz; with a WORK it only prints that work's chapters)

Left out: Erben's notes, the letters (they are in Palacký's edition, see hus.py), the Schaffhausen Bible's preface, the alphabet, the
moral sayings, and the short glosses in small type under the Gospel readings of the Postil. The chapters are in
data/hus-czech-chapters.tsv; the edition has no chapter 31 in the Exposition of the faith.
"""
import difflib
import lzma
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import column_text
from column_text import HERE, scan

WORKS = {"viera": 1, "svatokupectvi": 1, "postilla": 2, "piesnicky": 3, "dcerka": 3, "mensi": 3}

SONGS = (HERE / "data/hus-pisne.txt").read_text("utf-8").splitlines()            # the three hymns, copied from the page images
# Words the reading lost under a reader's pencil or beside a stain, from the page images: {chapter: [(as read, as printed)]}
OPENINGS = {
    "Kapitola III. Petr": [("Ae. Petr.", "")],
    "Kapitola IX. Tuto sě ukazuje, žě od viery sě učenie počíná": [("Tuto sě ukazuje., žé od viery sě učenie počíná.", "")],
    "Kapitola XII. Ondřěj, čtvrtý článek": [
        ("Čtvrtý kus položil svatý Ondřěj tento: vře me amoké ským . Pilátem, ukřižován, umřěl.i pohřčben.“. v mnohé strasti",
         "Čtvrtý kus položil svatý Ondřěj tento: „Trpěl pod Pontským Pilátem, ukřižován, umřěl i pohřěben.“ Trpěv mnohé strasti")],
    "Kapitola XV. Filip, sedmý článek": [
        ("Sedmý kus tento položil svatý Filip: „Vstúpil na nebesa, Ů na pravici boha otcě všemohúcieho.“ Věřiž, že po čtyřidÝ ch po",
                                          "Sedmý kus tento položil svatý Filip: „Vstúpil na nebesa, sedí na pravici boha otcě všemohúcieho.“ Věřiž, že po čtyřidcěti dnech po")],
    "Kapitola XVIII. Šimon, desátý článek": [("Desátý kus tento: „Svatú Ajerkov", "Desátý kus tento: „Svatú cierkev")],
    "Kapitola XXV": [("k. 7 aké", "Také")],
    "Kapitola XXXIII": [("eny Prvé", "Prvé")],
    "Kapitola XXXIV": [("o vŽe", "Že")],
    "Kapitola XXXVIII": [("zpSlušé-l přísahati Pro", "Pro")],
    "Kapitola XLI": [("Přikázanie čtvrté jest toto: „OCti", "Přikázanie čtvrté jest toto: „Cti")],
    "Kapitola XCII": [("Kapřto la\"X0HL u FAMŘŠŘNĚ Čtvrtá", "Čtvrtá")],
    "O brání odmrtí neb nápadóv odumrlých věcí": [("brání odmrtí neb nápadóv odumrlých věcí) bo, jabarto a psihavá : á bohem Pán buoh", "Pán buoh")],
    "Zrcadlo hřiešníka menší": [("Ze ižádnému", "Že ižádnému")],
    "Kázaní první o Antikristu": [("i Kázaní první.", ""), ("Kázaní první.", "")],
    "O vieře (úlomek)": [("věříme", "Ale ta viera toliko sama nižádného nespasí konečně; neb tak věříme")],
    "O poznání cěsty pravé k spasení": [("poznání cěsty pravé k spasení.*) ", "")],
    "Kapitula IV": [("rd, Ohledajme", "Ohledajme")],
}


def clean(text):
    """A line without the signs of notes; the edition writes ú, never ů, and the reading often gives both for one letter."""
    if re.search(r"sebran\w{0,2} spis|V Časop\. Česk|^v Praze z r\. 1472|^\W*\d{1,3}\W*$", text):                     # the printer's mark at the foot of a sheet
        return ""
    words = text.split()
    if text.count("—") > 2 or len(words) > 7 and sum(len(w) < 4 for w in words) > .85 * len(words) and not re.search(r"[^\W\d_]{6}", text.lower().replace("o", "")):
        return ""
    if len(text) < 64 and re.match(r"^\W*(\w{1,2}\W+)?(\d{1,3}\W+)?(Výklad (viery|desatera|páteř|modlitby|piesni)|Knížky o svatokup|O svatokupectv)", text):
        return ""
    text = re.sub(r"[úů][úůu]|ů", "ú", text)
    text = re.sub(r"[ÚŮ][ÚŮ]", "Ú", text)
    text = re.sub(r"(?<=\w)[*^°®™§'‘’“”´`]*\*\)?|(?<=\w)['‘’´`^°®]+(?=[\s,.;:)?!-]|$)", "", text)
    text = re.sub(r"(?<=[^\W\d]{2})\d{1,2}(?=[\s,.;:)]|$)", "", text)
    text = re.sub(r"(?:^|(?<=\s))[*^°®™§|'‘’´`~<>=_\\]+\)?(?=\s|$)", "", text)
    text = re.sub(r"(?<!\w)['‘’´`\"”]+(?=\w)", "", text)
    text = re.sub(r"(?<=\b[aikosuvz])['‘’´`](?=[^\W\d_]{1,})", " ", text)
    text = re.sub(r"(?<=[.!?] )[jíil] (?=[A-ZÁČĎÉÍŇÓŘŠŤÚÝŽ])", "", text)
    text = re.sub(r"(?<=[,.;:!?])['‘’´`*^°!]+(?=\s|$)", "", text)
    text = text.replace("„> ", "")
    text = re.sub(r"\bV(?=v\w)", "", text)
    return re.sub(r"\s+", " ", text).strip()


CHAPTER = re.compile(r"^.{0,16}?\bKa?[pb]\w{0,2}[iít]{1,2}\w{2,5}[ .]+[\w0]+\W*(?: [a-zA-Z]{1,2}\b\W*)?")


def opening(title, paragraphs, heading=""):
    """A chapter's paragraphs without what the reading left of its heading and of dirt beside it."""
    first = paragraphs[0] if paragraphs else ""
    if (m := CHAPTER.match(first[:45])):
        first = first[m.end():]
    name = title.split(". ", 1)[-1] if ". " in title else ""
    alike = lambda a: difflib.SequenceMatcher(None, a.strip(" .,").lower(), name.lower()).ratio() > .75
    for n in range(len(name) + 7, max(3, len(name) - 4), -1) if name and not any(alike(h) for h in heading.split(" / ")) else ():
        if first[n - 1:n] in (".", "") and alike(first[:n]):
            first = first[n:]
            break
    first = re.sub(r"^[\W\d_]+(?=\w)", lambda m: "„" if "„" in m[0] else "", first)
    found = [re.sub(r"(?<=[^\W\d_])- (?=[^\W\d_A-Z])", "", p) for p in [first, *paragraphs[1:]] if re.search(r"\w", p)]
    for old, new in OPENINGS.get(title, ()):
        if found and found[0].startswith(old):
            found[0] = new + found[0][len(old):]
            break
    # some of the sources write sě and some se: what the chapter has most of
    whole = " ".join(found)
    form = "sě" if len(re.findall(r"\bsě\b", whole)) > len(re.findall(r"\bse\b", whole)) else "se"
    return [re.sub(r"\bs[eéě]\b", form, p) for p in found if p]


GOSPEL = re.compile(r"^\W*(?:\w\W+|Si\W)?(Píše )?(?:[Ss](?:v\.|vat[ýy]|[.,]))?\s*(Jan|Mat|Mar[ek]+|Mat[úůu]š|Luk\w*)\W+v\W+([\dIl]+)\W+kap\w*[.,]*\s*")


def gospel(title, paragraphs, heading):
    """A chapter of the Postil, with the place of its Gospel as a line of its own."""
    place = next((m for h in heading.split(" / ") if (m := GOSPEL.match(h))), None)
    found = opening(title, paragraphs, heading)
    while len(found) > 1 and not place and len(found[0]) < 90 and not re.search(r"v\W+[\dIl]+\W+kap", found[0]):
        found = found[1:]
    if found and not place:
        bare = re.sub(r"^.{0,60}?(?=S[.v,]|Píše)", "", found[0]) if re.search(r"v\W+[\dIl]+\W+kap", found[0][:100]) else found[0]
        if (place := GOSPEL.match(bare)):
            found[0] = bare[place.end():]
    if found:                                                                       # the reading gives the marks of the glosses as ! and ?
        found[0] = re.sub(r"(?<=\w)[!?“](?= [^\W\dA-ZÁČĎÉÍŇÓŘŠŤÚÝŽ])", "", found[0]).lstrip("„ ")
    found = [p for n, p in enumerate(found) if not (0 < n < 4 and len(p) < 900 and len(p) / len(re.split(r"[.:;)] ", p)) < 30)]      # glosses
    return ([f"Sv. {'Lukáš' if place[2][0] == 'L' else 'Matúš' if place[2][:3] == 'Mat' else place[2]} v {place[3]} kapitole."] if place else []) + [p for p in found if p]


def make(folder, only=None):
    rows = column_text.starts("hus-czech-chapters.tsv")
    out, books = [], {}
    for key, volume in WORKS.items():
        if only and key != only:
            continue
        if volume not in books:
            books[volume] = scan.reread(Path(folder) / f"sebranespisyesk0{volume}husjuoft.k.tsv.xz")
        found = column_text.chapters(books[volume], rows[key], clean, middle=key == "postilla")
        out.append((key, volume, [(title, SONGS if title.startswith("Písně") else (gospel if key == "postilla" else opening)(title, paragraphs, heading), heading) for title, paragraphs, heading in found if title != "-"]))
    return out


if __name__ == "__main__":
    works = make(*sys.argv[1:3])
    if len(sys.argv) > 2:
        for title, paragraphs, heading in works[0][2]:
            print(len(" ".join(paragraphs)), len(paragraphs), title, "||", heading, "::", (paragraphs or [""])[0][:70])
    else:
        with lzma.open(HERE / "data/hus-czech.txt.xz", "wt", encoding="utf-8") as f:
            for key, volume, found in works:
                f.write(f"## {key}\tSebrané spisy české, ed. K. J. Erben, vol. {volume}, Prague 1865-1868, archive.org\n")
                for title, paragraphs, _ in found:
                    f.write(f"# {title}\n" + "".join(p + "\n" for p in paragraphs))
