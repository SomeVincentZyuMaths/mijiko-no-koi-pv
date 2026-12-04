"""A small multiplane cel stand. World units are drawing pixels, time is the original recording."""
from pathlib import Path
import math,sys
import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
sys.path[:0]=[str(ROOT/'edition43'),str(ROOT/'daylight')]
import full_daylight as base
from type43 import Press
gl=base.gl; W,H=1920,1080; FPS=60; N=2400; START=177.540; STOP=217.540
OUT=ROOT/'exports'; DIR={7:'v7-逆光游泳',8:'v8-把话藏进袖口'}
NAME={7:'溞子的爱恋 - V7 逆光游泳（40秒试片）.mp4',8:'溞子的爱恋 - V8 把话藏进袖口（40秒试片）.mp4'}
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
def ramp(t,a,b):return ease((t-a)/(b-a))
def curve(t,keys):
    if t<=keys[0][0]:return keys[0][1]
    for (a,v),(b,w) in zip(keys,keys[1:]):
        if t<=b:return v+(w-v)*ramp(t,a,b)
    return keys[-1][1]
def rgba(hexcol):return tuple(int(hexcol[i:i+2],16)/255 for i in (0,2,4))
def u(p,**kw):
    for k,v in kw.items():p[k].value=v

class Letters(Press):
    def __init__(self,version): super().__init__();self.version=version
    def page(self,key):
        if self.last==key:return None
        self.last=key; self.traces=[]; self.im=Image.new('RGBA',(W,H));self.d=ImageDraw.Draw(self.im)
        if key[0]=='blank':return self.im
        if key[0]!='lyric':raise ValueError('Unexpected title in the second encounter')
        _,i,k=key;r=self.rows[i];ja=''.join(r['j']);j=78 if len(ja)<6 else 61 if len(ja)>14 else 67
        fg,hot,sub,rs,rule=('#e1f0e8','#ffe2a3','#d2dfd9','#bbcfcb','#8caaa7') if self.version==7 else ('#2d4854','#846754','#415b63','#526871','#b4c0b9')
        x=102;width=594;cs=37;rom=29;js=self.wrap(r['j'],self.j,j,width);cc=self.wrap(r['c'],self.c,cs,width);rr=self.wrap(r['r'],self.rom,rom,width)
        h=j+(len(js)-1)*(j+13)+70+(len(cc)-1)*49+54+(len(rr)-1)*37
        top=525-h*.51+j*.80;ids=[k] if k>=0 else [];cids=r['map'][k] if k>=0 else []
        y=self.paint_lines(js,self.j,j,x,top,j+13,'j',ids,fg,hot);self.d.line((x+2,y+26,x+45,y+26),fill=rule,width=2)
        y=self.paint_lines(cc,self.c,cs,x+2,y+74,49,'c',cids,sub,hot);self.paint_lines(rr,self.rom,rom,x+2,y+51,37,'r',ids,rs,hot);return self.im

PLANE='''#version 330
uniform vec2 at,sz,anchor,focus,dest;uniform float z,turn,zoom,angle,roll;out vec2 st;
void main(){vec2 ids[6]=vec2[](vec2(0,0),vec2(1,0),vec2(1,1),vec2(0,0),vec2(1,1),vec2(0,1));st=ids[gl_VertexID];
 vec2 q=(st-anchor)*sz;float a=cos(angle),b=sin(angle);q=mat2(a,b,-b,a)*q;vec2 wp=(at+q-vec2(1340,540))*(1.-z/2450.);
 wp-=focus-vec2(1340,540);float s=sin(turn),c=cos(turn);float depth=z*c-wp.x*s;
 float d=1.-depth/2450.;vec2 w=vec2(wp.x*c+z*s,wp.y);float co=cos(roll),si=sin(roll);w=mat2(co,si,-si,co)*w;
 vec2 p=dest+w*zoom/d;gl_Position=vec4((p/vec2(1920,1080)*2.-1.)*vec2(1,-1)*d,0,d);}
'''
PIGMENT='''#version 330
in vec2 st;out vec4 outv;uniform sampler2D cel;uniform float opacity,loss,toyfade;
uniform vec4 warp0,warp1,warp2,warp3;uniform vec2 v0,v1,v2,v3;uniform vec4 toyzone;
vec2 warp(vec2 st,vec4 area,vec2 mv){vec2 k=(st-area.xy)/area.zw;return mv*exp(-2.4*dot(k,k));}
void main(){vec2 p=st-warp(st,warp0,v0)-warp(st,warp1,v1)-warp(st,warp2,v2)-warp(st,warp3,v3);
 if(any(lessThan(p,vec2(0)))||any(greaterThan(p,vec2(1))))discard;
 vec4 c=texture(cel,p);float g=.75*st.x+.25*(1.-st.y);float f=1.-smoothstep(1.-loss*1.42,1.13-loss*1.42,g);
 if(loss<=0.)f=1.;float tz=1.-smoothstep(.53,1.,length((st-toyzone.xy)/toyzone.zw));outv=c*(opacity*f*(1.-toyfade*tz));}
'''
BACKGROUND='''#version 330
in vec2 uv;out vec4 outv;uniform int version;void main(){vec2 p=vec2(uv.x,1.-uv.y);float n=fract(sin(dot(floor(gl_FragCoord.xy*.82),vec2(17.21,51.57)))*4398.75)-.5;
 if(version==7){vec3 c=mix(vec3(26.,48.,55.),vec3(33.,60.,65.),smoothstep(.18,1.15,p.x));outv=vec4((c+n*1.55)/255.,1.);}
 else{vec3 c=mix(vec3(254.,253.,250.),vec3(249.,250.,246.),.5*p.y+.25*p.x);outv=vec4((c+n*.95)/255.,1.);} }
'''
PRESS='''#version 330
in vec2 uv;out vec4 outv;uniform sampler2D scene,words;uniform float opacity,offset;
void main(){vec3 a=texture(scene,uv).rgb;vec4 c=texture(words,vec2(uv.x-offset/1920.,1.-uv.y));outv=vec4(mix(a,c.rgb,opacity*c.a),1);}
'''

class Film:
    def __init__(self,version):
        self.v=version;self.letters=Letters(version); self.c=c=gl.create_standalone_context(require=330);c.gc_mode='auto'
        self.art=self.tex((W,H));self.final=self.tex((W,H));self.words=self.tex((W,H));self.artf=c.framebuffer([self.art]);self.finalf=c.framebuffer([self.final]);self.packed=c.simple_framebuffer((W//4,H*3//2),components=4)
        screen=base.source('screen.vert');self.bg=c.program(vertex_shader=screen,fragment_shader=BACKGROUND);self.bgq=c.vertex_array(self.bg,[]);u(self.bg,version=version)
        self.p=c.program(vertex_shader=PLANE,fragment_shader=PIGMENT);self.q=c.vertex_array(self.p,[]);u(self.p,cel=0)
        self.press=c.program(vertex_shader=screen,fragment_shader=PRESS);self.pq=c.vertex_array(self.press,[]);u(self.press,scene=0,words=1)
        self.pack=c.program(vertex_shader=screen,fragment_shader=base.PACK);self.pquad=c.vertex_array(self.pack,[]);u(self.pack,picture=0,wh=(W,H))
        if version==7:from swim7 import Water as Set
        else:from paper8 import Paper as Set
        self.set=Set(self)
    def tex(self,sz,data=None):
        t=self.c.texture(sz,4,data,alignment=1);t.filter=(gl.LINEAR,gl.LINEAR);t.repeat_x=t.repeat_y=False;return t
    def upload(self,im):
        a=np.asarray(im.convert('RGBA')).copy();a[:,:,:3]=((a[:,:,:3].astype('u2')*a[:,:,3:4]+127)//255).astype('u1');t=self.tex(im.size,a.tobytes());t.build_mipmaps();t.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR);return t
    def cam(self,focus=(1340.,540.),dest=(1340.,540.),zoom=1.,turn=0.,roll=0.):u(self.p,focus=focus,dest=dest,zoom=zoom,turn=turn,roll=roll)
    def layer(self,tex,at,sz,z=0.,anchor=(.5,.5),angle=0.,alpha=1.,loss=0.,warps=(),toyfade=0.,toyzone=(.5,.5,.1,.1)):
        if alpha<.0002:return
        opts={};ws=list(warps)+[((0.,0.,1.,1.),(0.,0.))]*4
        for i,(b,v) in enumerate(ws[:4]):opts['warp'+str(i)]=b;opts['v'+str(i)]=v
        u(self.p,at=at,sz=sz,z=z,anchor=anchor,angle=angle,opacity=alpha,loss=loss,toyfade=toyfade,toyzone=toyzone,**opts);tex.use(0);self.q.render(vertices=6)
    def draw(self,i,letters=True):
        if not 0<=i<N:raise ValueError(i)
        abs_t=START+i/FPS;c=self.c;self.artf.use();c.disable(gl.BLEND|gl.DEPTH_TEST);self.bgq.render(vertices=3);c.enable(gl.BLEND);c.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);self.set.frame(i/FPS);c.disable(gl.BLEND)
        k,op,dx,*_=self.letters.state43(abs_t);im=self.letters.page(k)
        if im is not None:self.words.write(im.tobytes())
        self.finalf.use();self.art.use(0);self.words.use(1);u(self.press,opacity=op if letters else 0.,offset=dx);self.pq.render(vertices=3)
    def still(self,i,letters=True):
        self.draw(i,letters);return Image.frombytes('RGB',(W,H),self.finalf.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    nv12=base.Study.nv12
