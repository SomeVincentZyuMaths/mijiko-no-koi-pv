"""Full-resolution glyph cache stays still; GPU opacity and translation follow recording time."""
from bisect import bisect_right
import copy,hashlib,json
from pathlib import Path
from full_daylight import cn,ROOT,font,Image,ImageDraw,Titles,ramp

HERE=Path(__file__).resolve().parent
CARDS=((9.,24.,'title'),(92.,102.,'author'),(244.,251.3,'translation'),(251.3,258.5,'notice'))
class Press(Titles):
    def __init__(self):
        super().__init__('V4.1A');self.last=None;fix=json.loads((HERE/'reprise.json').read_text('utf8'))
        if hashlib.sha256((ROOT/'data/v3-timing.json').read_bytes()).hexdigest()!=fix['baseline_sha256']:raise ValueError('Timing baseline has changed; review the reprise before rendering')
        original=next(r for r in self.rows if r['start']==fix['source_row_start']);again=copy.deepcopy(original);again.update({k:fix[k] for k in ('start','on','release','off')});self.rows=sorted(self.rows+[again],key=lambda r:r['start']);self.starts=[r['start'] for r in self.rows];self.intervals=[];self.lyric_spans=[]
        for i,r in enumerate(self.rows):
            # Move the handover BEFORE the next sung consonant. No two rows occupy the same ink.
            duration=r['off']-r['start'];enter=5/60 if duration<2.05 else .16;pre=enter*.72;arrive=max(0.,r['start']-pre);self.intervals.append([arrive,r['off'],enter,.12]);
            if self.lyric_spans and arrive-self.lyric_spans[-1][1]<=.33:self.lyric_spans[-1][1]=r['off']
            else:self.lyric_spans.append([arrive,r['off']])
        for i in range(len(self.rows)-1):
            cur=self.intervals[i];nxt=self.intervals[i+1];cur[1]=min(cur[1],nxt[0]);cur[3]=min(cur[3],5/60) if self.rows[i]['off']>=nxt[0] else cur[3]
        self.left=[v[0] for v in self.intervals];self.traces=[]
    def state43(self,t):
        i=bisect_right(self.left,t)-1;wash=max([ramp(t,a-.13,a+.06)*(1-ramp(t,b-.04,b+.17)) for a,b in self.lyric_spans]+[0.]);extra=(1.,1.,1.)
        if i>=0:
            a,b,en,ex=self.intervals[i]
            if a<=t<b:
                r=self.rows[i];k=bisect_right(r['on'],t)-1 if t<r['release'] else -1;f=ramp(t,a,a+en);return ('lyric',i,k),f*(1-ramp(t,b-ex,b)),-10.*(1-f),wash,0,extra
        for a,b,k in CARDS:
            if a<=t<b:
                f=ramp(t,a,a+.48);op=f*(1.-ramp(t,b-.58,b));idx=1 if k=='title' else 2 if k=='author' else 0
                if idx==1:extra=(ramp(t,a+3.,a+3.60),1.,1.)
                if idx==2:extra=tuple(ramp(t,a+delay,a+delay+.48) for delay in (0.,.45,.90))
                return (k,),op,-6.*(1.-f),.95*op,idx,extra
        return ('blank',),0.,0.,wash,0,extra
    def paint(self,key):
        if self.last==key:return None
        self.last=key;im=self.im=Image.new('RGBA',(1920,1080));self.d=d=ImageDraw.Draw(im);self.traces=[];x=118;ink='#253136';sub='#424e4e';hot='#305f62'
        if key[0]=='blank':return im
        if key[0]=='lyric':
            _,i,k=key;r=self.rows[i];ids=[k] if k>=0 else [];cids=r['map'][k] if k>=0 else []
            size=104 if len(''.join(r['j']))<=4 else 82;ww=774;lines=self.wrap(r['j'],self.j,size,ww);base=512-(len(lines)-1)*43
            by=self.paint_lines(lines,self.j,size,x,base,size+18,'j',ids,ink,hot)+86
            cb=self.paint_lines(self.wrap(r['c'],self.c,39,ww),self.c,39,x+2,by,49,'c',cids,sub,hot)
            self.paint_lines(self.wrap(r['r'],self.rom,31,ww),self.rom,31,x+3,cb+49,38,'r',ids,sub,hot);d.line((x+2,by-58,x+58,by-58),fill='#899c97',width=2);return im
        def text(x,y,s,face,size,color=ink):d.text((x,y),s,font=cn(size) if face=='cn' else font(face,size),fill=color,anchor='ls')
        if key[0]=='title':
            text(x,335,'DAYLIGHT   /   SCIENCE ROOM','pal',25,sub);text(x,475,'ミジ子の恋','Title4',111);text(x+3,557,'溞子的爱恋','cn',48);d.line((x+3,613,x+83,613),fill='#879e99',width=2);text(x+3,698,'歌声','cn',34,sub);text(x+103,700,'役ついな','JP4',44)
        elif key[0]=='author':
            for j,role in enumerate(('Lyricist:', 'Composer:', 'Producer:')):
                y=461+j*102;text(x+3,y,role,'pal',43,sub);text(x+291,y,'Iyowa','pal',63)
        elif key[0]=='translation':
            text(x,381,'CREDITS','pal',27,sub);text(x,491,'中文翻译','cn',52);text(x,571,'gurantouw','pal',55);text(x,649,'原词、译词与罗马音：网易云音乐','cn',32,sub)
        else:
            text(x,375,'V4.3   /   DAYLIGHT','pal',27,sub);text(x,482,'白昼理科室','cn',64);text(x,579,'非官方二创 · 仅供娱乐 · 非盈利','cn',38);text(x,648,'如有侵权，请联系作品发布者。','cn',32,sub)
        return im
