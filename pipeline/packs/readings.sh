#!/usr/bin/env bash
# Put the manuscript readings into a finished pack, as footnotes (rows of its `notes` table with a language "var-...").
#
#   readings.sh greek|latin|fathers|ane|world|aquinas|medieval|reformers|writers|puritans PACK.db SOURCES
#
# SOURCES is a folder for the source repositories; those a build has already fetched there are used as they are.
# Running it again on the same pack replaces the readings of the last run and leaves all other footnotes alone.
set -euo pipefail
name="$1" db="$2" src="$3"
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$src"

get() {  # folder, repository, commit (or nothing for the newest)
  [ -d "$src/$1" ] && return
  git init -q "$src/$1"
  git -C "$src/$1" fetch -q --depth 1 "https://github.com/$2" "${3:-HEAD}"
  git -C "$src/$1" checkout -q FETCH_HEAD
}

python3 -c 'import lxml' 2>/dev/null || pip install -q lxml
python3 "$here/apparatus.py" "$db" --begin
case "$name" in
  greek)
    get canonical-greekLit PerseusDL/canonical-greekLit
    get First1KGreek OpenGreekAndLatin/First1KGreek
    get cntr Center-for-New-Testament-Restoration/transcriptions 79d63188dc6004cdcd0270a48c961517c867d3b0
    # Josephus (tlg0526) has readings of his own in pipeline/packs/notes, the New Testament (tlg0031) those of cntr.
    python3 "$here/apparatus.py" "$db" --tei "$src/canonical-greekLit/data" --tei "$src/First1KGreek/data" --skip tlg0526 tlg0031
    python3 "$here/nt_readings.py" "$db" --cntr "$src/cntr" ;;
  latin)
    get canonical-latinLit PerseusDL/canonical-latinLit
    python3 "$here/apparatus.py" "$db" --tei "$src/canonical-latinLit/data" ;;
  fathers)
    get csel OpenGreekAndLatin/csel-dev
    get pta PatristicTextArchive/pta_data
    get canonical-greekLit PerseusDL/canonical-greekLit
    get canonical-latinLit PerseusDL/canonical-latinLit
    get First1KGreek OpenGreekAndLatin/First1KGreek
    python3 "$here/apparatus.py" "$db" --tei "$src/csel/data" --tei "$src/pta/data" \
      --tei "$src/canonical-greekLit/data" --tei "$src/canonical-latinLit/data" --tei "$src/First1KGreek/data" ;;
  ane)
    get First1KGreek OpenGreekAndLatin/First1KGreek
    get morphhb openscriptures/morphhb db6c5c9b46b8f39346f10915ddb1a70dcd429901
    get samaritan DT-UCPH/sp eec6ab2249bea5a7e96a2e51c42de64fd0579f2a
    python3 "$here/apparatus.py" "$db" --tei "$src/First1KGreek/data" --only bible.
    python3 "$here/hebrew_readings.py" "$db" --morphhb "$src/morphhb" --samaritan "$src/samaritan"
    get targum ETCBC/targum b57577486b80c438a898ee8a3597c7708d761d7b
    get peshitta ETCBC/peshitta 9850f5addade26f681334aa475570bef9b0b440a
    python3 "$here/targum_readings.py" "$db" --targum "$src/targum"
    python3 "$here/peshitta_readings.py" "$db" --peshitta "$src/peshitta"
    python3 "$here/load_readings.py" "$db" "$here/data/vulgate-readings.tsv.xz" ;;
  world)
    get bilara-data suttacentral/bilara-data
    get quran-text quran-ws/quran-text 75bbdd2bf28743194502b7fe2c778e048f3d6e15
    python3 "$here/world_readings.py" "$db" --bilara "$src/bilara-data" --quran "$src/quran-text/data/word-index.json"
    # A large repository of which a few files are read: they are fetched when git is asked for them.
    [ -d "$src/gretil" ] || git clone -q --filter=blob:none --no-checkout https://github.com/INDOLOGY/GRETIL-mirror "$src/gretil"
    git -C "$src/gretil" update-ref --no-deref HEAD 0baf718d8e450821eb0403c03aacc9a4a82316d7
    python3 "$here/epic_readings.py" "$db" --gretil "$src/gretil" ;;
  # Scans read by the hand-run scripts made_leonine.py, made_later.py and made_writers.py (-2)
  aquinas|medieval|reformers|writers|puritans)
    python3 "$here/own_notes.py" "$db"
    for f in "$here/data/$name"-readings*.tsv.xz; do python3 "$here/load_readings.py" "$db" "$f"; done ;;
  *) echo "unknown pack: $name" >&2; exit 2 ;;
esac
python3 "$here/letter_key.py" "$db"
least=1000
case "$name" in writers|puritans) least=100 ;; esac      # one author each
python3 "$here/apparatus.py" "$db" --check --least "$least"
