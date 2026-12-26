"""Divide the lines of the scans into works, chapters and numbered paragraphs. usage: assemble.py -> new/<volume>/works/<slug>.md
Every paragraph is one line: number, tab, text; a chapter begins with "# number, tab, heading"."""
import re,pickle,bisect,collections,sys
from pathlib import Path
import read_scan as scans
from read_scan import words,stream,pitch,good
from correct import key
import places as W
VAL={c:v for c,v in zip('αβγδεςζηθικλμνξοπϟρσ',[1,2,3,4,5,6,7,8,9,10,20,30,40,50,60,70,80,90,100,200])}
def value(s):
    from identify import fold
    s=fold(s).replace('σ','ς').replace('ϛ','ς'); 
    return sum(VAL.get(c,1000) for c in s) or None
MARK=re.compile(r"^\W{0,3}(\S{1,6}?)\s?['΄’ʹ᾽´`*\"]{0,3}\s?[.,:]\W{0,3}(?=\w)")
def pl(s): return tuple(map(int,s.split('.')))
def ab(l): return N(l)
def build(S,heads,end,numbered,skip=2):
    """[(number, heading, [(ref, text)])]"""
    pos=[pl(h[0]) for h in heads]; out=[(n,t,[]) for _,n,t in heads]
    cur=None; buf=[]; ref=0
    def flush():
        nonlocal buf
        if buf and cur is not None:
            t=''
            for l in buf:
                l=l.strip()
                if re.search(r'\w[-»]$',t): t=t[:-1]+l
                else: t+=(' ' if t else '')+l
            t=tidy(t)
            if len(t)>2: out[cur][2].append((str(ref),t))
        buf=[]
    prev=''
    for p,c,a,k,t in S:
        x=(p,c,a)
        if x>=end: break
        i=bisect.bisect_right(pos,x)-1
        if i<0: continue
        if i!=cur:
            flush(); cur=i; ref=0 if numbered else 1; drop=skip; prev=''
        if x<=(pos[i][0],pos[i][1],pos[i][2]+3) and (k=='centre' or drop and len(t)<60) and re.search(r"ΚΕΦ|ΚΈΦ|Κεφ|^\W{0,3}(\(\w+\) ?)?(D |Β )?(Περ|Βίος|δίος|Δίος|Διήγ)|ΟΜ|ὉΜ|ὈΜ|ΜΙΛ|ΛΟΓ|ΠΕΡ|ΜΑΚ|στοιχ",t): drop=max(0,drop-1); continue
        if re.search('ρχὴ τοῦ|στοιχείου',t) and len(t)<34: continue
        m=MARK.match(t) if k!='text' or numbered==1 and re.match(r"^\W?[Α-ΩΑ-Ω]{1,3}['΄’ʹ᾽´]{1,2}\W ?\W?[Α-ΩἈ-Ὧ]",t) else None
        if numbered and m and key(m[1]) not in STOP and t[m.end():m.end()+1].isupper():
            v=value(m[1]); flush(); ref+=1
            if v and ref<v<=ref+3: ref=v
            t=t[m.end():]
            while t and False: pass
            q=re.search(r"[“\"'‘᾿῾]$",buf[-1]) if buf else None
        elif not numbered and k=='indent' and re.search(r'[.;·:!»"]\W*$',prev) and re.match(r"^\W{0,2}[Α-ΩἈ-Ὧ]",t) and sum(map(len,buf))>300: flush(); ref+=1
        buf.append(t); prev=t
    flush(); return [o for o in out if o[2]]
STOP={'ὁ','ἡ','τὸ','καὶ','τί','εἰ','ἢ','ὃς','ναί','οὔ','οὐ','ὢ','ὦ'}
def tidy(t):
    t=t.replace('ϑ','θ').replace('ϕ','φ').replace('ϐ','β').replace('ͅ','')
    t=re.sub(r'\*{1,3}|\^|\\|\||=|\$|§|_|[{}<>]|\[\s*\]','',t); t=re.sub(r'\(\s*[\dIlO]{1,3}\s*\)','',t)
    t=words(t)
    t=re.sub(r'(?<![\w])\d+[΄\']?(?!\w)','',t); t=re.sub(r'(?<!\w)[A-DÀ-Å](?!\w)','',t)
    t=re.sub(r"\s*[\"”]\s+(?=[Α-ΩἈ-ᾯα-ωἀ-ῼ])",'· ',t); t=re.sub(r'\s+[-᾿*]\s+','· ',t); t=t.replace('“','').replace('„','').replace('«','').replace('»','')
    t=re.sub(r'(?<=[α-ωἀ-ῼ])[:](?= [Α-ΩἈ-Ὧ])','·',t); t=re.sub(r"(?<=[α-ωἀ-ῼ᾽])\"",'·',t)
    t=re.sub(r'\s+',' ',t); t=re.sub(r'\s+([.,;:·)])',r'\1',t); t=re.sub(r'·(\s*·)+','·',t); t=re.sub(r'([.,;])·',r'\1',t)
    return t.strip(' -·"\'')
def write(vol,slug,B):
    p=Path('new')/vol/'works'/f'{slug}.md'; p.parent.mkdir(parents=True,exist_ok=True); L=[]
    for n,t,P in B:
        L.append(f'# {n}\t{t}'); L+=[f'{r}\t{x}' for r,x in P]
    p.write_text('\n'.join(L)+'\n'); t='\n'.join(L); print(slug,len(B),'chapters',sum(len(b[2]) for b in B),'paragraphs',len(t))
if __name__=='__main__':
    A,M,L=pickle.load(open('streams.pkl','rb'))
    write('PG065','apophthegmata-patrum',build(A,[(p,i+1,t) for i,(p,t) in enumerate(W.A)],(223,1,45),2))
    write('PG034','historia-lausiaca',build(L,[('510.0.0',0,'Προοίμιον')]+[(p,n if isinstance(n,int) else '-'.join(n),t) for (p,t),n in zip(W.L,W.LN)],(640,0,0),0))
    f='opus.pkl'
    if not Path(f).exists():
        scans.BODY=pitch('xml/034.pkl',417,494); pickle.dump(stream('xml/034.pkl',417,494),open(f,'wb'))
    O=pickle.load(open(f,'rb'))
    M=[x for x in M if x[0]<417]+O
    write('PG034','homiliae-spirituales',build(M,[(p,i+1,f'Ὁμιλία') for i,p in enumerate(W.HOM)],(419,0,18),1,1))
    T=['419.0.22|Περὶ φυλακῆς καρδίας','429.0.28|Περὶ τελειότητος ἐν πνεύματι','435.0.1|Περὶ προσευχῆς','441.0.27|Περὶ ὑπομονῆς καὶ διακρίσεως','453.0.25|Περὶ ὑψώσεως τοῦ νοός','462.0.22|Περὶ ἀγάπης','476.0.28|Περὶ ἐλευθερίας τοῦ νοός']
    write('PG034','opuscula',build(O,[(x.split('|')[0],i+1,x.split('|')[1]) for i,x in enumerate(T)],(493,0,0),1,3))
