import re,unicodedata,pickle,glob,sys,collections,json
from multiprocessing import Pool
from pathlib import Path
R=re.compile(r"[α-ω]{2,}")
T={ord(a):b for a,b in zip('ςϲ','σσ')}
def fold(t):
    t=unicodedata.normalize('NFD',t.lower()); return re.sub(r'[\u0300-\u036f\u0342\u0345\u1dc0-\u1dff]','',t).translate(T)
T0=Path('migne-greek/texts')
def ours(v):
    t='\n'.join(p.read_text() for p in sorted((T0/v).rglob('*.md'))+sorted((T0/v).rglob('*.txt')))
    w=R.findall(fold(t)); return v,{hash(' '.join(w[i:i+3])) for i in range(0,len(w)-3)}
def theirs(f):
    t=open(f,encoding='utf-8',errors='replace').read(); w=R.findall(fold(t))
    return f,len(w),{hash(' '.join(w[i:i+3])) for i in range(0,len(w)-3)}
if __name__=='__main__':
    vs=sorted(x.name for x in T0.iterdir() if x.is_dir())
    with Pool(4) as p:
        O=p.map(ours,vs); print([(v,len(s)) for v,s in O][:5])
        idx=collections.defaultdict(list)
        for v,s in O:
            for h in s: idx[h].append(v)
        out={}
        for f,n,s in p.imap_unordered(theirs,sorted(glob.glob('[abc]/*.txt')),chunksize=2):
            c=collections.Counter()
            for h in s:
                x=idx.get(h)
                if x and len(x)==1:c[x[0]]+=1
            out[f]=(n,c.most_common(2))
    json.dump(out,open('ident.json','w'))
    by=collections.defaultdict(list); size={v:len(s) for v,s in O}
    for f,(n,c) in out.items():
        if c and c[0][1]>1500: by[c[0][0]].append((round(c[0][1]/size[c[0][0]],2),f[:46]))
    for v in vs: print(v,sorted(by[v],reverse=True))
