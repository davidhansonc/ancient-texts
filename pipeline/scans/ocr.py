#!/usr/bin/env python3
"""
Read a scan of archive.org anew with Tesseract, where the archive's own reading is poor (Fraktur, the long s).

    python ocr.py ITEM MODEL FIRST LAST OUT.tsv.xz [--tessdata DIR] [--work DIR]

MODEL is a name in github.com/tesseract-ocr/tessdata_best ("fra", "script/Fraktur" saved as Fraktur). LAST 0 is
the last leaf. The readings are kept in pipeline/christian/data/ocr or in the "scans" release, one line of print a row: leaf, page width, height, left, top, right, bottom, starts a
paragraph, text.

ITEM.c is ITEM in two columns: a line that Tesseract read across both is cut between them, and the left column goes first.
"""
import argparse
import csv
import io
import json
import lzma
import os
import subprocess
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def fetch(url, path):
    """archive.org answers 404 now and then for a page it has."""
    for wait in (2, 5, 15, 40, 90, 180, None):
        try:
            data = urllib.request.urlopen(url, timeout=90).read()
            path.write_bytes(data)
            return
        except OSError:
            if wait is None:
                raise
            time.sleep(wait)


def leaves(item):
    """How many leaves a scan has. The count includes up to a few at the end, color cards mostly, that are not shown."""
    with urllib.request.urlopen(f"https://archive.org/metadata/{item}/metadata", timeout=90) as f:
        count = int(json.load(f)["result"]["imagecount"])
    for last in range(count, count - 8, -1):
        for wait in (3, 10, 0):
            try:
                urllib.request.urlopen(f"https://archive.org/download/{item}/page/n{last - 1}_w200.jpg", timeout=90).read()
                return last
            except OSError:
                time.sleep(wait)
    return count


def in_columns(rows, width):
    """The lines {key: words} cut at the space between two columns, without the letters A to D that Migne prints there;
    lines printed across both columns, as notes at the foot are, come first or last."""
    top = lambda line: sorted(w[1] for w in line)[len(line) // 2]
    middle = lambda w: (w[0] + w[2]) / 2
    if not rows:
        return rows
    crossed = lambda line, x: any(w[0] < x < w[2] for w in line)
    crossing, gutter = min(((sum(crossed(line, x) for line in rows.values()), abs(x - width / 2)), x) for x in range(int(width * .38), int(width * .62), 3))
    if crossing[0] > .4 * len(rows):
        return rows                                        # one column
    whole = {k: v for k, v in rows.items() if crossed(v, gutter)}
    parts = [[(k, v) for k, v in whole.items() if top(v) < min(map(top, rows.values())) + .05 * width]]
    for right in (False, True):
        cut = [(k, [w for w in v if (middle(w) > gutter) == right and not (w[4] in tuple("ABCD|—") and abs(middle(w) - gutter) < .03 * width)])
               for k, v in rows.items() if k not in whole]
        parts.append([(k, v) for k, v in cut if v])
    parts.append([x for x in whole.items() if x not in parts[0]])
    return {(n, *k[:2], i): v for n, part in enumerate(parts) for i, (k, v) in enumerate(sorted(part, key=lambda x: top(x[1])))}


def leaf(a, n):
    kept = a.work / f"{a.item}_{n:04d}.tsv"
    if not kept.exists():
        image = a.work / f"{a.item}_{n:04d}.jpg"
        fetch(f"https://archive.org/download/{a.item}/page/n{n - 1}_w{a.width}.jpg", image)
        raw = subprocess.run(["tesseract", str(image), "-", "--tessdata-dir", a.tessdata, "-l", a.model, "--psm", str(a.psm), "-c", "tessedit_create_tsv=1"],
                             capture_output=True, text=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"}, timeout=300).stdout
        image.unlink()
        rows, w, h, seen = {}, 1, 1, set()
        for r in csv.DictReader(io.StringIO(raw), delimiter="\t", quoting=csv.QUOTE_NONE):
            if r["level"] == "1":
                w, h = r["width"], r["height"]
            elif r["level"] == "5" and r["text"].strip() and float(r["conf"]) >= 0:
                key = (int(r["block_num"]), int(r["par_num"]), int(r["line_num"]))
                left, top = int(r["left"]), int(r["top"])
                rows.setdefault(key, []).append((left, top, left + int(r["width"]), top + int(r["height"]), r["text"].strip()))
        if a.columns and rows:
            rows = in_columns(rows, int(w))
        out = []
        for key, words in rows.items():
            out.append("\t".join(map(str, (n, w, h, min(x[0] for x in words), sorted(x[1] for x in words)[len(words) // 2], max(x[2] for x in words),
                                           sorted(x[3] for x in words)[len(words) // 2], int(key[:-1] not in seen), " ".join(x[4] for x in words)))))
            seen.add(key[:-1])
        kept.write_text("\n".join(out), "utf-8")
    return kept.read_text("utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("item"), p.add_argument("model"), p.add_argument("first", type=int), p.add_argument("last", type=int), p.add_argument("out", type=Path)
    p.add_argument("--tessdata", default="tessdata"), p.add_argument("--work", type=Path, default=Path("ocr-work"))
    p.add_argument("--psm", type=int, default=4), p.add_argument("--width", type=int, default=1000)
    a = p.parse_args()
    a.columns, a.item = a.item.endswith(".c"), a.item.removesuffix(".c")
    a.last = a.last or leaves(a.item)
    a.work.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(5) as pool:
        read = list(pool.map(lambda n: leaf(a, n), range(a.first, a.last + 1)))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with lzma.open(a.out, "wt", encoding="utf-8") as f:
        f.write("\n".join(r for r in read if r) + "\n")


if __name__ == "__main__":
    main()
