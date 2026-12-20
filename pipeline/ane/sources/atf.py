"""Shared helpers for ATF transliterations (CDLI, ORACC)."""
from __future__ import annotations

import re

SURFACES = {
    "obverse": "obv.", "reverse": "rev.", "left": "l.e.", "right": "r.e.", "top": "t.e.", "bottom": "b.e.",
    "edge": "e.", "seal": "seal", "face": "face", "surface": "surf.", "fragment": "frag.",
}
ROMAN = ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv",
         "xvi", "xvii", "xviii", "xix", "xx"]

LANGS = {
    "sux": "sux", "akk": "akk", "elx": "elx", "xhu": "xhu", "xur": "xur", "uga": "uga", "hit": "hit",
    "peo": "peo", "qpc": "qpc", "qpe": "qpe", "qcu": "qcu", "qeb": "qeb", "nlc": "nlc", "arc": "arc",
}

SUBSCRIPT = str.maketrans("0123456789x", "₀₁₂₃₄₅₆₇₈₉ₓ")


def pretty(t: str) -> str:
    """ASCII ATF -> conventional Unicode: sz->š, s,->ṣ, t,->ṭ, h->ḫ, j->ŋ, sign indices as subscripts."""
    t = t.replace("sz", "š").replace("SZ", "Š").replace("s,", "ṣ").replace("S,", "Ṣ")
    t = t.replace("t,", "ṭ").replace("T,", "Ṭ").replace("s'", "ś").replace("S'", "Ś")
    t = re.sub(r"(?<=[a-zšṣṭśŋḫ])(\d+|x)(?=[-.\s}\])#!?*]|$)", lambda m: m.group(1).translate(SUBSCRIPT), t)
    return t


class Tablet:
    """Collects lines and translations of one text as (ref, text) pairs."""

    def __init__(self):
        self.surface = ""
        self.column = ""
        self.lines: list[tuple[str, str]] = []
        self.tr: dict[str, list[str]] = {}
        self.last_ref: str | None = None

    def prefix(self) -> str:
        return " ".join(x for x in (self.surface, self.column) if x)

    def directive(self, line: str):
        word = line[1:].split()
        if not word:
            return
        d = word[0].lower()
        rest = " ".join(word[1:])
        if d in ("tablet", "object", "envelope", "prism", "cylinder", "bulla", "docket"):
            return
        if d == "column":
            n = rest.strip().rstrip("'").split()[0] if rest.strip() else ""
            self.column = ROMAN[int(n)] if n.isdigit() and int(n) < len(ROMAN) else n
            return
        if d in SURFACES:
            self.surface = (SURFACES[d] + (" " + rest if rest and d in ("seal", "face", "fragment", "surface") else "")).strip()
            self.column = ""
            return
        if d in ("h1", "h2", "h3"):
            return
        self.surface, self.column = d, ""

    def add_line(self, label: str, text: str):
        ref = f"{self.prefix()} {label}".strip()
        # Keep refs unique even when a column number repeats.
        base, n = ref, 2
        existing = {r for r, _ in self.lines}
        while ref in existing:
            ref = f"{base} ({n})"
            n += 1
        self.lines.append((ref, text))
        self.last_ref = ref

    def add_translation(self, text: str):
        if self.last_ref:
            self.tr.setdefault(self.last_ref, []).append(text)


LINE = re.compile(r"^([0-9a-zA-Z'′.]+?)\.\s+(.*)$")


def parse_body(lines: list[str]) -> Tablet:
    t = Tablet()
    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("@"):
            t.directive(line.strip())
        elif line.startswith("#tr.en:") or line.startswith("#tr.en "):
            t.add_translation(line.split(":", 1)[1].strip() if ":" in line else line[6:].strip())
        elif line.startswith(("#", ">>", "<<", "||", "=:", "$", "&")):
            continue
        elif line.startswith("=") or line.startswith(" "):
            continue
        else:
            m = LINE.match(line.strip())
            if m:
                t.add_line(m.group(1), pretty(m.group(2).strip()))
    return t
