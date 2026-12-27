"""Luther's Ninety-five Theses in Latin, from the text of Project Gutenberg 274, which numbers them in rows of twenty-five."""
import re


def theses(path):
    lines = open(path, encoding="utf-8").read().split("Amore et studio", 1)[1]
    lines = re.split(r"\n\s*\*\*\*|\nEnd of|\nM\.\s?D\.", lines)[0]
    text = "Amore et studio" + re.sub(r"\s+", " ", lines)
    opening, rest = re.split(r"\s(?=1\. Dominus et magister)", text, maxsplit=1)
    marks, at = [], 0
    for n in range(1, 96):
        m = re.compile(rf"(?:^|(?<= )){(n - 1) % 25 + 1}\. " + (rf"\[{n}\] ?" if n > 25 else "(?=[A-Z])")).search(rest, at)
        if not m:
            raise SystemExit(f"no thesis {n}")
        marks.append(m)
        at = m.end()
    ends = [m.start() for m in marks[1:]] + [len(rest)]
    out = [opening] + [f"{n}. {rest[m.end():end].strip()}" for n, (m, end) in enumerate(zip(marks, ends), 1)]
    return [("Disputatio pro declaratione virtutis indulgentiarum", out)]
