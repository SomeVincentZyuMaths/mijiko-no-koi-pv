"""A measured, unblurred title/lyric layer. Japanese/Chinese glyphs never use OS fallback."""
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path
import hashlib,json,os
from PIL import Image,ImageDraw,ImageFont
from direction import CARDS,EN
from fonts import FONTS,ROOT,TITLE,ROM_PUNCT

SIZE=(1920,1080); WINDOWS=Path(os.getenv('WINDIR','C:/Windows'))/'Fonts'
def read_json(p):return json.loads(p.read_text('utf8'))
def font_file(k):
    if k in ('pal','geoi','geo'):return WINDOWS/{'pal':'pala.ttf','geoi':'georgiai.ttf','geo':'georgia.ttf'}[k]
    return FONTS/(k+'.ttf')
@lru_cache(144)
def font(k,size):return ImageFont.truetype(str(font_file(k)),size)

class Type:
    def __init__(self,v):
        self.v=v;self.j='JP'+str(v);self.c='SC'+str(v);self.title='Title'+str(v);self.rom='pal' if v==4 else 'geoi'
        self.rows=read_json(ROOT/'data/v3-timing.json')['lines'];self.starts=[a['start'] for a in self.rows];self.data=read_json(ROOT/'data/film.json')
        for a in read_json(FONTS/'manifest.json'):
            if hashlib.sha256((FONTS/a['file']).read_bytes()).hexdigest()!=a['sha256']:raise ValueError('Font changed: '+a['file'])
        self.pix=None;self.last=None;self.traces=[]
    def state(self,t,s):
        i=bisect_right(self.starts,t)-1
        if i>=0 and t<self.rows[i]['off']:
            r=self.rows[i];k=bisect_right(r['on'],t)-1 if t<r['release'] else -1
            return ('line',i,k,s.side,s.palette)
        for a,b,*what in CARDS[self.v]:
            if a<=t<b:return ('card',tuple(what),s.side,s.palette)
        return ('blank',)
    def runs(self,txt,face):
        if face!=self.rom:return [(txt,face)]
        out=[]
        for ch in txt:
            key=self.j if ch in ROM_PUNCT else face
            if out and out[-1][1]==key:out[-1]=(out[-1][0]+ch,key)
            else:out.append((ch,key))
        return out
    def width(self,txt,face,size):return sum(font(k,size).getlength(s) for s,k in self.runs(txt,face))
    def txt(self,xy,txt,face,size,color,tag=None):
        x,y=xy;boxes=[]
        for text,ft in self.runs(txt,face):
            f=font(ft,size);self.d.text((x,y),text,font=f,fill=color,anchor='ls')
            if text.strip():boxes.append(self.d.textbbox((x,y),text,font=f,anchor='ls'))
            x+=f.getlength(text)
        if tag is not None and txt.strip():self.traces.append((tag,txt,boxes,color))
        return x
    def tracked(self,x,y,text,size,color,tracking=3):
        for ch in text:x=self.txt((x,y),ch,'pal',size,color)+tracking
    def style(self,p):
        if self.v==4:return '#292a2e','#4e4841','#962f28','#a27842'
        if p==3:return '#2b3538','#3d4541','#993d36','#9b7958'
        return '#f1ead7','#e0ddca','#ffa99a','#bd947c'
    def wrap(self,parts,face,size,width):
        """Break at a semantic boundary; a single long phrase can wrap without losing its index."""
        spans=[]
        for i,q in enumerate(parts):
            segs=[q]
            if self.width(q,face,size)>width:
                segs=[];buf=''
                units=q.split(' ') if face==self.rom else list(q)
                if face==self.rom:units=[s+(' ' if j<len(units)-1 else '') for j,s in enumerate(units)]
                for ch in units:
                    if buf and self.width(buf+ch,face,size)>width:segs.append(buf);buf=''
                    buf+=ch
                if buf:segs.append(buf)
            spans.extend((i,s,self.width(s,face,size)) for s in segs)
        if sum(e[2] for e in spans)<=width:return [spans]
        # Prefer two balanced lines over a tiny orphan on a second line.
        options=[(abs(sum(v[2] for v in spans[:j])-sum(v[2] for v in spans[j:])),j) for j in range(1,len(spans)) if max(sum(v[2] for v in spans[:j]),sum(v[2] for v in spans[j:]))<=width]
        if options:
            j=min(options)[1];return [spans[:j],spans[j:]]
        ls=[[]];n=0
        for e in spans:
            if ls[-1] and n+e[2]>width:ls.append([]);n=0
            ls[-1].append(e);n+=e[2]
        return ls
    def paint_lines(self,rows,face,size,x,y,leading,lane,ids,fg,hot):
        for j,spans in enumerate(rows):
            xx=x
            for idx,txt,w in spans:xx=self.txt((xx,y+j*leading),txt,face,size,hot if idx in ids else fg,(lane,idx,idx in ids))
        return y+leading*(len(rows)-1)
    def make(self,key):
        if self.last==key:return False
        self.last=key;self.traces=[];self.im=None;self.d=None
        if key[0]=='blank':return True
        self.im=Image.new('RGBA',SIZE,(0,0,0,0));self.d=ImageDraw.Draw(self.im)
        side,pal=key[-2:];x=103 if side=='L' else 1028; width=810 if side=='R' else 841
        fg,sub,hot,rule=self.style(pal);self.hot=hot
        if key[0]=='card':
            what=key[1];main=what[0]
            if main in ('title','credits'):
                self.tracked(x+3,372,EN[self.v],23,sub,3.2);self.txt((x,535),TITLE,self.title,143,fg)
                self.d.line((x+4,581,x+(114 if self.v==4 else 82),581),fill=hot,width=3)
                self.txt((x+3,646),'いよわ',self.j,47,fg);self.txt((x+177,644),'×','geo',37,rule);self.txt((x+231,646),'役ついな',self.j,44,fg)
                if main=='credits':
                    self.txt((x+3,711),'作詞・作曲・編曲　いよわ　　歌唱　役ついな',self.j,26,sub)
                    en=self.txt((x+3,758),'中文翻译　',self.c,27,sub);self.txt((en,758),'gurantouw','pal',29,sub)
                    self.tracked(x+3,811,'UNOFFICIAL  /  NONCOMMERCIAL FAN FILM',16,sub,1.7)
            else:
                self.tracked(x+3,435,what[1],21,sub,3.4);self.txt((x,565),main,self.j,111,fg);self.d.line((x+5,606,x+91,606),fill=hot,width=3)
            return True
        i,k=key[1:3];r=self.rows[i];ids=[k] if k>=0 else [];cids=r['map'][k] if k>=0 else [];ja=''.join(r['j'])
        vertical=self.v==4 and ja in ('こっちみて','君に会いたい','聞いて','おっこちて')
        jp=113 if len(ja)<6 else 92 if len(ja)<11 else 79; jp-=3 if self.v==5 and len(ja)>8 else 0
        jrows=self.wrap(r['j'],self.j,jp,width);rs=31 if self.v==4 else 32;cs=36 if self.v==4 else 37
        rr=self.wrap(r['r'],self.rom,rs,width-5);cr=self.wrap(r['c'],self.c,cs,width-9)
        if vertical:
            jp=85;total=len(ja)*85+130;y=(1080-total)*.43+70;xx=x+22
            for a,part in enumerate(r['j']):
                for ch in part:
                    self.txt((xx,y),ch,self.j,jp,hot if a in ids else fg,('j',a,a in ids));y+=85
            jb=y-85
        else:
            jl=round(jp*1.32);height=jp+(len(jrows)-1)*jl+55+38*(len(rr)-1)+86+50*(len(cr)-1)
            top=(1080-height)*.47;jy=top+jp*.86
            jb=self.paint_lines(jrows,self.j,jp,x,jy,jl,'j',ids,fg,hot)
        rb=self.paint_lines(rr,self.rom,rs,x+4,jb+60,42,'r',ids,sub,hot)
        self.d.line((x+5,rb+35,x+55,rb+35),fill=rule,width=2)
        self.paint_lines(cr,self.c,cs,x+3,rb+93,51,'c',cids,fg,hot)
        return True
