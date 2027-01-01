#!/usr/bin/env bash
# Download the sources of the Church Fathers pack, each at a fixed commit, and build the two CTS databases.
#   bash pipeline/fathers/fetch.sh SRC      (run from the repository root; needs git, curl, python3)
set -euo pipefail
src="$1"
here="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$src"
src="$(cd "$src" && pwd)"

checkout() {   # name, repository, commit, folders wanted
  local dir="$src/$1" url="https://github.com/$2" sha="$3"; shift 3
  [ -d "$dir/.git" ] || git init -q "$dir"
  git -C "$dir" sparse-checkout set --no-cone "$@"
  git -C "$dir" remote add origin "$url" 2>/dev/null || true
  git -C "$dir" fetch -q --depth 1 --filter=blob:none origin "$sha"
  GIT_LFS_SKIP_SMUDGE=1 git -C "$dir" checkout -q FETCH_HEAD
}

checkout patristic-sources len-rtz/patristic-sources e15604f93b206ee80b0b9bce850b10734cb317d3 /data/
checkout migne-greek clement315/Patrologiae-Graecae-Patris-Migne 7f6462d77cbb67756fee7e4bb5bbf5ea41ce65c5 /texts/
checkout csel OpenGreekAndLatin/csel-dev 2813e3a52b4206df0324299e5110e5bd0d95cee4 /data/
# Only the authors listed in catalogue.py; pta9999 (anonymous and mixed) and texts under NC licenses stay out.
authors=(pta0001 pta0002 pta0003 pta0005 pta0006 pta0013 pta0022 pta0029 pta0030 pta0037 pta0039 pta0040 pta0041 pta0100)
checkout pta PatristicTextArchive/pta_data 524eb9763b1181bc9f14edf52943bfe2f7a43aed "${authors[@]/#//data/}"

curl -fsSL --retry 4 -o "$src/fathers.sqlite.gz" \
  https://github.com/riverstudytools/fathers-lookup/releases/download/v0.8.0/fathers.sqlite.gz
echo "647012f6e53720ff95b1c3caa67c955ee60a3b8c503825a1c7f7522cd79b60aa  $src/fathers.sqlite.gz" | sha256sum -c -
gzip -dcf "$src/fathers.sqlite.gz" > "$src/fathers.sqlite" && rm "$src/fathers.sqlite.gz"
for pack in greek latin; do
  # Missing (404) for some seconds while a new build of the pack replaces it
  curl -fsSL --retry 10 --retry-delay 20 --retry-all-errors -o "$src/$pack-pack.db.gz" \
    "https://github.com/davidhansonc/ancient-texts/releases/download/pack-$pack/$pack-pack.db.gz"
  gzip -dcf "$src/$pack-pack.db.gz" > "$src/$pack-pack.db" && rm "$src/$pack-pack.db.gz"
done

# The Vienna edition and the Patristic Text Archive are in Perseus' format: Greek Reader's pipeline reads them.
for name in csel pta; do
  work="$src/work-$name"
  rm -rf "$work" && mkdir -p "$work/corpora/First1KGreek/data"
  cp -r "$here/greek" "$work/pipeline"
  rm -f "$work/pipeline/bekker_estimates.tsv"
  if [ "$name" = csel ]; then
    mkdir -p "$work/corpora/canonical-latinLit" && ln -s "$src/csel/data" "$work/corpora/canonical-latinLit/data"
    python3 "$here/packs/latinize.py" "$work/pipeline"
  else
    mkdir -p "$work/corpora/canonical-greekLit" && ln -s "$src/pta/data" "$work/corpora/canonical-greekLit/data"
  fi
  python3 "$work/pipeline/build_db.py" --out "$src/$name.db" --report "$work/report.json"
done

for name in patristic-sources migne-greek csel pta; do
  echo "$name $(git -C "$src/$name" rev-parse --short HEAD)"
done > "$src/VERSIONS"
echo "fathers-lookup v0.8.0" >> "$src/VERSIONS"
