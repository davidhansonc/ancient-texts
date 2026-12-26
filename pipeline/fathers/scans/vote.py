import correct,pickle,json
M=json.load(open('meta.json'))
W={'PG065':[('c/patrologicursus49migngoog.txt',True),('c/patrologiaecurs38hopfgoog.txt',False),('c/patrologiaecurs20hopfgoog.txt',False)],
   'PG034':[('c/patrologicursus18migngoog.txt',True),('c/patrologiaecurs25migngoog.txt',False)],
   'PG039':[('c/patrologicursus114migngoog.txt',True),('c/patrologiaecurs27hopfgoog.txt',False),('c/patrologiaecurs94migngoog.txt',False)],
   'PG066':[('c/patrologiaecursu66mignuoft.txt',True)]+[(f'c/{x}.txt','grc' in str((M.get(x)or{}).get('ocr_parameters'))) for x in ('patrologicursus87migngoog','patrologiaecurs107migngoog','patrologiaecurs245unkngoog')]}
from correct import toks,key,TOK
from pathlib import Path
import read_scan as scans,re,unicodedata
KEEP=re.compile('κελλ|κέλλ|κέλλ|σκῆτ|σκήτ|ἀββ|ἀμμᾶ|νετρᾶ',re.I)
def apply(r):
    by={}
    for f,i,o,n,k in r: by.setdefault(f,{})[i]=(o,n,k)
    n_=0
    for f,d in by.items():
        v,s=f.split('/'); p=Path('new')/v/'works'/f'{s}.md'; t=p.read_text(); out=[]; last=0
        for i,m in enumerate(TOK.finditer(t)):
            if i in d:
                o,n,k=d[i]
                if KEEP.search(o) or k[0]=='R' and len(o)<4 or t.rfind('#',0,m.start())>t.rfind('\n',0,m.start()): continue
                n=' '.join(scans.best(x) or x for x in n.split()); n_+=1
                if n.count('ί')+n.count('ὶ')>0 and False: pass
                out+=[t[last:m.start()],n]; last=m.end()
        p.write_text(''.join(out)+t[last:])
    print('applied',n_)
def unknown():
    from settle import valid
    for p in sorted(Path('new').rglob('*.md')):
        w=[x for l in p.read_text().split('\n') if l[:1]!='#' for _,_,x in toks(l) if len(x)>2]; b=[x for x in w if key(x) not in scans.K]
        print(p.stem,len(w),round(100*len(b)/len(w),2)); B.extend(b)
B=[]
if __name__=='__main__':
    r=correct.small(sorted(W),W); apply(r); r=correct.small(sorted(W),W); apply(r); unknown()
    import random; random.seed(2); print(random.sample(B,90))
