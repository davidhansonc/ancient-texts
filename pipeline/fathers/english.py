"""English translations of the Fathers (ANF, NPNF and older public-domain versions) from fathers.sqlite."""
import re
import sqlite3

from model import roman


class English:
    def __init__(self, path):
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        self.works = {}
        for wid, vol, slug, author, title in self.db.execute(
                "SELECT work_id, vol_id, slug, author, title FROM works WHERE editorial = 0"):
            self.works[f"{vol}:{slug}"] = (wid, author, title)
        self.used = set()

    def paragraphs(self, name):
        """[(book, chapter, section, text)]; "volume:slug#3" is chapter 3 alone, "volume:slug@short"
        the first of two versions printed chapter by chapter."""
        name, _, only = name.partition("#")
        name, _, version = name.partition("@")
        wid = self.works[name][0]
        rows = [(b, c, s, " ".join(t.split())) for b, c, s, t in self.db.execute(
            "SELECT book, chapter, section, text FROM paragraphs WHERE work_id = ? AND kind = 'text' ORDER BY ord", (wid,))
            if t and t.strip() and (not only or c == int(only))]
        if version:
            chapters = {}
            for row in rows:
                chapters.setdefault(row[1], []).append(row)
            rows = [row for part in chapters.values() for row in part[:(len(part) + 1) // 2]]
        return rows

    def renumbered(self, name, scheme):
        """{chapter: the number the original's edition gives it}"""
        wid = self.works[name][0]
        if isinstance(scheme, int):                     # one of several works that the original counts through
            return {c: c + scheme for c, in self.db.execute(
                "SELECT DISTINCT chapter FROM paragraphs WHERE work_id = ? AND chapter IS NOT NULL", (wid,))}
        if scheme == "oxford":                          # a note before each letter gives its number in Fell's and Hartel's order
            numbers, chapter = {}, 0
            for c, kind, text in self.db.execute("SELECT chapter, kind, text FROM paragraphs WHERE work_id = ? ORDER BY ord", (wid,)):
                if kind == "text" and c:
                    chapter = c
                m = re.search(r"Oxford ed[.,;: ]*Ep\.? ?([ivxlc]+)", text)
                if m:
                    numbers.setdefault(chapter + 1, roman(m[1].upper()))
            return numbers
        return dict(self.db.execute(
            "SELECT chapter, number FROM chapter_numbers WHERE work_id = ? AND scheme = ?", (wid, scheme)))
