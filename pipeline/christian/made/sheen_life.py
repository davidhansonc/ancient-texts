"""The Life of All Living (Fulton J. Sheen, 1929) from two scans of the same printing, into data/sheen-life.txt.xz.

    python3 made/sheen_life.py FIRST_djvu.xml SECOND_djvu.xml

The first (archive.org lifeofalllivingp0000unse) is read by position: running heads, page numbers and specks
go, footnotes stand in brackets after the paragraph that they belong to, verse keeps its lines. Where its word is not
one the rest of the book or the word list knows and the second (lifeofalllivingp0000fult) has a known one, that one is taken.
What is left is put right by hand in data/sheen-life-fixes.tsv, each line checked against the page.
"""
import lzma, pickle, re, statistics, sys
from collections import Counter
from difflib import SequenceMatcher
from itertools import groupby
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent.parent
CHAPTERS = {11: "Preface", 19: "I. What Is Life?", 59: "II. The Fecundity of Life", 105: "III. The First Law of Life: Expansion",
            145: "IV. The Second Law of Life: Mortification", 183: "V. The Death of Life", 221: "VI. The Hymn of Life"}
SKIP = {14, 56, 102, 15, 16, 17, 18, 57, 58, 103, 104, 143, 144, 181, 182, 219, 220}
LAST = 252
NOTE = re.compile(r"^(\d{1,2} ?|“)(?=[“”*]?[A-Z][a-zé])")
WORDS = Counter()


def lines(path):
    """For each page its lines as (left, top, right, bottom, text)."""
    found = []
    for page in ET.parse(path).iter("OBJECT"):
        rows = []
        for line in page.iter("LINE"):
            words = [([int(x) for x in w.get("coords").split(",")[:4]], w.text or "") for w in line.iter("WORD")]
            if words:
                rows.append((min(c[0] for c, _ in words), min(c[3] for c, _ in words), max(c[2] for c, _ in words),
                             max(c[1] for c, _ in words), " ".join(t for _, t in words)))
        rows.sort(key=lambda r: r[1] + r[3])
        level = []
        for r in rows:                      # pieces of one printed line
            if level and abs((level[-1][1] + level[-1][3]) - (r[1] + r[3])) < 44 and (r[0] >= level[-1][2] - 20 or r[2] <= level[-1][0] + 20):
                a, b = sorted((level.pop(), r))
                r = (a[0], min(a[1], b[1]), b[2], max(a[3], b[3]), f"{a[4]} {b[4]}")
            level.append(r)
        found.append(level)
    return found


def known(word):
    bare = re.sub(r"[^A-Za-z]", "", word)
    return not bare or WORDS[bare.lower()] > 0


def paragraphs(pages):
    """(chapter or None, text) of each paragraph, words cut by the line's end still parted by -\\n."""
    out, note, verse = [], [], False
    for leaf in range(11, LAST + 1):
        rows = pages[leaf - 1]
        if leaf in SKIP or not rows:
            continue
        heads = [i for i, r in enumerate(rows[:5]) if re.sub("[^A-Z]", "", r[4]).endswith(("PREFACE", "LIFE", "EXPANSION", "MORTIFICATION", "MORTIFICA", "ALLLIVING"))]
        head = rows[heads[-1]] if heads else None
        if leaf in CHAPTERS:
            out += [[f"# {CHAPTERS[leaf]}"], []]
            verse = False
        rows = rows[heads[-1] + 1 if heads else 0:]
        full = [r for r in rows if r[2] - r[0] > 1050]
        low = statistics.median(r[0] for r in full) if full else rows[0][0]
        left = (head[0] + head[2]) / 2 - 600 if head else low                # the running head stands over the middle
        rows = [r for r in rows if len(re.sub(r"[^A-Za-z]", "", r[4])) > (1 if r[0] - left < 200 else 3)]
        cut = next((i for i, r in enumerate(rows) if i > len(rows) - 9 and NOTE.match(r[4]) and (r[4][0] != "“" or leaf == 252)
                    and i and r[1] - rows[i - 1][1] > 60), len(rows))
        if cut < len(rows):
            text = "\n".join(r[4] for r in rows[cut:])
            note.append(text)
        body = rows[:cut]
        indents = [r[0] - (statistics.median([x[0] for x in full if abs(x[1] - r[1]) < 500] or [left]) if abs(low - left) < 40 else left) for r in body]
        mid = [(r[1] + r[3]) / 2 for r in body]
        close = []
        for i in range(len(body)):
            gaps = [b - a for a, b in zip(mid[max(0, i - 1):i + 1], mid[i:i + 2]) if b - a < 98] if i else [b - a for a, b in zip(mid[:1], mid[1:2])]
            close.append(bool(gaps) and sum(gaps) / len(gaps) < 77)
        edge = max((r[2] for r in body), default=0) - 60
        for is_close, run in groupby(range(len(body)), key=lambda i: close[i]):
            run = list(run)
            if is_close and sum(body[i][2] > edge for i in run) >= len(run) * 0.5:      # a quotation in prose
                for i in run:
                    close[i] = False
        for i, r in enumerate(body):
            # verse is set closer than prose; a paragraph of prose begins with an indent
            is_verse = close[i]
            deep = 40 < indents[i] < 130 or i and mid[i] - mid[i - 1] > 110
            wrapped = is_verse and verse and out[-1] and r[4][:1].islower() and (out[-1][-1].endswith("-") or indents[i] > 90 and r[2] - r[0] < 420)
            if not wrapped and (deep or is_verse or verse and not (i == 0 and r[4][:1].islower())):
                out.append([])
            verse = is_verse
            out[-1].append(r[4])
        if note:
            out[-1].append("\x00" + "\x01".join(note))
            note = []
    return out


def joined(rows):
    text = rows[0] if rows else ""
    for row in rows[1:]:
        cut = re.search(r"([A-Za-z]+)- ?_?$", text)
        if cut:
            first, rest = cut[1], re.match(r"[a-z]*", row)[0]
            whole = not rest or WORDS[(first + rest).lower()] >= WORDS[first.lower() + "-" + rest]
            text = text[:cut.start()] + first + ("" if whole and rest else "-") + row
        else:
            text += " " + row
    return text


def tidy(text):
    text = re.sub(r"[‘’']{2}|[“”][‘’']{1,2}(?=\w)|(?<=\w)[“”][“”‘’']", lambda m: "“" if text[m.end():m.end() + 1].isalpha() else "”", text)
    text = re.sub(r"“{2,}", "“", re.sub(r"”{2,}", "”", text))
    text = re.sub(r"(?<=[.,;:!?])[“](?=\s|$)|(?<=\w)“(?=[\s.,;:]|$)", "”", text)
    text = re.sub(r"\s[_|~](?=\s)|(?<=\s)_(?=\w)", "", text)
    text = re.sub(r"[*®]+(?=\s|$)", "", text)
    text = re.sub(r"(?<=\w)\s+(?=[;:!?,.](\s|$))", "", text)
    text = re.sub(r"\bi\. e\.", "i.e.", re.sub(r"\be\. g\.", "e.g.", text))
    return re.sub(r"\s+", " ", text).strip()


def main():
    global WORDS
    WORDS = pickle.load(open(sys.argv[3], "rb"))
    paras = []
    for rows in paragraphs(lines(sys.argv[1])):
        for row in [r for r in rows if r.startswith("\0")]:
            rows.remove(row)
            paras.append("\0" + row)
            hold = paras.pop()
            if rows:
                paras.append(joined(rows))
            paras += ["[" + joined(n.split("\n")) + "]" for n in hold[2:].split("\x01")]
            rows = []
        if rows:
            paras.append(joined(rows))
    text = "\n".join(p if p.startswith("#") else tidy(p) for p in paras if p)
    # a word that nobody knows gives way to the second scan's
    mine, other = text.split(" "), joined([r[4] for page in lines(sys.argv[2])[12:] for r in page]).split(" ")
    for op, a, b, c, d in SequenceMatcher(None, mine, other, autojunk=False).get_opcodes():
        if op == "replace" and b - a == d - c:
            for i, j in zip(range(a, b), range(c, d)):
                if not known(mine[i]) and known(other[j]) and SequenceMatcher(None, mine[i], other[j]).ratio() > 0.75:
                    print("second:", mine[i], "->", other[j])
                    mine[i] = other[j]
        if "-v" in sys.argv and op != "equal":
            x, y = " ".join(mine[a:b]), " ".join(other[c:d])
            if re.sub("[^A-Za-z]", "", x).lower() != re.sub("[^A-Za-z]", "", y).lower():
                print(f"  {' '.join(mine[max(0, a - 3):a])} [[{x[:90]}|{y[:90]}]] {' '.join(mine[b:b + 2])}".replace("\n", "¶"))
    text = " ".join(mine)
    for row in (HERE / "data/sheen-life-fixes.tsv").read_text("utf-8").splitlines():
        old, new = row.replace("\\n", "\n").split("\t")
        print("not once:", text.count(old), old) if text.count(old) != 1 else None
        text = text.replace(old, new)
    text = "## life\tThe Life of All Living, The Century Co., New York 1929\n" + text + "\n"
    (HERE / "data/sheen-life.txt.xz").write_bytes(lzma.compress(text.encode(), preset=9))


main()
