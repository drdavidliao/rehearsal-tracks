#!/usr/bin/env python3
"""Places on the scan beside the same places on the engraving, at 300 dpi (scan left, engraving right, one row each).

    python3 engrave/zoom.py engrave.json ly/score.pdf OUT.png "page,x,y,w,h" ...        page from 1, the rest in points"""
import sys,json,os,io,subprocess
from PIL import Image
cfg,pdf,out,*c=sys.argv[1:]; j=json.load(open(cfg)); d=os.path.dirname(os.path.realpath(cfg)); scan=os.path.join(d,j['pdf']); p0=json.load(open(os.path.join(d,'layout.json')))['pages'][0]['page']
rows=[]
for s in c:
    p,x,y,w,h=[float(v) for v in s.split(',')]; r=[]
    for f,n in((scan,int(p)),(pdf,int(p)-p0)):
        q=300/72; o=subprocess.run(['pdftoppm','-r','300','-gray','-cropbox','-f',str(n),'-l',str(n),'-x',str(int(x*q)),'-y',str(int(y*q)),'-W',str(int(w*q)),'-H',str(int(h*q)),f],capture_output=True).stdout; r.append(Image.open(io.BytesIO(o)))
    rows.append(r)
W=Image.new('L',(max(r[0].width for r in rows)*2+10,sum(r[0].height+10 for r in rows)),128); y=0
for r in rows: W.paste(r[0],(0,y)); W.paste(r[1],(r[0].width+10,y)); y+=r[0].height+10
W.save(out); print(W.size)
