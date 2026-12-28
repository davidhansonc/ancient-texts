"""
Writes data/kierkegaard-danish.txt.xz: works of Kierkegaard from the second edition of his Samlede Værker, read out of the scans
by pipeline/scans/ocr.py and mended by danish.py. A chapter is given by the leaf and the line it begins on.

    python kierkegaard.py READINGS
"""
import lzma
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import danish  # noqa: E402
import scan  # noqa: E402

FRYGT = """79:1 Stemning|81:0 I|83:1 II|84:1 III|85:2 IV|86 Lovtale over Abraham|97 Foreløbig Expectoration|125 Problema I: Gives der en teleologisk Suspension af det Ethiske?|
139 Problema II: Gives der en absolut Pligt mod Gud?|153 Problema III: Var det ethisk forsvarligt af Abraham, at han fortiede sit Forehavende?|193 Epilog"""
VINO = """27 Forerindring|38:0 In vino veritas|48:10 Det unge Menneskes Tale|64:25 Constantins Tale|73:10 Victor Eremitas Tale|83:3 Modehandlerens Tale|89:8 Johannes Forførerens Tale"""
INDBYDELSEN = """23 Udgiverens Forord|25 Paakaldelse|27 Nr. I. Indbydelsen · I|32:4 Indbydelsen · II|40:0 Indbydelsen · III|43 Standsningen|46:15 a. Hvo har sagt hine Indbydelsens Ord|
48:18 b. Kan man af Historien faae Noget at vide om Christus?|49:3 c. Kan man af Historien bevise, at Christus var Gud?|54:25 d. Er Følgen af Christi Liv vigtigere end hans Liv?|55:26 e. Sammenligningen mellem Christus og et Menneske|
58:21 f. Christenhedens Ulykke|60:1 Indbyderen|64:2 Hans Livs første Afsnit|77:31 Hans Livs andet Afsnit|82 III. Indbydelsen og Indbyderen|88:3 IV. Christendommen som det Absolute; Samtidigheden med Christus|93 Moralen|
103 Nr. II. „Salig Den, som ikke forarges paa mig“ · Stemning|108:2 Denne Fremstillings Indhold i et kort Indbegreb|111 A. Den Forargelsens Mulighed, der ikke forholder sig til Christus som Gud-Mennesket|121 B. Forargelsens Mulighed i Retning af Høiheden|
130 C. Forargelsens Mulighed i Retning af Ringheden|150 „Forargelsens“ Tankebestemmelser|179 Nr. III. Fra Høiheden vil Han drage Alle til sig · I|186 Fra Høiheden · II|196 Fra Høiheden · III|209 Fra Høiheden · IV|229 Fra Høiheden · V|263 Fra Høiheden · VI|289 Fra Høiheden · VII"""
DIEBLIKKET = """109 Nr. 1 · Stemning|111 Til „dette skal siges“; eller hvorledes anbringes et Afgjørende?|113 Er det forsvarligt af Staten — den christelige Stat! — om muligt at umuliggjøre Christendom?|117 „Tag et Bræk-Middel!“|
125 Nr. 2 · Til „min Læser“|127 At Opgaven er i en dobbelt Retning|129 Det Comfortable og — Bekymringen for en evig Salighed|132 Det Menneskelige beskytter (protegerer) det Guddommelige|135 Lovtale over Menneske-Slægten eller Beviis for, at det nye Testamente ikke mere er Sandhed|
137 Vi ere Alle Christne|139 En Vanskelighed ved det nye Testamente|141 Ere vi virkeligen Christne — hvad er saa Gud?|143 Dersom vi virkeligen ere Christne|145 Hvilken Lykke, at vi ikke alle ere Præster!|
161 Nr. 3 · Stat — Christendom|163 Er det forsvarligt af Staten, christeligt, at forlokke en Deel af den studerende Ungdom?|165 Er det forsvarligt af Staten at modtage en Eed?|167 Er det forsvarligt af Staten, christeligt, at vildlede Folket?|169 Lad „Staten“ gjøre Prøve paa Regningen|172 Vil Staten i Sandhed tjene Christendommen|
177 Nr. 4 · Læge-Skjønnet|180 Det der er det Oprørende|182 Sandhed og Levebrød|185 Sande Christne: Mange Christne|188 I „Christenhed“ ere alle Christne|190 Min Opgaves Vanskelighed|194 Det Officielle — det Personlige|
199 Nr. 5 · Vi ere Alle Christne — uden engang at have Anelse om, hvad Christendom er|202 Et Genie — en Christen|206 Aands-Menneskets Christendom; vi Menneskers Christendom|209 Det nye Testamentes Christendom; „Christenheds“ Christendom|211 Naar Alle ere Christne, er eo ipso Christendommen ikke til|214 Et Oprør i Trods — et Oprør i Hyklerie|217 En Eeds Aflæggelse eller det Officielle: det Personlige|219 Nymodens religieuse Betryggelser (Garantier)|222 „Vogter Eder for dem, som gjerne gaae i lange Klæder“|
229 Nr. 6 · Kort og Spidst|232 Afstands-Maal|238 Frygt meest af Alt at være i en Vildfarelse!|242 At vi, at „Christenhed“ slet ikke kan tilegne sig Christi Forjættelser|245 Hvad siger Brand-Majoren?|249 Smaa-Bemærkninger|
253 Nr. 7 · Hvorfor elsker „Mennesket“ fremfor Alle „Digteren“?|256 Menneske-Fiskeriet|258 Hvad man saadan kalder en Christen|262 „Først Guds Rige.“ Et Slags Novelle|266 At „Christenhed“ er fra Slægt til Slægt et Samfund af Ikke-Christne|272 Confirmationen|275 Vielsen|280 Det christelige Familie-Livs christelige Børne-Opdragelse|284 Sandheden af „Præstens“ Betydning for Samfundet|290 Om den Interesse, der vises min Sag|
315 Nr. 8 · Samtidigheden; hvad Du gjør i Samtidighed er det Afgjørende|322 Man lever kun een Gang|325 En Evighed til at fortryde|328 Hvad der evigt lader sig erindre?|331 Et Billede paa Livet, og, et Billede af Livet|334 Den guddommelige Retfærdighed|337 Skjælv — thi Gud er det i een Forstand saa uendeligt let at narre!|
343 Nr. 9 · Altsaa saaledes staaer Sagen|346 At Idealerne skulle forkyndes|348 En Dosis Livslede|350 Vær Piat — og Du skal see, alle Vanskeligheder forsvinde!|353 At Præsterne ere Menneske-Ædere, og paa den afskyeligste Maade|357 Præsten ikke blot beviser Christendommens Sandhed, men han modbeviser den med det Samme|
363 Nr. 10 · Det, jeg kalder Øienforblindelse|365 „Hvorledes kunne I troe, I, som tage Ære af hverandre?“|367 Hvad Gjensvaret svarer|368 At „Christenheds“ Forbrydelse er at sammenligne med det, uberettiget at ville tilvende sig en Arv|370 Naar er „Øieblikket“?|371:10 Min Opgave|379 Smaa-Bemærkninger"""
WORKS = (("diapsalmata", 1, "37:0 Diapsalmata", "65:0"), ("in-vino-veritas", 6, VINO, "105:0"), ("frygt-og-baeven", 3, "75 Forord|" + FRYGT, "197:0"),
         ("indovelse", 12, INDBYDELSEN, "293:0"), ("oieblikket", 14, DIEBLIKKET, "381:0"))
PAUSES = {120, 121, 147, 148, *range(149, 161), 173, 174, 175, 176, 195, 196, 197, 198, 225, 226, 227, 228, 251, 252, *range(291, 315), 339, 340, 341, 342, 359, 360, 361, 362}   # title pages, contents and the pieces between the numbers


# what the reading made of ornamental first letters, and the ends of titles left before the text
OPENINGS = """Baad er en=Hvad er en|Byitten=Hvilken|Itte blot=Ikke blot|„Dg Gud=„Og Gud|Deét var=Det var|Ye, salig=Ja, salig|Vi er det atten=Vel er det atten|Værre Jesus=Herre Jesus|Púto siger=Plato siger|De engang=Da engang|
Stat! — om muligt, at umuliggjøre Christendom? LW porgsmaa=Spørgsmaa|Ti det er=Nei det er|Y det nye=I det nye|Puis det=Hvis det|kristeligt, er i=Christeligt, er i|„Ldtat“=„Stat“|en Deel af den studerende Ungdom? At=At|Tan behøver=Man behøver|Líaar vi=Naar vi|
lad den tage de 1000 Levebrød bort. Waa længe=Saa længe|(Ütatsraads=Etatsraads|Ti den officielle=At den officielle|Tt Genie=Et Genie|Taar jeg=Naar jeg|Om Asffealdet fra Christendommen. At=At|ugang i=Engang i|D4 „Sand=Da „Sand|Win kiære=Min kjære|“ Christendommen=Christendommen|
Christi Forjættelser; thi vi, „Christenhed“, ere ikke der,=„Christenhed“ er ikke der,|(and: theol.=Cand. theol.|IM ormelen=Formelen|Wamvittigheden=Samvittigheden|det kristelige Familie-Livs <kristelige=Det christelige Familie-Livs christelige|Wom en=Som en|Iod mig=Lod mig|Pois Du=Hvis Du|LWom der=Som der|
Drfom=Dersom|Poad man=Hvad man|men han modbeviser den med det Samme. Der=Der|Vi er det=Vel er det|Kommer hid til mig alle IF=Kommer hid til mig alle I"""
OPENINGS = [r.strip().split("=") for r in OPENINGS.split("|")]


def body(page, width):
    """The line a chapter's own words begin on, under its title."""
    for k in range(1, min(9, len(page.lines) - 1)):
        a, b = page.lines[k], page.lines[k + 1]
        if b.right - b.left > 0.85 * width and a.right - a.left > 0.6 * width and b.left <= a.left + 0.02 * page.width and a.bottom - a.top < 1.35 * (b.bottom - b.top):
            return k
    return 1


def main(readings):
    D = danish.Danish(danish.books())
    out = []
    for key, volume, chapters, end in WORKS:
        book = scan.reread(Path(readings) / f"samledevaerkerud{volume:02}kieruoft.tsv.xz")
        width = scan.body_width(book)
        starts = []
        for row in chapters.replace("\n", "").split("|"):
            at, label = row.split(" ", 1)
            leaf, _, line = at.partition(":")
            page = book[int(leaf) - 1]
            starts.append((int(leaf), int(line) if line else body(page, width), 0 if not line else int(line), label))
        starts.append((*map(int, end.split(":")), int(end.split(":")[1]), ""))
        out.append(f"## kierkegaard.{key}\tSamlede Værker {volume}")
        for (leaf, first, _, label), (upto, _, last, _) in zip(starts, starts[1:]):
            pieces, notes = [], []
            for n in range(leaf, upto + 1):
                if volume == 14 and n in PAUSES and n != leaf and not any(x[0] == n for x in starts):
                    continue
                lines = book[n - 1].lines[first if n == leaf else 0: last if n == upto else None]
                if n == upto and last < 3 and starts[-1][0] != upto:
                    lines = []
                note = next((i for i, x in enumerate(lines) if re.match(r"\*+\) ?\w", x.text) and i > 2), None)
                if note is not None:
                    notes.append(lines[note:])
                    lines = lines[:note]
                keep = []
                for x in lines:
                    wide = x.right - x.left > 0.5 * width
                    if wide or re.search(r"[^\W\d_]{4}|[.?!“]$", x.text) and not re.search(r"Kierkegaard\. ?\W*[XVIT]+", x.text) and sum(c.isalpha() for c in x.text) > 3:
                        keep.append(x)
                    elif re.search(r"\*", x.text):
                        keep.append(None)
                pieces.append((n, keep))
            paragraphs, now = [], []
            for n, lines in pieces:
                full = [x.left for x in lines if x and x.right - x.left > 0.85 * width]
                margin = sorted(full)[len(full) // 3] if full else None
                for x in lines:
                    opens = x is None or margin is not None and 0.02 * book[n - 1].width < x.left - margin < 0.12 * book[n - 1].width
                    if opens and now:
                        paragraphs.append(now)
                        now = []
                    if x is not None:
                        now.append(x.text)
            paragraphs += [now] if now else []
            paragraphs += [[x.text for x in n] for n in notes]
            out.append("# " + label)
            for p in paragraphs:
                text = D.text(scan.join([re.sub(r"[-=]\W?$", "-", t) for t in p]))
                text = re.sub(r"\s+([.,;:?!])", r"\1", re.sub(r"[_|~]+|(?<= )[‘’^](?= )", "", text)).strip()
                text = re.sub(r"\b[I1]?[FJ]F?(?= [a-zæø])", "I", re.sub(r"\bI?[JF]n(?=[a-zæø])", "In", re.sub(r"\b0(?=[gs]\b)", "o", re.sub(r"(?<!\w)[<{]+(?=ri)", "ch", re.sub(r"(?<!\w)[}<>{]+(?=\w)", "s", text)))))
                if out[-1] == "# " + label:
                    text = next((new + text[len(old):] for old, new in OPENINGS if text.startswith(old)), text)
                if re.search(r"\w{3}", text):
                    out.append(text)
    data = "\n".join(out) + "\n"
    with lzma.open(HERE.parent / "data" / "kierkegaard-danish.txt.xz", "wt", encoding="utf-8") as f:
        f.write(data)
    return data


if __name__ == "__main__":
    text = main(sys.argv[1])
    print(len(text))
