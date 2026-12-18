#!/usr/bin/env python3
"""
Switch a copy of Greek Reader's pipeline (build_db.py) from Greek to Latin editions, for the Latin pack:
corpus canonical-latinLit instead of canonical-greekLit + First1KGreek, "-lat" editions instead of "-grc",
Latin titles and author names as the native ones. Everything else (TEI parsing, books, paragraphs, English
alignment in build_translations.py) is used as it is.

    python latinize.py work/pipeline        (edits work/pipeline/build_db.py in place)
"""
import sys
from pathlib import Path

REPLACE = [
    ('("perseus", ROOT / "corpora" / "canonical-greekLit" / "data"),', '("perseus", ROOT / "corpora" / "canonical-latinLit" / "data"),'),
    ('("first1k", ROOT / "corpora" / "First1KGreek" / "data"),', ''),
    ('return best, found.get("grc")', 'return best, found.get("lat")'),
    ('m = re.match(r"(.+?)-grc(\\d*)$", name)', 'm = re.match(r"(.+?)-lat(\\d*)$", name)'),
    ('if "-grc" not in eurn:', 'if "-lat" not in eurn:'),
    ('text_of(ed, "label", prefer=("grc",))', 'text_of(ed, "label", prefer=("lat",))'),
]


# Some canonical-latinLit files have citation patterns lxml can't evaluate: skip those editions like unparsable ones.
CATCH = ("except (ParseError, etree.XMLSyntaxError, OSError)", "except (ParseError, etree.XMLSyntaxError, etree.XPathError, OSError)")
CATCH_AS = ("except (ParseError, etree.XMLSyntaxError, OSError) as", "except (ParseError, etree.XMLSyntaxError, etree.XPathError, OSError) as")


def main(pipeline: Path):
    t = pipeline / "build_translations.py"
    s = t.read_text(encoding="utf-8")
    if CATCH_AS[0] not in s:
        sys.exit("latinize: Greek Reader's build_translations.py changed (exception list)")
    t.write_text(s.replace(CATCH[0], CATCH[1]), encoding="utf-8")
    p = pipeline / "build_db.py"
    s = p.read_text(encoding="utf-8")
    if CATCH[0] not in s:
        sys.exit("latinize: Greek Reader's build_db.py changed (exception list)")
    s = s.replace(CATCH[0], CATCH[1])
    for old, new in REPLACE:
        if old not in s:
            sys.exit(f"latinize: Greek Reader's build_db.py changed, not found: {old}")
        s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")
    print("build_db.py switched to Latin")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
