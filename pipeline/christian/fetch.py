#!/usr/bin/env python3
"""
Fetch the texts of a pack into a folder; what is already there is kept.

    python fetch.py writers SRC

archive.org is slow and fails now and then, so everything is tried again. ccel.org asks for ten seconds between requests.
"""
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCANS = "https://github.com/davidhansonc/ancient-texts/releases/download/scans/"
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "fathers"), str(HERE.parent / "packs")]


def get(url, path):
    if path.exists() and path.stat().st_size:
        return
    for wait in (3, 10, 30, 60, 120, None):
        try:
            request = urllib.request.Request(urllib.parse.quote(url, safe=":/%"), headers={"User-Agent": "ancient-texts-build"})
            data = urllib.request.urlopen(request, timeout=180).read()
            if len(data) < 500:
                raise OSError(f"only {len(data)} bytes")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.with_suffix(".part").write_bytes(data)
            path.with_suffix(".part").rename(path)
            print(f"{len(data) / 1e6:6.1f} MB  {url}", flush=True)
            return
        except OSError as e:
            if wait is None:
                raise SystemExit(f"{url}: {e}")
            time.sleep(wait)


def fetch(pack, src):
    import catalogue
    used = [t for e in catalogue.pack_entries(pack) for t in (e.text, e.english) if t]
    texts = {t.local: t for t in used if not t.reread and not t.item.startswith("kept:")}
    for path in {t.reading(src) for t in used if t.reread}:
        get(SCANS + path.name, path)
    slow = [t for t in texts.values() if "ccel.org" in t.url or "gutenberg.org" in t.url]
    with ThreadPoolExecutor(3) as pool:
        for done in [pool.submit(get, t.url, src / t.local) for t in texts.values() if t not in slow]:
            done.result()
    for t in slow:
        if not (src / t.local).exists():
            get(t.url, src / t.local)
            time.sleep(10 if "ccel.org" in t.url else 2)


if __name__ == "__main__":
    fetch(sys.argv[1], Path(sys.argv[2]))
