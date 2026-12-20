"""ORACC (Open Richly Annotated Cuneiform Corpus): transliterations from the projects' JSON
(CC0 per the JSON headers) and translations from ORACC's text pages, both from the snapshot
on Zenodo (record 24336925), with the live server's JSON as a fallback.

A text with a translation page is read from that page, which shows the transliteration and
the translation side by side; each translation cell spans one or more lines, and those lines
become one passage. Other texts are read from the JSON, one passage per line.
"""
from __future__ import annotations

import io
import json
import re
import zipfile
from pathlib import Path

from lxml import html as lhtml

from sources import cuneify
from db import ENGLISH, MODERN, ORIGINAL, Writer

LICENSE = "CC0 (ORACC open data)"
TR_LICENSE = "ORACC project translation (see project credits)"
SITE = "https://oracc.museum.upenn.edu/"
LANG_CODES = {
    "akkadian": "akk", "sumerian": "sux", "elamite": "elx", "hittite": "hit", "hurrian": "xhu",
    "urartian": "xur", "ugaritic": "uga", "old persian": "peo", "aramaic": "arc", "eblaite": "qeb",
    "greek": "grc", "egyptian": "egy",
}
# Big aggregator projects go last, so a text is filed under the curated project that edits it.
LAST = ("epsd2", "dcclt", "cdli", "contrib", "obta", "ogsl", "osl", "pcsl", "qcat", "xcat", "cmawro")
SKIP = ("ogsl", "osl", "pcsl", "epsd", "qcat", "xcat")   # sign lists and catalogues, not texts


def lang_code(name: str | None) -> str:
    n = (name or "").lower()
    for k, v in LANG_CODES.items():
        if n.startswith(k):
            return v
    return "akk"


def _text(el) -> str:
    for sup in el.iter("sup"):
        sup.text = "{" + (sup.text or "")
        sup.tail = "}" + (sup.tail or "")
    t = el.text_content().replace("\u00a0", " ")
    return re.sub(r"[ \t\r\n]+", " ", t).strip()


def parse_page(data: bytes):
    """-> (title, [(ref, translit, translation or None)], lang) from an ORACC text page."""
    doc = lhtml.fromstring(data.decode("utf-8", errors="replace"))
    title = _text(doc.find(".//h1/a")) if doc.find(".//h1/a") is not None else ""
    pager = doc.find(".//div[@id='p4Pager']")
    lang = (pager.get("data-lang") if pager is not None else None) or "en"
    table = doc.find(".//table[@class='transliteration']")
    if table is None:
        return title, [], lang
    groups: list[dict] = []
    remaining = 0
    for tr in table.iter("tr"):
        cls = tr.get("class") or ""
        if not cls.startswith("l"):
            continue
        lab = tr.find(".//span[@class='xlabel ']")
        label = (lab.text or "").replace("\u00a0", " ").strip() if lab is not None else ""
        tl = tr.find("./td[@class='tlit']")
        tlit = _text(tl) if tl is not None else ""
        xtr = tr.find("./td[@class='t1 xtr']")
        if xtr is not None:
            xl = xtr.find(".//span[@class='xtr-label']")
            xlabel = (xl.text or "").replace("\u00a0", " ").strip().strip("()") if xl is not None else ""
            if xl is not None:
                xl.getparent().remove(xl)
            groups.append({"ref": xlabel, "lines": [], "tr": _text(xtr)})
            remaining = int(xtr.get("rowspan") or 1)
        elif remaining <= 0 and (label or not groups):
            groups.append({"ref": "", "lines": [], "tr": None})
        remaining -= 1
        if not tlit:
            continue
        g = groups[-1]
        if not label and g["lines"]:
            g["lines"][-1] = (g["lines"][-1][0], g["lines"][-1][1] + "\n" + tlit)   # interlinear line
        else:
            g["lines"].append((label, tlit))
    out = []
    for g in groups:
        if not g["lines"]:
            continue
        lines = g["lines"]
        ref = g["ref"] or (lines[0][0] if len(lines) == 1 else f"{lines[0][0]}–{lines[-1][0].split(' ')[-1]}")
        text = lines[0][1] if len(lines) == 1 else "\n".join(f"{lab} {t}" for lab, t in lines)
        out.append((ref or "?", text, g["tr"] or None))
    return title, out, lang


def cdl_lines(d: dict) -> list[tuple[str, str]]:
    lines: list[list] = []

    def walk(n):
        if not isinstance(n, dict):
            return
        node = n.get("node")
        if node == "d" and n.get("type") == "line-start":
            lines.append([n.get("label") or n.get("n") or "?", []])
        elif node == "l":
            frag = n.get("frag") or (n.get("f") or {}).get("form")
            if frag and lines:
                lines[-1][1].append(frag)
        for c in n.get("cdl", []) or []:
            walk(c)

    walk(d)
    return [(lab, " ".join(ws)) for lab, ws in lines if ws]


def _json(zf: zipfile.ZipFile, name: str | None) -> dict:
    """A JSON member, or {} when it is missing, empty or broken (some projects ship empty files)."""
    if not name:
        return {}
    try:
        data = json.loads(zf.read(name).decode("utf-8", errors="replace") or "{}")
    except (ValueError, KeyError):
        print(f"  ! bad json {zf.filename}:{name}")
        return {}
    return data if isinstance(data, dict) else {}


def _project_zips(corpora: Path) -> list[Path]:
    root = corpora / "oracc" / "jsonzip"
    zips = sorted(root.glob("*.zip")) if root.exists() else []
    return sorted(zips, key=lambda z: (z.stem.split("-")[0] in LAST, z.stem))


def load(w: Writer, corpora: Path, limit: int | None = None) -> set[str]:
    """Returns the text ids (P/Q/X numbers) loaded, so CDLI can skip them."""
    seen: set[str] = set()
    trroot = corpora / "oracc" / "translations"
    zips = _project_zips(corpora)
    if not zips:
        print("  missing oracc")
        return seen
    names: dict[str, str] = {}
    for z in zips:
        top = z.stem.split("-")[0]
        if top in SKIP:
            continue
        try:
            zf = zipfile.ZipFile(z)
        except zipfile.BadZipFile:
            continue
        with zf:
            members = zf.namelist()
            meta_name = next((m for m in members if m.endswith("metadata.json")), None)
            cat_name = next((m for m in members if m.endswith("catalogue.json")), None)
            meta = _json(zf, meta_name)
            cat = _json(zf, cat_name).get("members") or {}
            pname = (meta.get("config") or {}).get("name") or z.stem
            ppath = (meta.get("config") or {}).get("pathname") or z.stem.replace("-", "/")
            names[ppath] = pname
            top_name = names.get(top, pname if "/" not in ppath else top.upper())
            texts = sorted(m for m in members if "/corpusjson/" in m and m.endswith(".json"))
            n_loaded = 0
            for m in texts:
                tid = m.rsplit("/", 1)[1][:-5]
                if tid in seen:
                    continue
                c = cat.get(tid, {})
                page = trroot / ppath / f"{tid}.html"
                lines_tr = None
                title = c.get("designation") or tid
                lang = "en"
                if page.exists():
                    try:
                        ptitle, lines_tr, lang = parse_page(page.read_bytes())
                        title = c.get("designation") or ptitle or tid
                    except Exception as e:  # noqa: BLE001 - a broken page falls back to the JSON
                        print(f"  ! {page}: {e}")
                        lines_tr = None
                if not lines_tr:
                    try:
                        lines = cdl_lines(json.loads(zf.read(m)))
                    except Exception:  # noqa: BLE001
                        continue
                    if not lines:
                        continue
                    lines_tr = [(ref, text, None) for ref, text in lines]
                seen.add(tid)
                group = ["Cuneiform", "ORACC", top_name] + ([pname] if "/" in ppath and pname != top_name else [])
                genre = c.get("genre")
                if genre and len([t for t in texts]) > 300:
                    group.append(genre)
                gid = w.group(tuple(group))
                info = "; ".join(x for x in (c.get("period"), c.get("provenience"), c.get("genre"), c.get("subgenre"),
                                             c.get("museum_no"), c.get("credits")) if x)
                work = w.work(gid, f"oracc.{tid}", f"{title} ({tid})" if title != tid else tid,
                              info=info or None, citation="line")
                code = lang_code(c.get("language"))
                src = f"{SITE}{ppath}/{tid}"
                cuneify.add_signs(w, work, [(r, t) for r, t, _ in lines_tr], code, src, "oracc", corpora, None, title)
                vid = w.version(work, "atf", f"{(c.get('language') or 'Cuneiform').split()[0]} · transliteration (ORACC)",
                                code, ORIGINAL, license=LICENSE, source=src)
                for ref, text, _ in lines_tr:
                    w.passage(work, vid, None, title, ref, text, "oracc")
                if any(t for _, _, t in lines_tr):
                    is_en = lang == "en"
                    tvid = w.version(work, "en" if is_en else lang, ("English" if is_en else lang) + " · ORACC translation",
                                     lang, ENGLISH if is_en else MODERN, license=TR_LICENSE, source=src)
                    for ref, _, t in lines_tr:
                        if t:
                            w.passage(work, tvid, None, title, ref, t, "oracc")
                n_loaded += 1
                if limit and n_loaded >= limit:
                    break
    return seen
