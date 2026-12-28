"""
Luther's Smalcald Articles and Small Catechism in German, out of the Concordienbuch (St. Louis 1881, archive.org
concordienbuchda00luthuoft), read in two columns by pipeline/scans/ocr.py: data/luther-konkordie.txt.xz. What was still misread
stands with its correction in data/konkordie-fixes.tsv.

    python made/konkordie.py READINGS        (READINGS holds concordienbuchda00luthuoft.c.tsv.xz)
"""
import lzma
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import scan
from repair import Mender, ligatures

# How the line begins that opens a chapter (it is left out where it is only a heading), and the chapter's label
WORKS = {
    ("schmalkalden", 227, 247): [
        ("Vorrede Doct", "Vorrede"), ("iſt von den hohen", "Das erste Teil: Von den hohen Artikeln der göttlichen Majestät"), ("iſt von den Artikeln, ſo das", "Das ander Teil: Von dem Amt und Werk Jesu Christi"),
        ("Bon der Meſſe,", "Der andere Artikel: Von der Messe"), ("Von Stiftern und K", "Der dritte Artikel: Von Stiften und Klöstern"), ("Bom Babſtthum", "Der vierte Artikel: Vom Papsttum"), ("+Folgende Stücke oder Art", "Das dritte Teil der Artikel")],
    ("kleiner-katechismus", 263, 275): [
        ("Vorrede Doct", "Vorrede"), ("+Das erſte Gchbot", "Die zehn Gebote"), ("+Der erſte Artikel", "Der Glaube"), ("+Vater unſer, der du", "Das Vaterunser"), ("+Zum erſten", "Das Sakrament der heiligen Taufe"),
        ("+Die Beichte begreift", "Wie man die Einfältigen soll lehren beichten"), ("+Was iſt das Sacrament des Altars", "Das Sakrament des Altars"), ("+Der Morgenſegen", "Morgen- und Abendsegen, Benedicite und Gratias"),
        ("+Den Biſhöfen, Pfarr", "Die Haustafel")],
}
END = "Johannes Agricola Fisleben"          # further names follow, then Melanchthon on the power of the pope


def flow(p):
    """The lines of a page in reading order: what stands above a title set across the page before what stands below it; without
    the head of the page, those titles, and the numbers in the margin."""
    middle = p.width / 2
    across = [x for x in p.lines if x.left < middle - 60 and x.right > middle + 160 or re.match(r"wie (?:das|ein Haus)|Doct\. Martini|Mart. Luthers|Martini Lutheri|Geſinde \w+ vor|im Hauſe ſtohn", x.text)]
    tops = sorted(x.top for x in across if x.top > 300)
    cuts = [0, *(t for i, t in enumerate(tops) if not i or t - tops[i - 1] > 200), p.height + 1]
    out = []
    for top, end in zip(cuts, cuts[1:]):
        for right in (False, True):
            side = [x for x in p.lines if ((x.left + x.right) / 2 > middle) == right and top <= x.top + 25 < end and not any(x is a for a in across)
                    and not (x.top < 250 and re.search(r"\d|Theil|Artikel|Vorrede|Pabſt|Glaube|Vater|Vom|Von|Die|Das|Wie|TE|Haus|Gebote", x.text) and x.right - x.left < 0.4 * p.width)
                    and not re.fullmatch(r"\W*[\dA-Za-z—|]{0,3}\W*|\W*\d{3}\W*|Die zehn|Gebote\W?|Das (?:erſte|andere|dritte) Theil\.?", x.text) or False]
            left = statistics.median(x.left for x in side) if side else 0
            out += [(re.sub(r"^\W?\d{3}[.,]\s|\s\d{3}[.,]?$", "", x.text), 40 < x.left - left) for x in side]
    return out


def main(readings):
    book = scan.reread(Path(readings) / "concordienbuchda00luthuoft.c.tsv.xz")
    fixes = [row.split("\t") for row in (HERE.parent / "data/konkordie-fixes.tsv").read_text("utf-8").splitlines() if row]
    out = []
    for (key, first, last), marks in WORKS.items():
        chapters, marks, over = [], list(marks), False
        for text, inset in (x for p in book[first - 1:last] for x in flow(p)):
            if text.startswith(END):
                over = True
            if over:
                continue
            if marks and text.startswith(marks[0][0].lstrip("+")):
                opening, label = marks.pop(0)
                chapters.append((label, []))
                if opening[0] != "+":
                    continue
            text = ligatures(text)
            paragraphs = chapters[-1][1]
            if not paragraphs or inset:
                paragraphs.append(text)
            elif re.search(r"[a-zſäöüß][-=]\W?$", paragraphs[-1]) and re.match("[a-zſäöü]", text):
                paragraphs[-1] = re.sub(r"[-=]\W?$", "", paragraphs[-1]) + text
            else:
                paragraphs[-1] += " " + text
        assert not marks, marks
        mender = Mender("de", " ".join(p for _, ps in chapters for p in ps))
        out.append(f"## {key}\tConcordienbuch, St. Louis 1881")
        for label, ps in chapters:
            text = "\n".join(mender.text(p.replace("ſ", "s")) for p in ps)
            for old, new in fixes:
                text = text.replace(old.replace("\\n", "\n"), new.replace("\\n", "\n"))
            out += [f"# {label}", *(q for p in text.split("\n") if (q := re.sub(r"\s+([;:?!,.])", r"\1", p).strip()))]
    (HERE.parent / "data/luther-konkordie.txt.xz").write_bytes(lzma.compress("\n".join(out).encode() + b"\n", preset=9))


if __name__ == "__main__":
    main(*sys.argv[1:])
