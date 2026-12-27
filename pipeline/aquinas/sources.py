#!/usr/bin/env python3
"""
Fetch what the Aquinas pack is built from into a folder; what is already there is kept.

    python sources.py SRC

The 29 volumes were read from the scans at archive.org by reread-scans.yml, which keeps them in the release "scans".
"""
import io
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

SCANS = "https://github.com/davidhansonc/ancient-texts/releases/download/scans/"
VOLUMES = range(1, 30)
CATENA = {"matthew": "CAMatthew.htm", "mark": "CAMark.htm", "luke": "CALuke.htm", "john": "CAJohn.htm"}
REPOSITORIES = {                                                 # folder: (repository, commit, files wanted)
    "summa": ("pantaleonfassbender-coder/Aquinas-summa", "b6202711d8417931d8ba65f1a64bab857db45f04", ("data/text/", "data/questions.json")),
    "contra-gentiles": ("ajmc/aquinas-summa-contra-gentiles", "aedd0ba7023cb4ed6afb8cd97b3ce026b499c039", ("book.json",)),
    "catena": ("Geremia/AquinasOperaOmnia", "8a671bc2d09450b13f2a510df3a49d8001dc9574", tuple(CATENA.values())),
}


def volume(src, n):
    return src / "scans" / f"{'doctorisangelic' if n in (2, 6) else 'doctorisangelici'}{n:02d}thom.tsv.xz"


def get(url):
    for wait in (3, 10, 30, 60, None):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ancient-texts-build"}), timeout=180).read()
        except OSError as e:
            if wait is None:
                raise SystemExit(f"{url}: {e}")
            time.sleep(wait)


def fetch(src):
    for n in VOLUMES:
        path = volume(src, n)
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(get(SCANS + path.name))
    for folder, (repository, commit, wanted) in REPOSITORIES.items():
        if (src / folder).exists():
            continue
        found = {}
        with tarfile.open(fileobj=io.BytesIO(get(f"https://codeload.github.com/{repository}/tar.gz/{commit}"))) as tar:
            for m in tar:
                name = m.name.split("/", 1)[-1]
                if m.isfile() and ".." not in name and any(name.startswith(w) if w.endswith("/") else name == w for w in wanted):
                    found[name] = tar.extractfile(m).read()
        if len(found) < len(wanted):
            raise SystemExit(f"{repository}: only {sorted(found)}")
        for name, data in found.items():
            path = src / folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


if __name__ == "__main__":
    fetch(Path(sys.argv[1]))
