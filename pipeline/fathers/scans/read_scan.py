"""Take the Greek out of the archive.org text of a Migne volume. usage: scans.py -> texts/<volume>/works/<slug>.md"""
import re,sys,itertools,unicodedata,collections
from pathlib import Path
from identify import fold
from correct import load,key,ENC
N=lambda s:unicodedata.normalize('NFC',s)
K=load()
for _w,_c in {'ἀββᾶς':900,'ἀββᾶ':900,'ἀββᾶν':500,'ἀββάδες':50,'ἀββάδων':50,'κελλίον':300,'κελλίου':300,'κελλίῳ':300,'κελλία':200,'κελλίων':100,'κέλλα':50,'κέλλαν':50,'σκήτει':200,'σκῆτιν':200,'σκῆτις':100,'ἀμμᾶς':50,'ἀμμᾶ':50}.items(): K[_w]+=_c
BY=collections.defaultdict(list)
for w,c in K.items(): BY[fold(w)].append((c,w))
SUM={f:sum(c for c,_ in v) for f,v in BY.items()}
for v in BY.values(): v.sort(reverse=True)
LAT={'a':'α','à':'α','á':'α','ἃ':'α','o':'ο','ó':'ο','ò':'ο','0':'ο','x':'κχ','X':'ι','l':'ι','i':'ι','t':'ι','v':'ν','y':'γυ','u':'υ','p':'ρ','k':'κ','6':'βδ','8':'δβ','d':'δ','e':'ε','é':'ε','c':'σ','n':'πη','s':'ς','w':'ω','r':'τ','b':'β','q':'φ','g':'ς','O':'ο','T':'τ','K':'κ','A':'α','E':'ε','H':'η','M':'μ','N':'ν','P':'ρ','B':'β','I':'ι','Z':'ζ','Y':'υ','G':'σ','5':'δ','€':'βδ','ξ':'ξ','ϐ':'β'}
GRK={'χ':'χκ','δ':'δβ','κ':'κχ','θ':'θβδ','ν':'νγ','γ':'γν'}
FIX={'xal':'καὶ','xaX':'καὶ','xai':'καὶ','xaV':'καὶ','xat':'καὶ','xol':'καὶ','xoi':'καὶ','xax':'κατ᾽','Kal':'Καὶ','ó':'ὁ','ò':'ὁ','ὃ':'ὃ','ἡ':'ἡ','οὗ':'οὗ'}
WORDCH=r"[^\W_]|[\u0300-\u036f\u1fbd-\u1fc1\u1fcd-\u1fcf\u1fdd-\u1fdf\u1fed-\u1fef\u1ffd\u1ffe'’᾽᾿‘ʼ´`]"
WD=re.compile(rf"(?:{WORDCH})+")
GR=re.compile(r'[\u0370-\u03ff\u1f00-\u1fbc\u1fc2-\u1fcc\u1fd0-\u1fdb\u1fe0-\u1fec\u1ff2-\u1ffc]')
def bare(w): return re.sub(r"['’᾽᾿‘ʼ´`῾\u1fbd-\u1fc1\u1fcd-\u1fcf\u1fdd-\u1fdf\u1fed-\u1fef\u1ffd\u1ffe]",'',w)
memo={}
def best(w):
    """the Greek word meant by a word of the scan, or None"""
    if w in memo: return memo[w]
    memo[w]=r=_best(w); return r
ABBA=re.compile(r"^[ἀἁάaàáâdAᾶ]{1,2}[δθβ6€£ξζδέόϐ&ΐῦδύ]{1,3}[ᾶαàáâäᾷᾳàüâa](ς|ν|v|»|y|c|g|)[.,]?$")
def _best(w):
    m=ABBA.match(w)
    if m and len(w)<=6 and w not in ('ἀδελφ',): return 'ἀββᾶ'+{'v':'ν','»':'ν','y':'ν','c':'ς','g':'ς'}.get(m[1],m[1])
    if w in FIX: return FIX[w]
    n=N(w); apo='᾽' if w[-1] in "'’᾽᾿ʼ´" and len(w)>1 else ''
    b=bare(n); lead=n[0] if n[0] in "᾿᾽῾‘’'`" and len(n)>1 else ''
    if not b: return None
    if lead and len(b)>1:                                  # ᾿Αντώνιος
        m='\u0314' if lead in '῾‘`' else '\u0313'
        d=unicodedata.normalize('NFD',b)
        if '\u0313' not in d and '\u0314' not in d: b=N(d[0]+m+d[1:]) if d[0].lower() in 'αεηιουω' else b
    kb=K.get(key(b+apo),0) if GR.search(b) and not re.search('[A-Za-z0-9]',b) else 0
    c=[]
    chars=unicodedata.normalize('NFD',b); base=[x for x in chars if not unicodedata.combining(x)]
    opts=[]
    for x in base:
        if GR.match(x): y=fold(x); opts.append(GRK.get(y,y) if y in GRK else y)
        else: opts.append(LAT.get(x) or '?')
    if any(o=='?' for o in opts): return b if kb else None
    q=1
    for o in opts: q*=len(o)
    if q>512: return b+apo if kb else None
    f0=fold(b)
    alt=[]
    for t in itertools.product(*opts):
        f=''.join(t).replace('ς','σ')
        for cnt,x in BY.get(f,())[:6]:
            same=sum(1 for a,b_ in zip(unicodedata.normalize('NFD',x),unicodedata.normalize('NFD',b.lower())) if a==b_)
            alt.append((cnt,f==f0,x,same))
    if not alt: return b+apo if kb else None
    top=max(a[0] for a in alt)
    if kb and top<6*kb: return b+apo
    # keep the accents of the scan where they make a word
    strip=lambda s:re.sub('[χκδβθ]','*',N(s))
    ex=[a for a in alt if strip(a[2])==strip(key(b))]
    pick=max(ex)if ex and max(ex)[0]*200>=top else max(alt)
    if kb and pick[0]<6*kb: return b+apo
    if pick[0]<4: return b+apo if kb else None
    x=pick[2]
    # grave
    if '\u0300' in unicodedata.normalize('NFD',b): x=grave(x)
    if base[0].isupper() and GR.match(base[0]): x=N(x[0].upper()+x[1:])
    return x+apo
def grave(w):
    d=unicodedata.normalize('NFD',w); i=d.rfind('\u0301')
    return N(d[:i]+'\u0300'+d[i+1:]) if i>=0 and not re.search('[αεηιουω]',d[i+1:]) else w
def good(line):
    t=[w for w in WD.findall(line)]; t=[(w,len(bare(w))) for w in t if bare(w)]
    tot=sum(n for _,n in t); g=sum(n for w,n in t if best(w)); gr=sum(1 for c in line if GR.match(c))
    return tot,g,gr
NUM=re.compile(r"^\W*([Α-Ωα-ωςϚϛ]{1,3})\s?[΄'’ʹ΄´᾿]\W")
def stream(pkl,first,last):
    """the Greek lines of pages first..last: [(page, column, line, kind, text)], kind = text, indent, centre"""
    import pickle,statistics
    out=[]
    for p,cols in enumerate(pickle.load(open(pkl,'rb'))[first:last+1],first):
        for c,S in enumerate(cols):
            if not S: continue
            S=S[1:] if re.search(r'\d{2,4}',S[0][4]) and good(S[0][4])[1]<.6*max(1,good(S[0][4])[0]) else S
            q=[good(x[4]) for x in S]
            ok=[(g>=.55*t and gr>=.5*t and t>=8) for t,g,gr in q]
            full=[S[i] for i in range(len(S)) if ok[i] and q[i][0]>25]
            if len(full)<2: continue
            left=statistics.median(x[1] for x in full); right=statistics.median(x[2] for x in full); wd=right-left
            pit=[b[0]-a[0] for a,b in zip(S,S[1:])]
            body=statistics.median([S[i+1][0]-S[i][0] for i in range(len(S)-1) if ok[i] and ok[i+1]] or [0]) or 1
            i=0; n=len(S)
            soft=[(not ok[i]) and q[i][2]>=.5*max(1,q[i][0]) and (q[i][0]<25 and q[i][1]>=.3*q[i][0] or q[i][0]>=25 and q[i][1]>=.3*q[i][0]) for i in range(n)]
            while i<n:
                if not(ok[i] or soft[i]): i+=1; continue
                j=i; miss=0; end=i
                while j<n:
                    if ok[j] or soft[j]: end=j; miss=0
                    else:
                        miss+=1
                        if miss>1: break
                    j+=1
                k=sum(ok[i:end+1]); 
                ps=[S[a+1][0]-S[a][0] for a in range(i,end) if ok[a] and ok[a+1]]
                fine=ps and statistics.median(ps)<.88*BODY
                if k>=2 and (k>=.55*(end-i+1)) and not fine or (k>=1 and i==0 and end<=1):
                    for a in range(i,end+1):
                        y,x0,x1,h,t=S[a]
                        if not(ok[a] or soft[a]) and q[a][2]<.5*max(1,q[a][0]): continue
                        kind='text'
                        if x0>left+.07*wd and x1<right-.07*wd and abs((x0-left)-(right-x1))<.16*wd: kind='centre'
                        elif x0>left+.022*wd: kind='indent'
                        out.append((p,c,a,kind,t))
                i=end+1
    return out
BODY=0
def words(line):
    line=re.sub(r'\(\s*[\dIl]{1,3}\s*\)','',line)          # note marks
    L='α-ωΑ-Ωἀ-ῼά-ώ'
    def lam(m):
        for x in ('λλ','λ'):
            if K.get(key(m[1]+x+m[2])) or best(m[1]+x+m[2]) and m[1]: return m[1]+x+m[2]
        return m[0]
    line=re.sub(rf"([{L}]*)\.{{1,3}}[1λΐ](?:[.:]{{1,2}}[1λ])?\.?([{L}]+)",lam,line)
    def iota(m):
        w=m[1]
        if not K.get(key(w)):
            for x in ('ι','ί','ὶ') if m[2] in ':!\'' else ('ς',):
                if K.get(key(w+x)) or (best(w+x) or w)!=w and x!='ς': return w+x+' '
        return m[0]
    line=re.sub(rf"([{L}]+)([:!;'])\s(?=\W?[{L}])",iota,line)
    def f(m):
        w=m[0]; r=best(w)
        if r: return r
        if re.search('[A-Za-zÀ-ÿ0-9€£&]',w) and GR.search(w): return ''.join((LAT.get(c) or c)[0] if not GR.match(c) else c for c in N(w))
        return N(w)
    return WD.sub(f,line)
def pitch(pkl,first,last):
    import pickle,statistics
    v=[]
    for cols in pickle.load(open(pkl,'rb'))[first:last+1]:
        for S in cols:
            q=[good(x[4]) for x in S]
            v+=[S[i+1][0]-S[i][0] for i in range(len(S)-1) if q[i][1]>=.7*q[i][0] and q[i+1][1]>=.7*q[i+1][0] and q[i][0]>25<q[i+1][0]]
    return statistics.median(v)
if __name__=='__main__':
    pk,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); BODY=pitch(pk,a,b); R=stream(pk,a,b)
    print(BODY,len(R),collections.Counter(r[3] for r in R))
    for p,c,a,k,t in R[:int(sys.argv[4])]: print(p,c,a,k[0],words(t))
