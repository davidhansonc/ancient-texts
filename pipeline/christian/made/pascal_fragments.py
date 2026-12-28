import sys,re; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import scan, pascal_pages as pasc
VOL=(('pensesnouvdc01pasc',333,431,83),('pensesnouvdc02pasc',13,464,87),('pensesdeblaisep01pascgoog',18,451,87))
SEC=re.compile(r"SECTION\s|^\W*(PENS[ÉE]ES|APPENDICE)\W*$")
T=str.maketrans("IlOoi:ÿ!|t","1100111111")
def num(s):
    s=s.strip(" .'‘’*\"”“").translate(T); return int(s) if re.fullmatch(r"\d{1,3}",s) else None
def items():
    """(kind, number read, bracketed?, foot numbers, line)"""
    out=[]; page=0
    for item,lo,hi,cut in VOL:
        got,_=pasc.vol(item,lo,hi,cut)
        tops=sorted(a[0].top/p.height for p,a in got if a); tm=tops[len(tops)//2]
        pit=sorted((y.top-x.top)/p.height for p,a in got for x,y in zip(a,a[1:])); pit=pit[len(pit)//2]
        for p,a in got:
            page+=1
            foot=[n for x in p.lines[len(a):] if len(x.text)<9 and .3<(x.left+x.right)/2/p.width<.75 and (n:=num(x.text))]
            long=[x for x in a if len(x.text)>30]
            left=sorted(x.left for x in long)[len(long)//4] if long else 0
            prev=None
            for x in a:
                g=(x.top-prev.top)/p.height/pit if prev else 1+(x.top/p.height-tm)/pit; prev=x
                if g>1.45 and (item,p.leaf)!=("pensesnouvdc01pasc",333): out.append(['G',None,0,foot,'',(item[6:9],p.leaf),0,0,g])
                s=x.text.strip(); w=(x.right-x.left)/p.width
                m=re.match(r"^(.{0,34}?)\s?[\])}|J\[]\s*(\S{1,4})\W{0,2}$",s)
                if m and w<.85 and not re.search(r"[a-z]{4}\W*$",s): out.append(['H',num(m[2]),1,foot,s,(item[6:9],p.leaf),0,0])
                elif (m:=re.fullmatch(r"\W*(?:\d{0,3}\W{1,3})?(\d{1,3})\W*",s)): out.append(['H',num(m[1]),0,foot,s,(item[6:9],p.leaf),0,0])
                elif SEC.search(s): out.append(['S',None,0,foot,s,(item[6:9],p.leaf),0,0])
                else: out.append(['T',None,0,foot,x.text,(item[6:9],p.leaf),bool(left and x.left-left>.018*p.width),0])
    return out
def chain(I):
    H=[i for i,x in enumerate(I) if x[0]=='H']
    best=[];
    for a,i in enumerate(H):
        n=I[i][1]
        if not n: best.append((-9,None)); continue
        w=1+I[i][2]+(n in I[i][3])
        b=(w if n<15 else -99,None)
        for c in range(max(0,a-60),a):
            m=I[H[c]][1]
            if m and m<n<=m+(a-c)*2+4 and best[c][0]>-50:
                # skipping costs a little; gaps not backed by unread heads cost
                gap=n-m-1; have=sum(I[H[d]][2] for d in range(c+1,a))
                s=best[c][0]+w-.8*max(0,gap-have)-.4*max(0,have-gap)
                if s>b[0]: b=(s,c)
        best.append(b)
    a=max(range(len(H)),key=lambda k:best[k][0]); keep=[]
    while a is not None: keep.append(a); a=best[a][1]
    keep=keep[::-1]
    for k in keep: I[H[k]][7]=I[H[k]][1]
    for u,v in zip(keep,keep[1:]):
        m,n=I[H[u]][7],I[H[v]][7]; mid=[H[d] for d in range(u+1,v) if I[H[d]][2]]
        need=n-m-1-len(mid)
        if need>0:
            G=[i for i in range(H[u]+1,H[v]) if I[i][0]=='G' and not (i+1<len(I) and I[i+1][0]=='H' and (I[i+1][7] or I[i+1][2])) and not (I[i-1][0] in 'HS' and I[i-1][5]==I[i][5])]
            G=sorted(sorted(G,key=lambda i:-I[i][8]-(1 if any(m<f<n for f in I[i][3]) else 0))[:need])
            for i in G: I[i][0]='H'; I[i][4]='gap'
            mid=sorted(mid+G)
        if len(mid)==n-m-1:
            for j,i in enumerate(mid,1): I[i][7]=m+j
        elif mid:
            t=m
            for i in mid:
                c=[f for f in I[i][3] if t<f<n]
                if c or t+1<n: t=c[0] if c else t+1; I[i][7]=t
    return I
def build():
    I=items(); i=next(i for i,x in enumerate(I) if x[0]=='S'); I.insert(i+1,['H',1,1,[1],'',I[i][5],0,0]); I=chain(I); F=[]
    for k,n,b,foot,s,leaf,ind,num_,*_ in I:
        if k=='G': continue
        if k=='H' and num_: F.append([num_,leaf,[]])
        elif k=='S': F.append([-1,leaf,[],s])
        elif k=='H': F and F[-1][2].append((s,'drop?'))
        elif F: F[-1][2].append((s,ind))
    return F
if __name__=='__main__':
    F=build(); N=[f[0] for f in F if f[0]>0]
    print(len(N),N[-1],'missing',[k for k in range(1,960) if k not in N]); print([ (f[1],t) for f in F for t,i in f[2] if i=='drop?'][:60]); print([(f[1],f[3]) for f in F if f[0]<0])
