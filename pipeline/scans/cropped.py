"""
Reads a scan again line by line with only its column of text cut out of the page, for books with notes in the margin that run into the
lines and for small scans, which are enlarged first. The column is found in the archive's own reading.

    python pipeline/scans/cropped.py ITEM FIRST LAST TESSDATA OUT.tsv.xz [LANGUAGES]    (keeps its pages in OUT.pages/, so it can go on where it stopped)

In rereads.tsv such a scan has the name ITEM.k and the psm "column". OUT has the rows of pipeline/scans/ocr.py: leaf, width, height, left, top, right, bottom, starts a paragraph, text.
"""
import csv
import io
import lzma
import os
import statistics
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "christian"))
import scan


def column(page):
    wide = [l for l in page.lines if l.right - l.left > 0.45 * page.width and len(l.text) > 25]
    if len(wide) < 8:
        return None
    lefts, rights = sorted(l.left for l in wide), sorted(l.right for l in wide)
    near = lambda v: max(v, key=lambda x: (sum(abs(x - y) < 0.008 * page.width for y in v), -abs(x - statistics.median(v))))
    return near(lefts) / page.width, near(rights) / page.width


def read(item, leaf, box, tessdata, keep, languages):
    kept = keep / f"{leaf:04d}.tsv"
    if not kept.exists():
        picture = keep / f"{leaf:04d}.jpg"
        for _ in range(4):
            try:
                urllib.request.urlretrieve(f"https://archive.org/download/{item}/page/n{leaf - 1}_w2000.jpg", picture)
                image = Image.open(picture).convert("L")
                break
            except Exception as error:
                print(leaf, error)
        else:
            return ""
        w, h = image.size
        image = image.crop((int((box[0] - 0.008) * w), 0, int((box[1] + 0.008) * w), h))
        image = image.resize((1700, int(h * 1700 / image.width)), Image.LANCZOS)
        image.save(picture.with_suffix(".png"))
        raw = subprocess.run(["tesseract", str(picture.with_suffix(".png")), "-", "--tessdata-dir", tessdata, "-l", languages, "--psm", "6", "-c", "tessedit_create_tsv=1"],
                             capture_output=True, text=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"}).stdout
        picture.unlink(), picture.with_suffix(".png").unlink()
        rows = {}
        for r in csv.DictReader(io.StringIO(raw), delimiter="\t", quoting=csv.QUOTE_NONE):
            if r["level"] == "5" and r["text"].strip() and float(r["conf"]) >= 0:
                left, top = int(r["left"]), int(r["top"])
                rows.setdefault((r["block_num"], r["par_num"], r["line_num"]), []).append((left, top, left + int(r["width"]), top + int(r["height"]), r["text"].strip()))
        middle = lambda words, i: sorted(x[i] for x in words)[len(words) // 2]
        kept.write_text("\n".join("\t".join(map(str, (leaf, 1700, image.height, words[0][0], middle(words, 1), max(x[2] for x in words), middle(words, 3), 0, " ".join(x[4] for x in words))))
                                  for words in rows.values()), "utf-8")
    return kept.read_text("utf-8")


def main(item, first, last, tessdata, out, languages="Latin+lat"):
    item = item.removesuffix(".k")
    keep = Path(out + ".pages")
    keep.mkdir(parents=True, exist_ok=True)
    xml = keep / "archive.xml"
    if not xml.exists():
        urllib.request.urlretrieve(f"https://archive.org/download/{item}/{item}_djvu.xml", xml)
    boxes = {p.leaf: column(p) for p in scan.pages(xml)}
    usual = {k: [b for l, b in boxes.items() if b and l % 2 == k and first <= l <= last] for k in (0, 1)}
    leaves = range(first, last + 1)
    box = lambda l: boxes.get(l) or tuple(statistics.median(b[i] for b in usual[l % 2]) for i in (0, 1))
    with ThreadPoolExecutor(4) as pool:
        text = list(pool.map(lambda l: read(item, l, box(l), tessdata, keep, languages), leaves))
    with lzma.open(out, "wt", encoding="utf-8") as f:
        f.write("\n".join(t for t in text if t) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), *sys.argv[4:])
