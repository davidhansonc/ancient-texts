import sys,re,lzma; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import pascal_fragments as pasc2, scan
from repair import Mender
F=pasc2.build()
F=[f for f in F if not (f[1][0]=='deb' and (310<=f[1][1]<=317 or f[1][1]>413))]
START=[1,60,184,242,291,339,425,556,589,642,693,737,803,857]
NAME="Pensées sur l’esprit et sur le style|Misère de l’homme sans Dieu|De la nécessité du pari|Des moyens de croire|La justice et la raison des effets|Les philosophes|La morale et la doctrine|Les fondements de la religion chrétienne|La perpétuité|Les figuratifs|Les prophéties|Preuves de Jésus-Christ|Les miracles|Appendice : fragments polémiques".split('|')
JUNK={'nerfs?','ri » rs','ee ———————','roI','— Ft sur','ANNINNAN','t sui?','goo','mures SERR','ea:','vraies.— et we A','éd)','glise.'}
ROM="I II III IV V VI VII VIII IX X XI XII XIII XIV".split()
def clean(t):
    t=re.sub(r"\s+"," ",t).strip()
    t=re.sub(r"(?<=[a-zà-ÿ])[?’'‘\"”“](?=[a-zà-ÿ])","’",t)
    t=t.replace("…","...")
    t=re.sub(r"(?<![a-zà-ÿA-ZÀ-Þ])[‘’'\"”“*°®^`+|]+",'',t); t=re.sub(r"[‘’'\"”“*°®^`+|]+(?![a-zà-ÿA-ZÀ-Þœ])",'',t)
    t=re.sub(r"(?<=[a-zà-ÿ])(?<!\bn)(?<!\bM)[¹²³0-9](?=[\s.,;:?!)]|$)",'',t)
    t=re.sub(r"[*\[\]\\{}#$@%€<>©=_~|]|(?<=\s)[-/](?=\s)|&#41;",'',t); t=re.sub(r"\(Voyez[^)]*\)",lambda m:m[0],t)
    t=re.sub(r"\bétre\b","être",t); t=re.sub(r"\bdone\b","donc",t); t=re.sub(r"\bete\b","etc",t); t=re.sub(r"\bmème","même",t)
    t=re.sub(r"\b1l(s?)\b",r"il\1",t); t=re.sub(r"\bIl(s?)\b",r"Il\1",t); t=re.sub(r"(?<=[a-z’ ])1(?=[a-zà-ÿ]{2})","i",t)
    t=re.sub(r" ([.,])",r"\1",t); t=re.sub(r"\s+"," ",t)
    t=re.sub(r"\.\.\.+","…",t)
    return t.strip(' _~')
secs=[[] for _ in START]; joined=[]
for f in F:
    if f[0]<0: 
        if joined and f[1][1] not in(13,): pass
        joined.append([None,f[2]]); continue
    joined.append([f[0],f[2]])
last=None; frag=[]
for n,L in joined:
    if n is None:
        if frag: frag[-1][1].extend(L if L and len(L)>0 and not any(len(t)<1 for t,_ in L) else [])
        continue
    frag.append([n,list(L)])
for n,L in frag:
    ps=[]; 
    for t,i in L:
        if i=='drop?' or not re.search(r"[a-zà-ÿA-Z]{2}",t): continue
        if re.search(r"PENS[ÉE]ES|SECTION",t): continue
        if i or not ps: ps.append([t])
        else: ps[-1].append(t)
    k=max(i for i,s in enumerate(START) if s<=n)
    secs[k].append((n,ps))
allw=' '.join(t for s in secs for _,ps in s for p in ps for t in p)
from repair import Mender
known=set(re.findall(r"[^\W\d_]+-[^\W\d_]+",allw.lower()))|set(re.findall(r"[^\W\d_]+",allw.lower()))
out=[]; seen={}
for k,s in enumerate(secs):
    out.append(f"# Section {ROM[k]} · {NAME[k]}")
    for n,ps in s:
        qs=[clean(scan.join(p,known)) for p in ps]; qs=[q for q in qs if len(q)>2 and q not in JUNK and not re.search(r'PENS[ÉE]ES',q[:14])]
        if qs: qs[0]=f"{n}. {qs[0]}" if seen.get('n')!=n else qs[0]; seen['n']=n
        out+=qs
mend=Mender('fr',' '.join(out)); out=[x if x[0]=='#' else mend.text(x) for x in out]
if __name__=='__main__':
    txt="## pascal.pensees\tBrunschvicg 1904\n"+'\n'.join(out)+'\n'
    lzma.open(''+__file__.rsplit('/', 2)[0]+'/data/pascal-french.txt.xz','wt',encoding='utf-8').write(txt)
print(len(txt),len(out))
