"""Three independent 48 s film studies. The edit decision list is in source seconds."""
from pathlib import Path
import sys, math, argparse, subprocess as sp, tempfile, os, json, collections, hashlib
from bisect import bisect_right
from io import BytesIO
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(ROOT/'dual'))
import numpy as np, moderngl as gl
from PIL import Image, ImageDraw, ImageFont
from direction import ease,Shot,camera
from gpu import setu,source,PACK,SHV,SHF,sun_matrix
from release import encoder,has_nvenc,COL
from letterpress import Type,font
import room,cels
from fontTools.ttLib import TTFont
EDIT=((56.50,70.50),(179.50,213.50));FPS=60;CUT=840;N=2880
VERS={'V4.1A':'白昼理科室','V6A':'从载玻片里看你','V6B':'转校生的四拍'}; KEYS=list(VERS)
OUT=ROOT/'exports/三版试播';WORK=Path('D:/temp/codex/mijiko-trio-1202');SAMPLES=(61.03,68.56,188.56,201.98)
AUDIO=ROOT/'music/3320782801.mp3';CNFONT=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/NotoSerifSC-VF.ttf'
def filename(v):return f'{v} - {VERS[v]}.mp4'
def source_time(i):return EDIT[0][0]+i/FPS if i<CUT else EDIT[1][0]+(i-CUT)/FPS
def preview_time(t):return t-EDIT[0][0] if t<EDIT[0][1] else 14+t-EDIT[1][0]
def ramp(t,a,b):return ease((t-a)/(b-a))
class Titles(Type):
    def __init__(self,v):
        super().__init__(5 if v=='V6A' else 4);self.ed=v
    def lay(self,t):
        i=bisect_right(self.starts,t)-1;r=self.rows[i];k=bisect_right(r['on'],t)-1 if t<r['release'] else -1
        key=(i if t<r['off'] else -1,k,t>=179.5)
        if self.last==key:return None
        self.last=key;self.traces=[];self.im=Image.new('RGBA',(1920,1080));self.d=d=ImageDraw.Draw(self.im);v=self.ed
        dark=v=='V6A';fg='#f3f2e8' if dark else '#273035';hot='#c2e6e4' if dark else '#335c60';sub='#d7dcd5' if dark else '#454b49';x=106 if dark else 118
        if v!='V6A':
            self.txt((x,110),'ミジ子の恋',self.j,28,fg);self.txt((x,1009),'IYOWA   /   TSUINA','pal',20,sub)
        if key[0]<0:return self.im
        ids=[k] if k>=0 else [];cids=r['map'][k] if k>=0 else [];ja=''.join(r['j']);width=774
        if v=='V6B':
            # Japanese in tategaki, with kana prolongation signs rotated. Columns are read right to left.
            size=70 if len(ja)>9 else 82; widthcol=7 if len(ja)<=14 else 9; cols=self.wrap(r['j'],self.j,size,size*widthcol+1)
            for ci,col in enumerate(cols):
                xx=495-ci*(size+20); yy=174
                for j,q,_ in col:
                    for ch in q:
                        if ch=='ー':d.line((xx+size*.51,yy+7,xx+size*.49,yy+size-7),fill=hot if j==k else fg,width=4)
                        elif ch.strip():self.txt((xx,yy+size*.89),ch,self.j,size,hot if j==k else fg)
                        yy+=size*.96
            by=858;cw=770
        else:
            size=82 if v=='V4.1A' else 75
            if len(ja)<=4:size+=22
            rows=self.wrap(r['j'],self.j,size,width);base=512-(len(rows)-1)*43;self.paint_lines(rows,self.j,size,x,base,size+18,'j',ids,fg,hot)
            by=base+(len(rows)-1)*(size+18)+86;cw=width
        cr=self.wrap(r['c'],self.c,38,cw);cb=self.paint_lines(cr,self.c,38,x+2,by,49,'c',cids,sub,hot)
        rr=self.wrap(r['r'],self.rom,29,cw);self.paint_lines(rr,self.rom,29,x+3,cb+48,36,'r',ids,sub,hot)
        if v!='V6B':d.line((x+2,by-59,x+57,by-59),fill='#a9b0a5' if not dark else '#9caeaa',width=2)
        return self.im
# Repeated camera path for the two meetings. Slower first lift followed by one deliberate rack to the small bead.
ROOMCUT=[(56.5,'through'),(57.63,'edge'),(63.35,'sill'),(67.86,'small'),(179.5,'through'),(180.24,'edge'),(186.22,'sill'),(190.71,'empty'),(195.18,'low'),(198.13,'bead'),(201.19,'edge'),(204.08,'slide'),(211.60,'clock')]
from direction import CAM4
CAM4['small']=((-.5,.56,1.44),(-.69,.39,1.16),(-.37,.14,.30),(-.41,.16,.32),33)
# In-process additions only; never modify the V4/V5 source or its camera table on disk.
from direction import MACRO
MACRO.add('small')
POSECUT=[(56.5,0),(60.44,1),(63.35,2),(65.15,3),(67.86,4),(179.5,0),(183.41,1),(186.22,2),(187.99,5),(202.78,6)]
class Study:
    def __init__(self,v):
        self.v=v;self.mode=KEYS.index(v);self.type=Titles(v);self.lastcel=None;self.slot=None
        self.c=c=gl.create_standalone_context(require=330);c.gc_mode=None;c.depth_func='<=';sz=(1920,1080)
        def tex(size):
            a=c.texture(size,4);a.filter=(gl.LINEAR,gl.LINEAR);a.repeat_x=a.repeat_y=False;return a
        self.art=tex(sz);self.artf=c.framebuffer([self.art]);self.words=tex(sz);self.final=tex(sz);self.finalf=c.framebuffer([self.final]);self.packed=c.simple_framebuffer((480,1620),components=4)
        vert=source('screen.vert');self.screen=c.program(vertex_shader=vert,fragment_shader=(HERE/'composite.frag').read_text());self.quad=c.vertex_array(self.screen,[]);setu(self.screen,art=0,words=1,cel=3,gesture=4,mode=self.mode)
        self.pack=c.program(vertex_shader=vert,fragment_shader=PACK);self.pquad=c.vertex_array(self.pack,[]);setu(self.pack,picture=0,wh=sz)
        if self.mode==0:
            self.ms=c.framebuffer([c.renderbuffer(sz,4,samples=4)],c.depth_renderbuffer(sz,samples=4));self.model=c.program(vertex_shader=source('room.vert'),fragment_shader=(HERE/'daylight.frag').read_text());self.light=c.program(vertex_shader=SHV,fragment_shader=SHF);self.shd=c.depth_texture((1536,1536));self.shd.compare_func='';self.shd.repeat_x=self.shd.repeat_y=False;self.sf=c.framebuffer(depth_attachment=self.shd);self.rooms=[];self.shadows=[];setu(self.model,shade=2)
            for data in (room.classroom(),room.slide()):
                b=c.buffer(data.tobytes());self.rooms.append(c.vertex_array(self.model,[(b,'3f 3f 1f 1f','pos','normal','material','variation')],skip_errors=True));self.shadows.append(c.vertex_array(self.light,[(b,'3f 12x 1f 4x','pos','material')]))
        if self.mode==2:self.cels=[tex((800,1200)),tex((800,1200))]
    def draw(self,i):
        t=source_time(i);c=self.c;im=self.type.lay(t)
        if im is not None:self.words.write(im.tobytes())
        if self.mode==0:
            ix=bisect_right([s[0] for s in ROOMCUT],t)-1;a,n=ROOMCUT[ix];b=ROOMCUT[ix+1][0] if ix+1<len(ROOMCUT) else 213.5
            u=(t-a)/(min(b,70.5) -a if a<75 else b-a);u=min(u,1.)
            if n=='clock':u=.83
            s=Shot(ix,a,b,n,'L',0,u);actual=57.63+(t-a) if n=='edge' else t
            vp,eye,dist=camera(4,s,212.5 if n=='clock' else actual);m=int(n in MACRO);sm=sun_matrix(m);slot=(m,0 if m else int(t*4));self.ms.use();self.ms.clear(.96,.96,.94,1,depth=1.);c.enable(gl.DEPTH_TEST)
            if slot!=self.slot:
                self.sf.use();self.sf.clear(depth=1.);self.light['sunvp'].write(sm);setu(self.light,tim=t);self.shadows[m].render();self.slot=slot;self.ms.use()
            self.shd.use(2);self.model['sunvp'].write(sm);self.model['vp'].write(vp.T.copy().tobytes());setu(self.model,tim=t,eye=tuple(eye));self.rooms[m].render();c.disable(gl.DEPTH_TEST);c.copy_framebuffer(self.artf,self.ms);setu(self.screen,focus=float(dist+(1-ramp(t,a,a+.76))*(1.9 if n=='small' else .35)));self.art.use(0)
        elif self.mode==1:
            rel=t-(180.24 if t>170 else 57.63);tilt=ramp(t,67.62,68.47)*(1-ramp(t,69.15,70.45)) if t<75 else -.42*ramp(t,193,197)+.70*ramp(t,199.4,203);near=ramp(rel,-.9,2.8)*(1-.76*ramp(rel,7.,11.));setu(self.screen,tilt=tilt,nearby=near,drift=.68*math.sin(rel*.37)+.21*math.sin(rel*.93))
        else:
            at=math.floor(t*12)/12;ix=max(0,bisect_right([q[0] for q in POSECUT],at)-1);a,pose=POSECUT[ix];prev=POSECUT[ix-1][1] if ix not in (0,5) else pose;frac=min(3,max(0,int((at-a)*7.8)));idx=(prev,pose,frac) if frac<3 else (pose,pose,3); breath=int((math.sin(at*2.9)+1)*1.49);blink=int((at+.15)%3.71<.16);hand_only=t>=211.6;key=(idx,breath,blink,hand_only)
            if self.lastcel!=key:
                for n,tx in enumerate(self.cels):tx.write(cels.raster(idx,breath,blink if n==0 else 0,2 if hand_only and n else n))
                self.lastcel=key
            for n,tx in enumerate(self.cels):tx.use(3+n)
            rel=t-(180.24 if t>170 else 57.63);push=ramp(rel,-1.2,3.3);close=ramp(t,67.60,68.3)*(1-ramp(t,69.4,70.5)) if t<75 else .65*ramp(t,197.8,200.9);dis=ramp(t,201.19,203.25);wide=ramp(rel,5.1,5.72)*(1.-ramp(rel,7.2,8.6));setu(self.screen,opac=1.-.89*dis-.11*ramp(t,210.6,211.61),handAlpha=1.-.60*dis,scaleC=.92+.13*push+.34*close-.25*wide,camX=.035*math.sin(rel*.42)-.028*push,camY=-.045+.013*math.sin(rel*.45)+.18*close+.075*push-.105*wide)
        self.finalf.use();self.words.use(1);setu(self.screen,tim=t);self.quad.render(vertices=3)
    def still(self):return Image.frombytes('RGB',(1920,1080),self.finalf.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    def nv12(self,b):self.packed.use();self.final.use(0);self.pquad.render(vertices=3);self.packed.read_into(b,components=4,alignment=1)

def run(*args,**kw):return sp.run(list(map(str,args)),check=True,**kw)
def shared_audio(dst):
    parts=[]
    for i,(a,b) in enumerate(EDIT):
        fade='afade=t=out:st=13.996:d=0.004' if i==0 else 'afade=t=in:st=0:d=0.004'
        parts.append(f'[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,{fade}[a{i}]')
    run('ffmpeg','-v','error','-y','-i',AUDIO,'-filter_complex',';'.join(parts+['[a0][a1]concat=n=2:v=0:a=1[a]']),'-map','[a]','-c:a','aac','-b:a','256k',dst)
def render(v,d,hw):
    s=Study(v);out=d/filename(v);buf=[s.c.buffer(reserve=1920*1080*3//2,dynamic=True) for _ in range(3)];queue=collections.deque()
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pixel_format','nv12','-video_size','1920x1080','-framerate','60',*COL,'-i','pipe:0','-i',str(d/'sound.m4a'),'-map','0:v','-map','1:a',*encoder(hw),*COL,'-g','120','-c:a','copy','-metadata',f'title=溞子的爱恋 · {v} {VERS[v]}','-movflags','+faststart',str(out)]
    print('render',v,s.c.info['GL_RENDERER'],flush=True)
    try:
        with sp.Popen(cmd,stdin=sp.PIPE,bufsize=2**20) as proc:
            for i in range(N):
                s.draw(i);q=buf[i%3];s.nv12(q);queue.append(q)
                if len(queue)>=3:proc.stdin.write(queue.popleft().read())
                if (i+1)%720==0:print(v,i+1,'/',N,flush=True)
            while queue:proc.stdin.write(queue.popleft().read())
            proc.stdin.close()
            if proc.wait():raise RuntimeError('FFmpeg failed')
    finally:s.c.release()
def frame(path,t):
    data=run('ffmpeg','-v','error','-ss',f'{t:.8f}','-i',path,'-frames:v','1','-vf','scale=480:270:flags=lanczos','-f','image2pipe','-c:v','png','pipe:1',capture_output=True).stdout
    return Image.open(BytesIO(data)).convert('RGB')
def grid(images,path):
    sheet=Image.new('RGB',(2020,1052),'#eeeee7');d=ImageDraw.Draw(sheet);title=ImageFont.truetype(str(CNFONT),34);f=ImageFont.truetype(str(CNFONT),22)
    d.text((32,13),'溞子的爱恋   /   同刻试映',font=title,fill='#232b2e');d.text((1620,25),'IYOWA   /   THREE STUDIES',font=font('pal',22),fill='#485355')
    for j,label in enumerate(('第一次平视','问喜欢的水质','看不透你的心','自己的身体透明')):d.text((32+j*492,70),f'{j+1:02d}   {label}    {int(SAMPLES[j])//60}:{SAMPLES[j]%60:05.2f}',font=f,fill='#3a4748')
    for i,v in enumerate(KEYS):
        y=119+i*308;d.text((32,y-10),v+'　'+VERS[v],font=f,fill='#344143')
        for j in range(4):sheet.paste(images[i][j],(32+492*j,y+23))
    sheet.save(path,quality=94,subsampling=0)
def check(p):
    streams=json.loads(run('ffprobe','-v','error','-show_streams','-of','json',p,capture_output=True).stdout)['streams'];v,a=streams
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']),float(v['duration']))==(1920,1080,'60/1',2880,48.0);assert a['codec_name']=='aac' and abs(float(a['duration'])-48.)<.001
    return run('ffmpeg','-v','error','-i',p,'-map','0:a','-c','copy','-f','hash','-hash','sha256','pipe:1',capture_output=True).stdout.strip()
def main():
    par=argparse.ArgumentParser();par.add_argument('action',choices=['proof','render']);par.add_argument('--replace',action='store_true');args=par.parse_args();WORK.mkdir(parents=True,exist_ok=True)
    assert source_time(839)<70.5 and source_time(840)==179.5
    with TTFont(CNFONT) as face:assert ord('溞') in face.getBestCmap()
    if args.action=='proof':
        pics=[]
        for v in KEYS:
            s=Study(v);row=[]
            for t in SAMPLES:s.draw(round(preview_time(t)*60));row.append(s.still().resize((480,270),Image.Resampling.LANCZOS))
            pics.append(row);s.c.release()
        grid(pics,WORK/'proof.jpg');return
    names=[filename(v) for v in KEYS]+['同刻实帧对照.jpg'];OUT.mkdir(exist_ok=True,parents=True)
    if not args.replace and any((OUT/n).exists() for n in names):raise FileExistsError('Existing output; use --replace explicitly')
    with tempfile.TemporaryDirectory(dir=WORK,prefix='encode-') as wd:
        d=Path(wd);shared_audio(d/'sound.m4a');hw=has_nvenc();pics=[];hashes=[]
        for v in KEYS:
            render(v,d,hw);p=d/filename(v);hashes.append(check(p));pics.append([frame(p,round(preview_time(t)*60)/60) for t in SAMPLES]);assert frame(p,839/60).tobytes()!=frame(p,840/60).tobytes()
        assert len(set(hashes))==1;grid(pics,d/names[-1]);print('shared AAC:',hashes[0],flush=True)
        for n in names:os.replace(d/n,OUT/n)
if __name__=='__main__':main()
