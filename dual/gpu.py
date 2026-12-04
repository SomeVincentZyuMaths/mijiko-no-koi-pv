"""Offline OpenGL composite. Render everything at recording time, no window or frame clock."""
from pathlib import Path
import math
import moderngl as gl
import numpy as np
from PIL import Image
from direction import camera,shot,END,ease,MACRO
from letterpress import Type
import room

HERE=Path(__file__).resolve().parent
def source(n):return (HERE/n).read_text('utf8')
def setu(p,**kw):
    for k,v in kw.items():
        if k in p:p[k].value=v

def stroke_data():
    all=[];n=164
    for fam,count in ((0,53),(1,31),(2,12),(3,8),(4,1),(5,1),(6,2)):
        for j in range(count):
            q=(j+.5)/count
            vs=[(i/n,q,fam,sg) for i in range(n+1) for sg in (-1,1)]
            if all:all.extend([all[-1],vs[0]])
            all.extend(vs)
    return np.array(all,dtype='f4')

def sun_matrix(small):
    target=np.array([.03,0.,0.] if small else [0.,.7,-.8]);direction=np.array([.89,.78,.43] if small else [1.,.50,.36]);z=direction/np.linalg.norm(direction);x=np.cross([0.,1.,0.],z);x=x/np.linalg.norm(x);y=np.cross(z,x);v=np.eye(4);v[:3,:3]=[x,y,z];v[:3,3]=-v[:3,:3]@(target+z*28.)
    size=4.3 if small else 11.8;p=np.eye(4);p[0,0]=p[1,1]=1/size;p[2,2]=-2/54.;p[2,3]=-56./54.;return (p@v).astype('f4').T.copy().tobytes()

SHV='''#version 330
in vec3 pos;in float material;uniform mat4 sunvp;uniform float tim;flat out int m;
void main(){m=int(material+.1);vec3 p=pos;if(m==9){float h=clamp((3.88-p.y)/2.3,0.,1.);p.x-=h*h*(.055+.075*sin(tim*1.15+p.z*1.7));p.z+=h*.065*sin(tim*.74+p.y);}gl_Position=sunvp*vec4(p,1.);}'''
SHF='''#version 330
flat in int m;void main(){if(m==10)discard;}'''

PACK='''#version 330
uniform sampler2D picture;uniform ivec2 wh;out vec4 outv;
float y(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
vec2 ch(vec3 c){float l=y(c);return (vec2(c.b-l,c.r-l)/vec2(1.8556,1.5748)*224.+128.)/255.;}
void main(){ivec2 g=ivec2(gl_FragCoord.xy);int x=g.x*4;
if(g.y<wh.y){ivec2 p=ivec2(x,wh.y-1-g.y);outv=(vec4(y(texelFetch(picture,p,0).rgb),y(texelFetch(picture,p+ivec2(1,0),0).rgb),y(texelFetch(picture,p+ivec2(2,0),0).rgb),y(texelFetch(picture,p+ivec2(3,0),0).rgb))*219.+16.)/255.;}
else{float yv=1.-(float((g.y-wh.y)*2)+1.)/float(wh.y);vec2 a=ch(texture(picture,vec2((float(x)+1.)/float(wh.x),yv)).rgb);vec2 b=ch(texture(picture,vec2((float(x)+3.)/float(wh.x),yv)).rgb);outv=vec4(a,b);}}'''

class Film:
    def __init__(self,version,w=1920,h=1080):
        self.v=version;self.w=w;self.h=h;self.type=Type(version);self.ctx=c=gl.create_standalone_context(require=330);c.gc_mode='auto'
        self.art=c.texture((w,h),4);self.art.filter=(gl.LINEAR,gl.LINEAR);self.art.repeat_x=self.art.repeat_y=False
        self.artf=c.framebuffer([self.art]);self.ms=c.framebuffer([c.renderbuffer((w,h),4,samples=4)],c.depth_renderbuffer((w,h),samples=4))
        self.final=c.texture((w,h),4);self.final.filter=(gl.LINEAR,gl.LINEAR);self.final.repeat_x=self.final.repeat_y=False;self.finalf=c.framebuffer([self.final]);self.packed=c.simple_framebuffer((w//4,h*3//2),components=4)
        self.letters=c.texture((1920,1080),4);self.letters.filter=(gl.LINEAR,gl.LINEAR);self.letters.repeat_x=self.letters.repeat_y=False
        self.screen=c.program(vertex_shader=source('screen.vert'),fragment_shader=source('screen.frag'));self.fullquad=c.vertex_array(self.screen,[]);setu(self.screen,art=0,words=1,resolution=(w,h),version=version)
        self.pack=c.program(vertex_shader=source('screen.vert'),fragment_shader=PACK);self.pquad=c.vertex_array(self.pack,[]);setu(self.pack,picture=0,wh=(w,h))
        if version==4:
            self.model=c.program(vertex_shader=source('room.vert'),fragment_shader=source('room.frag'))
            self.rooms={};self.shadows={};self.light=c.program(vertex_shader=SHV,fragment_shader=SHF);self.shd=c.depth_texture((1536,1536));self.shd.compare_func='';self.shd.repeat_x=self.shd.repeat_y=False;self.sf=c.framebuffer(depth_attachment=self.shd);setu(self.model,shade=2);self.shadow_slot=None
            for key,data in [(0,room.classroom()),(1,room.slide())]:
                b=c.buffer(data.tobytes());self.rooms[key]=c.vertex_array(self.model,[(b,'3f 3f 1f 1f','pos','normal','material','variation')]);self.shadows[key]=c.vertex_array(self.light,[(b,'3f 12x 1f 4x','pos','material')])
        else:
            self.model=c.program(vertex_shader=source('water.vert'),fragment_shader=source('water.frag'));b=c.buffer(stroke_data().tobytes());self.stroke=c.vertex_array(self.model,[(b,'4f','spec')]);setu(self.model,resolution=(w,h))
        self.renderer=c.info['GL_RENDERER'];c.depth_func='<=';self.last_shot=None
    def draw(self,t):
        c=self.ctx;s=shot(self.v,t);key=self.type.state(t,s);self.last_shot=s;self.key=key
        if self.type.make(key) and self.type.im is not None:self.letters.write(self.type.im.tobytes())
        ink=key[0]!='blank';side=1. if s.side=='L' else -1.;is_macro=self.v==4 and s.name in MACRO
        vp,eye,dist=camera(self.v,s,t);cam=self.model;cam['vp'].write(vp.T.copy().tobytes())
        env=self.type.data['env'];aud=env[min(len(env)-1,int(t*30))]
        guard=1. if ink else .14;dark=(1.-ease((t-173.)/8.))*ease((t-104.)/15.)+.34*ease((t-205.)/22.)
        self.ms.use();self.ms.clear(.915,.848,.709,1.,depth=1.);c.disable(gl.DEPTH_TEST|gl.BLEND)
        self.letters.use(1);setu(self.screen,tim=t,side=side,palette=s.palette,guard=guard,passid=0,hasInk=int(ink),macro=float(is_macro),focus=float(dist),fade=1.)
        if self.v==4:
            c.enable(gl.DEPTH_TEST);mode=int(is_macro);slot=(mode,0 if mode else int(t*4));sm=sun_matrix(mode)
            if self.shadow_slot!=slot:
                self.sf.use();self.sf.clear(depth=1.);self.light['sunvp'].write(sm);setu(self.light,tim=t);self.shadows[mode].render();self.shadow_slot=slot;self.ms.use()
            self.shd.use(2);cam['sunvp'].write(sm);setu(cam,tim=t,eye=tuple(eye),evening=dark);self.rooms[mode].render()
        else:
            self.fullquad.render(vertices=3);c.enable(gl.DEPTH_TEST|gl.BLEND);c.blend_func=(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA)
            form={'seed':0,'shell':1,'pair':2,'align':2,'alignhold':2,'tilt':3,'bridge':4,'wave':5,'lens':6,'chime':7,'ripple':8,'echo':9}[s.name]
            setu(cam,tim=t,breath=float(aud[0]),eye=tuple(eye),ivory=int(s.palette==3),form=form);self.stroke.render(gl.TRIANGLE_STRIP)
        c.disable(gl.DEPTH_TEST|gl.BLEND);c.copy_framebuffer(self.artf,self.ms);self.finalf.use();self.art.use(0)
        fd=ease((END-t)/.60);focus=float(dist*(.52+.48*ease(s.u*1.85))) if is_macro else float(max(1.2,dist*(.34+.63*ease(s.u*1.6))))
        setu(self.screen,passid=1,focus=focus,fade=fd);self.fullquad.render(vertices=3);return key
    def still(self):return Image.frombytes('RGB',(self.w,self.h),self.finalf.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    def nv12(self,buf):
        self.packed.use();self.final.use(0);self.pquad.render(vertices=3);self.packed.read_into(buf,components=4,alignment=1)
    def close(self):self.ctx.release()
