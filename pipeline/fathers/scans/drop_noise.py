"""Drop what is not Greek text: runs of misread Latin, stray letters and signs"""
import re,sys
from pathlib import Path
import read_scan as scans
from read_scan import K,key,bare,fold,GR
SHORT=set('ὁ ἡ ὅ ἥ ὃ ἣ ἢ ἤ ᾗ ᾧ ᾖ ὦ ὢ ὧ οὐ οὗ οὔ οἱ οἵ οἳ αἱ αἵ αἳ εἰ εἶ εἷ εἴ ἐν ἓν ἕν ἐκ ἐξ ἓξ ὡς ὣς ὥς ὧν ὢν ὤν ὃν ὅν ἣν ἥν ἦν ἧς ἦς ὃς ὅς ᾧ ἂν ἄν ἐὰν τῷ τῇ τὸ τό τὰ τά τί τι τὶ γε δὲ δέ δὴ δή μὴ μή με σὲ σε σὺ σύ σὰ τε νὴ ναὶ ἆρ ᾆ ἧ ὅτ ᾔ ὑπ ἀπ ἐπ ἐφ ἀφ ὑφ δι δ τ γ μ σ ἀλλ παρ κατ μετ καθ μεθ οὐδ μηδ οὔτ οὐκ οὐχ εὖ εὐ ἵν οὖν μου σου ὤ ἃ ἅ ᾳ ἔτ ἔσθ ἴσθ ποτ ἀντ ἀνθ νῦν γὰρ γάρ'.split())
SH={x.rstrip("'’᾽") for x in SHORT}
def ok(w):
    b=re.sub(r"['’᾽᾿ʼ´῾‘`]",'',w)
    if not b or not GR.search(b): return False
    k=key(b)
    if len(b)<=2: return k in {key(x) for x in ()} or b.lower() in SH or b in SH or k in SHK
    return k in K
SHK={key(x) for x in SH}
def clean(t):
    T=t.split(' '); O=[]
    for w in T:
        c=re.sub(r"^[^\w᾽᾿'’]+|[^\w᾽᾿'’]+$",'',w)
        O.append((w,ok(c) if c else None,len(c),c))
    keep=[True]*len(O); i=0
    while i<len(O):                                                       # runs without a Greek word
        if O[i][1] is not True:
            j=i; good_=0
            while j<len(O) and O[j][1] is not True: j+=1
            run=O[i:j]; bad=[x for x in run if x[1] is False]
            if len(bad)>=3: keep[i:j]=[False]*(j-i)
            else:
                for q in range(i,j):
                    w,o,n,c=O[q]
                    if n==0 and not re.search(r'[.,;·:()]',w): keep[q]=False
                    elif n<=1 or n==2 and o is False: keep[q]=False if not (n==0) else keep[q]
            i=j
        else: i+=1
    r=' '.join(O[i][0] for i in range(len(O)) if keep[i])
    lost=sum(1 for i in range(len(O)) if not keep[i] and O[i][1] is False)
    r=re.sub(r'[?&¡!{}]|(?<!\w)\d+(?!\w)','',r); r=re.sub(r'\(\s*[.,·;]*\s*\)','',r); r=re.sub(r' {2,}',' ',r); r=re.sub(r' +([.,;·:)])',r'\1',r); r=re.sub(r'([.,;·:])[.,;·:\s]*(?=[.,;·:])','',r)
    return r.strip(' ,'),lost,len(O)
if __name__=='__main__':
    for p in sorted(Path('new').rglob('*.md')):
        L=[];lost=n=u=0; D=0
        for l in p.read_text().split('\n'):
            if not l: continue
            if l[0]=='#': L.append(l); continue
            r,t=l.split('\t',1); t,a,b=clean(t); w=[x for x in scans.WD.findall(t) if len(bare(x))>2]; x=sum(key(y) not in K for y in w)
            if len(w)<3 or a>.3*b or x>.25*len(w) and len(w)<60: D+=1; continue
            lost+=a; n+=b; u+=x; L.append(f'{r}\t{t}')
        p.write_text('\n'.join(L)+'\n'); print(f'{p.stem:32} dropped tokens {100*lost/n:.2f}% unknown {100*u/n:.2f}% paragraphs dropped {D}')
