# Big downloads: keep only listings and a few members.
cd probe/out
curl -sL -m 600 -o all.zip "https://zenodo.org/records/24336925/files/oracc_jsonzip_all.zip?download=1" && unzip -l all.zip > oracc-all.list && unzip -o -q all.zip 'rinap*' -d oraccall 2>/dev/null; ls -la oraccall >> oracc-all.list; rm -f all.zip
for z in oraccall/*.zip oraccall/*/*.zip; do [ -f "$z" ] && unzip -l "$z" | head -50 > "$z.list"; done
f=$(ls oraccall/*rinap4*.zip oraccall/*/*rinap4*.zip 2>/dev/null | head -1); [ -n "$f" ] && mkdir -p r4 && unzip -o -q "$f" -d r4 && find r4 -name 'catalogue.json' -exec head -c 3000 {} \; > r4-catalogue.json && find r4 -path '*corpusjson*' -name '*.json' | head -2 | xargs -I{} cp {} . ; rm -rf r4 oraccall/*.zip oraccall/*/*.zip
curl -sL -m 600 -o tr.zip "https://zenodo.org/records/24336925/files/oracc_html_translations.zip?download=1" && unzip -l tr.zip > oracc-tr.list && unzip -o -q tr.zip -d trx && find trx -type f | head -3 | xargs -I{} cp {} . ; rm -rf tr.zip trx
curl -sL -m 600 -o rinapcsv.zip "https://zenodo.org/records/24336925/files/rinap.zip?download=1" && unzip -l rinapcsv.zip > rinapcsv.list && unzip -o -q rinapcsv.zip -d rc && find rc -type f | head -3 | while read f; do head -c 4000 "$f" > "rinapcsv-$(basename "$f")"; done; rm -rf rinapcsv.zip rc
true
