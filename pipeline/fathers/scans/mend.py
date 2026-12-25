"""Last step for the words no dictionary has: undo the letters the machine always confuses, where the beginning and end of the word then look like Greek ones"""
import re,itertools,collections,unicodedata
from pathlib import Path
import read_scan as scans
from read_scan import K,key,fold,N,WD,GR,bare
PRE=collections.Counter(); SUF=collections.Counter()
for w,c in K.items():
    if c>=2:
        f=fold(w)
        for i in range(3,len(f)+1): PRE[f[:i]]+=1; SUF[f[-i:]]+=1
SW={'χ':'κ','δ':'β','θ':'β'}
def score(f):
    a=max((i for i in range(len(f)+1) if PRE[f[:i]]>=1 or i==0)); b=max((i for i in range(len(f)+1) if SUF[f[-i:]]>=1 or i==0)); return min(a+b,len(f)+3)
def mend(w):
    if key(w) in K or len(w)<5: return w
    pos=[i for i,c in enumerate(w) if c in SW][:6]
    if not pos: return w
    best=(score(fold(w)),0,w)
    for r in range(1,len(pos)+1):
        for s in itertools.combinations(pos,r):
            x=''.join(SW[c] if i in s else c for i,c in enumerate(w)); g=score(fold(x)); 
            k=sum(1 if w[i]=='χ' else -1 for i in s)
            if (g+(.5 if k>0 else -1),k)>(best[0],best[1]): best=(g+(.5 if k>0 else -1),k,x)
    return best[2]
def line(t):
    def f(m):
        w=m[0]
        if not GR.search(w) and re.search('[A-Za-zÀ-ÿ]',w): return ''
        return mend(w)
    return re.sub(r' +([.,;·])',r'\1',re.sub(r' {2,}',' ',WD.sub(f,t))).strip()
def rate(t):
    w=[x for x in WD.findall(t) if len(bare(x))>2]; return sum(key(x) not in K for x in w)/max(1,len(w)),len(w)
if __name__=='__main__':
    import random; random.seed(3)
    for p in sorted(Path('new').rglob('*.md')):
        L=[l if l[:1]=='#' else l.split('\t')[0]+'\t'+line(l.split('\t',1)[1]) for l in p.read_text().split('\n') if l]
        p.write_text('\n'.join(L)+'\n')
        R=[(rate(l),l) for l in L if l[0]!='#']; n=sum(r[1] for r,_ in R)
        print(p.stem,round(sum(r[0]*r[1] for r,_ in R)/n*100,2),'paras >10%:',sum(r[0]>.1 for r,_ in R),'words in them',sum(r[1] for r,_ in R if r[0]>.1),'of',n)
        B=[x for _,l in R for x in WD.findall(l.split('\t')[1]) if len(x)>2 and key(x) not in K]; print(random.sample(B,25))
