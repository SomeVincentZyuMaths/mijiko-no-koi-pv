"""New exposures live only on this stand. The V8.1 stand remains available for A/B."""
import math
from functools import lru_cache
import cv2,numpy as np
from PIL import Image
from project82 import *
from letter82 import Letter82,AX,AY,AW,AH
from camera81 import Film81
from feature import base,gl,ramp,u
from cels8 import plate,lut

OVER='''#version 330
in vec2 uv;out vec4 color;uniform sampler2D scene,words,atlas;uniform float opacity,offset;uniform int card;uniform vec3 reveal;
uniform float active[8],chinese[8],sweep[8];
void main(){vec3 bg=texture(scene,uv).rgb;vec2 st=vec2(uv.x-offset/1920.,1.-uv.y);
 if(card==82){vec2 px=st*vec2(1920,1080)-vec2(80,184);if(any(lessThan(px,vec2(0)))||any(greaterThanEqual(px,vec2(736,690)))){color=vec4(bg,1);return;}
 vec4 a=texture(atlas,px/vec2(736,690));int id=int(texelFetch(atlas,ivec2(px),0).g*255.+.5)-1;if(id<0){color=vec4(bg,1);return;}
 int lane=id/8,id0=id%8;float w=lane==1?chinese[id0]:active[id0];vec3 ink=lane==0?vec3(45,72,84):lane==1?vec3(65,87,96):vec3(70,93,104);
 vec3 hot=lane==1?vec3(146,81,57):vec3(151,79,53);float fill=1.-smoothstep(sweep[id0]-.006,sweep[id0]+.006,a.b);
 float line=(lane!=1 && sweep[id0]>0.)?a.a*w*fill:0.;vec3 dst=mix(bg,mix(ink,hot,w)/255.,opacity*a.r);color=vec4(mix(dst,hot/255.,opacity*line),1);return;}
 float row=1.;if(card==81){row=st.y<521./1080.?reveal.x:(st.y<621./1080.?reveal.y:reveal.z);st.x-=(1.-row)*.0018;}
 vec4 tx=texture(words,st);color=vec4(mix(bg,tx.rgb,opacity*tx.a*row),1);}
'''
VERT='''#version 330
uniform vec2 centre,size;uniform float turn;out vec2 st;
void main(){vec2 vs[6]=vec2[](vec2(0,0),vec2(1,0),vec2(1,1),vec2(0,0),vec2(1,1),vec2(0,1));st=vs[gl_VertexID];vec2 q=(st-.5)*size;float c=cos(turn),s=sin(turn);vec2 p=centre+mat2(c,s,-s,c)*q;gl_Position=vec4((p/vec2(1920,1080)*2.-1.)*vec2(1,-1),0,1);}
'''
REFRACT='''#version 330
in vec2 st;out vec4 color;uniform sampler2D drawing;uniform int kind;uniform float time,waterY,opacity;
float pulse(float t,float decay){return t<=0.?0.:(1.-exp(-t*11.))*exp(-t*decay);}
void main(){vec2 p=st;float t=time;float z=st.y-waterY;float below=smoothstep(-.002,.026,z);float amplitude=0.;
 if(kind==1){float hit=pulse(t-.11,.93),echo=.34*pulse(t-1.04,1.1);amplitude=hit+echo;
   p.x+=below*(.052*hit*sin(39.*z-8.7*t)+.023*echo*sin(50.*z-7.*t+.8));p.y+=below*.012*amplitude*sin(27.*z-6.5*t+3.1*st.x);}
 if(kind==2){float hold=smoothstep(.26,1.3,t)*(1.-.26*smoothstep(1.48,2.60,t));vec2 v=(st-vec2(.62,.385))/vec2(.20,.12);p.y-=.009*exp(-2.*dot(v,v))*hold;
   p.x+=below*.0045*sin(18.*z+t*1.65);p.y+=below*.002*sin(16.*z+t*1.65);}
 if(kind==3||kind==4){p.x+=below*.0027*sin(t*1.32+20.*z);p.y+=below*.0017*sin(15.*z+t*1.55);}
 if(any(lessThan(p,vec2(0)))||any(greaterThan(p,vec2(1))))discard;
 color=texture(drawing,p)*opacity;}
'''
@lru_cache(None)
def art_image(k):
    src=ART/(k+'.png');im=Image.open(src).convert('RGBA');v=np.asarray(im);a=v[:,:,3]
    if (a<16).mean()>.065:
        q=v.copy();u8=q[:,:,:3];ix=((u8.astype('u2')+4)//8).astype('u1');q[:,:,:3]=np.uint8(np.clip(u8.astype('f4')+lut()[ix[:,:,0],ix[:,:,1],ix[:,:,2]],0,255));z=np.clip((a.astype('f4')-22)/210.,0,1);q[:,:,3]=np.uint8(z*z*(3.-2.*z)*255.+.5)
    else:q=plate(src)
    if k=='threshold':
        # Ivory plaster is not blushing skin. Leave the saturated gold slit/its reflection untouched.
        raw=v[:,:,:3].astype('f4');r,g,b=raw.transpose(2,0,1);m=(np.clip((r-g-5)/15,0,1)*(1-np.clip((g-b-26)/12,0,1))*np.clip((r-173)/30,0,1))[:,:,None]
        l=raw@np.float32([.27,.58,.15]);paper=np.clip((l[:,:,None]-208.)*.47+np.float32([236,237,228]),0,255);q[:,:,:3]=np.uint8(q[:,:,:3]*(1-m)+paper*m+.5)
    # Suppress isolated pinpricks of keyed matte, not the transparent islands in the instrument.
    mask=np.uint8(q[:,:,3]>55);n,l,stats,_=cv2.connectedComponentsWithStats(mask,connectivity=8);include=np.r_[False,stats[1:,4]>=16];q[:,:,3]*=cv2.dilate(include[l].astype('u1'),np.ones((5,5),'u1'));return Image.fromarray(q)

class WaterStand:
    def __init__(self,f,original):
        self.f=f;self.original=original;self.prog=f.c.program(vertex_shader=VERT,fragment_shader=REFRACT);self.quad=f.c.vertex_array(self.prog,[]);u(self.prog,drawing=0)
        self.sheets={k:(f.upload(art_image(k)),art_image(k).width/art_image(k).height) for k in [s['id'] for s in SHOTS]+['cuff']}
    def cel(self,k,x,y,w,t,kind,water=.70,angle=0.,alpha=1.):
        tex,aspect=self.sheets[k];u(self.prog,centre=(x,y),size=(w,w/aspect),time=t,waterY=water,kind=kind,turn=angle,opacity=alpha);tex.use(0);self.quad.render(vertices=6)
    @staticmethod
    def door_pose(t):
        v=ramp(t,45.55,48.55);return (1378.-10*v,512.-2*v,699.+9*v)
    def frame(self,t,end):
        if 45.55<=t<48.55:
            v=ramp(t,45.55,48.55);d=t-45.55;q=math.floor(d*12)/12;catch=math.sin(math.pi*ramp(q,.32,1.18));x,y,w=self.door_pose(t);f=self.f;o=self.original.old;f.cam()
            o.draw('window',1505-28*v,438-3*v,w=721+10*v,z=-180,alpha=.38);o.draw('sill',1372+8*v,981,w=770,z=-70,alpha=.82)
            # A single registered foreground; the tiny hair warp is far from all bag/jamb contacts.
            self.original.layer('enter',x,y,w,warps=[((.282,.148,.090,.078),(-.0045*catch,.0021*catch))]);return
        for s in SHOTS:
            if not s['start']<=t<s['end']:continue
            k=s['id'];d=t-s['start'];v=ramp(t,s['start'],s['end']);q=math.floor(d*12.+1.e-7)/12.
            if k=='arch':self.cel(k,1378-19*v,549-7*v,1150+69*v,d,3,.74,-.005+.008*v)
            elif k=='pane':self.cel(k,1352,540,1140,d,1,.728)
            elif k=='lid':self.cel(k,1382-16*v,539+5*v,1137+58*v,d,2,.715,-.004+.004*v)
            else:
                self.cel(k,1347,542,1155,d,4,.705);lift=ramp(d,.55,2.60);away=ramp(d,1.06,3.60);breathe=math.sin(1.6*q)*(1-lift)
                # The cropped end of this forearm ALWAYS stays beyond the right edge. Fingers leave last.
                self.cel('cuff',1552+852*away,539-141*lift-22*away+1.3*breathe,1090-43*lift,d,0,1.,-.025-.105*lift)
            return
        self.original.frame(t,end)

class Film82(Film81):
    def __init__(self):
        super().__init__();self.original=self.set;self.set=WaterStand(self,self.original);self.letters=Letter82(8);self.idx=None;self.pq.release();self.press.release()
        self.press=self.c.program(vertex_shader=base.source('screen.vert'),fragment_shader=OVER);self.pq=self.c.vertex_array(self.press,[]);self.atlas_tex=self.tex((AW,AH));u(self.press,scene=0,words=1,atlas=2)
    def scene(self,t,stand=None):
        c=self.c;self.artf.use();c.disable(gl.BLEND|gl.DEPTH_TEST);self.bgq.render(vertices=3);c.enable(gl.BLEND);c.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);(stand or self.set).frame(t,self.end);c.disable(gl.BLEND)
    def draw(self,i,letters=True):
        if not 0<=i<N:raise ValueError(i)
        t=i/FPS;self.scene(t);key,op,dx,_,card,rows=self.letters.state43(t)
        if key[0]=='lyric':
            idx=key[1];card=82
            if idx!=self.idx:self.atlas_tex.write(self.letters.atlas(idx));self.idx=idx
            w,c,s=self.letters.envelopes(idx,t);u(self.press,active=w,chinese=c,sweep=s)
        elif key[0]!='blank':
            im=self.letters.page(key)
            if im is not None:self.words.write(im.tobytes())
        self.finalf.use();self.art.use(0);self.words.use(1);self.atlas_tex.use(2);u(self.press,opacity=op if letters else 0.,offset=dx,card=card,reveal=rows);self.pq.render(vertices=3)

