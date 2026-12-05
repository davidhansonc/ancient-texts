"""Targums and rabbinic texts from Sefaria's database export (huggingface.co/Sefaria/database_export).

Only versions under an open license are used; Sefaria records the license per version.
"""
from __future__ import annotations

import html
import re
import urllib.parse

import bible
from db import ANCIENT, ENGLISH, ORIGINAL, Writer
from net import fetch_json

HF_TREE = "https://huggingface.co/api/models/Sefaria/database_export/tree/main/"
HF_FILE = "https://huggingface.co/Sefaria/database_export/resolve/main/"
API_VERSIONS = "https://www.sefaria.org/api/texts/versions/"
SITE = "https://www.sefaria.org/"

# Licenses we accept, best first. Everything else (unknown, copyrighted) is skipped.
LICENSES = ["Public Domain", "CC0", "CC-BY", "CC-BY-SA", "CC-BY-NC", "CC-BY-NC-SA"]

# Targum folder -> (version key, label, language)
TARGUMS = {
    "Onkelos": ("onkelos", "Aramaic · Targum Onkelos", "arc"),
    "Targum Jonathan": ("jonathan", "Aramaic · Targum Jonathan", "arc"),
    "Targum Jerusalem": ("jerusalem", "Aramaic · Targum Yerushalmi (Fragment)", "arc"),
    "Targum Neofiti": ("neofiti", "Aramaic · Targum Neofiti", "arc"),
    "Aramaic Targum": ("targum", "Aramaic · Targum", "arc"),
}

# Rabbinic and other late-antique texts: (export folder, group path in the app, include filter)
RABBINIC = [
    ("Mishnah", ("Rabbinic Literature", "Mishnah"), None),
    ("Tosefta", ("Rabbinic Literature", "Tosefta"), None),
    ("Talmud/Bavli", ("Rabbinic Literature", "Babylonian Talmud"), None),
    ("Talmud/Yerushalmi", ("Rabbinic Literature", "Jerusalem Talmud"), None),
    ("Midrash/Halakhic Midrash", ("Rabbinic Literature", "Halakhic Midrash"), None),
    ("Midrash/Halachic Midrash", ("Rabbinic Literature", "Halakhic Midrash"), None),
    ("Midrash/Aggadah/Midrash Rabbah", ("Rabbinic Literature", "Midrash Rabbah"), None),
    ("Midrash/Aggadah", ("Rabbinic Literature", "Aggadic Midrash"), None),
    ("Midrash", ("Rabbinic Literature", "Other Midrash"), None),
    ("Second Temple", ("Second Temple Literature",), None),
]
COMMENTARY = re.compile(r"Commentary|Rishonim|Acharonim|on Mishnah|on Talmud|on Tosefta|Quoting|Guides", re.I)


def _tree(path: str, depth: int = 0) -> list[dict]:
    """All files below path. Lists one folder at a time: the API caps a recursive listing at
    one page, which cut off big folders like the Talmud. Commentary folders are skipped."""
    page = fetch_json(HF_TREE + urllib.parse.quote(path), delay=0.3)
    out = []
    for item in page if isinstance(page, list) else []:
        if item.get("type") == "directory":
            name = item.get("path", "").rsplit("/", 1)[-1]
            if depth < 7 and not COMMENTARY.search(name):
                out.extend(_tree(item["path"], depth + 1))
        else:
            out.append(item)
    return out


def _texts(root: str) -> dict[str, dict[str, list[str]]]:
    """title -> {"Hebrew": [file paths], "English": [...]} for every text below root."""
    out: dict[str, dict[str, list[str]]] = {}
    for item in _tree("json/" + root):
        p = item.get("path", "")
        if item.get("type") != "file" or not p.endswith(".json") or p.endswith("/merged.json"):
            continue
        parts = p.split("/")
        if len(parts) < 4 or parts[-2] not in ("Hebrew", "English"):
            continue
        if any(COMMENTARY.search(x) for x in parts[1:-3]):
            continue
        title = parts[-3]
        out.setdefault(title, {}).setdefault(parts[-2], []).append(p)
    return out


def _norm(s: str) -> str:
    return re.sub(r"[^0-9a-z֐-׿]", "", s.lower())


def _choose(title: str, files: dict[str, list[str]]):
    """Pick the best-licensed original (Hebrew/Aramaic) and English version of a text."""
    meta = fetch_json(API_VERSIONS + urllib.parse.quote(title.replace(" ", "_")), delay=0.4) or []
    by_name = {}
    for lang, paths in files.items():
        for p in paths:
            by_name[(lang, _norm(p.rsplit("/", 1)[1][:-5]))] = p
    best = {}
    for v in meta:
        lic = v.get("license") or ""
        if lic not in LICENSES:
            continue
        lang = "Hebrew" if v.get("language") == "he" else "English" if v.get("language") == "en" else None
        if not lang:
            continue
        path = by_name.get((lang, _norm(v.get("versionTitle", ""))))
        if not path:
            continue
        rank = LICENSES.index(lic)
        if lang not in best or rank < best[lang][0]:
            best[lang] = (rank, path, v)
    return {k: (p, v) for k, (_, p, v) in best.items()}


_FOOTNOTE = re.compile(r'<sup[^>]*class="footnote-marker"[^>]*>.*?</sup>\s*<i[^>]*class="footnote"[^>]*>.*?</i>', re.S)
_NOTE = re.compile(r'<i[^>]*class="footnote"[^>]*>.*?</i>', re.S)
_TAG = re.compile(r"<[^>]+>")


def strip_html(s: str) -> str:
    s = _FOOTNOTE.sub("", s)
    s = _NOTE.sub("", s)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = _TAG.sub("", s)
    return html.unescape(s).replace("‏", "").replace("‎", "")


def _addr(i: int, kind: str) -> str:
    if kind == "Talmud":
        return f"{i // 2 + 1}{'ab'[i % 2]}"
    return str(i + 1)


def walk(text, kinds: list[str], prefix: tuple = ()):
    """Yield (address tuple, segment) for a nested Sefaria text."""
    if isinstance(text, str):
        if text.strip():
            yield prefix, text
        return
    if isinstance(text, dict):
        for k, v in text.items():
            yield from walk(v, kinds, prefix + ((k if k else ""),))
        return
    if isinstance(text, list):
        kind = kinds[len(prefix)] if len(prefix) < len(kinds) else "Integer"
        for i, v in enumerate(text):
            yield from walk(v, kinds, prefix + (_addr(i, kind),))


def _load_version(path: str):
    return fetch_json(HF_FILE + urllib.parse.quote(path), delay=0.2)


def load_targums(w: Writer, only: set[str] | None = None):
    texts = _texts("Tanakh/Targum")
    for title, files in sorted(texts.items()):
        folder = next((t for t in TARGUMS if any(f"/Targum/{t}/" in p for ps in files.values() for p in ps)), None)
        if not folder:
            continue
        book_id = next((bid for name, bid in sorted(bible.SEFARIA_TO_ID.items(), key=lambda x: -len(x[0]))
                        if title.endswith(" " + name) or title.endswith(", " + name)), None)
        if not book_id or (only and book_id not in only):
            continue
        key, label, lang = TARGUMS[folder]
        chosen = _choose(title, files)
        for which, (path, meta) in chosen.items():
            data = _load_version(path)
            if not data:
                continue
            vkey = key if which == "Hebrew" else f"{key}-en"
            vlabel = label if which == "Hebrew" else f"English · {label.split(' · ')[1]} ({meta.get('shortVersionTitle') or meta.get('versionTitle')})"
            vlang = lang if which == "Hebrew" else "en"
            kind = ANCIENT if which == "Hebrew" else ENGLISH
            gid = w.group(bible.group_path(book_id), native=bible.SECTION_NATIVE)
            native = next((b[2] for b in bible.TANAKH if b[0] == book_id), None)
            work = w.work(gid, bible.work_key(book_id), bible.NAMES[book_id], title_native=native)
            # Onkelos English from Sefaria duplicates ebible's Etheridge; keep the first loaded.
            if vkey == "onkelos-en" and "onkelos-en" in work.versions:
                continue
            vid = w.version(work, vkey, vlabel, vlang, kind, license=meta.get("license"),
                            source=SITE + title.replace(" ", "_"))
            for addr, seg in walk(data.get("text"), ["Integer", "Integer"]):
                if len(addr) < 2:
                    continue
                w.passage(work, vid, addr[0], f"Chapter {addr[0]}", ".".join(addr[1:]), strip_html(seg), "targum")


def load_rabbinic(w: Writer, only_titles: set[str] | None = None):
    seen = set()
    for root, group, include in RABBINIC:
        texts = _texts(root)
        if not texts:
            page = fetch_json(HF_TREE + urllib.parse.quote("json/" + root.rsplit("/", 1)[0]), delay=0.3) or []
            print(f"  {root}: nothing there; siblings: {[x.get('path') for x in page if isinstance(x, dict)][:30]}")
        stats = {"texts": len(texts), "no Hebrew file": 0, "no open Hebrew version": 0, "loaded": 0}
        for title, files in sorted(texts.items()):
            if title in seen or (include and not include.search(title)):
                continue
            if only_titles and title not in only_titles:
                continue
            if "Hebrew" not in files:
                stats["no Hebrew file"] += 1
                continue
            seen.add(title)
            chosen = _choose(title, files)
            if "Hebrew" not in chosen:
                stats["no open Hebrew version"] += 1
                if stats["no open Hebrew version"] <= 3:
                    print(f"  skip {title}: open versions {sorted(chosen)}; files {[p.rsplit('/', 1)[1] for p in files['Hebrew']][:4]}")
                continue
            stats["loaded"] += 1
            schema = fetch_json(HF_FILE + "schemas/" + urllib.parse.quote(title.replace(" ", "_")) + ".json", delay=0.2) or {}
            node = schema.get("schema") or {}
            kinds = node.get("addressTypes") or ["Integer", "Integer"]
            sections = node.get("sectionNames") or ["Chapter", "Verse"]
            he_title = schema.get("heTitle") or node.get("heTitle")
            # Group under the seder / sub-folder the export uses.
            sub = None
            for p in files["Hebrew"]:
                parts = p.split("/")
                if len(parts) > 5:
                    sub = parts[-4]
            gpath = group + ((sub,) if sub and sub not in group and not sub.startswith("Talmud") else ())
            gid = w.group(gpath)
            citation = ".".join(s.lower() for s in sections[:2])
            work = w.work(gid, "sefaria." + title, title, title_native=he_title, citation=citation)
            for which, (path, meta) in sorted(chosen.items(), key=lambda x: x[0] != "Hebrew"):
                data = _load_version(path)
                if not data:
                    continue
                lang = "hbo" if which == "Hebrew" else "en"
                if which == "Hebrew" and ("Talmud" in root or "Targum" in title):
                    lang = "arc"
                label = ("Hebrew/Aramaic · " if which == "Hebrew" else "English · ") + (
                    meta.get("shortVersionTitle") or meta.get("versionTitle") or "")
                vid = w.version(work, "orig" if which == "Hebrew" else "en", label, lang,
                                ORIGINAL if which == "Hebrew" else ENGLISH,
                                license=meta.get("license"), source=SITE + title.replace(" ", "_"))
                for addr, seg in walk(data.get("text"), kinds):
                    if not addr:
                        continue
                    if len(addr) == 1:
                        book, ref = None, addr[0]
                    else:
                        book, ref = addr[0], ".".join(a for a in addr[1:] if a)
                    label_b = f"{sections[0]} {book}" if book is not None else title
                    w.passage(work, vid, book, label_b, ref or "1", strip_html(seg), "rabbinic")
        print(f"  {root}: {stats}")
