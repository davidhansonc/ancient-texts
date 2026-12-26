"""Second look at the corrections of correct.py: drop the doubtful ones, tidy the rest. usage: fixup.py"""
import json,pickle,re,unicodedata,collections,gzip
from correct import key,lev,load,APO,toks,T0
from identify import fold
from correct import ENC
N=lambda s:unicodedata.normalize('NFC',s)
D=lambda s:unicodedata.normalize('NFD',s)
VOWEL='αεηιουωΑΕΗΙΟΥΩ'
def graves(w):
    """a grave stands on the last syllable alone"""
    d=D(w); i=d.rfind('\u0300')
    if i>=0 and re.search(f'[{VOWEL}]',re.sub(r'^[ιυ](?=[\u0300-\u036f]*)','',d[i+1:]) if d[i+1:i+2] in 'ιυ' else d[i+1:]): d=d.replace('\u0300','\u0301')
    return N(d)
bare=lambda w:re.sub('[\u0300\u0301\u0342]','',D(w.lower()))
def valid(w):
    """a word that begins with a vowel has a breathing, one that begins with a consonant has none (but for crasis)"""
    d=D(w)
    if not d: return False
    m=re.match(f'([{VOWEL}]+)([\u0300-\u036f]*)',d)
    if m: return '\u0313' in m[2] or '\u0314' in m[2] or bool(re.match(f'[{VOWEL}][\u0300-\u036f]*[ιυ][\u0300-\u036f]*[\u0313\u0314]',d))
    return d[0] in 'ρῥκτχθπμ' or not re.search('[\u0313\u0314]',d)
NUCLEUS=re.compile('(?:αι|ει|οι|υι|αυ|ευ|ου|ηυ|[αεηιουω])')
def leaning(w):
    """the accent a word gets on its last syllable before an enclitic"""
    d=D(w); last=[i for i,c in enumerate(d) if c in VOWEL]
    if not last: return w
    m=re.search('[\u0301\u0342]',d)
    if not m or '\u0300' in d: return w
    after=len(NUCLEUS.findall(re.sub('[\u0300-\u0307\u0309-\u036f]','',d[m.end():]).lower()))
    if '\u0308' in d or d[m.end():].count('\u0301') or after!=(2 if m[0]=='\u0301' else 1): return w
    j=last[-1]+1
    while j<len(d) and d[j] in '\u0313\u0314': j+=1
    return N(d[:j]+'\u0301'+d[j:])
def grave_end(w):
    """an acute on the last syllable is a grave within a sentence"""
    d=D(w); i=d.rfind('\u0301')
    if i>=0 and d.count('\u0301')==1 and '\u0342' not in d and not re.search(f'[{VOWEL}]',d[i+1:]): d=d[:i]+'\u0300'+d[i+1:]
    return N(d)
def main():
    K=load(); K={w:c for w,c in K.items() if valid(w)}; B=collections.defaultdict(list)
    CONF=json.load(open('conf.json'))
    for w,c in K.items(): B[fold(w)].append((c,w))
    for b in B.values(): b.sort(reverse=True)
    def accents(o):
        """the word o is but for its accents, if that is plain"""
        b=B.get(fold(o))
        if not b: return None
        if len(b)==1 or b[0][0]>=20*b[1][0]: return b[0][1]
        same=[(c,w) for c,w in b if bare(w)==bare(o)]
        if same and (len(same)==1 or same[0][0]>=20*same[1][0]): return same[0][1]
    memo={}
    def alone(o):
        """(new, kind) for a word no other reading helps with"""
        if o in memo: return memo[o]
        memo[o]=None; a=fold(o)
        if len(a)<3 or key(o) in K or o.isupper(): return None
        p=accents(o)
        if p and K[p]>=(500 if len(a)<=3 else 5): memo[o]=(p,'A')
        elif a not in B and len(a)>=4:
            c=collections.Counter()
            for i in range(len(a)):
                for y in CONF.get(a[i],()):
                    for n,x in B.get(a[:i]+y+a[i+1:],()): c[x]+=n
            c=c.most_common(2)
            if c and c[0][1]>=60 and (len(c)==1 or c[0][1]>=30*c[1][1]): memo[o]=(c[0][0],'C')
        return memo[o]
    out=[]; st=collections.Counter(); done={}
    for f,i,o,n,w in pickle.load(open('fixes.pkl','rb')):
        a=fold(o); kind=w[0]; votes=int(w[1:] or 0)
        if ' ' in n:
            j=fold(n.replace(' ',''))
            if a in B or (j in B and B[j][0][0]>=5) or (j!=a and votes<2):
                p=accents(o)
                if not p: st['split dropped']+=1; continue
                n=p; kind='A'
        elif kind in 'WFC':
            b=fold(n)
            if a in B and a!=b and (kind=='C' or votes<2):
                p=accents(o)
                if not p: st['kept old']+=1; continue
                n=p; kind='A'
            elif len(b)<=len(a)-2 and (a.endswith(b) or a.startswith(b) or votes<2): st['short dropped']+=1; continue
            elif len(b)<len(a) and K.get(key(n),0)<20: st['short dropped']+=1; continue
        if kind=='A' and len(a)<=3 and K.get(key(n),0)<500: st['A short']+=1; continue
        if not all(valid(x) for x in n.lower().split()):
            p=alone(o)
            if not p: st['not a word']+=1; continue
            n,kind=p
        n=dress(n,o); done[f,i]=(n,kind)
        if n==o: continue
        st[kind]+=1
    for v in sorted(T0.iterdir()):
        for p in sorted((v/'works').glob('*.md')) if v.is_dir() else ():
            f=f'{v.name}/{p.stem}'
            text=p.read_text(encoding='utf-8'); t=toks(text)
            for i,(_,end,o) in enumerate(t):
                r=done.get((f,i))
                if not r:
                    r=alone(o)
                    if not r: continue
                    st['late '+r[1]]+=1; r=(dress(r[0],o),r[1])
                n=r[0]
                if ' ' not in n:
                    if 'ῤῥ' in o: n=n.replace('ρρ','ῤῥ')
                    if i+1<len(t) and fold(t[i+1][2]) in ENC: n=leaning(n)
                    if i+1<len(t) and t[i+1][0]==end+1 and text[end]==' ' and fold(t[i+1][2]) not in ENC and fold(o) not in ('τισ','τι'): n=grave_end(n)
                if n!=o: out.append((f,i,o,n,r[1]))
    print(st,len(out)); pickle.dump(out,open('final.pkl','wb'))
def dress(n,o):
        if ' ' not in n:
            n=n[0]+n[1:].lower() if len(D(n[0]))>=1 and not n.isupper() else n
            if o[0].isupper() and not n[0].isupper(): n=N(n[0].upper())+n[1:]
        n=graves(n) if ' ' not in n else n
        if o[-1] in APO and n[-1] not in APO: n+=o[-1]
        return n
if __name__=='__main__': main()
