"""V4.3 / two optical layers. Old V4.1A geometry, cameras and releases remain available."""
from pathlib import Path
from bisect import bisect_right
import sys
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/'daylight'))
import full_daylight as base
from full_daylight import gl, np, setu, source, SHF, PACK, sun_matrix, camera, Shot, MACRO, ramp, W, H, FPS
from type43 import Press
from geometry import Millwork

def file(n):return (HERE/n).read_text('ascii')
class Film43:
    nv12=base.Study.nv12
    def __init__(self):
        self.type=Press();self.c=c=gl.create_standalone_context(require=330);c.depth_func='<=';size=(W,H)
        def rgba():
            q=c.texture(size,4);q.filter=(gl.LINEAR,gl.LINEAR);q.repeat_x=q.repeat_y=False;return q
        self.art=rgba();self.final=rgba();self.words=rgba();self.back=rgba();self.artf=c.framebuffer([self.art]);self.finalf=c.framebuffer([self.final]);self.backf=c.framebuffer([self.back]);self.ms=c.framebuffer([c.renderbuffer(size,4,samples=4)],c.depth_renderbuffer(size,samples=4));self.packed=c.simple_framebuffer((W//4,H*3//2),components=4)
        vert=source('screen.vert');self.screen=c.program(vertex_shader=vert,fragment_shader=file('press.frag'));self.quad=c.vertex_array(self.screen,[]);setu(self.screen,art=0,words=1);self.pack=c.program(vertex_shader=vert,fragment_shader=PACK);self.pquad=c.vertex_array(self.pack,[]);setu(self.pack,picture=0,wh=size)
        linen=(base.HERE/'linen.glsl').read_text('ascii');vert='#version 330\nin vec3 pos,normal;in float material,variation;uniform float tim;uniform mat4 vp;out vec3 world,N;out vec2 fabric;flat out int m;out float var,dist;\n'+linen+'''void main(){m=int(material+.1);world=pos;N=normal;var=variation;fabric=vec2(0);if(m==9){fabric=pos.xy;world=linen(pos,tim);vec3 du=linen(pos+vec3(.0005,0,0),tim)-linen(pos-vec3(.0005,0,0),tim);vec3 dv=linen(pos+vec3(0,.0005,0),tim)-linen(pos-vec3(0,.0005,0),tim);N=normalize(cross(dv,du));}gl_Position=vp*vec4(world,1);dist=gl_Position.w;}'''
        self.model=c.program(vertex_shader=vert,fragment_shader=file('light.frag'));self.light=c.program(vertex_shader='#version 330\nin vec3 pos;in float material;uniform mat4 sunvp;uniform float tim;flat out int m;\n'+linen+'void main(){m=int(material+.1);gl_Position=sunvp*vec4(m==9?linen(pos,tim):pos,1.);}',fragment_shader=SHF);setu(self.model,shade=2,behind=3,clothShade=4)
        self.shadow=[];self.shf=[]
        for side in (2048,1536):
            z=c.depth_texture((side,side));z.compare_func='';z.repeat_x=z.repeat_y=False;self.shadow.append(z);self.shf.append(c.framebuffer(depth_attachment=z))
        self.mesh=[];self.casters=[];whole=base.classroom(Millwork);cloth=whole[:,6]==9
        for data in [whole[~cloth],base.room.slide(Millwork),whole[cloth]]:
            buf=c.buffer(data.tobytes());self.mesh.append(c.vertex_array(self.model,[(buf,'3f 3f 1f 1f','pos','normal','material','variation')]));self.casters.append(c.vertex_array(self.light,[(buf,'3f 12x 1f 4x','pos','material')]))
        self.shadow_mode=None;self.wind=None
    def draw(self,i,end):
        t=i/FPS;c=self.c;key,alpha,dx,wash,card,reveal=self.type.state43(t);im=self.type.paint(key)
        if im is not None:self.words.write(im.tobytes())
        # Same lenses and paths as the previous edition. Hold the window a beat longer
        # during the author card; even the previous edition's room remains recognisable.
        ct=min(t,100.99999) if 101<=t<102.2 else t;ix=bisect_right(base.BEG,ct)-1;a,n=base.CUT[ix];b=base.BEG[ix+1] if ix+1<len(base.BEG) else end;u=(ct-a)/(b-a);si=ix
        if n=='edge' and a in (57.63,180.24):ct=57.63+t-a;si=1
        if n=='clockhold':n='clock';u=1.;ct=127.08
        if n=='hold':n='edge';u=1.;ct=202.78;si=ix-1
        if n=='rest':n='table';u=1.;ct=258.5
        if n=='confess':ct=t-a;si=0
        s=Shot(si,a,b,n,'L',0,u);vp,eye,dist=camera(4,s,ct);m=int(n in MACRO);sm=sun_matrix(m);c.enable(gl.DEPTH_TEST);self.light['sunvp'].write(sm);setu(self.light,tim=t)
        if m!=self.shadow_mode:
            self.shf[0].use();self.shf[0].clear(depth=1.);self.casters[m].render();self.shadow_mode=m
        wind=i if any(g<=t<=g+7 for g in (86,139,228)) else -1
        if not m and self.wind!=wind:
            self.shf[1].use();self.shf[1].clear(depth=1.);self.casters[2].render();self.wind=wind
        self.ms.use();self.ms.clear(.957,.951,.933,1.,depth=1.);self.shadow[0].use(2);self.shadow[1].use(4);self.back.use(3);self.model['vp'].write(vp.T.copy().tobytes());self.model['sunvp'].write(sm);setu(self.model,tim=t,eye=tuple(eye),macro=m);self.mesh[m].render()
        if not m:
            c.copy_framebuffer(self.backf,self.ms);self.ms.use();self.back.use(3);self.mesh[2].render()
        c.disable(gl.DEPTH_TEST);c.copy_framebuffer(self.artf,self.ms);self.finalf.use();self.art.use(0);self.words.use(1);setu(self.screen,focus=float(dist+(1-ramp(t,a,a+.76))*(1.9 if n=='small' else 0.)),alpha=alpha,dx=dx,wash=wash,card=card,reveal=reveal,fade=1-ramp(t,end-2.,end-1/FPS));self.quad.render(vertices=3)
