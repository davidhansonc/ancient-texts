import scan,sys,re,json
from pathlib import Path
R = Path('/home/user/rr')     # where the readings of pipeline/scans lie
NOTE=re.compile(r"\W{0,3}(?:\d{1,4}|\w?[1Il/i(!]\w?\s?[.,]|[2-9][.,]|(?:C[fF]|G[EeFf£])\b).{0,3}(?:$|\s)")
def main_lines(p,cut):
    L=p.lines; d=[len(x.text)/((x.right-x.left)/p.width+.001) if len(x.text)>25 else None for x in L]
    best=None;n=len(L)
    costs=[sum(1 for v in d[:k] if v and v>cut)+sum(1 for v in d[k:] if v and v<=cut) for k in range(n+1)]
    m=min(costs); ks=[k for k in range(n+1) if costs[k]==m]
    ok=[k for k in ks if k<n and (NOTE.match(L[k].text))]
    k=ok[0] if ok else ks[0] if ks[0]==0 and n and d[0] and d[0]>cut else ks[-1]
    return L[:k],L[k:],bool(ok) or k in(0,n),m
V1='pensesnouvdc01pasc'
HAND={(V1,333):["SECTION I"," Différence entre l'esprit de géométrie et l'esprit de","finesse. — En l’un, les principes sont palpables,","mais éloignés de l'usage commun ; de sorte qu'on a","peine à tourner la tête de ce côté-là, manque d’ha-","bitude ; mais pour peu qu'on l'y tourne, on voit les","principes à plein ; et il faudrait avoir tout à fait l’es-","prit faux pour mal raisonner sur des principes si","gros qu'il est presque impossible qu’ils échappent."],
(V1,339):["213] 2"," Diverses sortes de sens droit ; les uns dans un","certain ordre de choses, et non dans les autres","ordres, où ils extravaguent."," Les uns tirent bien les conséquences de peu de","principes, et c'est une droiture de sens."," Les autres tirent bien les conséquences des choses","où il y a beaucoup de principes."," Par exemple, les uns comprennent bien les effets de","l'eau, en quoi il y a peu de principes ; mais les con-","séquences en sont si fines qu'il n'y a qu’une extrême","droiture d'esprit qui y puisse aller."," Et ceux-là ne seraient peut-être pas pour cela"],
(V1,341):["213] 3"," Ceux qui sont accoutumés à juger par le senti-","ment ne comprennent rien aux choses de raisonne-","ment, car ils veulent d'abord pénétrer d'une vue et","ne sont point accoutumés à chercher les principes.","Et les autres, au contraire, qui sont accoutumés à","raisonner par principes, ne comprennent rien aux","choses de sentiment, y cherchant des principes et ne","pouvant voir d’une vue.","213] 4"," Géométrie, finesse. — La vraie éloquence se"],
(V1,343):["213] 5"," Ceux qui jugent d’un ouvrage sans règle sont,","à l'égard des autres, comme ceux qui n’ont pas de","montre à l'égard des autres. L'un dit : Il y a deux"]}
def vol(item,lo,hi,cut):
    S=scan.reread(R/f'{item}.tsv.xz'); out=[];bad=[]
    for p in S[lo-1:hi]:
        a,b,ok,m=main_lines(p,cut)
        while a and re.match(r"\W?\w{1,2}\W{1,2} ?\[|\W?\w{0,2}\W? ?(Cf|CF|GF|C[EÊ])[.,] ",a[-1].text): b=[a.pop()]+b
        for i,x in enumerate(a):
            if re.search(r"\b(F[ao][vuw][eacou]?|Hav|M[oc]c|M[ir][ucr][uhnzx]s?|Bos|P\. ?R)[.,]+ .*\d|^\W*G?[CG][FfEe£][.,]? [BCG]\W|APPENDICE POUR",x.text):
                while i and (re.fullmatch(r"\W*\w{1,3}\W*",a[i-1].text)): i-=1
                b=a[i:]+b; a=a[:i]; break
        h=HAND.get((item,p.leaf))
        if h:
            x0=a[0]; pit=int(.0208*p.height); a=[]
            for j,t in enumerate(h): a.append(scan.Line(t.strip(),x0.left+(int(.04*p.width) if t[0]==' ' else 0),x0.top+j*pit,x0.left+int(.6*p.width),x0.top+j*pit+pit//2,False)); b=[]
        if not ok or m>2: bad.append((p.leaf,m,len(a),b[0].text[:50] if b else ''))
        out.append((p,a))
    return out,bad
if __name__=='__main__':
    tot=0;last=0;miss=[]
    for item,lo,hi in (('pensesnouvdc01pasc',333,431),('pensesnouvdc02pasc',13,464),('pensesdeblaisep01pascgoog',18,451)):
        out,bad=vol(item,lo,hi,87); print(item,len(out),'bad',len(bad),bad[:25])
        for p,a in out:
            for x in a:
                m=re.search(r"[\])}|J]\s*[*‘'\"]?(\d{1,3})\W*$",x.text)
                if m and x.right-x.left<.75*p.width:
                    n=int(m[1])
                    if n!=last+1: miss.append((item[6:9],p.leaf,last,n,x.text))
                    last=n
    print(len(miss)); print(*miss[:70],sep='\n')
