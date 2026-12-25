"""Correct Migne OCR words that are not Greek words, from other readings of the same page. usage: correct.py"""
import re,unicodedata,pickle,glob,sys,collections,json,gzip,sqlite3
from multiprocessing import Pool
from pathlib import Path
from identify import fold
T0=Path('migne-greek/texts')
G=r"[\u0370-\u037d\u0386-\u03ff\u1f00-\u1fbc\u1fc2-\u1fcc\u1fd0-\u1fdb\u1fe0-\u1fec\u1ff2-\u1ffc\u0300-\u036f]"
APO="'’᾽ʼ´"
TOK=re.compile(rf"{G}+(?:-\s+{G}+)*[{APO}]?")
ACUTE=str.maketrans({chr(0x1f70+2*i):c for i,c in enumerate('άέήίόύώ')})
def key(w):
    w=unicodedata.normalize('NFC',w).lower().replace('ῤῥ','ρρ').translate(ACUTE).rstrip(APO)
    d=unicodedata.normalize('NFD',w)
    k=[i for i,c in enumerate(d) if c in '\u0300\u0301\u0342']
    if len(k)==2 and d[k[1]]=='\u0301': d=d[:k[1]]+d[k[1]+1:]     # ἄνθρωπός -> ἄνθρωπος
    return unicodedata.normalize('NFC',d)
def toks(t):
    out=[]
    for m in TOK.finditer(t):
        s=re.sub(r'-\s+','',m[0]); s=unicodedata.normalize('NFC',s)
        out.append((m.start(),m.end(),s))
    return out
def load():
    p=Path('known.pkl')
    if p.exists(): return pickle.loads(p.read_bytes())
    cl=pickle.load(open('clean.pkl','rb')); K=collections.Counter()
    for w,c in cl.items(): K[key(w)]+=c
    P=sqlite3.connect('parsing.db'); 
    for f,a in P.execute("select form,a from parse_forms where lang='grc'"):
        if a and not a.startswith('0.0'): K[key(f)]+=2
    K=collections.Counter({w:c for w,c in K.items() if c>=2}); p.write_bytes(pickle.dumps(K)); return K
ENC=set('τις τι τινος τινι τινα τινες τινων τινας τε γε που ποτε πως μου μοι με σου σοι σε εστι εστιν εισι εισιν φησι φησιν εσμεν εστε ειμι τοι περ'.split())
CONF={}
def lev(a,b,m=3):
    if abs(len(a)-len(b))>m: return m+1
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1): q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]
K=None; BYF=None
def init():
    global K,BYF,CONF
    if Path('conf.json').exists(): CONF=json.load(open('conf.json'))
    K=load(); BYF={}
    for w,c in K.items():
        f=fold(w); b=BYF.get(f)
        if b is None: BYF[f]=[(c,w)]
        else: b.append((c,w))
def dress(new,old):
    """keep the old word's capital"""
    if old[0].isupper() and not new[0].isupper(): return unicodedata.normalize('NFC',new[0].upper()+new[1:]) if len(new)>0 else new
    return new
def close(o,n):
    d=lev(o,n); return d<=max(1,len(o)//3) and d<=3
def vol(a):
    v,wit=a
    files=[p for p in sorted((T0/v/'works').glob('*.md'))]
    idx=collections.defaultdict(list); W=[]
    for wi,(f,grc) in enumerate(wit):
        t=toks(open(f,encoding='utf-8',errors='replace').read()); t=[(x,fold(x)) for _,_,x in t]; t=[(x,y) for x,y in t if y]
        W.append((t,grc))
        for i in range(len(t)-3):
            idx[t[i][1],t[i+1][1]].append((wi,i))
    res=[]; st=collections.Counter(); conf=collections.Counter()
    for p in files:
        s=p.read_text(encoding='utf-8'); t=toks(s); F=[fold(x[2]) for x in t]
        for i,(a_,b_,w) in enumerate(t):
            if len(F[i])<2: continue
            st['tok']+=1
            k=key(w); c0=K.get(k,0)
            if w.isupper(): continue
            real=c0>0
            if real and len(F[i])<3: continue
            if not real: st['bad']+=1
            votes=collections.Counter(); same=False; hits=0
            # left context two words, or right context two words, with at least one word right on the other side
            L=[]
            if i>1: L+= [(wi,j+2,1) for wi,j in idx.get((F[i-2],F[i-1]),())[:60]]
            if i+2<len(t): L+= [(wi,j-1,-1) for wi,j in idx.get((F[i+1],F[i+2]),())[:60]]
            seen=set()
            for wi,j,d in L:
                if (wi,j) in seen or j<0: continue
                seen.add((wi,j)); tw,grc=W[wi]
                if j>=len(tw): continue
                x,fx=tw[j]
                if fx==F[i] and ((not grc) or key(x)==k):
                    if grc: same=True
                    # letters agree, accents unknown (modern-Greek reading)
                    votes['F',fx]+=1; hits+=1; continue
                # single word
                nb=((j>0 and i>0 and tw[j-1][1]==F[i-1]) + (j+1<len(tw) and i+1<len(t) and tw[j+1][1]==F[i+1]))
                if close(F[i],fx) and (nb==2 or len(F[i])>=5):
                    hits+=1
                    if grc and key(x) in K: votes['W',x]+=1
                    elif fx in BYF: votes['F',fx]+=1
                    continue
                # the OCR ran two words together, or split one
                if d==1 and j+1<len(tw):
                    y,fy=tw[j+1]
                    if fx+fy==F[i] or (len(F[i])>=6 and lev(F[i],fx+fy)<=1):
                        if grc and key(x) in K and key(y) in K: votes['W',x+' '+y]+=1; hits+=1
            if same:
                if not real: st['same']+=1
                continue
            if real:
                ws=[(n,x) for (q,x),n in votes.items() if q=='W' and ' ' not in x]
                if len(ws)==1 and ws[0][0]>=2 and lev(F[i],fold(ws[0][1]))<=1 and K.get(key(ws[0][1]),0)>=30*c0 and key(ws[0][1])!=k and not any(q=='F' and x==F[i] and n for (q,x),n in votes.items()):
                    new=ws[0][1]
                    if new[-1:] in APO and w[-1:] not in APO: continue
                    st['fix R']+=1; res.append((f'{v}/{p.stem}',i,w,dress(new,w),'R'))
                continue
            if hits: st['seen']+=1
            new=None; why=''
            ws=[(n,x) for (q,x),n in votes.items() if q=='W']
            if ws:
                ws.sort(key=lambda z:(-z[0],-min(K.get(key(y),0) for y in z[1].split()))); new=ws[0][1]; why='W%d'%ws[0][0]
                if ' ' not in new and ws[0][0]==1 and lev(F[i],fold(new))>2: new=None
            else:
                fs=[(n,x) for (q,x),n in votes.items() if q=='F' and x in BYF]
                fs=[(n,x) for n,x in fs if lev(F[i],x)<=(2 if n>1 and len(x)>5 else 1)]
                if fs:
                    fs.sort(reverse=True); b=sorted(BYF[fs[0][1]],reverse=True)
                    if len(b)==1 or b[0][0]>=20*b[1][0]: new=b[0][1]; why='F%d'%fs[0][0]
            if not new:                                                  # only the accents are wrong
                b=sorted(BYF.get(F[i],()),reverse=True)
                if b and b[0][0]>=5 and (len(b)==1 or b[0][0]>=20*b[1][0]): new=b[0][1]; why='A'
            if not new and len(F[i])>=4:                                 # a letter the machine often confuses
                cand=collections.Counter()
                f=F[i]
                for pos in range(len(f)):
                    for y in CONF.get(f[pos],()):
                        for c,x in BYF.get(f[:pos]+y+f[pos+1:],()): cand[x]+=c
                b=cand.most_common(2)
                if b and b[0][1]>=60 and (len(b)==1 or b[0][1]>=30*b[1][1]): new=b[0][0]; why='C'
            if new and new.rstrip(APO)!=w.rstrip(APO):
                apo=w[-1] if w[-1] in APO else ''
                if ' ' not in new: new=new.rstrip(APO)+(apo or (new[-1] if new[-1] in APO else ''))
                # grave stays grave
                new=dress(new,w)
                if why[0]!='W':
                    nd=unicodedata.normalize('NFD',new.rstrip(APO)); od=unicodedata.normalize('NFD',w)
                    nx=s[b_:b_+2]
                    last=re.search(r'\u0301[\u0300-\u036f]*[^\W\d_ιυΙΥaeiou]?$',nd) if re.search(r'[αεηιουωΑΕΗΙΟΥΩ][\u0300-\u036f]*\u0301[\u0345]?[νςσρξψκχ]?$',nd) else None
                    if last and not apo and nx[:1]==' ' and i+1<len(t) and F[i+1] not in ENC and re.match(G,nx[1:2] or ' '): new=unicodedata.normalize('NFC',nd.replace('\u0301','\u0300'))
                    elif '\u0300' in od and '\u0301' in nd: new=unicodedata.normalize('NFC',nd.replace('\u0301','\u0300'))+(new[len(new.rstrip(APO)):])
                st['fix '+why[0]]+=1; res.append((f'{v}/{p.stem}',i,w,new,why))
    return v,res,st
def small(vols,wit):
    global T0
    T0=Path('new')
    allr=[]
    with Pool(2,init) as p:
        for v,r,st in p.imap(vol,[(v,wit[v]) for v in vols]): allr+=r; print(v,dict(st))
    return allr
if __name__=='__main__':
    load(); id_=json.load(open('ident.json')); meta=json.load(open('meta.json'))
    wit=collections.defaultdict(list)
    for f,(n,c) in id_.items():
        for v,h in c:
            if h>4000:
                grc = 'grc' in str((meta.get(f[2:-4])or{}).get('ocr_parameters')) if f[0]=='c' else True
                wit[v].append((f,grc))
    vs=sorted(x.name for x in T0.iterdir() if x.is_dir()); vs=[v for v in vs if len(sys.argv)<2 or v in sys.argv[1:]]
    tot=collections.Counter(); allr=[]
    with Pool(4,init) as p:
        for v,r,st in p.imap(vol,[(v,wit[v]) for v in vs]):
            allr+=r; tot.update(st); print(v,len(wit[v]),sum(g for _,g in wit[v]),dict(st),flush=True)
    print(tot); pickle.dump(allr,open('fixes.pkl' if len(sys.argv)<2 else 'fixes_t.pkl','wb'))
