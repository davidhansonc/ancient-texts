#!/usr/bin/env python3
"""
A key to the manuscript letters: after the readings of the editions below, a last line says what the letters in them stand for, as
"Manuscripts: A Alexandrinus; B Vaticanus". Runs after the readings are in the pack, and only on those of the same run.

    python letter_key.py greek-pack.db

The names are from the lists printed in the editions themselves: Swete's Introduction to the Old Testament in Greek (the table of
uncials), Adler's Suidae Lexicon, Cohn and Wendland's Philo (vols. I-III), Holl's Epiphanius (vols. I-II), Heyse and Tischendorf's
Codex Amiatinus (preface), the prefaces of the Leonine edition (numbers checked on the page images), the introductions of the
Wyclif Society's volumes, Lechler's Trialogus, and those of Gerberon (Anselm), Gerardo (John of the Cross), Tschackert and Plitt-Kolde. apparatus.py does the same for files that carry their own list. A letter that
is not explained there stays as it is.
"""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def table(s: str) -> dict:
    return dict(x.split(" ", 1) for x in s.split("; "))


SWETE = table("ℵ Sinaiticus; א Sinaiticus; A Alexandrinus; B Vaticanus")
PIANA = {"P": "the Roman edition of 1570"}
PHILO = table("V Vienna theol. gr. 29; M Florence Laur. X 20; U Vatican gr. 381; F Florence Laur. LXXXV 10; G Vatican Pal. gr. 248; A Munich gr. 459; B Venice gr. 41; P St Petersburg XX Aa 1; H Venice gr. 40; L Paris gr. 433; Pap the papyrus; Arm the Armenian translation")
VULGATE = table("A Amiatinus; B Toletanus; C the Bible of St Paul's outside the Walls; D Vallicellianus; E Ottobonianus; F a Bible once at S. Maria ad Martyres, Rome; G a Bible of the Barnabites, Rome; K Cavensis; M a medieval list of corrections; N a medieval list of corrections")

# the source as the app shows it, the work's key (both as patterns), the letters
KEYS = [
    (r"Swete, ", r"tlg0527\.tlg001\b", SWETE | table("D Cottonianus; E Bodleianus; M Coislinianus")),
    (r"Swete, ", r"tlg0527\.tlg0(?:0[2-9]|10)\b", SWETE | table("F Ambrosianus; G Sarravianus; M Coislinianus")),
    (r"Swete, ", r"tlg0527\.tlg027\b", SWETE | table("R Veronensis; T Turicensis; U Londinensis")),
    (r"Swete, ", r"tlg0527\.tlg0(?:3[6-9]|4[0-9]|5[0-9])\b", SWETE | table("Q Marchalianus; Γ Cryptoferratensis; V Venetus")),
    (r"Swete, ", r"tlg0527", SWETE | table("V Venetus")),
    (r"Adler, 1928", r"", table("A Paris gr. 2625/2626; B Paris gr. 2622; C Oxford, Corpus Christi 76–77; F Florence Laur. 55, 1; G Paris gr. 2623; I Rome, Angelica 75; M Venice, Marcianus 448; S Vatican gr. 1296; T Vatican gr. 881; V Leiden, Vossianus Fol. 2")),
    (r"(?:Cohn, 1896|Wendland, 189[78])", r"tlg0018", PHILO),
    (r"Holl, 1915", r"tlg2021\.tlg001", table("L Florence Laur. VI 12; J Jena, Bose 1")),
    (r"Holl, 1915", r"tlg2021\.tlg002", table("V Vatican gr. 503; M Venice, Marcianus 125; U Urbinas 17/18")),
    (r"Vercellone", r"", VULGATE),
    (r"Leonine edition, 1884", r"", PIANA | table("A Vienna Pal. 912; B Vienna Pal. 1470; C Vienna Pal. 2331; D Vatican lat. 762; E Vatican lat. 763; F Vatican lat. 764; G Vatican lat. 765; H Vatican lat. 766; I Córdoba cathedral; K Vienna, Dominicans; L Urbinas 213; M Palatinus 1036; N Borghese 115; O Borghese 75; Q Urbinas 206; R Leipzig 1404; S Darmstadt 512; T Erfurt, Amplon. 347; V Paris lat. 16153; X Paris lat. 12968; Y Paris, Mazarine 316; Z Borghese 114")),
    (r"Leonine edition, 1886", r"on-the-heavens", PIANA | table("A Urbinas 214; B Urbinas 24; C Palatinus 1036; D Paris, Mazarine 316; E Borghese 114; F Erfurt, Amplon. 354; G Leipzig 1405; H Leipzig 1402; I Berlin Qrt. 195")),
    (r"Leonine edition, 188[89]", r"summa", PIANA | table("A Vatican lat. 10154; B Ottobonianus 206; C Vatican lat. 4330; D Ottobonianus 205; E Vatican, Reginensis 1936; F Urbinas 129; G Palatinus 235")),
    (r"Leonine edition, 189[12]", r"summa", PIANA | table("A Vatican lat. 10155; B Vatican lat. 737; C Vatican lat. 734; D Vatican lat. 736; E Ottobonianus 209; F Ottobonianus 202; G Vatican lat. 735; H Urbinas 130; I Palatinus 353; K Vatican lat. 732; L Vatican lat. 733")),
    (r"Leonine edition, 189[579]", r"summa", PIANA | table("A Vatican lat. 10156; B Vatican lat. 743; C Vatican lat. 739; D Vatican lat. 740; E Vatican lat. 742; F Vatican lat. 744; G Urbinas 131; H Palatinus 354; I Palatinus 355; K Vatican lat. 738 and 745")),
    (r"Leonine edition, 190[36]", r"summa", PIANA | table("A Paris lat. 15800; B Vatican lat. 748; C Vatican lat. 750; D Vatican lat. 10157; E Ottobonianus 207; F Vatican lat. 747; G Vatican lat. 749; H Naples, Bibl. Nazionale; I Naples, Bibl. Nazionale")),
    (r"Leonine edition, 1918", r"contra-gentiles", PIANA | table("A Thomas's own handwriting; B Ottobonianus 186; C Ottobonianus 211; D Vatican lat. 789")),
    (r"Wyclif Society", r"eucharistia", table("A Vienna 3927; B Vienna 3932; C Vienna; D Prague IV. D. 22; E Prague XI. E. 3")),
    (r"Wyclif Society", r"ecclesia", table("A Vienna 1294; B Prague X. D. 11; D Dublin, Trinity College")),
    (r"Gerberon", r"anselm", table("Vict Saint-Victor, Paris; Thu the library of de Thou; Cister Cîteaux; Gem Jumièges; Bec Bec; Mich Mont Saint-Michel; Corb Corbie; Germ Saint-Germain; Joly the manuscript of Joly, precentor of Paris; Goth two early editions in black letter")),
    (r"Gerardo", r"ascent|dark-night|living-flame", table("A Alba de Tormes; B Burgos; C Calatayud; D Madrid 2201; G Gayangos; P Pamplona; P. Br Father Bretón's book; T the Carmelite nuns of Toledo")),
    (r"Tschackert", r"confessio-augustana", table("Nor Nuremberg; Hann Hanover; Marb Marburg; Onold Ansbach; Dess Dessau; Dresd Dresden")),
    (r"Tschackert", r"augsburger-konfession", table("Nürnb Nuremberg; Ansb Ansbach; Marb Marburg; Reutl Reutlingen; Zerbst Zerbst; Dresd Dresden; Mainz Mainz (now in Vienna)")),
    (r"Plitt", r"loci", table("A the first printing, 1521; B the second, 1521; C Melanchthon's edition of 1522")),
    (r"Lechler", r"trialogus", table("A Vienna 1387; B Vienna 3930; C Vienna 4505; D Vienna 3932") | {"ed. pr.": "the first printed edition"}),
]
GREEK = str.maketrans("ΑΒΕΖΗΙΚΜΝΟΡΤΥΧ", "ABEZHIKMNOPTYX")


def letters(text: str, key: dict, greek: bool, spanish: bool = False) -> list[str]:
    """Which letters of the key stand in the readings: alone, or written together as in "ABF" or "Gab"."""
    used = set()
    for line in text.split("\n"):
        line = line.split("] ", 1)[-1]
        for m in re.finditer(r"(?<![^\W\d_])([A-ZΑ-Ω]{1,12})([a-d]{0,3})[\dᵃᵇᶜᵈ]*(?![^\W_])", line):
            if m[1] + m[2] in ("Ab", "Ac", "Ad", "Da", "Ea"):
                continue                                     # Latin words
            if spanish and (re.match(r"\.? (?:Br|José)", line[m.end():]) or re.match(r" [a-záéíóú]{2}", line[m.end():])):
                continue                                     # Padre Bretón; the word "A" at the head of a quotation
            group = m[1].translate(GREEK) if greek else m[1]
            if all(c in key for c in group) and len(set(group)) == len(group):
                used |= set(group)
    used |= {k for k in key if not re.fullmatch(r"[A-ZΑ-Ω]", k) and re.search(rf"(?<!\w){re.escape(k)}(?!\w)", text)}
    return [k for k in key if k in used]


def main(db):
    con = sqlite3.connect(db)
    first = int(con.execute("SELECT value FROM meta WHERE key = 'readings_from'").fetchone()[0])
    done = 0
    for i, work, source, language, text in con.execute(
            "SELECT n.id, w.key, n.source, n.language, n.text FROM notes n JOIN books b ON b.id = n.book_id JOIN works w ON w.id = b.work_id "
            "WHERE (n.id >= ? OR n.source LIKE 'Gerardo%' OR n.source LIKE 'Plitt%') AND n.language LIKE 'var-%'", (first,)).fetchall():
        key = next((k for s, w, k in KEYS if re.match(s, source) and re.search(w, work)), None)
        if key and "\nManuscripts: " not in text and (used := letters(text, key, language == "var-grc", language == "var-es")):
            con.execute("UPDATE notes SET text = ? WHERE id = ?", (f"{text}\nManuscripts: " + "; ".join(f"{k} {key[k]}" for k in used), i))
            done += 1
    con.commit()
    print("key to the letters in", done, "footnotes")


if __name__ == "__main__":
    main(sys.argv[1])
