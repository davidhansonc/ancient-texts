"""Books of the Christian Classics Ethereal Library (ThML) read into chapters of paragraphs, with their footnotes."""
import html
import re
import xml.etree.ElementTree as ET

SKIP = {"index", "indexes", "title page", "contents", "table of contents", "subject index", "index of scripture references", "list of illustrations"}
BLOCK = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "l", "li", "td", "th", "verse", "lg", "div", "table", "tr", "blockquote", "ul", "ol", "dl", "dt", "dd"}


def parse(path):
    t = path.read_text("utf-8", errors="replace")
    t = t[t.index("<ThML.body"):t.index("</ThML.body>") + len("</ThML.body>")]
    t = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[\da-fA-F]+);)(\w+);", lambda m: html.escape(html.unescape(m[0])), t)
    return ET.fromstring(t)


def squeeze(s):
    return re.sub(r"\s+", " ", s).strip()


class Chapter:
    def __init__(self, titles):
        self.titles = titles
        self.paragraphs = []         # [text]
        self.notes = []              # [(paragraph number, mark, text)]


def text_of(e, notes):
    """The words of an element; its footnotes go to `notes`."""
    out = [e.text or ""]
    for c in e:
        if c.tag == "note":
            words = squeeze(" ".join(text_of(x, []) for x in c) if len(c) else c.text or "") or squeeze("".join(c.itertext()))
            if words:
                mark = c.get("n") or ""
                if words.startswith(mark + " ") and not re.match(r"\d ?(?:Sam|Ki|Chr|Mac|Cor|Th|Tim|Pet|Jo|Es)", words):
                    words = words[len(mark) + 1:]        # its number stands in the note too
                notes.append((mark, words))
        elif c.tag == "br":
            out.append(" ")
        elif c.tag not in ("pb", "index", "insertIndex", "img"):
            out.append(text_of(c, notes))
        out.append(c.tail or "")
    return "".join(out)


def chapters(path, skip=r"$^", rows=None):
    """[Chapter], one for every division that has text of its own; titles run from the outermost division inwards.
    `rows` reads a table another way: [(cells, notes, whether each cell is a paragraph)]."""
    out = []

    def add(chapter, e, notes=None):
        notes = [] if notes is None else notes
        t = squeeze(text_of(e, notes))
        if t:
            chapter.paragraphs.append(t)
        elif not chapter.paragraphs:
            return
        chapter.notes += [(len(chapter.paragraphs), n, w) for n, w in notes]

    def walk(e, chapter):
        for c in e:
            if re.fullmatch(r"div\d", c.tag):
                title = squeeze(c.get("title") or "")
                if title.lower().strip(".") in SKIP or re.match(skip, title):
                    continue
                inner = Chapter(chapter.titles + [title])
                out.append(inner)
                walk(c, inner)
            elif re.fullmatch(r"h\d", c.tag):
                if not chapter.paragraphs and not c.findall(".//note"):          # the heading is the chapter's title
                    continue
                add(chapter, c)
            elif c.tag in ("div", "blockquote", "table", "ul", "ol", "dl", "verse", "center") and any(x.tag in BLOCK for x in c):
                if c.tag == "verse":
                    notes = []
                    lines = [squeeze(text_of(x, notes)) for x in c.iter() if x.tag == "l"]
                    if lines:
                        chapter.paragraphs.append("\n".join(x for x in lines if x))
                        chapter.notes += [(len(chapter.paragraphs), n, w) for n, w in notes]
                elif c.tag == "table" and rows:
                    for cells, notes, apart in rows(c):
                        cells = [x for x in cells if x]
                        if cells:
                            chapter.paragraphs += cells if apart else [" | ".join(cells)]
                            chapter.notes += [(len(chapter.paragraphs), n, w) for n, w in notes]
                else:
                    walk(c, chapter)
            elif c.tag == "tr":
                notes = []
                cells = [squeeze(text_of(x, notes)) for x in c]
                if any(cells):
                    chapter.paragraphs.append(" | ".join(x for x in cells if x))
                    chapter.notes += [(len(chapter.paragraphs), n, w) for n, w in notes]
            elif c.tag not in ("pb", "index", "insertIndex", "style", "img", "script", "hr"):
                add(chapter, c)

    walk(parse(path), Chapter([]))
    return [c for c in out if sum(map(len, c.paragraphs)) > 60]
