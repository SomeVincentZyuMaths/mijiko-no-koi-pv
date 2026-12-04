"""Stable glyph/phrase atlas per lyric row. Only envelopes and sweep travel per frame."""
from dataclasses import dataclass
from functools import lru_cache
from collections import defaultdict
import math
import numpy as np
from PIL import Image,ImageDraw
from project82 import *
from camera81 import Film81  # establishes the historical stage/font module search path
from ink81 import Ink81,face,TEXT
from letterpress import font
from stage import ease
# The y coordinates in the atlas count from the top of the film, like the font baselines.
AX,AY,AW,AH=80,184,736,690
SLOTS=8; WIDTH=690
@dataclass
class Span:
    lane:int; group:int; x:float; y:int; size:int; runs:list; box:tuple; left:float; right:float; line:int
@dataclass
class Rule:
    lane:int; group:int; line:int; x:float; end:float; y:int; thickness:int; phase0:float=0.; phase1:float=1.
class Letter82(Ink81):
    def layout(self,i):
        r=self.rows[i];n=len(''.join(r['j']));jp=98 if n<6 else 76 if n>14 else 84
        spans=[];rules=[];base=0;counts=[]
        for lane,(name,f,s,leading) in enumerate([('j',self.j,jp,jp+17),('c',self.c,48,61),('r',self.rom,39,54)]):
            lines=self.wrap(r[name],f,s,WIDTH);counts.append(len(lines));assert len(r[name])<=SLOTS
            for line,ls in enumerate(lines):
                x=102 if lane==0 else 104;y=base+line*leading;part=[]
                for idx,text,advance in ls:
                    xx=x;runs=[];boxes=[]
                    for txt,k in self.runs(text,f):
                        ff=font(k,s);ll,t,rr,b=ff.getbbox(txt,anchor='ls');runs.append((xx,k,txt));
                        if txt.strip():boxes.append((xx+ll,y+t,xx+rr,y+b))
                        xx+=ff.getlength(txt)
                    if boxes:
                        box=(min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes));trim=text.lstrip();left=x+self.width(text[:len(text)-len(trim)],f,s);right=x+self.width(text.rstrip(),f,s)
                        q=Span(lane,idx,x,y,s,runs,box,left,right,line);spans.append(q);part.append(q)
                    x+=advance
                if lane!=1 and part:
                    thick=3 if lane==0 else 2; top=math.ceil(max(p.box[3] for p in part))+(5 if lane==0 else 4)
                    rules.extend(Rule(lane,p.group,line,p.left,p.right,top,thick) for p in part if p.right>p.left)
            base+=(len(lines)-1)*leading+(93 if lane==0 else 68)
        lo=min(p.box[1] for p in spans);hi=max([p.box[3] for p in spans]+[q.y+q.thickness for q in rules]);shift=round(526-(lo+hi)/2)
        for p in spans:
            a,b,c,d=p.box;p.box=(a,b+shift,c,d+shift);p.y+=shift
        by=defaultdict(list)
        for q in rules:q.y+=shift;by[(q.lane,q.group)].append(q)
        for same in by.values():
            total=sum(q.end-q.x for q in same);pos=0.
            for q in same:q.phase0=pos/total;pos+=q.end-q.x;q.phase1=pos/total
        return spans,rules,counts
    @lru_cache(maxsize=2)
    def atlas(self,i):
        spans,rules,_=self.layout(i);ink=Image.new('L',(AW,AH));d=ImageDraw.Draw(ink);ids=Image.new('L',ink.size);g=ImageDraw.Draw(ids);track=np.zeros((AH,AW),'u1');alpha=track.copy()
        for p in spans:
            code=1+p.lane*SLOTS+p.group
            for x,k,s in p.runs:
                if s:d.text((x-AX,p.y-AY),s,font=font(k,p.size),fill=255,anchor='ls')
            l,t,r,b=p.box;g.rectangle((math.floor(l)-AX,math.floor(t)-AY,math.ceil(r)-AX-1,math.ceil(b)-AY-1),fill=code)
        for q in rules:
            # Coverage of a real capsule at pixel centres, indexed by distance along the word (not the line).
            l=math.floor(q.x)-1;r=math.ceil(q.end)+1;t=q.y-1;b=q.y+q.thickness+1
            y,x=np.mgrid[t:b,l:r];x=x+.5;y=y+.5;rad=q.thickness*.5;xc=x.clip(q.x+rad,q.end-rad);dist=np.hypot(x-xc,y-(q.y+rad));mask=np.uint8(np.clip(rad+.5-dist,0.,1.)*255+.5);g.rectangle((l-AX,t-AY,r-AX-1,b-AY-1),fill=1+q.lane*SLOTS+q.group)
            region=np.s_[t-AY:b-AY,l-AX:r-AX];alpha[region]=np.maximum(alpha[region],mask);track[region]=np.uint8(255*np.clip(q.phase0+(q.phase1-q.phase0)*(x-q.x)/(q.end-q.x),0,1)+.5)
        return np.dstack((np.asarray(ink),np.asarray(ids),track,alpha)).tobytes()
    def envelopes(self,i,t):
        row=self.rows[i];times=row['on']+[row['release']];phase=[0.]*SLOTS;w=[0.]*SLOTS;cn=[0.]*SLOTS
        for j,(a,b) in enumerate(zip(times,times[1:])):
            duration=b-a;en=min(.10,.30*duration,.30*(a-times[j-1]) if j else .10);ex=min(.10,.30*duration,.30*(times[j+2]-b) if j+2<len(times) else .10)
            if t<a or t>=b+ex:continue
            k=ease((t-a)/en)*(1-ease((t-b)/ex));w[j]=k;phase[j]=min(1.,max(0.,(t-a)/duration))**.81
            # Consecutive mappings of the same Chinese span crossfade to a constant sum=1.
            for z in set(row['map'][j]):cn[z]=min(1.,cn[z]+k)
        return w,cn,phase
    def page(self,key):
        if key[0]!='notice81':return super().page(key)
        if key==self.last:return None
        self.last=key;self.im=Image.new('RGBA',(1920,1080));d=ImageDraw.Draw(self.im)
        for f,s,x,y,txt,ink in TEXT['notice81']:d.text((x,y),txt.replace('V8.1','V8.2'),font=face(f,s),fill=ink,anchor='ls')
        d.line((106,516,159,515),fill='#a7bbb3',width=2);return self.im

