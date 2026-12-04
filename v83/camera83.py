"""Five new exposures on the V8.2 stand. The 60 Hz type is composed after this camera."""
import math,copy
from PIL import Image,ImageDraw
from project83 import FPS, N, SHOTS, select_frame
from camera82 import Film82, VERT, base, ramp, u
from letter82 import Letter82
from ink81 import TEXT, face
from paper83 import cel,specimen

EXPOSE='''#version 330
in vec2 st;out vec4 col;uniform sampler2D print;uniform int kind;uniform float beat,clock,travel;
float oval(vec2 p,vec2 c,vec2 r){vec2 v=(p-c)/r;return exp(-2.*dot(v,v));}
void main(){vec2 p=st;
 if(kind==0){ // Straightedge and its pushing finger translate together; slide is immobile.
   float split=mix(.583,.571,smoothstep(.62,.83,p.x));
   p.x-=travel*smoothstep(split-.001,split+.006,p.y)*smoothstep(.25,.37,p.x);}
 if(kind==1){ // Lift the pencil towards the sketch about the cuff; the name line is a separate print.
   float a=smoothstep(.57,.714,p.x)*(1.-smoothstep(.625,.785,p.y))*smoothstep(.29,.44,p.y);
   vec2 v=p-vec2(.903,.72);p-=a*beat*(vec2(-.014,-.010)+vec2(-v.y,v.x)*.092);
   p.y-=.0016*sin(clock*2.)*a;}
 if(kind==2){ // Stretch only the hanging bead, with its upper attachment pinned and air below.
   float w=exp(-pow((p.x-.425)/.024,2.))*(1.-smoothstep(.822,.855,p.y));
   p.y-=w*max(p.y-.708,0.)*(.24*beat+.017*sin(clock*2.1));}
 if(kind==3){ // The loose lock and its reflection move; her ear and the cuff contact do not shear.
   p.x-=.0046*sin(clock*2.1)*oval(p,vec2(.364,.685),vec2(.095,.15));
   float water=smoothstep(.836,.875,p.y);p.x-=water*.0027*sin(26.*p.y+clock*2.2);p.y-=water*.0018*sin(14.*p.x+clock*2.);}
 if(any(lessThan(p,vec2(0)))||any(greaterThan(p,vec2(1))))discard;
 vec4 c=texture(print,p);
 if(kind==4){ // Only a moving glint on the near end of the straightedge; no overlay on the room or letters.
   vec2 A=vec2(.185,.824),v=vec2(.536,-.318),across=vec2(.148,.046);vec2 g=inverse(mat2(v,across))*(p-A);
   float on=smoothstep(-.008,.008,g.x)*(1.-smoothstep(.39,.47,g.x))*smoothstep(0.,.13,g.y)*(1.-smoothstep(.82,1.,g.y));
   float band=exp(-pow((g.x+.056*g.y-mix(-.10,.50,travel))/.085,2.));
   c.rgb=mix(c.rgb,vec3(1.,.923,.705)*c.a,.54*band*on);}
 col=c;}
'''

class Letters83(Letter82):
    def page(self,key):
        if key[0]!='notice81':return super().page(key)
        if key==self.last:return None
        self.last=key;im=self.im=Image.new('RGBA',(1920,1080));d=ImageDraw.Draw(im)
        for f,s,x,y,txt,ink in TEXT['notice81']:
            d.text((x,y),txt.replace('V8.1','V8.3'),font=face(f,s),fill=ink,anchor='ls')
        d.line((106,516,159,515),fill='#a7bbb3',width=2);return im

def pose(k,v):
    return {'zero':(1361-10*v,527-7*v,1112+36*v),'name':(1352-21*v,531.,1100+53*v),
            'drop':(1367+7*v,485-14*v,1050+57*v),'listen':(1372-10*v,538+3*v,1090+54*v),
            'drawer':(1360-11*v,536+2*v,1050+24*v)}[k]

class DeskStand:
    def __init__(self,f,prior):
        self.f,self.prior=f,prior;self.old=prior.original.old
        self.small=copy.copy(self.old);self.small.tex=self.old.tex.copy()
        for key,img in zip(('shell','oars'),specimen()):self.small.tex[key]=(f.upload(img),img.width/img.height)
        self.p=f.c.program(vertex_shader=VERT,fragment_shader=EXPOSE);self.quad=f.c.vertex_array(self.p,[]);u(self.p,print=0)
        self.drawings={s['id']:tuple(f.upload(x) if x else None for x in cel(s['id'])) for s in SHOTS}
    def expose(self,texture,x,y,w,mode,clock,beat=0.,travel=0.):
        u(self.p,centre=(x,y),size=(w,w/1.5),turn=0.,kind=mode,clock=clock,beat=beat,travel=travel);texture.use(0);self.quad.render(vertices=6)
    def frame(self,t,end):
        # Old stand sometimes calls frame with arbitrary fractional seconds for inspection.
        s=next((s for s in SHOTS if s['start']<=t<s['end']),None)
        if s is None:return self.prior.frame(t,end)
        k=s['id'];d=t-s['start'];v=ramp(t,s['start'],s['end']);q=math.floor(12*d+1e-6)/12.;a,line=self.drawings[k];x,y,w=pose(k,v)
        if k=='zero':
            # The first stop puts the physical zero directly below the flea, not in the middle of the scale.
            go=ramp(q,.12,1.28);jump=ramp(q,2.54,2.97);late=ramp(q,3.29,4.36)
            travel=-.022*(1.-go)+.014*go+.011*late
            self.expose(a,x,y,w,0,q,travel=travel)
            self.f.cam();bx=.484+.031*jump;by=.515-.009*math.sin(math.pi*jump)
            self.small.bug(x+(bx-.5)*w,y+(by-.5)*w/1.5,w*.083,q,1.,tilt=-.09-.09*math.sin(math.pi*jump),movement=.13+.60*math.sin(math.pi*jump))
        elif k=='name':
            turn=ramp(q,3.13,4.45)
            self.expose(a,x,y,w,1,q,beat=turn);self.expose(line,x,y,w,5,q)
        elif k=='drop':
            self.expose(a,x,y,w,2,q,beat=ramp(q,.20,2.73))
        elif k=='listen':
            self.expose(a,x,y,w,3,q)
        else:
            self.expose(a,x,y,w,4,q,travel=ramp(d,.23,5.13))

class Film83(Film82):
    def __init__(self):
        super().__init__();self.set=DeskStand(self,self.set);self.letters=Letters83(8)
