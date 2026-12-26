"""The works without chapters of their own: divided by Migne's columns. usage: cont.py -> new/<volume>/works/<slug>.md"""
import pickle,re,bisect,sys
import read_scan as scans
from pathlib import Path
from chapters import tidy,pl,write
from read_scan import stream,pitch
def T(s): return [tuple(x.split('|')) for x in s.strip().split('\n')]
GR_=lambda n:''.join({1:'α',2:'β',3:'γ',4:'δ',5:'ε',6:'ϛ',7:'ζ',8:'η',9:'θ'}.get(d,'') if u==0 else {1:'ι',2:'κ',3:'λ',4:'μ'}[d] for u,d in ((1,n//10),(0,n%10)) if d)+'ʹ'
MARC=T('''456.0.2|Περὶ νόμου πνευματικοῦ
468.0.26|Περὶ τῶν οἰομένων ἐξ ἔργων δικαιοῦσθαι
486.0.5|Περὶ μετανοίας
496.0.1|Περὶ τοῦ ἁγίου βαπτίσματος
517.1.45|Πρὸς Νικόλαον νουθεσίαι ψυχωφελεῖς
530.0.31|Κεφάλαια νηπτικά
539.1.1|Ἀντιβολὴ πρὸς σχολαστικόν
555.1.1|Συμβουλία νοὸς πρὸς τὴν ἑαυτοῦ ψυχήν
558.0.30|Περὶ νηστείας
562.0.3|Εἰς τὸν Μελχισεδέκ''')
PROC=T('''343.1.28|Ἐγκώμιον εἰς τὴν παναγίαν Θεοτόκον Μαρίαν
349.1.21|Εἰς τὴν ἐνανθρώπησιν τοῦ Κυρίου
355.1.39|Εἰς τὴν ἐνανθρώπησιν τοῦ Κυρίου
357.1.37|Εἰς τὸ γενέθλιον τοῦ Κυρίου
361.1.9|Ἐγκώμιον εἰς τὴν ἁγίαν Παρθένον καὶ Θεοτόκον
364.0.23|Ἐγκώμιον εἰς τὴν Θεοτόκον Μαρίαν
382.0.25|Εἰς τὰ ἅγια Θεοφάνεια
385.1.15|Εἰς τὴν μεταμόρφωσιν τοῦ Κυρίου
389.1.22|Εἰς τὰ βαΐα
392.0.6|Εἰς τὴν ἁγίαν Πέμπτην
394.0.45|Εἰς τὸ πάθος τοῦ Κυρίου
397.1.8|Εἰς τὴν ἀνάστασιν τοῦ Κυρίου
398.0.34|Εἰς τὸ ἅγιον Πάσχα
401.1.13|Εἰς τὸ ἅγιον Πάσχα
403.1.15|Εἰς τὸ ἅγιον Πάσχα, καὶ εἰς τό, Ἐν ἀρχῇ ἦν ὁ Λόγος
406.0.19|Εἰς τὴν ἁγίαν Πεντηκοστήν
408.0.1|Ἐγκώμιον εἰς τὸν ἅγιον πρωτομάρτυρα Στέφανον
412.0.36|Ἐγκώμιον εἰς τὸν ἅγιον Παῦλον τὸν ἀπόστολον
414.0.50|Ἐγκώμιον εἰς τὸν ἅγιον Ἀνδρέαν τὸν ἀπόστολον
417.1.45|Ἐγκώμιον εἰς τὸν ἅγιον Ἰωάννην τὸν Χρυσόστομον''')
SYN=T('''531.0.0|Περὶ βασιλείας, εἰς τὸν αὐτοκράτορα Ἀρκάδιον
558.1.99|Δίων, ἢ περὶ τῆς κατ᾽ αὐτὸν διαγωγῆς
588.0.27|Φαλακρίας ἐγκώμιον
609.0.32|Αἰγύπτιοι, ἢ περὶ προνοίας
645.0.12|Περὶ ἐνυπνίων
665.0.19|Ἐπιστολαί
787.0.0|Κατάστασις
793.0.9|Πρὸς Παιόνιον περὶ τοῦ δώρου''')
BK=[('139.0.0','1','Βιβλίον αʹ'),('225.0.28','2','Βιβλίον βʹ'),('389.0.19','3','Βιβλίον γʹ')]
def cont(vol,pkl,slug,heads,end,off,numbered=True):
    a,b=pl(heads[0][0])[0],end[0]; scans.BODY=pitch(pkl,a,b); S=stream(pkl,a,b); pos=[pl(h[0]) for h in heads]; out=[(h[1],h[2],[]) for h in heads]
    cur=None; buf=[]; col=None; prev=''
    def flush():
        nonlocal buf
        if buf and cur is not None:
            t=''
            for l in buf: l=l.strip(); t=t[:-1]+l if re.search(r'\w[-»]$',t) else t+(' ' if t else '')+l
            t=re.sub(r"^\W{0,3}\S{1,5}?\s?['΄’ʹ᾽´]{1,2}\s?[.,:]\s*",'',t); t=tidy(t)
            if len(t)>12: out[cur][2].append((str(col),t))
        buf=[]
    for p,c,l,k,t in S:
        x=(p,c,l)
        if x>=end: break
        i=bisect.bisect_right(pos,x)-1
        if i<0: continue
        if i!=cur: flush(); cur=i; prev=''
        if x<=(pos[i][0],pos[i][1],pos[i][2]+3) and (k=='centre' or len(t)<48) and not re.search(r"^\W?[Α-Ω]{1,2}['΄’ʹ᾽´]",t) and re.search('ΛΟΓ|ΛΌΓ|AOT|AOF|^\\W*(Περ|Εἰς|Ἐγκ|᾿Εγκ|"Ey)|Χρισ|ΒΙΒ',t): continue
        if re.search(r'^\W*(ΚΕΦ|ΕΠΙΣΤΟΛ)',t) and len(t)<30: flush(); prev=''; continue
        n=2*p+c+off
        if k!='text' and (re.search(r'[.;·:!»"]\W*$',prev) or not buf) and re.match(r"^\W{0,2}[Α-ΩἈ-Ὧ]",t) and sum(map(len,buf))>300 or sum(map(len,buf))>1500 and re.search(r'[.;·]\W*$',prev): flush()
        if not buf: col=n
        buf.append(t); prev=t
    flush(); write(vol,slug,[o for o in out if o[2]])
def main():
    n=lambda H,w='': [(p,str(i+1),(w+' '+GR_(i+1)+'. ' if w else '')+t) for i,(p,t) in enumerate(H)]
    cont('PG065','xml/065.pkl','marcus-eremita-opuscula',n(MARC),(573,0,40),-7)
    cont('PG065','xml/065.pkl','diadochus-sermo-de-ascensione',[('574.0.7','','')],(577,1,12),-7)
    cont('PG065','xml/065.pkl','diadochus-contra-arianos',[('578.0.6','','')],(587,0,24),-7)
    cont('PG065','xml/065.pkl','proclus-orationes',n(PROC),(420,0,0),-7)
    cont('PG039','xml/039.pkl','didymus-de-trinitate',BK,(500,1,0),-9)
    cont('PG066','xml/066b.pkl','synesius',n(SYN),(797,0,40),-9)
if __name__=='__main__': main()
