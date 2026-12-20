"""Turn an ATF transliteration into Unicode cuneiform signs, using the ORACC Sign List (osl.asl, CC0).

Each sign reading (a, be, ŋeš₂, KUR, 3(diš) ...) names one sign, so the conversion is a lookup.
Signs inside [ ] (broken, restored by the editor) become "…", unknown readings and x become "·",
and determinatives ({d}, {ki}) are written as signs like any other. The result uses standard
Unicode sign shapes, not the script of the tablet's own period.
"""
from __future__ import annotations

import re
from pathlib import Path

_SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉ₓ", "0123456789x")
_UNSUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

# Determinatives and shorthand that are not readings in the sign list.
SPECIAL = {"d": "AN", "m": "DIŠ", "1": "DIŠ", "f": "MUNUS", "mul": "MUL", "lu₂": "LU₂", "ki": "KI"}


class SignList:
    def __init__(self, path: Path):
        self.by_value: dict[str, str] = {}
        self.by_name: dict[str, str] = {}
        sign_ucun = None
        form_ucun = None
        in_form = False
        pending_names: list[str] = []
        pending_values: list[str] = []

        def flush():
            u = (form_ucun if in_form else None) or sign_ucun
            if u:
                for n in pending_names:
                    self.by_name.setdefault(n, u)
                for v in pending_values:
                    self.by_value.setdefault(v, u)
            pending_names.clear()
            pending_values.clear()

        for raw in path.read_text("utf-8", errors="replace").splitlines():
            if not raw.startswith("@"):
                continue
            tag, _, rest = raw.partition("\t") if "\t" in raw else raw.partition(" ")
            rest = rest.strip()
            if tag == "@sign":
                flush()
                in_form, sign_ucun, form_ucun = False, None, None
                pending_names.append(rest)
            elif tag == "@form":
                flush()
                in_form, form_ucun = True, None
                pending_names.append(rest.split()[0] if rest else rest)
            elif tag == "@end":
                flush()
                if rest.startswith("form"):
                    in_form, form_ucun = False, None
            elif tag == "@ucun":
                if in_form:
                    form_ucun = rest
                else:
                    sign_ucun = rest
            elif tag == "@aka":
                pending_names.append(rest)
            elif tag == "@v":
                v = rest.split()[0].rstrip("?") if rest else ""
                if v and "ₓ" not in v and not v.startswith("%"):
                    pending_values.append(v)
        flush()

    def sign(self, reading: str) -> str | None:
        r = reading.strip()
        if not r:
            return None
        if r in SPECIAL:
            return self.by_name.get(SPECIAL[r])
        low = r.lower()
        for cand in (low, low.replace("h", "ḫ"), _subscripts(low), _subscripts(low).replace("h", "ḫ")):
            u = self.by_value.get(cand)
            if u:
                return u
        for cand in (r, r.upper(), r.upper().replace("H", "Ḫ"), _subscripts(r.upper())):
            u = self.by_name.get(cand)
            if u:
                return u
        return None


def _subscripts(r: str) -> str:
    """be2 -> be₂ (the sign list writes indices as subscripts); leaves 3(diš) alone."""
    return re.sub(r"(?<=[^\d(])(\d+)$", lambda m: m.group(1).translate(_UNSUB), r)


_DET = re.compile(r"\{\{?([^}]*)\}\}?")
_SPLIT = re.compile(r"[-.+:]")
_NUM = re.compile(r"^\d+\([^)]*\)$")


def cuneify(text: str, sl: SignList) -> str | None:
    """The transliteration in cuneiform, or None when too little of it could be converted."""
    out_words = []
    broken = False
    known = total = 0
    for word in text.split():
        if word in {"...", "…"}:
            out_words.append("…")
            continue
        signs: list[str] = []
        # Determinatives become separate readings in place.
        word = _DET.sub(lambda m: f"-{m.group(1)}-", word)
        # Track [ ] state character by character on the sign readings.
        for part in re.split(r"([-.+:\[\]])", word):
            if part == "[":
                broken = True
                if not signs or signs[-1] != "…":
                    signs.append("…")
                continue
            if part == "]":
                broken = False
                continue
            if not part or part in "-.+:":
                continue
            reading = re.sub(r"[#!?*⸢⸣<>()]", "", part) if not _NUM.match(re.sub(r"[#!?*⸢⸣<>]", "", part)) \
                else re.sub(r"[#!?*⸢⸣<>]", "", part)
            reading = reading.replace("...", "").replace("…", "")
            if not reading:
                continue
            if broken:
                if not signs or signs[-1] != "…":
                    signs.append("…")
                continue
            total += 1
            if reading.lower() in {"x", "n"}:
                signs.append("·")
                continue
            u = sl.sign(reading)
            if u:
                known += 1
                signs.append(u)
            else:
                signs.append("·")
        if signs:
            out_words.append("".join(signs))
    if total == 0 or known < max(1, total * 0.6):
        return None
    return re.sub(r"(…\s*)+", "… ", " ".join(out_words)).strip()


if __name__ == "__main__":   # python cuneify.py osl.asl "a-na {d}UTU be-li₂-ia"
    import sys
    s = SignList(Path(sys.argv[1]))
    print(len(s.by_value), "values,", len(s.by_name), "names")
    for t in sys.argv[2:]:
        print(t, "->", cuneify(t, s))


# --- used by the ORACC, CDLI and ETCSL loaders --------------------------------
_LOADED: dict[str, SignList | None] = {}
LABEL = "Cuneiform · signs (generated from the transliteration)"
NOTE = "Signs generated from the transliteration with the ORACC Sign List (CC0); standard sign shapes."


def signlist(corpora: Path) -> SignList | None:
    key = str(corpora)
    if key not in _LOADED:
        p = corpora / "osl" / "osl.asl"
        _LOADED[key] = SignList(p) if p.exists() else None
        if _LOADED[key] is None:
            print(f"  missing {p}: no cuneiform signs")
    return _LOADED[key]


def add_signs(w, work, lines, lang: str, source: str | None, source_name: str, corpora: Path,
              book_ref=None, book_label: str = ""):
    """Add a "Cuneiform signs" version made from (ref, transliteration) lines; lines it can't
    convert are left out. Call it before adding the transliteration so the signs come first."""
    sl = signlist(corpora)
    if sl is None:
        return
    out = []
    for ref, text in lines:
        conv = [cuneify(t, sl) for t in text.split("\n")]
        conv = [c for c in conv if c]
        if conv:
            out.append((ref, "\n".join(conv)))
    if len(out) < max(1, len(lines) // 3):
        return
    from db import ORIGINAL
    vid = w.version(work, "cun", LABEL, lang, ORIGINAL, license=NOTE, source=source, rtl=False)
    for ref, text in out:
        w.passage(work, vid, book_ref, book_label, ref, text, source_name)
