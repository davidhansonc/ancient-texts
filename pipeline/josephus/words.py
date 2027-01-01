#!/usr/bin/env python3
"""
The word lists readings.py checks words against: every word that occurs more than once in the texts, with its count.

    python words.py OUT REGEX GLOB...

    python words.py grc.words '[\\u0370-\\u03ff\\u1f00-\\u1fff’ʼ]+' 'canonical-greekLit/data/**/*grc*.xml' 'First1KGreek/data/**/*grc*.xml'
    python words.py lat.words '[A-Za-z]+' 'canonical-latinLit/data/**/*lat*.xml'
"""
import re,sys,glob,collections,unicodedata
from concurrent.futures import ProcessPoolExecutor
def f(p):
    t=unicodedata.normalize('NFC',open(p,encoding='utf8',errors='ignore').read()); t=re.sub(r'<[^>]*>',' ',t[t.find('<body'):])
    return collections.Counter(re.findall(sys.argv[2],t))
fs=[p for a in sys.argv[3:] for p in glob.glob(a,recursive=True)]
c=collections.Counter()
with ProcessPoolExecutor(4) as e:
    for x in e.map(f,fs,chunksize=8): c.update(x)
with open(sys.argv[1],'w') as o:
    for w,n in c.most_common():
        if n>1:o.write(f'{w}\t{n}\n')
print(len(fs),len(c))
