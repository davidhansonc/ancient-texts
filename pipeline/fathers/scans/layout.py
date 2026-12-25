"""Pages of an archive.org djvu.xml as columns of lines."""
import re,html,statistics,pickle,sys
from pathlib import Path
W=re.compile(r'<WORD coords="(\d+),(\d+),(\d+),(\d+)[^"]*"[^>]*>([^<]*)</WORD>')
def pages(path):
    """[(width, height, [(x0, y0, x1, y1, word)])]; y grows downwards"""
    buf=[]; size=None; out=[]
    for l in open(path,encoding='utf-8',errors='replace'):
        if '<OBJECT' in l:
            m=re.search(r'height="(\d+)"',l); n=re.search(r'width="(\d+)"',l); size=(int(n[1]),int(m[1])); buf=[]
        elif '</OBJECT' in l: out.append((*size,buf))
        elif '<LINE' in l: cur=[]
        for m in W.finditer(l):
            x0,y1,x1,y0=map(int,m.groups()[:4]); cur.append((x0,min(y0,y1),x1,max(y0,y1),html.unescape(m[5])))
        if '</LINE' in l and cur: buf.append(cur)
    return out
def columns(page):
    """(head lines, left column, right column), each line (y, x0, x1, height, text), from top to bottom"""
    w,h,lines=page
    ws=[x for l in lines for x in l]
    if len(ws)<60: return [],[],[]
    lo=min(x[0] for x in ws); hi=max(x[2] for x in ws)
    # gutter: the x near the middle that fewest words cross
    best=None
    x0=sorted(x[0] for x in ws)[len(ws)//50]; x1=sorted(x[2] for x in ws)[-len(ws)//50]
    mid=(x0+x1)//2; span=(x1-x0)//10
    for x in range(mid-span,mid+span,max(1,w//400)):
        c=sum(1 for a in ws if a[0]<x<a[2]); k=(c,abs(x-mid))
        if best is None or k<best[0]: best=(k,x)
    g=best[1]; L=[];R=[]
    for l in lines:
        for side,part in ((L,[x for x in l if (x[0]+x[2])/2<g]),(R,[x for x in l if (x[0]+x[2])/2>=g])):
            if part: side.append((statistics.median((x[1]+x[3])/2 for x in part),part[0][0],part[-1][2],statistics.median(x[3]-x[1] for x in part),' '.join(x[4] for x in part)))
    return [],join(L),join(R)
def join(S):
    """pieces of one printed line, which the machine put in several lines, joined again"""
    S.sort(); out=[]
    for s in S:
        if out and abs(s[0]-out[-1][-1][0])<.45*max(12,min(s[3],out[-1][-1][3])) and all(s[1]>=o[2]-10 or s[2]<=o[1]+10 for o in out[-1]): out[-1].append(s)
        else: out.append([s])
    return [(o[0][0],min(x[1] for x in o),max(x[2] for x in o),max(x[3] for x in o),' '.join(x[4] for x in sorted(o,key=lambda x:x[1]))) for o in out]
if __name__=='__main__':
    P=[columns(p)[1:] for p in pages(sys.argv[1])]; pickle.dump(P,open(sys.argv[2],'wb')); print(len(P))
