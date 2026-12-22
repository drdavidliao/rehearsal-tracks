"""Fills a new picks folder with a whole arrangement: the tune in Part I; in Part II some bars of the other singing staves and random notes of the held chords. To sing and measure.

    python3 ciab/check_oohs.py TAKE NEW_FOLDER SEED
"""
import sys,json,os,random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pick import *
T,D,seed=sys.argv[1:]; c=json.load(open(T+'/take.json'))['pick']; P=Picks(D,Study(T+'/show.musicxml',c)); S=P.study; R=random.Random(int(seed)); n=0
ix={s['part']:i for i,s in enumerate(S.staves) if not s['to'] and s['part'] not in c['pianos']}
P.change(dict(op='pick',staff=ix[c['tune']],a=0,b=S.end,to=['I']))
for bar in range(2,len(S.bars)+1,3): 
    try: P.change(dict(op='pick',staff=R.choice([i for p, i in ix.items() if p != c['tune']]),a=S.bars[bar-1][1],b=S.bars[bar-1][2],to=['II']))
    except No: pass
ch=sorted(S.changes)+[S.end]
for a,b in zip(ch,ch[1:]):
    if R.random()<.8:
        o=[(i,midi(n)) for q,z,i,e in S.chords if q<=a<z for n in e['n'] if 50<=midi(n)<=65]
        if o:
            i,m=R.choice(o)
            try: P.change(dict(op='ooh',staff=i,a=a,b=b,m=m,to=['II'],word=R.choice(['ooh','aah'])))
            except No: pass
            if R.random()<.2:
                try: P.change(dict(op='fresh',to=['II'],a=a,b=b))
                except No: pass
