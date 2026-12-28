"""Russian works for the Orthodox pack, from books at archive.org: the text under the page images, or the words read from them.

    python russian.py FOLDER       # FOLDER: the files of BOOKS, .pdf (read with pdftotext) or .txt

writes data/orthodox-russian.txt.xz, in the form that greek.py describes. The sources are in SOURCES.
"""
import html
import lzma
import re
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path

FILE = Path(__file__).resolve().parent / "data" / "orthodox-russian.txt.xz"
THEOPHAN = "Svt.FeofanZatvornik_biblecomments"
SOURCES = {                                          # {name in FOLDER: (archive.org item, what its file's name has)}
    "eph": (THEOPHAN, "Святитель … К Ефесянам.pdf"), "gal": (THEOPHAN, "Святитель … К Галатам.pdf"), "col": (THEOPHAN, "Святитель … К Колоссянам к Филиппийцам.pdf"),
    "thess": (THEOPHAN, "Святитель … К Солунянам к Филимону к Евреям.pdf"), "tim": (THEOPHAN, "Святитель … К Титу к Тимофейу.pdf"), "1cor": (THEOPHAN, "Святитель … К Коринфянам первого.pdf"),
    "2cor": (THEOPHAN, "Святитель … К коринфянам второго.pdf"), "rom1": (THEOPHAN, "Святитель … К Римлянам главы 1-8.pdf"), "rom2": (THEOPHAN, "Святитель … К Римлянам главы 9-16.pdf"),
    "ps118": (THEOPHAN, "Святитель … Псалом Давиду 118.pdf"), **{f"dob{n}": ("ii_20211101", f"Добротолюбие. Том {t}_djvu.txt") for n, t in enumerate(("I", "II", "III", "IV", "V"), 1)},
    "sym1": ("1_20230423_20230423_2014", "pdf"), "sym2": ("2_20230423_202304", "pdf"), "sym3": ("3_20230423_20230423_2022", "pdf"), "ign3": ("B-001-026-709-ALL", "pdf"), "bran": ("B-001-027-773-ALL", "pdf"),
    "blackmore": ("doctrineofrussia00blac", "_djvu.txt"), "mlic": ("MyLifeInChrist", "_djvu.txt"), "j805": ("B-001-032-805-ALL", "_djvu.txt"), "j806": ("B-001-032-806-ALL", "_djvu.txt"), "kat": ("bub_gb_H0aFlfTopQ4C", "_djvu.txt"), "strannik": ("strannik_202301", "epub"),
}
NUMBERS = "перв втор трет четверт пят шест седьм восьм девят десят одиннадцат двенадцат тринадцат четырнадцат пятнадцат шестнадцат семнадцат восемнадцат девятнадцат".split()
TENS = {"двадцат": 20, "тридцат": 30, "сорок": 40, "пятьдесят": 50, "пятидесят": 50, "шестьдесят": 60, "шестидесят": 60, "семьдесят": 70, "семидесят": 70, "восемьдесят": 80, "восьмидесят": 80, "девяност": 90}


def ordinal(words):
    """21 for "двадцать первое"."""
    words = re.sub(r"\bв?осьмнад", "восемнад", re.sub(r"\bосьм", "восьм", words.lower().replace("ѣ", "е")))
    total = 0
    for w in words.split():
        ten = next((v for k, v in TENS.items() if w.startswith(k)), None)
        total += ten or next((i for i, n in sorted(enumerate(NUMBERS, 1), key=lambda x: -len(x[1])) if w.startswith(n)), 0)
    return total


def pages(path):
    """[[line]]: the lines of every page with their indents."""
    if path.suffix == ".pdf":
        text = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, check=True).stdout.decode("utf-8")
        return [p.split("\n") for p in text.split("\f")]
    return [path.read_text("utf-8").split("\n")]


NOTE = re.compile(r"\s*(?:[1-9IlЧ■»'!]{1,2}\s?\)|\*+\s?\)?|[¹²³⁴⁵])\s*[«А-ЯA-ZІ]")


def flow(books, head, notes=True, blank=False):
    """[(label or None, line, whether a paragraph begins)] of the pages. head(line, first line of a page?) gives "" for a line to drop, a label, or None for text."""
    out = []
    for page in books:
        lines = [x.rstrip() for x in page]
        full = [x for x in lines if x.strip()]
        margin = min((len(x) - len(x.lstrip()) for x in full[1:]), default=0)
        cut = len(lines)
        if notes and not blank:
            cut = next((i for i, x in enumerate(lines) if i > .6 * len(lines) and NOTE.match(x)), cut)
        first, new = True, False
        for i, x in enumerate(lines[:cut]):
            t = " ".join(x.split())
            if not t:
                new = new or blank
                continue
            label = head(t, first)
            first = False
            if label is not None or re.fullmatch(r"\W*\d{1,3}\W*", t):
                if label:
                    out.append((label, "", True))
                continue
            out.append((None, t, new or not blank and len(x) - len(x.lstrip()) >= margin + 2))
            new = False
    return out


def words(folder):
    """How often each word stands in the books whose text is sound."""
    text = "\n".join((folder / f"dob{n}.txt").read_text("utf-8") for n in range(1, 6)) + subprocess.run(["pdftotext", folder / "sym1.pdf", "-"], capture_output=True, check=True).stdout.decode("utf-8")
    return Counter(re.findall("[а-яё]+", text.lower()))


def close(p, known):
    """Joins words that the page reader broke: "П ослан ия" is Послания when the pieces are no words and the whole is one."""
    tokens = p.split(" ")
    bare = [re.sub(r"^\W+|\W+$", "", t).lower() for t in tokens]
    out, i = [], 0
    while i < len(tokens):
        for n in range(min(6, len(tokens) - i), 1, -1):
            pieces = bare[i:i + n]
            if all(re.fullmatch("[а-яё]+", b) for b in pieces) and not any(re.search(r"\W$", t) for t in tokens[i:i + n - 1]) and not any(re.match(r"\W", t) for t in tokens[i + 1:i + n]):
                whole = known["".join(pieces)]
                if whole >= 3 and min(known[b] if len(b) > 1 or b in "аивксоуяж" else 0 for b in pieces) * 20 < whole:
                    out.append("".join(tokens[i:i + n]))
                    i += n
                    break
        else:
            out.append(tokens[i])
            i += 1
    return " ".join(out)


def between(chapters, begin=None, end=None):
    """The paragraphs from the one that matches begin to the one before end."""
    out, on = [], begin is None
    for label, ps in chapters:
        kept = []
        for p in ps:
            if not on and (m := re.search(begin, p)):
                on, p = True, p[m.start():]
            elif on and end and re.match(end, p):
                return out + ([(label, kept)] if kept else [])
            if on:
                kept.append(p)
        if kept:
            out.append((label, kept))
    if end or not on:
        print("not found:", begin, on, end)
    return out


def gather(items):
    """[(label, paragraphs)]"""
    found, open_ = [["", []]], False
    for label, line, new in items:
        if label:
            if label != found[-1][0]:
                found.append([label, []])
            continue
        ps = found[-1][1]
        if ps and re.search(r"[­¬\-‐–]$", ps[-1]) and re.match("[a-zа-яёѣѳіѵ]", line):
            ps[-1] = re.sub(r"[­¬\-‐–]$", "", ps[-1]) + line
        elif ps and (not new or not re.search(r"[.!?:;»…)\]]\W*$", ps[-1])):
            ps[-1] += " " + line
        else:
            ps.append(line)
    out = []
    for label, ps in found:
        ps = [q for p in ps if len(re.findall(r"[^\W\d]", q := tidy(p))) > 3 and not (len(q) < 160 and re.match(r"\W*[іiIl1-9]?\W*\)\W*(?:\d\W*)?[А-ЯІѲ][а-яѳѣ]+\W", q) and re.search(r"[\dXVI]", q))]
        if ps:
            out.append((label, ps))
    return out


def tidy(p):
    p = re.sub(r"[­¬]\s?|[■•^~|_]", "", p)
    p = re.sub(r"\s?[*]+\s?\)|(?<=[а-яѣъ»])\s?[1-9іг]\s?\)(?=[\s.,;:—])", "", p)     # calls of the notes
    p = re.sub(r"\b(?:[А-Яа-яё] ){2,}[А-Яа-яё]\b", lambda m: m[0].replace(" ", ""), p)       # letters s p a c e d out
    return re.sub(r"\s+([,.;:!?»])", r"\1", re.sub(r"\s+", " ", p)).strip()


def parts(chapters, size=45000):
    """Chapters too long to read in one piece, cut between paragraphs."""
    out = []
    for label, ps in chapters:
        total = sum(map(len, ps))
        count = max(1, round(total / size))
        groups, at = [[] for _ in range(count)], 0
        for p in ps:
            groups[min(count - 1, at * count // total)].append(p)
            at += len(p)
        out += [(f"{label} ({i})" if label and count > 1 else label or f"{i}", g) for i, g in enumerate(groups, 1) if g]
    return out


def epistles(path, books):
    """Theophan's commentaries: the running heads name the chapter; it falls back to 1 where the next epistle begins."""
    last = [None, 0]

    def head(t, first):
        if not first:
            return None
        squeezed = re.sub(r"\W|\s", "", t).upper()
        m = re.search(r"ГЛАВА(\d{1,2}?)(?=СТИХ|С?ТИХ)", squeezed)
        if m:
            n = int(m[1])
            if last[0] is None or n < last[0] and n == 1:
                last[1] += 1
            elif not last[0] <= n <= last[0] + 2:
                n = last[0]
            last[0] = n
            return f"{books[min(last[1], len(books)) - 1]}. Глава {n}".strip(". ")
        return "" if len(t) < 80 and re.search(r"^\d{1,3}\s|\s\d{1,3}$", t) else None
    return gather(flow(pages(path), head))


def octaves(path):
    seen = [0]

    def head(t, first):
        squeezed = re.sub(r"\W|\s", "", t).upper()
        if first and "ВОСЬМИСТИШИЕ" in squeezed:
            n = ordinal(re.sub("ВОСЬМИСТИШИЕ|\\d", "", squeezed).replace("ДВАДЦАТЬ", "ДВАДЦАТЬ "))
            if seen[0] < n <= seen[0] + 2:
                seen[0] = n
            return f"Восьмистишие {seen[0]}"
        return "" if first and len(t) < 80 and re.search(r"^\d{1,3}\s|\s\d{1,3}$", t) else None
    return gather(flow(pages(path), head))


def numbered(path, word, start=1, name=None, again=None, stop=None):
    """Chapters headed by a word and an ordinal in letters on a line of their own ("Слово первое"), which must rise. again: the line after which they begin at 1 once more; stop: the line that ends them."""
    n = [start - 1]
    part = [name or word]

    def head(t, first):
        if again and n[0] > 1 and re.fullmatch(again, t):
            n[0], part[0] = 0, "Часть вторая. " + part[0]
            return ""
        if stop and n[0] >= start and re.fullmatch(stop, t):
            part[0] = None
        if not part[0]:
            return ""
        m = re.fullmatch(rf"{word} ([а-яѣъё]+(?: [а-яѣъё]+)?)\W*", t)
        if m and n[0] < (k := ordinal(m[1])) <= n[0] + 3:
            n[0] = k
            return f"{part[0]} {k}"
        return "" if first and (re.search(r"^\W*\d{1,3}\W|\W\d{1,3}\W*$", t) and len(t) < 90) else None
    return [c for c in gather(flow(pages(path), head)) if c[0]]


def running(path, title):
    """The Philokalia: the running heads of the odd pages name the father."""
    count = {}

    def head(t, first):
        t = t.replace("ДОБРОТОЙЮБИЕ", title)
        if re.fullmatch(rf"(?:\d{{1,3}} )?{title}(?: \d{{1,3}})?", t):
            return ""
        m = re.fullmatch(r"((?:ПРЕПОДОБН|СВЯТ|БЛАЖЕНН|АВВ|ИЛ[ИЬ]|СКАЗАНИ|НАСТАВЛЕНИ|КАЛЛИСТ|ФЕОЛИПТ|НИКИФОР|ИЗ)[А-Я ,.-]*) (\d{1,3})\W*", t)
        if m:
            name = " ".join(w.capitalize() if len(w) > 2 else w.lower() for w in m[1].split())
            count[name] = count.get(name, 0) + 1
            return name if count[name] > 1 else ""
        return None
    return gather(flow(pages(path), head, blank=True))


def capitals(path, start):
    """Chapters headed by lines in capitals."""
    lines = [" ".join(x.split()) for p in pages(path) for x in p]
    begin = next(i for i, x in enumerate(lines) if re.match(start, x))
    out, label = [], ""
    for i, x in enumerate(lines[begin:]):
        letters = [c for c in x if c.isalpha()]
        if len(letters) > 4 and sum(c.isupper() for c in letters) > .75 * len(letters) and not re.search(r"[A-Z]{3}", x):
            label = f"{label} {x}".strip() if out and out[-1][0] else x
            if out and out[-1][0]:
                out.pop()
            out.append((label.strip(" .").capitalize(), "", True))
        elif re.match(r"(?i)соч\W+[а-я]{2}\W+[и\w]{2,4}\W+б", x):
            continue
        elif x and not re.fullmatch(r"\W*\d{1,3}\W*", x) and len(letters) > 1:
            out.append((None, x, not lines[begin + i - 1]))
            label = ""
    return gather(out)


def blackmore(path):
    """Philaret's longer catechism in R. W. Blackmore's English (1845)."""
    lines = [" ".join(x.split()) for x in path.read_text("utf-8").split("\n")]
    begin = next(i for i, x in enumerate(lines) if x.startswith("ON THE ARTICLES OF THE CREED"))
    begin = max(i for i in range(begin) if re.match("INTRODUCTION|PRELIMINARY", lines[i]))
    end = next(i for i, x in enumerate(lines) if i > begin and x.startswith("THE END"))
    out, headed = [], False
    for i, x in enumerate(lines[begin:end], begin):
        if not x or re.fullmatch(r"\W*\d{1,3}\W*|(?:.{0,8}T?HE LONGER CATECHISM|OF THE( RUSSIAN CHURCH)?)\W*\d*|(?:PART|FIRST|SECOND|THIRD|INTRO|DUC|TION)\W*[.•*IT\W]*", x):
            continue
        letters = [c for c in x if c.isalpha()]
        if len(letters) > 4 and all(c.isupper() for c in letters):
            label = f"{out.pop()[0]} {x}" if headed else x
            out.append((label.strip(" .,").capitalize(), "", True))
            headed = True
            continue
        x = re.sub(r"^(?:FIRST|SECOND|THIRD|PART|INTRO-?|DUCTION)\b\s*", "", x)
        x = re.sub(r"^A,", "A.", x)
        if x:
            out.append((None, x, not lines[i - 1] and bool(re.match(r"[QA]\.|[A-Z]", x))))
            headed = False
    return gather(out)


def goulaeff(path):
    """My Life in Christ in E. E. Goulaeff's English (1897)."""
    lines = path.read_text("utf-8").split("\n")
    begin = max(i for i, x in enumerate(lines) if re.match(r"TRANSLATOR.S\s+PREFACE", x))
    begin = next(i for i, x in enumerate(lines) if i > begin and re.match(r"MY\s+LIFE\s+IN\s+CHRIST", x))
    end = next(i for i, x in enumerate(lines) if i > begin and re.match(r"Printed.*London", x))

    def head(t, first):
        return "" if re.match(r"Digitized by|(\d{1,3} )?MY LIFE IN CHRIST|\W*Google|[1-9*] (?:[1-3] ?)?(?:St\. )?[A-Z][a-z]+\.? [xvilc]+\. ?[\dG]", t) else None
    return [(label, [re.sub(r"(?<=[.,;:!?”’])\s?[1-9](?= |$)|<\^\S*", "", p) for p in ps]) for label, ps in gather(flow([lines[begin:end]], head, blank=True))]


def pilgrim(path):
    book = zipfile.ZipFile(path)
    out = []
    for file, label in (("rasskaz1", "Рассказ первый"), ("rasskaz2", "Рассказ второй"), ("rasskaz3", "Рассказ третий"), ("rasskaz4", "Рассказ четвертый"), ("rasskaz5", "Пятое свидание"), ("6svidanie", "Шестое свидание"),
                        ("7svidanie", "Седьмое свидание")):
        name = next(n for n in book.namelist() if n.endswith(f"/{file}.xhtml"))
        text = re.sub(r"(?s)<a\b.*?</a>", "", book.read(name).decode("utf-8"))
        ps = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", p)).split()) for p in re.findall(r"(?s)<p\b.*?</p>", text)]
        out.append((label, [re.sub(r"\s+([,.;:!?])", r"\1", p) for p in ps if p]))
    return out


CONTENTS = r"(?:Сэ )?С ?О ?Д ?Е ?Р ?Ж ?А ?Н ?И ?Е\W+(?:.{0,300}\.{6}|ПРЕДИС|Предис)|© ?П ?о ?д|В свет уже вышла серия"


CATECHISM = [                                        # (what its heading has in Russian, in English, the names)
    ("Предварительныя", "Preliminary", "Предварительныя понятія", "Preliminary Instruction"), ("откровеніи", "divine revelation", "О Божественномъ откровеніи", "On Divine Revelation"),
    ("преданіи", "holy tradition", "О священномъ преданіи и священномъ писаніи", "On Holy Tradition and Holy Scripture"), ("особен", "in particular", "О священномъ писаніи въ особенности", "On Holy Scripture in Particular"),
    ("Составъ", "composition", "Составъ катихизиса", "The Composition of the Catechism"), ("Часть первая", "first paet", "Часть первая. О вѣрѣ. О сѵмволѣ вѣры вообще", "Part One. On Faith. On the Creed Generally"),
    ("О членахъ", "articles of the creed", "О членахъ сѵмвола вѣры", "On the Articles of the Creed"), ("нервомъ", "first article", "О первомъ членѣ", "On the First Article"),
    ("второмъ", "second article", "О второмъ членѣ", "On the Second Article"), ("третьемъ", "third article", "О третьемъ членѣ", "On the Third Article"), ("четвертомъ", "fourth article", "О четвертомъ членѣ", "On the Fourth Article"),
    ("пятомъ", "fifth article", "О пятомъ членѣ", "On the Fifth Article"), ("шестомъ", "sixth article", "О шестомъ членѣ", "On the Sixth Article"), ("седмом", "seventh article", "О седмомъ членѣ", "On the Seventh Article"),
    ("осьмомъ", "eighth a", "Объ осьмомъ членѣ", "On the Eighth Article"), ("девятомъ", "ninth article", "О девятомъ членѣ", "On the Ninth Article"), ("десятомъ", "tenth article", "О десятомъ членѣ", "On the Tenth Article"),
    ("крещеніи", "baptism", "О крещеніи", "On Baptism"), ("мѵропомазаніи", "chrism", "О мѵропомазаніи", "On Unction with Chrism"), ("причащеніи", "communion", "О причащеніи", "On the Communion"),
    ("покаяніи", "penitence", "О покаяніи", "On Penitence"), ("священств", "ordek", "О священствѣ", "On Orders"), ("брак", "matrimony", "О бракѣ", "On Matrimony"), ("елеосвященіи", "with oil", "О елеосвященіи", "On Unction with Oil"),
    ("одиннадцатомъ", "eleventh", "Объ одиннадцатомъ членѣ", "On the Eleventh Article"), ("двенадцатом", "twelfth", "О двѣнадцатомъ членѣ", "On the Twelfth Article"),
    ("часть вторая", "second part", "Часть вторая. О надеждѣ", "Part Two. On Hope"), ("молитвѣ", "on prayer", "О молитвѣ; о молитвѣ Господней", "On Prayer; on the Lord's Prayer"),
    ("призываніи", "invocation", "О призываніи, первомъ и второмъ прошеніи", "On the Invocation and the First and Second Petitions"), ("третьем", "third petition", "О третьемъ прошеніи", "On the Third Petition"),
    ("четвертомъ прошеніи", "fourth petition", "О четвертомъ прошеніи", "On the Fourth Petition"), ("пятомъ прошеніи", "fifth petition", "О пятомъ прошеніи", "On the Fifth Petition"), ("шестом", "sixth petition", "О шестомъ прошеніи", "On the Sixth Petition"),
    ("седьмомъ прошеніи", "seventh petition", "О седьмомъ прошеніи", "On the Seventh Petition"), ("славословіи", "doxology", "О славословіи", "On the Doxology"), ("ученіи блаженства", "blessedness", "О ученіи блаженства", "On the Doctrine of Blessedness"),
    ("первой", "first beatitude", "О первой заповѣди блаженства", "On the First Beatitude"), ("второй", "second beatitude", "О второй заповѣди блаженства", "On the Second Beatitude"), ("третіей", "third beatitude", "О третіей заповѣди блаженства", "On the Third Beatitude"),
    ("четвертой", "fourth beatitude", "О четвертой заповѣди блаженства", "On the Fourth Beatitude"), ("пятой", "fifth beatitude", "О пятой заповѣди блаженства", "On the Fifth Beatitude"), ("шестой", "sixth beatitude", "О шестой заповѣди блаженства", "On the Sixth Beatitude"),
    ("седмой", "seventh beatitude", "О седмой заповѣди блаженства", "On the Seventh Beatitude"), ("осьмой", "eighth beatitude", "О осьмой и девятой заповѣди блаженства", "On the Eighth and Ninth Beatitudes"),
    ("часть третія", "third part", "Часть третія. О любви", "Part Three. On Charity"), ("законѣ", "law of god", "О законѣ Божіемъ и заповѣдяхъ", "On the Law of God and the Commandments"), ("раздѣленіи", "division", "О раздѣленіи заповѣдей на двѣ скрижали", "On the Division of the Commandments into Two Tables"),
    ("первой", "first commandment", "О первой заповѣди", "On the First Commandment"), ("второй", "second commandment", "О второй заповѣди", "On the Second Commandment"), ("третьей", "third commandment", "О третьей заповѣди", "On the Third Commandment"),
    ("четвертой", "fourth commandment", "О четвертой заповѣди", "On the Fourth Commandment"), ("пятой", "fifth commandment", "О пятой и шестой заповѣди", "On the Fifth and Sixth Commandments"), ("седмой", "seventh commandment", "О седмой заповѣди", "On the Seventh Commandment"),
    ("осьмой", "eighth commandment", "Объ осьмой заповѣди", "On the Eighth Commandment"), ("девятой", "ninth commandment", "О девятой заповѣди", "On the Ninth Commandment"), ("десятой", "tenth commandment", "О десятой заповѣди", "On the Tenth Commandment"),
    ("употребленіе", "conclusion", "Заключеніе", "Conclusion"),
]


def named(chapters, table):
    """The chapters under the names of the table, [(what a heading has, name)]; those with other headings, which are mostly misread running heads, belong to the chapter before."""
    out, at = [], 0
    for label, ps in chapters:
        k = next((i for i in range(at, min(at + 3, len(table))) if table[i][0].lower() in label.lower()), None)
        if k is None:
            out[-1][1].extend(ps)
        else:
            out.append((table[k][1], list(ps)))
            at = k + 1
    if at < len(table):
        print("not found:", table[at:at + 2])
    return out


def works(folder):
    f = lambda name, kind="pdf": folder / f"{name}.{kind}"
    known = words(folder)

    def modern(chapters, begin, end=CONTENTS):
        return [(label or "Введение и глава 1", [close(p, known) for p in ps]) for label, ps in between(chapters, begin, end)]
    yield "theophan.romans", modern(epistles(f("rom1"), [""]), "ПРОСВЕЩЕНИЕ РИМЛЯН") + modern([(label or "Глава 9", ps) for label, ps in epistles(f("rom2"), [""])], r"5\) НЕВЕРИЕ ИУДЕЕВ")
    yield "theophan.1-corinthians", modern(epistles(f("1cor"), [""]), r"1. СВЕДЕНИЯ О КОР")
    yield "theophan.2-corinthians", modern(epistles(f("2cor"), [""]), r"I. ПОВОД")
    yield "theophan.galatians", modern(epistles(f("gal"), [""]), r"1\W+Сведенияо стра")
    yield "theophan.ephesians", modern(epistles(f("eph"), [""]), "1. Основание")
    yield "theophan.colossians-philippians", modern(epistles(f("col"), ["К Колоссянам", "К Филиппийцам"]), "Вера колоссян")
    yield "theophan.thessalonians-philemon", modern(epistles(f("thess"), ["1 К Солунянам", "2 К Солунянам", "К Филимону", "К Евреям"]), "1. С ?ведения")
    yield "theophan.pastoral-epistles", modern(epistles(f("tim"), ["К Титу", "1 К Тимофею", "2 К Тимофею"]), "Под Пастырскими Посланиями")
    yield "theophan.psalm-118", modern(octaves(f("ps118")), "Сто восемнадцатый псалом")
    for n in range(1, 6):
        yield f"theophan.philokalia-{n}", [(label or "Предисловие", ps) for label, ps in between(running(f(f"dob{n}", "txt"), "ДОБРОТОЛЮБИЕ"), "ВВЕДЕНИЕ|ПРЕДИСЛОВИЕ", r"ПРИЛОЖЕНИЕ" if n == 5 else CONTENTS)]
    yield "symeon.homilies", [c for n, first in ((1, 1), (2, 45), (3, 82)) for c in numbered(f(f"sym{n}"), "Слово", first, stop="Божественные гимны.*" if n == 3 else None)]
    yield "symeon.hymns", numbered(f("sym3"), "Гимн")
    yield "theophan.unseen-warfare", between(numbered(f("bran"), "Глава", again=r"ЧАСТЬ ВТОРАЯ\W*"), None, r".*Изданія Аѳонскаго")
    yield "ignatius.death", [(label or "Слово о смерти", ps) for label, ps in capitals(f("ign3"), "Слово о смерти") if not re.match("Письмо|Ваше|Оглав", label)]
    yield "john.my-life-1", between(gather(flow(pages(f("j805", "txt")), lambda t, first: None, blank=True)), "Вся ко бла", "090|.*Балто-слав")
    yield "john.my-life-2", between(gather(flow(pages(f("j806", "txt")), lambda t, first: None, blank=True)), "Вся ко бла")
    yield "john.my-life-en", goulaeff(f("mlic", "txt"))
    yield "philaret.catechism", named([c for c in capitals(f("kat", "txt"), "ПРЕДВАРИТЕЛЬНЫЯ ПОНЯТІЯ") if c[0] != "Оглавленіе"], [(a, c) for a, _, c, _ in CATECHISM])
    yield "philaret.catechism-en", named(blackmore(f("blackmore", "txt")), [(b, d) for _, b, _, d in CATECHISM])
    yield "pilgrim.tales", pilgrim(f("strannik", "epub"))


def main(folder):
    out = []
    for key, chapters in works(folder):
        chapters = parts(chapters)
        out.append(f"## {key}\t")
        for label, ps in chapters:
            out += [f"# {label}", *ps]
        sizes = [sum(map(len, ps)) // 1000 for _, ps in chapters]
        print(f"{key}: {len(chapters)} chapters, {sum(sizes)}K, {sum(len(ps) for _, ps in chapters)} paragraphs; " + " | ".join(f"{c[0][:26]}~{s}" for c, s in list(zip(chapters, sizes))[:200:max(1, len(chapters) // 7)]))
    with lzma.open(FILE, "wt", encoding="utf-8", preset=9) as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
