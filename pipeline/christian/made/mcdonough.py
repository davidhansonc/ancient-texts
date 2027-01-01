"""Mary E. McDonough, God's Plan of Redemption: the text of the American edition of 1920 as marymcdonough.ccws.org gives it, from
the PDF that the owner of this app made of that site. The editors' preface of 1999 is left out, and so are the sentences that the
site repeats in large type between the paragraphs.

    pdftohtml -xml -i book.pdf book
    python made/mcdonough.py book.xml [--report]     # writes data/mcdonough.txt.xz
"""
import html
import lzma
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Printed in the type of the headings, but words of the text.
NOT_HEADINGS = ("Under this head", "Study these words", "In other words", "must", "Can we understand", "Malachi Taylor", "In the light of", "The teacher will now",
                "Well has Andrew", "The following quotation", "The Christian who has", "Does it not seem", "The teacher must so", "Says Mr. Mead", "Continually may")


def letters(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower().replace("’", "'")).strip()


def lines(path):
    """[(kind, text)] in reading order, kind "part", "head", "line", and "gap" between paragraphs."""
    text = path.read_text("utf-8")
    size, right = {}, 0
    for page in re.split(r"(?=<page )", text)[1:]:
        size |= {i: int(s) for i, s in re.findall(r'<fontspec id="(\d+)" size="(\d+)"', page)}
        if int(re.match(r'<page number="(\d+)"', page)[1]) in (1, 2, 4, 5):           # title, preface of 1999, figures
            continue
        below = None
        for top, left, width, font, words in re.findall(r'<text top="(\d+)" left="(\d+)" width="(\d+)" height="\d+" font="(\d+)">(.*)</text>', page):
            top, words = int(top), re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", words))).strip()
            if not words:
                continue
            kind = {24: "part", 20: "head"}.get(size[font], "line")
            if below is None and right < 760 or below is not None and top - below > 22 or kind == "head" and words.startswith(NOT_HEADINGS):
                yield "gap", ""
            below, right = top, int(left) + int(width)
            yield kind, words


def paragraphs(path):
    out, new = [], True
    for kind, words in lines(path):
        if kind == "gap":
            new = True
        elif not new and out and out[-1][0] == kind or kind == "line" and out and out[-1][0] == "line" and not new:
            out[-1][1] += " " + words
        else:
            out.append([kind, words])
            new = False
    return out


def main(path, report):
    found = paragraphs(path)
    for p in found:
        if p[0] == "head" and p[1].startswith(NOT_HEADINGS):
            p[0] = "line"
    # The list of headings that opens each part: the headings of the text are found by it, and it goes.
    heads = [p[1] for p in found if p[0] == "head"]
    lists = [p for p in found if p[0] == "line" and sum(letters(h) in letters(p[1]) for h in heads) > 8]
    for p in found:
        if p[0] == "line" and len(p[1]) < 100 and p[1][-1] not in ".?!:;,”" and p[1][:1].isupper() and any(letters(p[1]) in letters(x[1]) for x in lists):
            p[0] = "head"
            heads.append(p[1])
    for p in lists:
        ends = [m.end() for h in heads for m in re.finditer(r"\W+".join(letters(h).split()), p[1].replace("’", "'"), re.I)]
        if report:
            print("LIST", p[1][:max(ends)][-60:], "||", p[1][max(ends):][:80])
        p[1] = p[1][max(ends):].strip()
    found = [p for p in found if p[1]]
    kept, gone = [], set()
    for i, (kind, words) in enumerate(found):
        if kind == "line" and len(words) < 400 and len(letters(words)) > 12:
            def near(n):
                return letters(" ".join(w for j, (k, w) in enumerate(found) if abs(i - j) <= n and j != i and j not in gone and k == "line"))
            pieces = [letters(x) for x in re.split(r"\.\.\.|…", words) if letters(x)]
            wide, close = near(len(found)), near(9)
            block = SequenceMatcher(None, letters(words), close, autojunk=False).get_matching_blocks()
            share = sum(b.size for b in block if b.size > 12) / len(letters(words))
            if all(x in wide for x in pieces) or share > 0.85:
                gone.add(i)
                if report:
                    print("REPEATED", round(share, 2), words[:170])
                continue
        kept.append([kind, words])
    out = []
    for kind, words in kept:
        last = out[-1] if out else None
        whole = last and re.search(r"[.?!:;—…][\"'”’)\]]*$|[a-zA-Z]\)$|\)[.,]+$", last[1])
        if kind == "line" and last and last[0] == "line" and (not whole or words[0].islower()):
            twice = next((k for k in range(min(len(words), 200), 4, -1) if words[:k] == last[1][-k:] and words[k:k + 1] in ("", " ")), 0)
            if report:
                print("JOINED", last[1][-70:], "|", words[:twice], "|", words[twice:][:70])
            last[1] = f"{last[1]} {words[twice:].strip()}".strip()
        elif kind == "part" and last and last[0] == "part":
            last[1] += " " + words
        else:
            out.append([kind, words])
    # Quotation marks turned the wrong way, a space after a dash, and a repeated sentence that stands inside a paragraph.
    for p in out:
        p[1] = re.sub(r"(?<=\w)— (?=[a-z])", "—", re.sub(r"(^|[\s—(-])”(?=\w)", r"\1“", p[1]))
        p[1] = p[1].replace("in width, Uncreated Life has no beginning and no end. to which", "in width, to which")
    return out


def write(found):
    numbers = iter(("I", "II", "III"))
    with lzma.open(HERE.parent / "data/mcdonough.txt.xz", "wt", encoding="utf-8") as f:
        f.write("## plan-of-redemption\t1\n")
        for kind, words in found:
            if kind == "part":
                title = re.sub(r"^God's Plan of Redemption( —)? (?=Cond|Fully)", "", words).replace("Fully", "Redemption Fully")
                f.write(f"# {title if 'Foreword' in title else next(numbers) + '. ' + title}\n")
            elif kind == "head":
                if "Foreward" not in words:
                    f.write(f"# {words.replace(chr(0x2019), chr(39))}\n")
            else:
                f.write(words + "\n")


if __name__ == "__main__":
    write(main(Path(sys.argv[1]), "--report" in sys.argv))
