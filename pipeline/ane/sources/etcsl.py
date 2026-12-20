"""Sumerian literature from the Electronic Text Corpus of Sumerian Literature (etcsl.orinst.ox.ac.uk).

Each composition has a composite transliteration (c.N.N.N) and an English translation (t.N.N.N)
in paragraphs; each transliteration line links to its translation paragraph, which is how the
two are lined up here.
"""
from __future__ import annotations

import html
import re

from sources import cuneify
from db import ENGLISH, ORIGINAL, Writer
from net import fetch

BASE = "https://etcsl.orinst.ox.ac.uk/"
CGI = BASE + "cgi-bin/etcsl.cgi?text="
LICENSE = "ETCSL, University of Oxford (free for non-commercial use)"
CATEGORIES = {
    "0": "Ancient literary catalogues",
    "1": "Narratives and mythology",
    "2": "Royal praise poetry and historical compositions",
    "3": "Literary letters and law codes",
    "4": "Hymns and cult songs",
    "5": "Other literature",
    "6": "Proverbs",
}
SUB = str.maketrans("0123456789x", "₀₁₂₃₄₅₆₇₈₉ₓ")


def _get(url: str) -> str | None:
    data = fetch(url, delay=1.0)
    return data.decode("utf-8", errors="replace") if data else None


def _text(fragment: str) -> str:
    s = re.sub(r"<sup>(.*?)</sup>", r"{\1}", fragment, flags=re.S)
    s = re.sub(r"<sub>(.*?)</sub>", lambda m: m.group(1).translate(SUB), s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def composition_ids() -> list[str]:
    ids: set[str] = set()
    index = _get(BASE + "edition2/etcslbycat.php") or ""
    wild = sorted(set(re.findall(r"text=(c\.[0-9.]+)\*", index)))
    for wc in wild:
        page = _get(CGI + wc + "*") or ""
        ids.update(re.findall(r"text=(c\.\d+(?:\.\d+)+)(?![\d.*])", page))
    ids.update(re.findall(r"text=(c\.\d+(?:\.\d+)+)(?![\d.*])", index))
    return sorted(ids, key=lambda s: [int(x) if x.isdigit() else x for x in s[2:].split(".")])


def parse_composite(page: str):
    title = _text((re.search(r"<h2>(.*?)</h2>", page, re.S) or [None, ""])[1])
    lines = []
    for row in re.findall(r"<tr>(.*?)</tr>", page, re.S):
        m = re.search(r"lineid=(t[\w.]+)'>([^<]*)</a>", row)
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if not m or len(cells) < 2:
            continue
        label = m.group(2).strip().rstrip(".")
        text = _text(cells[-1])
        if text:
            lines.append((m.group(1), label, text))
    return title, lines


def parse_translation(page: str):
    paras = []
    for p in re.findall(r"<p>(.*?)</p>", page, re.S):
        m = re.search(r"<a href='[^']*lineid=[^']*'>([^<]*)</a><a name='(t[\w.]+)'></a>(.*)", p, re.S)
        if m:
            paras.append((m.group(2), m.group(1).strip().rstrip("."), _text(m.group(3))))
    return paras


def load(w: Writer, limit: int | None = None, corpora=None):
    ids = composition_ids()
    print(f"  etcsl: {len(ids)} compositions")
    for n, cid in enumerate(ids):
        if limit and n >= limit:
            break
        comp = _get(CGI + cid + "&display=Crit&charenc=gcirc")
        if not comp:
            continue
        title, lines = parse_composite(comp)
        if not lines:
            continue
        tr_page = _get(CGI + "t" + cid[1:])
        paras = parse_translation(tr_page) if tr_page else []
        cat = CATEGORIES.get(cid.split(".")[1], "Other literature")
        gid = w.group(("Cuneiform", "Sumerian literature (ETCSL)", cat))
        work = w.work(gid, f"etcsl.{cid[2:]}", title or cid, info=f"ETCSL {cid[2:]}", citation="line")
        # One passage per translation paragraph: the lines it covers, then its English.
        by_para: dict[str, list[tuple[str, str]]] = {}
        for pid, label, text in lines:
            by_para.setdefault(pid, []).append((label, text))
        refs = {}
        for pid, label, _ in paras:
            refs[pid] = label
        order = []
        for pid, label, text in lines:
            if pid not in order:
                order.append(pid)
        chunks = []
        for pid in order:
            ls = by_para[pid]
            ref = refs.get(pid) or (ls[0][0] if len(ls) == 1 else f"{ls[0][0]}-{ls[-1][0]}")
            chunks.append((ref, "\n".join(t for _, t in ls)))
        if corpora is not None:
            cuneify.add_signs(w, work, chunks, "sux", CGI + cid, "etcsl", corpora, None, title)
        sux = w.version(work, "sux", "Sumerian · composite transliteration (ETCSL)", "sux", ORIGINAL,
                        license=LICENSE, source=CGI + cid)
        for ref, text in chunks:
            w.passage(work, sux, None, title, ref, text, "etcsl")
        if paras:
            en = w.version(work, "en", "English · ETCSL translation", "en", ENGLISH, license=LICENSE,
                           source=CGI + "t" + cid[1:])
            for pid, label, text in paras:
                w.passage(work, en, None, title, label, text, "etcsl")
