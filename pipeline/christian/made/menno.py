"""
Menno Simons in English: The Complete Works of Menno Simon, translated from the Dutch, Elkhart 1871 (archive.org
completeworksofm00menn), as read by pipeline/scans/ocr.py: data/menno.txt.xz. The book is set in two columns, and its headings
across both, so a page is read band by band. Where the works and their parts begin stands in data/chapters/menno.tsv:
leaf, number of the line in the reading, "key: label"; "-" for what is left out (title pages, indexes).

    python made/menno.py READINGS        (READINGS holds completeworksofm00menn.tsv.xz)
"""
import dataclasses
import lzma
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import scan
from repair import Mender


def is_heading(x):
    t = re.sub("[^A-Za-z]", "", x.text)
    return x.bottom - x.top >= 38 and len(t) > 1 and sum(c.isupper() for c in t) > 0.75 * len(t)


def halved(k, x, middle):
    """A line that was read across both columns, as two."""
    n = round(len(x.text) * (middle - x.left) / (x.right - x.left))
    cuts = [m.start() for m in re.finditer(r"\|", x.text) if abs(m.start() - n) < 15] or [m.start() for m in re.finditer(" ", x.text)]
    at = min(cuts, key=lambda c: abs(c - n), default=n)
    return [(k, dataclasses.replace(x, text=x.text[:at].strip(" |"), right=int(middle - 5))), (k, dataclasses.replace(x, text=x.text[at:].strip(" |"), left=int(middle + 5)))]


def flow(p):
    """[(number, line, whether a heading, whether set in)] in reading order."""
    lines = [(k, x) for k, x in enumerate(p.lines) if x.bottom - x.top < 0.09 * p.height]
    if not lines:
        return []
    middle = statistics.median([x.left for _, x in lines if x.left > 0.42 * p.width] or [p.width / 2]) - 0.01 * p.width
    crossing = lambda x: x.left < middle - 0.06 * p.width and x.right > middle + 0.06 * p.width
    wide = [x for _, x in lines if crossing(x)]
    if len(wide) > 0.4 * len(lines) and sum("|" in x.text[20:-20] for x in wide) < 0.25 * len(wide):          # one column
        left = statistics.median(x.left for _, x in lines)
        return [(k, x, is_heading(x), x.left > left + 0.015 * p.width) for k, x in lines]
    heads = [(k, x) for k, x in lines if is_heading(x)]
    across = {k for k, x in heads if crossing(x) or abs((x.left + x.right) / 2 - middle) < 0.12 * p.width or any(j != k and abs(y.top - x.top) < 25 and (y.left > middle - 30) != (x.left > middle - 30) for j, y in heads)}
    across |= {k for k, x in lines if crossing(x) and x.right - x.left < 0.75 * p.width}
    out, rest = [], [half for k, x in sorted(lines, key=lambda t: t[1].top) for half in (halved(k, x, middle) if crossing(x) and k not in across else [(k, x)])]
    band = []

    def close():
        for right in (False, True):
            side = [(k, x) for k, x in band if ((x.left + x.right) / 2 > middle) == right]
            if side:
                left = statistics.median(x.left for _, x in side)
                out.extend((k, x, is_heading(x), 0.012 * p.width < x.left - left < 0.06 * p.width) for k, x in side)
        band.clear()

    row = []
    for k, x in rest:
        if k in across:
            close()
            row.append((k, x))
        else:
            if row:
                out.extend((j, y, True, True) for j, y in sorted(row, key=lambda t: (round(t[1].top / 30), t[1].left)))
                row = []
            band.append((k, x))
    out.extend((j, y, True, True) for j, y in row)
    close()
    return out


def join(a, b):
    a = re.sub(r"\s*\|$", "", a)
    return re.sub(r"-\W?$", "", a) + b if re.search(r"[a-z]-\W?$", a) and re.match("[a-z]", b) else a + " " + b


def main(readings):
    book = scan.reread(Path(readings) / "completeworksofm00menn.tsv.xz")
    marks = {(int(a), int(b)): label for a, b, label in (r.split("\t") for r in (HERE.parent / "data/chapters/menno.tsv").read_text("utf-8").splitlines() if r)}
    works, key, paragraphs, seen, opened = {}, None, None, set(), set()
    for p in book:
        before = None
        for k, x, heading, inset in flow(p):
            if (p.leaf, k) in marks:
                seen.add((p.leaf, k))
                opened.add(p.leaf)
                key, _, label = marks[p.leaf, k].partition(": ")
                paragraphs = [""]
                if key != "-":
                    works.setdefault(key, []).append((label, paragraphs))
                before = x
                continue
            text = re.sub(r"^[|‘'“.,:\s]+(?=[a-z])|\s*[|]\s*$", "", x.text.strip())
            if not heading and re.search("[a-z]{3}", text):
                opened.discard(p.leaf)
            if key in (None, "-") or not re.search("[A-Za-z]{2}|[0-9]", text):
                continue
            text = text.lstrip("#%* ")
            letters = re.sub("[^A-Za-z]", "", text)
            if heading and (x.top < 0.075 * p.height or p.leaf in opened):       # a running head, or the rest of a chapter's heading
                continue
            if len(text) < 45 and len(re.findall(r"\b[a-zA-Z]{3,}\b", text)) < 2 and not re.search(r"[a-z]{4}|\d\.$|[IVX]\.$", text):
                continue
            if paragraphs == [""] and (sum(c.isupper() for c in letters) > 0.7 * len(letters) or re.fullmatch(r"(?i)(?:or|and|of the|to the|amen|with their replications)\W*", text)):
                continue
            if heading:
                if paragraphs != [""] and not (before is not None and before == "heading"):
                    paragraphs.append("")
                if paragraphs == [""]:         # the rest of the chapter's own heading
                    continue
                paragraphs[-1] = (paragraphs[-1] + " " + text).strip()
                before = "heading"
                continue
            if before == "heading" or inset or not paragraphs[-1]:
                paragraphs.append(text) if paragraphs[-1] else paragraphs.__setitem__(-1, text)
            else:
                paragraphs[-1] = join(paragraphs[-1], text)
            before = x
    assert len(seen) == len(marks), set(marks) - seen
    mender = Mender("en", " ".join(t for cs in works.values() for _, ps in cs for t in ps))
    out = []
    for key, chapters in works.items():
        out.append(f"## {key}\tThe Complete Works of Menno Simon, Elkhart 1871")
        for label, ps in chapters:
            out += [f"# {label}", *(q for t in ps if (q := re.sub(r"\s+([;:?!,.])", r"\1", mender.text(t.replace(" | ", " "))).strip()))]
        print(key, len(chapters), sum(len(t) for _, ps in chapters for t in ps))
    (HERE.parent / "data/menno.txt.xz").write_bytes(lzma.compress("\n".join(out).encode() + b"\n", preset=9))


if __name__ == "__main__":
    main(*sys.argv[1:])
