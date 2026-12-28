"""John Hus's letters in Latin and Czech, from František Palacký's Documenta Mag. Joannis Hus (Prague 1869, archive.org
documentamagjoa00palagoog), part one. Letters that Hus wrote in Czech stand in Czech with Palacký's Latin after them.
Palacký's summaries, his lists of manuscripts and his footnotes are left out.

    python made/hus.py READINGS_DIR      # writes data/hus-epistolae.txt.xz
"""
import lzma
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import scan

LAST = 171
# number, page of the scan, line where the letter's heading starts, line after its date (both counted from the top), heading
LETTERS = """
1 24 2 8 Zbynkoni archiepiscopo Pragensi (1408, m. Julio)
2 26 0 5 Zbynkoni archiepiscopo Pragensi (1408 fin.)
3 28 9 13 Virginibus monialibus cujusdam coenobii
4 30 16 20 Magistro Zawissio, plebano Prachaticensi (cc. 1409)
5 31 17 23 Lunensibus (cc. 1410)
6 33 5 10 M. Richardo Anglico (1410)
7 35 19 24 Monacho cuidam (1411, 18 m. Januar.)
8 37 0 5 Joanni Barbato et Krumloviensibus (1411, 25 m. Maji)
9 39 19 27 Joanni XXIII Romano pontifici (1411, 1 Septemb.)
10 41 27 34 Collegio ecclesiae cardinalium (1411, m. Sept.)
11 43 0 4 Collegio judicum regni Bohemiae supremo (1411, m. Decembri)
12 45 20 27 Plsnensibus (1412)
13 51 11 17 Wladislao regi Poloniae (1412, 10 Jun.)
14 52 19 23 Fratribus monasterii Dolancensis in Moravia (1412)
15 54 0 5 Magistris Martino et Nicolao de Miličin (1412)
16 55 18 27 Pragensibus (1412 m. Nov.)
17 57 30 37 Eisdem (1412)
18 62 4 10 Eisdem (1412)
19 64 12 16 Eisdem (1412)
20 65 20 25 Fidelibus Bohemis
21 67 0 4 Pragensibus (1412, m. Dec.)
22 68 25 30 Eisdem (1412, 25 Dec.)
23 70 0 3 Eisdem (1413)
24 71 9 15 Eisdem (1413)
25 73 0 4 Synodo Pragensi anni 1413 (1413 m. Febr.)
26 75 0 8 M. Christanno de Prachatic, rectori universitatis studii Pragensis (1413)
27 76 22 29 Eidem (1413)
28 78 10 17 Eidem (1413)
29 81 0 6 Eidem
30 83 0 5 Eidem (1413)
31 84 9 14 M. Joanni Sybart in universitate Viennensi (1413, Jul. 1)
32 85 15 19 Pragensibus (1414)
33 87 11 17 Intimatio (Pragae, 1414, 26 Aug.)
34 88 0 2 Similis intimatio bohemica (Pragae, 26 Aug. 1414)
35 89 6 13 Intimatio applicata in ostio regis (Pragae, cc. 30 Aug.)
36 90 33 38 Sigismundo Romanorum et Hungariae regi (Pragae, 1414, 1 Sept.)
37 92 14 20 Bohemis amicis, itinere Constantiam suscepto (Pragae, init. m. Octobris 1414)
38 95 0 3 Mag. Martino discipulo suo (Pragae, init. Octobris 1414)
39 96 17 22 Bohemis amicis (Norimbergae, 20 Oct. 1414)
40 98 0 3 Eisdem (Constantiae, 4 Nov. 1414)
41 99 18 26 Eisdem (Constantiae, 6 Nov. 1414)
42 100 29 32 Eisdem (M. Joannes Cardinalis) (Constantiae, 10 Nov. 1414)
43 102 0 4 Fidelibus Bohemis (Constantiae, 16 Nov. 1414)
44 104 19 27 Pragensibus (Constantiae, 19 Januar. 1415)
45 106 0 5 D. Joanni de Chlum
46 106 20 27 Joannes de Chlum M. Joanni Hus
47 107 17 23 Joanni de Chlum
48 108 16 20 Petro de Mladenowic
49 109 11 17 Joanni de Chlum
50 110 22 29 Eidem
51 112 10 17 Amicis suis Constantiae
52 114 0 3 Joanni de Chlum
53 114 14 17 Joannes de Chlum M. Joanni Hus
54 115 24 29 Joanni de Chlum
55 117 0 3 Joannes de Chlum Joanni Hus (m. Mart.)
56 117 16 20 Amicis suis
57 119 0 4 Joanni de Chlum (1415, 4 Mart.)
58 120 21 24 Amicis suis post fugam papae (1415, post 20 Mart.)
59 121 3 9 Eisdem (1415, 24 Mart.)
60 122 0 7 D. Joanni de Chlum (1415, m. Jun.)
61 123 5 13 Amicis suis Constantiae commorantibus (1415, m. Jun.)
62 124 13 19 Petro de Mladenowic (1415, m. Jun.)
63 125 24 30 Amicis suis Constantiae commorantibus (1415, 5 Jun.)
64 126 24 30 D. Joanni de Chlum (1415, 6 Jun.)
65 127 22 29 Amicis suis Constantiae commorantibus (1415, 7 Jun.)
66 129 14 20 Eisdem (1415, m. Jun.)
67 131 0 3 Eisdem
68 132 17 24 Henrico Skopek de Duba
69 134 23 27 Eidem (1415, 9 Jun.)
70 135 3 7 Amicis Bohemis (1415, post 8 Jun.)
71 136 5 9 Universo Bohemiae populo (1415, 10 Jun.)
72 139 7 11 Henrico Skopek de Duba (1415, 18 Jun.)
73 140 12 19 M. Martino discipulo suo (1415, 16 Jun.)
74 142 0 4 „Pater“ M. Joanni Hus
75 142 20 25 M. J. Hus „Patri“
76 143 22 26 „Pater“ M. Joanni Hus
77 144 17 22 M. Joannes Hus „Patri“
78 145 14 22 Amicis Constantiae
79 147 23 30 Amicis suis (1415, 21 Jun.)
80 149 0 4 Gallo (Havlikoni) praedicatori in Bethlehem (1415, 21 Jun.)
81 149 26 30 Mag. Christanno
82 150 9 16 Amicis suis Constantiae (1415, 23 Jun.)
83 152 19 27 Fidelibus Bohemis (1415, 24 Jun.)
84 156 32 36 Amicis Bohemis
85 158 21 26 Fidelibus Bohemis (1415, 26 Jun.)
86 161 18 24 Eisdem (1415, 27 Jun.)
87 163 4 12 Universitati studii Pragensis (1415, 27 Jun.)
88 164 15 21 Dominis Wenceslao de Duba et Joanni de Chlum
89 165 18 25 D. Joanni de Chlum (1415, 29 Jun.)
90 167 0 4 D. Wenceslao de Duba (1415, 29 Jun.)
91 168 0 3 Amicis suis in Bohemia (1415, 29 Jun.)
92 170 0 4 Additamentum. Sacerdoti cuidam
"""
SOURCES = re.compile(r"\W*(?:E Cod\. M8|Edidit C|Exstat in MS|it\. 4902|MS\. Mladen|\(?E Cod\. MS|[EFK]\w? ?MSS?\b|[EF][dđD]\w*\.? (?:[iíĂ]n|Höf)|E M.{1,3}\. |MS\. (?:cap|univ)|— ?4\d\d\d|I?t?\.? ?4\d\d\d f)")


def main(root):
    pages = {p.leaf: sorted(p.lines, key=lambda x: x.top) for p in scan.reread(Path(root) / "documentamagjoa00palagoog.tsv.xz")}
    letters = [(int(n), int(leaf), int(head), int(body), title) for n, leaf, head, body, title in (row.split(" ", 4) for row in LETTERS.strip().split("\n"))]
    out = ["## epistolae\tDocumenta Mag. Joannis Hus, ed. F. Palacký, Prague 1869, archive.org documentamagjoa00palagoog"]
    for i, (n, leaf, _, body, title) in enumerate(letters):
        stop = letters[i + 1][1:3] if i + 1 < len(letters) else (LAST + 1, 0)
        paragraphs, sources, old = [""], False, None
        for at in range(leaf, stop[0] + 1):
            lines = pages.get(at, []) if at <= LAST else []
            wide = [x for x in lines if x.right - x.left > 1900]
            if not wide:
                continue
            for k, x in enumerate(lines):
                if (at, k) < (leaf, body) or (at, k) >= stop:
                    continue
                if x.top > 3300 and re.match(r"\W{0,2}\*{1,3} ?\)", x.text):       # a footnote: the rest of the page
                    break
                if SOURCES.match(x.text) and x.left > min(w.left for w in wide) + 80:
                    sources = True
                    continue
                left = margin(wide, x)
                if sources and (SOURCES.match(x.text) or re.search(r"Prag\.|Vienn|Opp\.|Höf|\bfol?\.", x.text)):
                    continue
                sources = False
                text = re.sub(r"\s?\*{1,2} ?\)", "", x.text).strip()
                if len(re.findall(r"\w{2,}", text)) < 1:
                    continue
                if paragraphs[-1] and (90 < x.left - left and x.right - x.left > 900 and not re.search(r"\w[-=]$", paragraphs[-1]) and re.search(r"[.!?:“]\W*$", paragraphs[-1])):
                    paragraphs.append("")
                joined = paragraphs[-1]
                paragraphs[-1] = joined[:-1] + text if re.search(r"\w[-=]$", joined) else (joined + " " + text).strip()
        paragraphs = [clean(p) for p in paragraphs if len(re.sub(r"\W", "", p)) > 3]
        out += [f"# {n}. {title}" if n < 92 else f"# {title}", *paragraphs]
    (HERE.parent / "data/hus-epistolae.txt.xz").write_bytes(lzma.compress("\n".join(out).encode() + b"\n", preset=9))
    print(len(letters), sum(map(len, out)))


def margin(wide, x):
    """Where the lines around this one start: the pages are a little askew."""
    return min(w.left for w in sorted(wide, key=lambda w: abs(w.top - x.top))[:7])


def clean(p):
    p = re.sub(r"\b[3ɔ]c\.", "etc.", p)
    p = re.sub(r"\s+([,.;:?!])", r"\1", re.sub(r"[|\\{}~^`_°¢§]+", "", p))
    return re.sub(r"\s{2,}", " ", p).strip()


if __name__ == "__main__":
    main(*sys.argv[1:])
