# How the Greek of Migne was corrected and completed

Working scripts, run by hand once in December 2026; the build does not need them. They made two files in `../data`:

* `greek-corrections.tsv.xz` (read by `../corrections.py`): corrections of the clement315 transcription of the
  Patrologia Graeca, for the files the pack uses
* `missing-volumes.txt.xz` (read by `../missing_volumes.py`): ten works from volumes 34, 39, 65 and 66, which that
  transcription does not have

Run them in a working folder that holds `migne-greek/` (see `../fetch.sh`), `a/`, `b/`, `c/` with the plain texts of the
archive.org scans of Migne (`https://archive.org/download/ID/ID_djvu.txt`), `meta.json` with their archive.org metadata,
`clean.pkl` (word counts of the Greek and Patristic Text Archive editions) and `parsing.db` (release `parsing`).

Corrections:

1. `identify.py` finds out which volume each scan is, by the three-word phrases it shares with the transcription.
2. `correct.py` looks every unknown word up in the other scans, by the words before and after it, and otherwise in the
   dictionary (accents only, or one letter the machine often confuses).
3. `settle.py` checks those answers and takes back the doubtful ones. A sample was about 97 % right.

Missing works:

1. `layout.py` turns the word positions of a scan (`ID_djvu.xml`) into columns of lines.
2. `read_scan.py` keeps the Greek lines and undoes the usual misreadings (χ for κ, δ for β, Latin letters for Greek).
3. `chapters.py` and `columns.py` divide the text by the headings listed in `places.py` and `columns.py`.
4. `vote.py` compares the words with the other scans; `mend.py` and `drop_noise.py` deal with what is left.

## The Greek of Irenaeus (`../data/irenaeus-grc.tsv`)

Against Heresies survives whole only in Latin. This file holds the Greek of 212 sections, one line each: book, chapter
(0 = preface), section, source, text. "…" marks a gap. Edit it by hand; the scripts that made it were not kept.

* The pieces and the sections they belong to follow Migne (PG 7), whose Greek was read from the scans.
* Where a digital edition has the same words, its text is used: Epiphanius (Holl), Hippolytus, Eusebius, Theodoret,
  Harvey's Irenaeus (1857) for book 1, and the catena on Acts (Cramer).
* The rest was corrected word by word against other scans of Migne, Harvey and Stieren, and then by hand. No source is
  named where Migne names none.
* Left out: the letters (to Florinus and others), and the paraphrases of 1.29-30 in Theodoret and Epiphanius.
