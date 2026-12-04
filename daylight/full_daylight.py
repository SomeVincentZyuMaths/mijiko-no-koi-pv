"""V4.1A full-length cut. Full soundtrack clock; no dependency on the teaser edit list."""
from pathlib import Path
import sys, math, subprocess as sp, json, argparse, os, tempfile, collections
from bisect import bisect_right
from functools import lru_cache
from io import BytesIO
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(ROOT/'trio'))
from render import Titles, Study, AUDIO, CNFONT, ramp, font, room, source, setu, PACK, SHF, sun_matrix, CAM4, MACRO, camera, Shot, gl, np, Image, ImageDraw, ImageFont, TTFont, encoder, has_nvenc, COL
from letterpress import font_file, ROM_PUNCT
WORK=Path('D:/temp/codex/mijiko-daylight-full');OUT=ROOT/'exports/v4.1A';FULL='溞子的爱恋 - V4.1A 白昼理科室.mp4';SAMPLE='窗边八秒 - 窗帘校样.mp4';BOARD='全片实帧分镜.jpg'
FPS=60;W,H=1920,1080;START=83.42;SN=480
CUT=[(0,'confess'),(4.1,'edge'),(7.91,'retreat'),(17.4,'reveal'),(25,'high'),(31.18,'low'),(36.70,'slide'),(42.51,'aisle'),(48.55,'window'),(51.55,'lip'),(56.5,'through'),(57.63,'edge'),(63.35,'sill'),(67.86,'small'),(70.5,'diagonal'),(75.19,'slide'),(78.21,'edge'),(83.42,'cloth'),(94.5,'window'),(101,'slide'),(106.57,'sill'),(115.25,'bead'),(118.22,'empty'),(124.10,'clock'),(127.08,'clockhold'),(133.65,'aisle'),(144.76,'empty'),(150.52,'low'),(156.74,'edge'),(162.57,'slide'),(168.93,'sill'),(174.46,'diagonal'),(179.5,'through'),(180.24,'edge'),(186.22,'bead'),(190.71,'empty'),(195.18,'low'),(198.13,'bead'),(201.19,'edge'),(202.78,'hold'),(204.08,'confess'),(211.60,'clockhold'),(216.50,'clockback'),(223,'window'),(232,'high'),(240,'table'),(258.5,'rest')];BEG=[a for a,b in CUT]
CAM4.update(confess=CAM4['slide'],retreat=((-1.86,1.22,2.12),(-2.35,2.5,5.35),(.4,.2,0),(.12,.19,0),40),reveal=((2.08,1.11,2.70),(.88,1.73,4.34),(2.38,.91,2.11),(2.35,.96,1.80),45),cloth=((2.78,2.56,-2.02),(3.12,2.43,-.95),(5.82,2.66,.63),(5.82,2.59,.98),49),table=((.6,2.23,4.44),(1.04,1.77,4.03),(2.38,.91,2.11),(2.38,.91,2.11),44),clockback=(CAM4['clock'][1],(-.40,2.22,-1.69),CAM4['clock'][2],(.63,2.38,-8.40),44));MACRO.update(('confess','retreat'))
CARDS=[(9.0,16.9,'title'),(244.,249.5,'title'),(249.5,254.6,'credit'),(254.6,258.5,'notice')]
@lru_cache(None)
def cn(size):return ImageFont.truetype(str(CNFONT),size)
class Words(Titles):
 def __init__(self):super().__init__('V4.1A');self.key=None
 def layer(self,t):
    i=bisect_right(self.starts,t)-1;active=i>=0 and t<self.rows[i]['off'];card=next(((a,b,k) for a,b,k in CARDS if a<=t<b),None)
    if active:
        idx=bisect_right(self.rows[i]['on'],t)-1 if t<self.rows[i]['release'] else -1;key=('lyric',i,idx);alpha=wash=1.
    elif card:
        a,b,k=card;key=(k,);alpha=ramp(t,a,a+.45)*(1-ramp(t,b-.45,b));wash=.92*alpha
    else:key=('clean',);alpha=wash=0.
    if self.key==key:return None,alpha,wash
    self.key=key
    if active:
        self.last=None;im=self.lay(t)
    else:
        im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im);ink='#293236';sub='#475351';x=118
        def txt(y,text,face,size,col=ink):d.text((x,y),text,font=cn(size) if face=='cn' else font(face,size),fill=col,anchor='ls')
        if key==('title',):
            txt(362,'DAYLIGHT   /   SCIENCE ROOM','pal',24,sub);txt(514,'ミジ子の恋','Title4',108);d.line((x+3,555,x+76,555),fill='#7c9898',width=3);txt(626,'溞子的爱恋','cn',45);txt(696,'いよわ   ×   役ついな','JP4',32,sub)
        if key==('credit',):
            txt(364,'CREDITS','pal',26,sub);txt(468,'词曲・编曲　いよわ','cn',49);txt(548,'演唱　役ついな','cn',45);txt(630,'中文翻译　gurantouw','cn',36,sub);txt(697,'歌词与罗马音来源：网易云音乐','cn',30,sub)
        if key==('notice',):
            txt(391,'V4.1A   /   DAYLIGHT','pal',26,sub);txt(496,'白昼理科室','cn',66);txt(593,'非官方二创 · 仅供娱乐 · 非盈利','cn',36);txt(655,'如有侵权，请联系作品发布者。','cn',30,sub)
    return im,alpha,wash

def classroom(mesh_factory=room.Mesh):
    base=room.classroom(mesh_factory);base=base[base[:,6]!=9];rail=room.Mesh();rail.rod((5.83,3.97,-8.6),(5.83,3.97,7.18),.019,4,n=10)
    verts=[];U=65;V=18
    for k in range(4):
        z=-7.90+4.2*k;width=.90+.11*math.sin(k*1.713+.4)
        for u in np.linspace(0.,1.,6):
            phase=u*5+.092*math.sin(2*math.pi*u+k*1.713)*math.sin(math.pi*u);xx=5.83+(.037+.009*math.sin(9*u+k*1.713))*math.sin(2*math.pi*phase);zz=z+width*u
            rail.rod((5.83,3.97,zz),(xx,3.873,zz),.010,4,n=6)
        for i in range(U):
            for j in range(V):
                for di,dj in ((0,0),(0,1),(1,1),(0,0),(1,1),(1,0)):verts.append(((i+di)/U,(j+dj)/V,k,0,0,0,9,0))
    return np.concatenate((base,rail.data(),np.array(verts,dtype='f4')))

def shader(file):return (HERE/file).read_text('ascii')
class Film:
 nv12=Study.nv12
 def __init__(self):
    self.type=Words();self.slot=None;self.c=c=gl.create_standalone_context(require=330);c.depth_func='<=';size=(W,H)
    def tex():
        a=c.texture(size,4);a.filter=(gl.LINEAR,gl.LINEAR);a.repeat_x=a.repeat_y=False;return a
    self.art=tex();self.artf=c.framebuffer([self.art]);self.words=tex();self.final=tex();self.finalf=c.framebuffer([self.final]);self.packed=c.simple_framebuffer((W//4,H*3//2),components=4);self.ms=c.framebuffer([c.renderbuffer(size,4,samples=4)],c.depth_renderbuffer(size,samples=4));vert=source('screen.vert');self.screen=c.program(vertex_shader=vert,fragment_shader=shader('print.frag'));self.quad=c.vertex_array(self.screen,[]);setu(self.screen,art=0,words=1);self.pack=c.program(vertex_shader=vert,fragment_shader=PACK);self.pquad=c.vertex_array(self.pack,[]);setu(self.pack,picture=0,wh=size)
    linen=shader('linen.glsl');vert='#version 330\nin vec3 pos,normal;in float material,variation;uniform float tim;uniform mat4 vp;out vec3 world,N;flat out int m;out float var,dist;\n'+linen+'''void main(){m=int(material+.1);world=pos;N=normal;var=variation;if(m==9){world=linen(pos,tim);vec3 du=linen(pos+vec3(.0005,0,0),tim)-linen(pos-vec3(.0005,0,0),tim);vec3 dv=linen(pos+vec3(0,.0005,0),tim)-linen(pos-vec3(0,.0005,0),tim);N=normalize(cross(dv,du));}gl_Position=vp*vec4(world,1);dist=gl_Position.w;}'''
    frag=(ROOT/'trio/daylight.frag').read_text('ascii');old='if(m==9)c=mix(vec3(.77,.79,.785),paper,.53+.41*cos(var*28.27));';assert old in frag
    frag=frag.replace(old,'if(m==9){float diffuse=dot(n,normalize(vec3(-.43,.37,.82)));c=mix(vec3(.785,.803,.795),paper,.56+.39*diffuse);light=.93;sh=.83+.17*sh;}').replace('smoothstep(186.8,189.,tim)','smoothstep(187.99,189.26,tim)');self.model=c.program(vertex_shader=vert,fragment_shader=frag)
    self.light=c.program(vertex_shader='#version 330\nin vec3 pos;in float material;uniform mat4 sunvp;uniform float tim;flat out int m;\n'+linen+'void main(){m=int(material+.1);gl_Position=sunvp*vec4(m==9?linen(pos,tim):pos,1.);}',fragment_shader=SHF);self.shd=c.depth_texture((1536,1536));self.shd.compare_func='';self.shd.repeat_x=self.shd.repeat_y=False;self.sf=c.framebuffer(depth_attachment=self.shd);setu(self.model,shade=2);self.rooms=[];self.shadows=[]
    for data in (classroom(),room.slide()):
        b=c.buffer(data.tobytes());self.rooms.append(c.vertex_array(self.model,[(b,'3f 3f 1f 1f','pos','normal','material','variation')],skip_errors=True));self.shadows.append(c.vertex_array(self.light,[(b,'3f 12x 1f 4x','pos','material')]))
 def draw(self,i,end):
    t=i/FPS;c=self.c;im,alpha,wash=self.type.layer(t)
    if im is not None:self.words.write(im.tobytes())
    ix=bisect_right(BEG,t)-1;a,n=CUT[ix];b=BEG[ix+1] if ix+1<len(BEG) else end;u=(t-a)/(b-a);ct=t;si=ix
    if n=='edge' and a in (57.63,180.24):ct=57.63+t-a;si=1
    if n=='clockhold':n='clock';u=1.;ct=127.08
    if n=='hold':n='edge';u=1.;ct=202.78;si=ix-1
    if n=='rest':n='table';u=1.;ct=258.5
    if n=='confess':ct=t-a;si=0
    s=Shot(si,a,b,n,'L',0,u);vp,eye,dist=camera(4,s,ct);m=int(n in MACRO);sm=sun_matrix(m);moving=not m and any(a<=t<=a+7.0 for a in (86,139,228));slot=(m,i if moving else -1)
    self.ms.use();self.ms.clear(.965,.96,.94,1,depth=1.);c.enable(gl.DEPTH_TEST)
    if slot!=self.slot:
        self.sf.use();self.sf.clear(depth=1.);self.light['sunvp'].write(sm);setu(self.light,tim=t);self.shadows[m].render();self.slot=slot;self.ms.use()
    self.shd.use(2);self.model['sunvp'].write(sm);self.model['vp'].write(vp.T.copy().tobytes());setu(self.model,tim=t,eye=tuple(eye));self.rooms[m].render();c.disable(gl.DEPTH_TEST);c.copy_framebuffer(self.artf,self.ms);self.finalf.use();self.art.use(0);self.words.use(1);setu(self.screen,focus=float(dist+(1-ramp(t,a,a+.76))*(1.9 if n=='small' else 0.)),letterAlpha=alpha,wash=wash,fade=1.-ramp(t,end-2.,end-1./FPS));self.quad.render(vertices=3)
def run(*args,**kw):return sp.run(list(map(str,args)),check=True,**kw)
def probe(p):return json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',p,capture_output=True).stdout)
def audit_words():
    w=Words();faces={k:TTFont(font_file(k)).getBestCmap() for k in (w.j,w.c,w.rom,'Title4')};system=TTFont(CNFONT).getBestCmap();assert ord('溞') in system
    for r in w.rows:
        for lane,name in [('j',w.j),('c',w.c),('r',w.rom)]:
            for ch in ''.join(r[lane]):assert ch.isspace() or ord(ch) in faces[w.j if lane=='r' and ch in ROM_PUNCT else name],(lane,ch)
        w.layer(r['start']+.001)
        for _,text,boxes,_ in w.traces:
            for box in boxes:assert box[0]>=80 and box[2]<945 and box[1]>135 and box[3]<970,(r['start'],text,box)
    assert w.rows[0]['start']==.25 and w.rows[-1]['off']==216.5

def encode(path,start,frames,end,sample,film_factory=Film):
    film=film_factory();c=film.c;slots=[c.buffer(reserve=W*H*3//2,dynamic=True) for _ in range(3)];queue=collections.deque();offset=math.ceil(start*FPS);af=['-af',f'atrim=start={offset/FPS}:duration={frames/FPS},asetpts=PTS-STARTPTS'] if sample else []
    cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','nv12','-video_size',f'{W}x{H}','-framerate',str(FPS),*COL,'-i','pipe:0','-i',str(AUDIO),'-map','0:v','-map','1:a:0',*encoder(has_nvenc()),'-g','120',*COL,*af,'-c:a','aac','-b:a','256k','-metadata',f'title={path.stem}','-metadata','artist=いよわ feat. 役ついな','-movflags','+faststart',str(path)];print(path.name,c.info['GL_RENDERER'],frames,flush=True)
    try:
        with sp.Popen(cmd,stdin=sp.PIPE,bufsize=2**20) as proc:
            for i in range(frames):
                film.draw(offset+i,end);b=slots[i%3];film.nv12(b);queue.append(b)
                if len(queue)>=3:proc.stdin.write(queue.popleft().read())
                if i and i%2400==0:print(f'{i}/{frames}',flush=True)
            while queue:proc.stdin.write(queue.popleft().read())
            proc.stdin.close()
            if proc.wait():raise RuntimeError('encoder')
    finally:c.release()
def verify(p,n,seconds):
    v,a=probe(p)['streams'];assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(W,H,'60/1',n);assert abs(float(v['duration'])-float(a['duration']))<1/FPS and abs(float(a['duration'])-seconds)<1/FPS,(v['duration'],a['duration'],seconds);assert v['start_time']==a['start_time']=='0.000000';print('verified:',p.name,v['duration'],a['duration'],flush=True)
def still(p,t,width=480):
    png=run('ffmpeg','-v','error','-ss',f'{t:.6f}','-i',p,'-frames:v','1','-vf',f'scale={width}:-2:flags=lanczos','-f','image2pipe','-c:v','png','pipe:1',capture_output=True).stdout;return Image.open(BytesIO(png)).convert('RGB')
def board(p,out):
    cues=[(.8,'玻片里的告白'),(11.4,'片名'),(22.6,'退到桌沿'),(32.2,'穿过桌脚'),(61.03,'第一次平视'),(68.56,'问水质'),(85.2,'帘布垂落'),(88.5,'风到自由边'),(109.85,'另一种声音'),(128.1,'挂钟停住'),(146,'还在的空座'),(183.64,'第二次平视'),(189.05,'反光消退'),(203,'听我说'),(207,'回到开场'),(213,'最后的钟'),(238,'只剩一张桌子'),(246,'静音片尾'),(252,'署名'),(260,'无字空桌')];sheet=Image.new('RGB',(1994,1680),'#efeee7');d=ImageDraw.Draw(sheet);d.text((32,13),'溞子的爱恋　/　白昼理科室',font=cn(38),fill='#263137');d.text((1420,28),'V4.1A    /    DAYLIGHT SCIENCE ROOM',font=font('pal',22),fill='#435158')
    for i,(t,label) in enumerate(cues):
        x=25+(i%4)*490;y=82+i//4*316;sheet.paste(still(p,t),(x,y));d.text((x+2,y+276),f'{int(t)//60:02d}:{t%60:05.2f}   {label}',font=cn(21),fill='#344346')
    sheet.save(out,quality=92,subsampling=0)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=('sample','full'));ap.add_argument('--replace',action='store_true');args=ap.parse_args();audit_words();end=float(probe(AUDIO)['format']['duration']);full=args.action=='full';names=[FULL,BOARD] if full else [SAMPLE];OUT.mkdir(exist_ok=True,parents=True);WORK.mkdir(exist_ok=True,parents=True)
    if not args.replace and any((OUT/n).exists() for n in names):raise FileExistsError(names)
    with tempfile.TemporaryDirectory(dir=WORK,prefix='render-') as wd:
        wd=Path(wd);p=wd/names[0];n=math.ceil(end*FPS) if full else SN;encode(p,0 if full else START,n,end,not full);verify(p,n,end if full else SN/FPS)
        if full:board(p,wd/BOARD)
        for name in names:os.replace(wd/name,OUT/name)
if __name__=='__main__':main()
