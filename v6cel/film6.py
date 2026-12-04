"""Local 1080p compositor. No network or image-generation code lives in the renderer."""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image
from plates import HERE,ROOT,SOURCES,SW,SH,rgb,separate,cuff_plate,find_eye,eyelids,flea
sys.path[:0]=[str(ROOT/'edition43'),str(ROOT/'daylight')]
import full_daylight as base
from letters import Ink
import objects as obj
from direction6 import shot,act,swimmer,ramp,START,STOP,FPS
gl=base.gl; su=base.setu
W,H=1920,1080
CAM=(HERE/'camera.glsl').read_text('ascii')
MV='#version 330\nin vec3 pos, color;out vec3 pigment;\n'+CAM+'\nvoid main(){pigment=color;gl_Position=project(pos);}'
MF='''#version 330
in vec3 pigment;out vec4 result;void main(){result=vec4(pigment,1.);}'''
TV='#version 330\nin vec3 pos;in vec2 st;out vec2 tex;uniform float twist;\n'+CAM+'''
void main(){tex=st;vec3 p=pos;float co=cos(twist),si=sin(twist);p.xy=pivot+mat2(co,si,-si,co)*(p.xy-pivot);gl_Position=project(p);}'''
GIRL='''#version 330
in vec2 tex;out vec4 result;uniform sampler2D portrait;uniform sampler2DArray eyes;
uniform vec4 eyeRect, performance;uniform vec2 smallAct,mouthAt;uniform int lid;
void main(){
 vec2 p=tex*vec2(1672,941);
 float h=(1.-smoothstep(585.,825.,p.y+max(p.x-1170.,0.)*.49))*smoothstep(0.,230.,p.y);
 float sleeve=smoothstep(1110.,1430.,p.x)*smoothstep(450.,708.,p.y);
 p-=vec2(performance.y,performance.x)*h;
 p.y-=performance.z*sleeve + performance.w*(.36*h+.98*sleeve);
 float bang=exp(-pow((p.x-838.)/143.,2.))*smoothstep(271.,625.,p.y);
 p.x-=smallAct.x*bang;
 vec2 dm=p-mouthAt;float lip=exp(-pow(dm.x/15.,2.)-pow(dm.y/10.5,2.));p.y-=dm.y*smallAct.y*lip;
 vec4 c=texture(portrait,clamp(p/vec2(1672,941),vec2(.0004),vec2(.9995)));if(c.a<.012)discard;
 vec2 u=(p-eyeRect.xy)/eyeRect.zw;
 if(lid>=0 && all(greaterThanEqual(u,vec2(0))) && all(lessThanEqual(u,vec2(1))))c.rgb=texture(eyes,vec3(u,float(lid))).rgb*c.a;
 result=c;
}'''
BUG='''#version 330
in vec2 tex;out vec4 result;uniform sampler2DArray drawing;uniform int cel;
uniform vec2 dest,focus,travel;uniform float roll,zoom;
void main(){vec4 c=texture(drawing,vec3(tex,float(cel)));if(c.a<.012)discard;
 vec2 p=vec2(gl_FragCoord.x/1920.*1672.,(1.-gl_FragCoord.y/1080.)*941.);
 float co=cos(roll),si=sin(roll);p=mat2(co,-si,si,co)*(p-dest)/zoom+focus-travel*(1.-1./(1.-98./1420.));
 float nx=(p.x-770.1)/113.3;float edge=705.8-60.6*pow(max(0.,1.-nx*nx),1.08);
 if(p.y<edge+.55)discard;result=c;}'''
PRESS='''#version 330
in vec2 uv;out vec4 result;uniform sampler2D art,words;uniform float opacity,offset;
void main(){vec3 a=texture(art,uv).rgb;vec2 u=vec2(uv.x-offset/1920.,1.-uv.y);vec4 w=texture(words,u);result=vec4(mix(a,w.rgb,w.a*opacity),1.);}'''

def premult(im):
    a=np.asarray(im).copy();a[:,:,:3]=((a[:,:,:3].astype('u2')*a[:,:,3:4]+127)//255).astype('u1');return a

class Film:
    nv12=base.Study.nv12
    def __init__(self):
        self.type=Ink();self.c=c=gl.create_standalone_context(require=330);c.depth_func='<=';sz=(W,H)
        def texture(sz,n=4,data=None):
            q=c.texture(sz,n,data,alignment=1);q.filter=(gl.LINEAR,gl.LINEAR);q.repeat_x=q.repeat_y=False;return q
        self.art=texture(sz);self.final=texture(sz);self.words=texture(sz);self.artf=c.framebuffer([self.art]);self.finalf=c.framebuffer([self.final]);self.ms=c.framebuffer([c.renderbuffer(sz,4,samples=4)],c.depth_renderbuffer(sz,samples=4));self.packed=c.simple_framebuffer((W//4,H*3//2),components=4)
        screen=base.source('screen.vert');self.screen=c.program(vertex_shader=screen,fragment_shader=PRESS);self.screenquad=c.vertex_array(self.screen,[]);su(self.screen,art=0,words=1)
        self.pack=c.program(vertex_shader=screen,fragment_shader=base.PACK);self.pquad=c.vertex_array(self.pack,[]);su(self.pack,picture=0,wh=sz)
        self.solid=c.program(vertex_shader=MV,fragment_shader=MF);self.girl=c.program(vertex_shader=TV,fragment_shader=GIRL);self.bug=c.program(vertex_shader=TV,fragment_shader=BUG);su(self.girl,portrait=0,eyes=1);su(self.bug,drawing=0)
        self.mesh={}
        for name,fn in [('desk',obj.furniture),('slide',obj.slide),('water',obj.water),('scope',obj.scope),('ripple',obj.ripple)]:
            a=fn().data()
            if name=='ripple':a[:,0]+=830.;a[:,1]+=667.8;a[:,2]=137.
            self.mesh[name]=c.vertex_array(self.solid,[(c.buffer(a.tobytes()),'3f 3f','pos','color')])
        def page(rect,z,prog,art=False):
            x,y,xx,yy=rect;u,v,uu,vv=(x/SW,y/SH,xx/SW,yy/SH) if art else (0,0,1,1)
            a=np.array([(x,y,z,u,v),(xx,y,z,uu,v),(xx,yy,z,uu,vv),(x,y,z,u,v),(xx,yy,z,uu,vv),(x,yy,z,u,vv)],'f4');return c.vertex_array(prog,[(c.buffer(a.tobytes()),'3f 2f','pos','st')])
        self.people=page((-140,-150,SW+160,SH+110),-98.,self.girl,True)
        self.animal=page((734.7,655.,824.9,710.2),138.,self.bug)
        self.poses=[];images=[rgb(p) for p in SOURCES]
        for i,im in enumerate(images):
            rect=find_eye(images[0],im);patches=eyelids(im,rect);matte=separate(im,i==0);tex=texture((SW,SH),4,premult(matte).tobytes())
            if i==2:self.cuff=texture((SW,SH),4,premult(cuff_plate(im,matte)).tobytes())
            atlas=c.texture_array((rect[2],rect[3],4),3,b''.join(p.tobytes() for p in patches),alignment=1);atlas.repeat_x=atlas.repeat_y=False;atlas.filter=(gl.LINEAR,gl.LINEAR);self.poses.append((tex,atlas,rect))
        sprites=[premult(flea(i)) for i in range(24)];fh,fw=sprites[0].shape[:2];self.swim=c.texture_array((fw,fh,24),4,b''.join(x.tobytes() for x in sprites),alignment=1);self.swim.repeat_x=self.swim.repeat_y=False;self.swim.build_mipmaps();self.swim.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
    def draw(self,i,end=STOP,letters=True):
        t=i/FPS
        if not START<=t<STOP:raise ValueError('V6 pilot is defined only for 56.5–90.5 s')
        s=shot(t);c=self.c;self.ms.use();self.ms.clear(253/255,226/255,217/255,1.,depth=1.);c.enable(gl.DEPTH_TEST|gl.BLEND);c.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
        for prog in (self.solid,self.girl,self.bug):su(prog,focus=s.focus,dest=s.dest,travel=s.travel,roll=s.roll,zoom=s.zoom,localShift=(0.,0.),localScale=1.,pivot=(0.,0.),twist=0.)
        if not s.solo:
            tex,lids,rect=self.poses[s.pose];h,x,cu,br,bang,mouth,state=act(t,s);(self.cuff if s.name=='cuff' else tex).use(0);lids.use(1);su(self.girl,eyeRect=tuple(map(float,rect)),performance=(h,x,cu,br),smallAct=(bang,mouth),mouthAt=((1165.,513.) if s.pose==1 else (1139.,675.)),lid=state);self.people.render()
        if s.name!='glass lip':self.mesh['desk'].render()
        if s.name!='cuff':
            self.mesh['slide'].render();self.mesh['water'].render();pace,angle,phase=swimmer(t);self.swim.use(0);su(self.bug,localShift=pace,twist=angle,pivot=(775.,682.),cel=phase);self.animal.render()
        for at,length in [(68.27,.87),(68.57,.55),(86.67,.66)]:
            if at<=t<at+length:
                u=(t-at)/length;scale=(.16+1.33*u)*(1.-.09*ramp(u,.8,1.));su(self.solid,localScale=scale,pivot=(830.,667.8),localShift=(-3.9*u,2.5*u));self.mesh['ripple'].render()
        if s.scope:
            u=ramp(t,57.02,57.84);su(self.solid,localScale=1.,pivot=(0.,0.),localShift=(-125.-38.*u,44.-360.*u));self.mesh['scope'].render()
        c.disable(gl.DEPTH_TEST|gl.BLEND);c.copy_framebuffer(self.artf,self.ms);self.finalf.use();self.art.use(0);self.words.use(1)
        key,alpha,dx,*_=self.type.state43(t);im=self.type.paint6(key)
        if im is not None:self.words.write(im.tobytes())
        su(self.screen,opacity=(float(alpha) if letters else 0.),offset=float(dx));self.screenquad.render(vertices=3)
    def still(self,t,letters=True):
        self.draw(round(t*FPS),letters=letters);return Image.frombytes('RGB',(W,H),self.finalf.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
