"""Texts of The Latin Library, from the copy at github.com/cltk/lat_text_latin_library: a paragraph is a line, and so is a heading."""
import re

import texts

URL = "https://raw.githubusercontent.com/cltk/lat_text_latin_library/master/"
SITE = r"(?:The Latin Library|The Classics Page|Christian Latin|Neo-Latin|Hugo of (?:St\.|Saint) Victor|St\. Bonaventure)\W*$"


def chapters(path, heads, start=None):
    """[(label, [paragraph])]; a chapter opens with a line that matches `heads`; a bare "CAPUT I" takes its title from the line below."""
    lines = [re.sub(r"\s+", " ", x).strip() for x in path.read_text("utf-8").splitlines()]
    lines = [x for x in lines if x and not re.match(SITE, x)]
    if start:
        lines = lines[next(i for i, x in enumerate(lines) if re.match(start, x)):]
    found, i = [], 0
    while i < len(lines):
        x = lines[i]
        i += 1
        if len(x) < 260 and re.match(heads, x):
            if re.fullmatch(r"(?i)caput \w+", x) and i < len(lines):
                x = f"{x} · {lines[i]}"
                i += 1
            found.append((texts.tidy(re.sub(r"\[\d+[A-D]\] ?", "", x)), []))
        elif found:
            found[-1][1].append(re.sub(r"\s*\[\d+[A-D]\]\s*", " ", x).strip())
    return [c for c in found if c[1]]
