"""E-books (EPUB) and Project Gutenberg texts read into chapters of paragraphs."""
import html
import re
import zipfile
from dataclasses import dataclass

TENS = r"(?:twenty|thirty|forty|fifty)[- ]?"
WORDS = (rf"(?:{TENS}(?:one|two|three|four|five|six|seven|eight|nine)|twenty|thirty|forty|fifty|eleven|twelve|thirteen|fourteen|fifteen|"
         r"sixteen|seventeen|eighteen|nineteen|one|two|three|four|five|six|seven|eight|nine|ten)")
NUMBER = rf"(?:\d+\b|[IVXLCivxlc]+\b|{WORDS})"
PREFATORY = r"|(?:introduction|introductory|preface|foreword|conclusion|appendix|epilogue)\b(?: note)?\W*$"
# What chapters are called, in the order of preference; the first that occurs three times is taken.
FAMILIES = [rf"chapter\s+{NUMBER}(?:\W+part \d)?", rf"[\w-]+ (?:day|lesson)\W*$", rf"(?:section|part|letter|sermon|lecture)\s+{NUMBER}", r"[IVXL]{1,7}\.?$"]


@dataclass
class Block:
    text: str
    heading: bool = False    # marked as one in the e-book


def clean(s):
    s = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br[^>]*>", " ", s)))
    return re.sub(r"\s+", " ", s.replace("\u00ad", "")).strip()


def epub(path):
    """The paragraphs and headings of an EPUB in reading order, without the title page and table of contents."""
    z = zipfile.ZipFile(path)
    opf = next(n for n in z.namelist() if n.endswith(".opf"))
    meta = z.read(opf).decode("utf-8", "replace")
    items = {}
    for tag in re.findall(r"<(?:opf:)?item\b[^>]*>", meta):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        items[a.get("id")] = a.get("href", "")
    base = opf.rsplit("/", 1)[0] + "/" if "/" in opf else ""
    out = []
    for ref in re.findall(r'<(?:opf:)?itemref\b[^>]*idref="([^"]+)"', meta):
        name = base + html.unescape(items.get(ref, ""))
        if name not in z.namelist():
            continue
        body = z.read(name).decode("utf-8", "replace")
        body = body[max(0, body.find("<body")):]
        for m in re.finditer(r"<(h[1-6]|p|li|div|blockquote)\b[^>]*>((?:(?!<(?:h[1-6]|p|li|div|blockquote)\b).)*?)</\1>", body, re.S):
            text = clean(m[2])
            if text:
                out.append(Block(text, m[1][0] == "h"))
    return out


def gutenberg(path):
    """The paragraphs of a Project Gutenberg text, without its header, license and transcriber's notes."""
    raw = open(path, "rb").read()
    try:
        t = raw.decode("utf-8")
    except UnicodeDecodeError:
        t = raw.decode("latin-1")
    t = t.replace("\r", "")
    begin = re.search(r"\*\*\*\s*START OF.*?\*\*\*", t, re.S)
    end = re.search(r"\*\*\*\s*END OF|\n\s*End of (?:the )?Project Gutenberg|\n\W*Transcriber'?s'? Notes?\b(?=[\s\S]{0,6000}\Z)", t, re.I)
    t = t[begin.end() if begin else 0:end.start() if end else None]
    t = re.sub(r"\[Illustration[^\]]*\]", "", t)
    t = t.replace("--", "—").replace("_", "").replace("=", "")
    return [Block(re.sub(r"\s+", " ", b).strip()) for b in re.split(r"\n\s*\n", t) if b.strip(" \n*-")]


def title_like(b):
    return len(b.text) < 110 and (b.heading or b.text.isupper() or bool(re.fullmatch(r"(?:[A-Z\d][\w’'.,:;-]*|of|the|and|to|in|on|a|for|with|or|by|as|is|at|from|his|our|[–—&-])(?:\s+(?:[A-Z\d“\"][\w’'”\".,:;!?-]*|of|the|and|to|in|on|a|an|for|with|or|by|as|is|at|from|his|our|not|unto|[–—&-]))*", b.text))
                                    ) and not re.search(r"[a-z]\.$|\d[-–]\d|\d:\d", b.text)


def tidy(label):
    """"CHAPTER ONE" + "THE SCHOOL OF CHRIST" as "Chapter 1 · The School of Christ"."""
    small = {"Of", "The", "And", "To", "In", "On", "A", "An", "For", "With", "Or", "By", "As", "Is", "At", "From", "Unto", "But"}
    if sum(c.islower() for c in label) < 0.4 * sum(c.isalpha() for c in label):
        words = re.sub(r"[^\W\d_]+(?:['’][^\W\d_]+)?", lambda m: m[0] if re.fullmatch(r"[IVXL]+", m[0]) and len(m[0]) > 1 or m[0] == "I"
                       else m[0].capitalize(), label).split(" ")
        label = " ".join(w.lower() if w in small and i and words[i - 1][-1] not in ".:·–—" else w for i, w in enumerate(words))
    label = re.sub(r"\b(Psalm|Chap\.|Chapter|Capitolo|Caput|CAPUT) ([IVXLC][ivxlc]+|[IVXLC]+)\b", lambda m: f"{m[1].capitalize()} {m[2].upper()}", label)
    return re.sub(r"\s+", " ", label).strip(" .:–—-")


def heading(b, heads):
    """The match if the block opens a chapter; not a sentence, and not a line of a table of contents ("Moses 12")."""
    t = b.text
    m = re.match(heads, t, re.I) if len(t) < 140 else None
    rest = t[m.end():] if m else ""
    return None if not m or re.search(r"[a-z]{3,}\.$", rest) or re.search(r"\w\W+\d+$", rest) else m


def family(blocks):
    for f in FAMILIES:
        if sum(bool(heading(b, f)) for b in blocks) >= 3:
            return f
    return FAMILIES[0]


def sections(blocks, heads=None, start=None, end=None, least=350):
    """[(label, [paragraph])]. A chapter opens with a block that matches `heads`; what comes before `start` or after `end` is left out."""
    if start:
        blocks = blocks[max(i for i, b in enumerate(blocks) if re.match(start, b.text)):]
    if end:
        blocks = blocks[:max(i for i, b in enumerate(blocks) if re.match(end, b.text))]
    heads = heads[1:] if heads and heads[0] == "!" else (heads or family(blocks)) + PREFATORY      # "!": only these
    out, label, body = [], "", []

    def done():
        if sum(map(len, body)) >= least:
            out.append((tidy(label), body))

    i = 0
    while i < len(blocks):
        m = heading(blocks[i], heads)
        if m:
            done()
            number, rest = m[0].strip(" .:"), blocks[i].text[m.end():].strip(" .:–—-")
            parts = [rest] if rest else []
            i += 1
            if not parts and i < len(blocks) and len(blocks[i].text) < 70 and not re.match(r"[\"'“‘(\[]", blocks[i].text) and not re.search(r"\d:\d|[a-z]\. [A-Z]", blocks[i].text):
                parts.append(blocks[i].text.strip(" ."))      # right under a bare number stands its title, however it is written
                i += 1
            while i < len(blocks) and len(parts) < 3 and title_like(blocks[i]) and not heading(blocks[i], heads):
                parts.append(blocks[i].text.strip(" ."))
                i += 1
            label, body = " · ".join(tidy(x) for x in (number, " ".join(parts)) if x), []
            continue
        body.append(blocks[i].text)
        i += 1
    done()
    return out
