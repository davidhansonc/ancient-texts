#!/usr/bin/env python3
"""
Read a volume of Niese's Josephus (Flavii Iosephi opera, 1885-1895) from archive.org's scan with Tesseract.

    python read_scan.py ITEM OUT.tsv.xz --tessdata DIR [--first N] [--last N] [--work DIR]

The text and the readings printed under it are read apart: a rule across the page divides them. The readings mix Greek,
Latin and the letters of the manuscripts in small type, and no single reading gets them all right, so they are read four
times (NOTES: model and enlargement) for apparatus.py to choose between, after taking out the asterisks that Niese puts
before some of them, which otherwise spoil the next word.

A word a row: leaf, reading, line of print (block.paragraph.line), left, top, right, bottom, confidence, text. A row with the
reading "rule" gives the place of the dividing rule, and one with "star" that of an asterisk. Runs in
.github/workflows/read-josephus.yml; the results are in the "scans" release, as josephus-niese-<volume>.tsv.xz.
"""
import argparse
import csv
import io
import lzma
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scans"))
from ocr import fetch, leaves  # noqa: E402

TEXT = (("grc", 1), ("Greek", 1))
NOTES = (("Greek+lat", 1), ("Greek+lat", 1.5), ("Greek+lat", 2), ("grc+lat", 1.5))
STAR = cv2.imread(str(Path(__file__).with_name("asterisk.png")), 0)


def rule(page, faint=False):
    """The height of the line across the page that divides text and readings, or None."""
    high, wide = page.shape
    dark = cv2.blur(page, (1, 41)).astype(int) - page > 12 if faint else page < 150
    dark = cv2.dilate(dark.astype(np.uint8), np.ones((5, 1), np.uint8))
    lines = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((1, 150 if faint else 400), np.uint8)).sum(1)
    found = [y for y in range(int(high * .1), int(high * .95)) if lines[y] > wide * .3]
    if not found:
        return None
    last = found[0]
    while last + 1 in found:
        last += 1
    return last + 4


def straight(page):
    """The page and its dividing rule, turned a little where the scan is askew and the rule is not seen at first."""
    found = rule(page)
    if found is None:
        high, wide = page.shape
        for angle in (a * sign for a in (.3, .6, .9, 1.2, 1.5, 1.8) for sign in (1, -1)):
            turned = cv2.warpAffine(page, cv2.getRotationMatrix2D((wide / 2, high / 2), angle, 1), (wide, high), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            if rule(turned):
                return turned, rule(turned)
        found = rule(page, faint=True)
    return page, found


def stars(part):
    """Take the asterisks out of a part of the page, and say where they were."""
    found = np.full(part.shape, -1, np.float32)
    for scale in (1, 1.07):     # the volumes are scanned a little differently
        star = cv2.resize(STAR, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        if part.shape[0] > star.shape[0]:
            match = cv2.matchTemplate(part, star, cv2.TM_CCOEFF_NORMED)
            np.maximum(found[:match.shape[0], :match.shape[1]], match, out=found[:match.shape[0], :match.shape[1]])
    places, paper = [], int(np.median(part))
    while True:
        _, best, _, (x, y) = cv2.minMaxLoc(found)
        if best < .7:
            return places
        places.append((x, y))
        part[y:y + STAR.shape[0], x:x + STAR.shape[1]] = paper
        found[max(0, y - 15):y + 15, max(0, x - 15):x + 15] = -1


def words(image, a, model):
    raw = subprocess.run(["tesseract", str(image), "-", "--tessdata-dir", a.tessdata, "-l", model, "--psm", "6", "-c", "tessedit_create_tsv=1"],
                         capture_output=True, text=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"}, timeout=900).stdout
    for r in csv.DictReader(io.StringIO(raw), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r["level"] == "5" and r["text"].strip():
            yield (f"{r['block_num']}.{r['par_num']}.{r['line_num']}", *(int(r[k]) for k in ("left", "top", "width", "height")), round(float(r["conf"])), r["text"].strip())


def leaf(a, n):
    kept = a.work / f"{n:04d}.tsv"
    if kept.exists():
        return kept.read_text("utf-8")
    image, part = a.work / f"{n:04d}.jpg", a.work / f"{n:04d}.png"
    fetch(f"https://archive.org/download/{a.item}/page/n{n}_w2400.jpg", image)
    page, rows = cv2.imread(str(image), 0), []
    page, divide = straight(page)
    pieces = [(page if divide is None else page[:divide - 8], 0, TEXT)]
    if divide:
        notes = page[divide:].copy()
        rows += [(n, "rule", "", 0, divide, page.shape[1], divide, "", "")]
        rows += [(n, "star", "", x, y + divide, x + STAR.shape[1], y + divide + STAR.shape[0], "", "*") for x, y in stars(notes)]
        pieces.append((notes, divide, NOTES))
    for piece, down, readings in pieces:
        for model, scale in readings:
            cv2.imwrite(str(part), piece if scale == 1 else cv2.resize(piece, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC))
            for line, x, y, w, h, sure, text in words(part, a, model):
                x, y, w, h = (round(v / scale) for v in (x, y, w, h))
                rows.append((n, f"{model}@{scale}", line, x, y + down, x + w, y + h + down, sure, text))
    image.unlink(), part.unlink()
    kept.write_text("\n".join("\t".join(map(str, r)) for r in rows), "utf-8")
    return kept.read_text("utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("item"), p.add_argument("out", type=Path), p.add_argument("--tessdata", default="tessdata")
    p.add_argument("--first", type=int, default=0), p.add_argument("--last", type=int), p.add_argument("--work", type=Path, default=Path("ocr-work"))
    a = p.parse_args()
    last = leaves(a.item) - 1 if a.last is None else a.last
    a.work.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        read = list(pool.map(lambda n: leaf(a, n), range(a.first, last + 1)))
    with lzma.open(a.out, "wt", encoding="utf-8") as f:
        f.write("\n".join(r for r in read if r) + "\n")


if __name__ == "__main__":
    main()
