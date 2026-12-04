"""Full V8 camera stand. Original 40 s are performed by the unchanged pilot stand."""
import math,sys
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(ROOT/'pilots78'))
from stage import Film,Letters,base,gl,u,ramp,ease,W,H,FPS,START,STOP
from separations import cel,ink_layers,locked_files,lid_patch,swimmer_layers
from score8 import shot
from litho7 import drawing,p,circ,lines

def mix(a,b,k):return a+(b-a)*k
def damp(t,rate,hz):return 0. if t<0 else math.sin(t*hz)*math.exp(-t*rate)

class Ink(Letters):
    def page(self,key):
        if key[0] in ('lyric','blank'):return super().page(key)
        if key==self.last:return None
        self.last=key;self.traces=[];im=self.im=Image.new('RGBA',(W,H));d=self.d=ImageDraw.Draw(im)
        dark='#304d59';mid='#526c73';soft='#71827f';accent='#ac9367';x=104
        def line(y,short=73):d.line((x+2,y,x+short,y-1),fill='#abbbb4',width=2)
        def text(x,y,t,face,size,col):d.text((x,y),t,font=base.cn(size) if face=='cn' else base.font(face,size),fill=col,anchor='ls')
        if key==('title',):
            text(x+3,365,'いよわ',self.j,38,mid);line(401,54)
            text(x,533,'ミジ子の恋','Title4',106,dark);text(x+3,609,'溞子的爱恋','cn',45,mid)
            text(x+3,710,'歌声',self.j,29,soft);text(x+94,710,'役ついな',self.j,41,dark)
        elif key==('author',):
            for i,role in enumerate(('Lyricist:','Composer:','Producer:')):
                y=414+i*109;text(x+2,y,role,'pal',43,mid);text(x+267,y,'Iyowa','pal',63,dark)
        elif key==('translation',):
            text(x+2,383,'Translation','pal',34,mid);line(420,45);text(x,506,'中文译词','cn',50,dark)
            text(x+1,591,'gurantouw','pal',64,dark);text(x+3,665,'日文、译词、罗马音沿用网易云歌词。','cn',28,mid)
        elif key==('notice',):
            text(x+2,373,'V8   /   After the bell','pal',30,mid);line(414,50)
            text(x,515,'把话藏进袖口','cn',64,dark);text(x+2,610,'非官方二创 · 娱乐性质 · 非盈利','cn',36,mid)
            text(x+2,673,'如有侵权，请联系作品发布者处理。','cn',29,mid)
        else:raise ValueError(key)
        return im

COMPOSITE='''#version 330
in vec2 uv;out vec4 result;uniform sampler2D scene,words;uniform float opacity,offset;uniform int card;uniform vec3 reveal;
void main(){vec2 p=vec2(uv.x-offset/1920.,1.-uv.y);float row=1.;
 if(card==1 && p.y>.604)row=reveal.x;
 if(card==2){row=p.y<.421?reveal.x:(p.y<.527?reveal.y:reveal.z);p.x-=(row-1.)*.003;}
 vec4 c=texture(words,p);result=vec4(mix(texture(scene,uv).rgb,c.rgb,opacity*c.a*row),1.);}
'''

class Scene:
    def __init__(self,f,pilot):
        self.f=f;self.pilot=pilot;assets=ink_layers()
        for key in locked_files():assets[key.split('-')[0]]=cel(key)
        assets['shut']=lid_patch(assets['12'],assets.pop('25'));assets['shell'],assets['oars']=swimmer_layers(assets['10'])
        # Independent cel for the last motion of the bag: attachment eye is at (0.5,0).
        assets['charm']=drawing(66,134,p('M33 3 Q32 15 36 31 T32 64',s='#85928b',w=1.55)+p('M33 62 Q28 60 27 66 Q27 72 32 73 Q38 72 37 66 Q37 62 33 62Z','#d8d3b6','#8a948b',1.1)+p('M32 74 C17 73 13 92 23 99 Q14 110 21 119 C30 133 51 122 48 108 Q47 103 42 100 C51 84 43 74 32 74Z','#f5d992','#9b916c',1.8)+p('M24 82 Q21 85 21 89',s='#fff3bf',w=1.8),4)
        assets['tearlet']=drawing(34,48,p('M18 5 C20 16 28 22 26 30 C24 41 10 40 8 31 Q6 23 18 5Z','#e5f2ef','#86a7ad',1.6)+p('M13 29 Q12 33 15 34',s='#fff',w=2.2),3)
        assets['light']=drawing(420,360,p('M116 22 L122 21 L321 334 L311 334Z','#dce9e1',o=.65)+p('M141 21 L143 20 L340 324 L337 325Z','#eae8d2',o=.8),2)
        self.tex={k:(f.upload(im),im.width/im.height) for k,im in assets.items()}

    def draw(self,name,x,y,*,w=None,h=None,z=0.,ang=0.,anchor=(.5,.5),alpha=1.,warps=()):
        texture,asp=self.tex[name];w=h*asp if w is None else w;h=w/asp if h is None else h
        self.f.layer(texture,(x,y),(w,h),z,anchor=anchor,angle=ang,alpha=alpha,warps=warps)

    def bug(self,x,y,w,q,alpha=1.,tilt=0.,movement=1.):
        s=math.sin(q*3.1+1); push=(max(0.,math.sin(q*4.3))**4)*movement
        a=tilt+s*.012*movement;cx=x+5*s*movement;cy=y-5*push
        self.draw('shell',cx,cy,w=w,z=46,ang=a,alpha=alpha,warps=[((.88,.77,.14,.12),(0.,-.006*s))])
        pivot=(.316,.485);px=(pivot[0]-.5)*w;py=(pivot[1]-.5)*w/self.tex['10'][1];co,si=math.cos(a),math.sin(a)
        self.draw('oars',cx+co*px-si*py,cy+si*px+co*py,w=w,z=46,anchor=pivot,ang=a-.142*push+.028*math.sin(q*4.3-.55)*movement,alpha=alpha,
                  warps=[((.12,.16,.19,.24),(-.008*push,.015*push))])

    def actress(self,cel,x,y,h,q,anchor=(.50,1.),*,ang=0.,act=0.,z=0,alpha=1.):
        breath=math.sin(q*1.62+.6);lag=math.sin(q*1.62-.24);hair=math.sin(q*1.24+.18)
        if cel=='07':warps=[((.51,.15,.35,.13),(breath*.0015,breath*.0018)),((.70,.17,.16,.08),(.004*hair,.002*lag)),((.77,.43,.23,.14),(.005*lag,.002*breath)),((.77,.87,.16,.1),(.005*act,-.005*act))]
        elif cel=='11':warps=[((.115,.585,.135,.2),(-.013*act,-.004*act)),((.63,.645,.13,.20),(.009*act,.003*act)),((.82,.23,.16,.16),(.004*hair,breath*.002)),((.52,.78,.26,.25),(0.,breath*.0022))]
        elif cel=='12':warps=[((.31,.76,.22,.22),(.002*breath,-.009*act)),((.84,.40,.15,.14),(.005*hair,.002*lag)),((.5,.84,.22,.2),(0.,breath*.0023))]
        else:warps=[((.83,.36,.15,.14),(.004*hair,.002*lag)),((.52,.87,.22,.18),(0.,breath*.0022))]
        # Pairs of 12 fps drawings, not an iris stretch or a dark mask across the bangs.
        if cel=='12' and any(0<=q-t0<dur for t0,dur in ((55.75,.17),(69.75,.17),(73.75,.16),(85.90,.26),(107.50,.17),(110.50,.17),(148.58,.17),(166.20,.25))):cel='shut'
        self.draw(cel,x,y,h=h,z=z,ang=ang,alpha=alpha,anchor=anchor,warps=warps)

    def glass(self,x,y,w,q,wet,angle=0.):
        # Register all three layers to the evaporated ring measured in the actual cel.
        self.draw('21',x,y,w=w,z=-22,ang=angle); hh=w/self.tex['21'][1];px=-.183*w;py=.156*hh;c,s=math.cos(angle),math.sin(angle);cx=x+px*c-py*s;cy=y+px*s+py*c
        if wet>0:
            self.draw('bubble',cx,cy,w=w*.177,z=7,ang=-.37+angle,alpha=.92*wet)
            self.bug(cx-1.2,cy+.6,w*.094,q,wet,tilt=-.30+angle,movement=.49)

    def ripple(self,x,y,w,q,phase=0.,strength=.76):
        u=(q*.36+phase)%1.;self.draw('ripple',x,y,w=w*(.70+.42*u),z=-25,alpha=strength*math.sin(u*math.pi)**1.3,ang=-.10)

    def bench(self,x,y,w,window=True,alpha=1.):
        if window:self.draw('window',x+43,y-w*.32,w=w*.90,z=-200,alpha=.63*alpha,ang=.012)
        self.draw('08',x,y,w=w,z=-64,alpha=alpha)

    def clock(self,x,y,w,t,q,kind,scale=1.):
        # The escapement stutters three times, locks, and only then does the *whole case* fall.
        tt=min(q,127.08);ticks=math.floor(tt*2);minute=2.25+ticks*.0048;hour=5.64+ticks*.00041;sweep=(ticks%60)*math.tau/60
        if t>=127.08:
            jitter=sum(damp(q-tt0,6.2,30.)*.14 for tt0 in (127.10,127.49,128.38));sweep+=jitter
        roll=0.
        if kind=='fall':
            fall=ramp(t,130.04,131.13);x-=76*fall;y+=880*fall;roll=-.62*fall;minute-=.14*fall
        self.draw('dial',x,y,w=w,z=-2,ang=roll)
        for key,theta in [('hour',hour),('minute',minute),('sweep',sweep)]:self.draw(key,x,y,w=w,z=4,ang=theta+roll)
        self.draw('rivet',x,y,w=w*.042,z=8)

    def book(self,x,y,w,q,leaf=0.,pen=True):
        self.draw('book',x,y,w=w,z=-28);v=leaf
        if v>0:
            # One curled leaf rises and turns around the sewn spine, not a crossfade between pages.
            self.draw('leaf',x-.025*w,y+.002*w,w=w*max(.025,abs(math.cos(v*math.pi))),h=w*250/430,z=14,anchor=(.475,.5),ang=-.018*math.sin(v*math.pi),alpha=math.sin(v*math.pi)**.64)
        if pen:self.draw('pencil',x+.052*w,y+.224*w,w=w*.42,z=30,ang=-.085-.012*math.sin(q*1.2))

    def frame(self,t,end):
        if START<=t<STOP:self.pilot.frame(t-START);return
        (a,k,s0,s1,x0,x1),b=shot(t,end);dt=t-a;q=math.floor(t*12+1e-6)/12.;d=q-a;v=ramp(t,a,b);scale=mix(s0,s1,v);x=mix(x0,x1,v)
        f=self.f;slow=math.sin(q*1.28);turn=.035*math.sin((t-a)*.45+.1);roll=.004*math.sin(t*.52)
        if k in ('door','step','enter','room','lab','empty','twoseats','lastroom'):turn=.09*(v-.47);roll=0.
        f.cam(turn=turn,roll=roll)
        if k in ('wet','glassair','leak','evaporate','trace'):
            wet=(1. if k in ('wet','glassair') else 1.-ramp(t,a+.15,b-.25) if k in ('leak','evaporate') else 0.)
            if k in ('wet','glassair'):self.draw('light',x,485,w=scale*.92,z=-145,alpha=.33)
            self.glass(x,548+7*math.sin(dt*.28),scale,q,wet,(-.06+.08*v) if k!='trace' else -.07)
            if k=='glassair':self.ripple(x-100,680,221,q,.26,.45)
        elif k in ('across','observe2','eyewet'):
            # Shot / countershot: a tiny live body on the other side of her gaze. Keep the cuff just below it.
            if k=='observe2':
                self.actress('12',x+30,1120,scale,q,ang=-.027,act=1-ramp(t,a+.15,b-.1));self.bug(x-397,544,108,q,tilt=.08)
            elif k=='across':
                # Three returns to the same physical eyeline: an insert, the whole horizontal pose, then a nearer reply.
                w=(1770+110*v) if a<10 else (1075+60*v) if a<75 else (1525+65*v)
                eye=(.157,.637);ex=(1322-28*v) if a<10 else (1069+8*v) if a<75 else (1262-18*v);ey=525 if a<10 else 532
                dx=217 if a<10 else 192 if a<75 else 234
                self.draw('sill',ex+360,ey+(.958-eye[1])*w/self.tex['26'][1]+1,w=w*1.03,z=-105,alpha=.78)
                self.draw('26',ex,ey,w=w,z=-3,anchor=eye,warps=[((.185,.408,.18,.40),(0.,.0027*slow)),((.43,.30,.10,.22),(.0028*slow,.0015)),((.14,.79,.19,.16),(-.003*ramp(t,a+.1,a+.62),0.))])
                self.ripple(ex-dx,ey+32,216,q,.23,.65);self.bug(ex-dx,ey+2.2*slow,97 if a<75 else 78,q,tilt=.04)
            else:
                key='17' if k=='eyewet' else '12';self.actress(key,x+82,1130,scale,q,anchor=(.52,.95),ang=-.025+.010*v,act=ramp(t,a,a+.55))
                eye_y=1130+(.55-.95)*scale if key=='17' else 1130+(.48-.95)*scale
                self.bug(x-382,eye_y+6*slow,117 if k=='across' else 77,q,tilt=.06)
                self.ripple(x-378,eye_y+30,236,q,.2,.47)
        elif k in ('enter','door','step','footfall','part'):
            ground=970 if k!='step' else 947
            if k!='part':self.draw('window',x+136,486,w=850 if k in ('step','enter') else 663,z=-250,alpha=.61)
            elif k=='part':self.bench(x+240,636,812,False,.93)
            xx=x-(113 if k in ('footfall','part') else 0)
            self.draw('sill',xx,ground-4,w=518,z=-88,alpha=.71)
            self.actress('07',xx,ground,scale,q,anchor=(.48,.983),ang=-.012+.012*v,act=ramp(t,a+.18,a+1.18),z=18,alpha=(1.-ramp(t,a+1.60,b-.28)) if k=='part' else 1.)
            if k=='door':self.draw('sill',xx+252,876,w=658,z=120,ang=-.048,alpha=.5)
        elif k in ('room','lab','twoseats','empty','lastroom'):
            yy=622 if k=='lab' else 590
            if k=='lab':self.draw('window',x+90,242,w=850,z=-185,alpha=.62)
            self.bench(x,yy,scale,k!='lab')
            if k in ('room','twoseats'):self.bug(x-scale*.19,yy-scale*.16,48 if k=='twoseats' else 40,q,.89,tilt=-.12,movement=.35)
            if k=='empty':self.draw('light',x-35,445,w=scale*.62,z=48,alpha=.32*(1-v))
        elif k in ('swim','surface'):
            self.ripple(x+24,595,scale*1.36,q,.17);self.ripple(x-48,512,scale*.98,q,.63,.42)
            self.bug(x,524-16*math.sin(.53*d),scale,q,tilt=-.08+.08*v,movement=1.)
        elif k in ('measure','fingers','cuff','retort','listen','quiet','tear'):
            if k in ('measure','fingers'):
                # Counterpressure in the two hands pulls opposite ways while the centre of the drawing stays still.
                by=1124 if k=='measure' else 550;anc=(.50,1.) if k=='measure' else (.42,.62)
                self.actress('11',x,by,scale,q,anc,act=ramp(t,a+.1,a+1.15)*(1-.35*v),ang=-.006+.008*v)
            elif k=='tear':
                self.actress('17',x,461,scale,q,(.49,.574),ang=0.);delta=ramp(q,a+.49,a+1.88)
                self.draw('tearlet',x+(.485-.49)*scale*self.tex['17'][1],461+(.617-.574)*scale+7*delta,w=12+5*delta,z=9,alpha=.83*ramp(t,a+.13,a+.72))
            elif k=='quiet':
                part=self.pilot.art[0];ww=scale/1.5
                for tex in (part['main'][0],part['charm'],part['near']):
                    if tex is not None:f.layer(tex,(x,557),(ww,scale),0)
            else:
                sh=-.04 if k=='listen' else -.006;self.actress('12',x,1135,scale,q,(.53,.98),ang=sh*(.4+.6*v),act=.5+.5*math.sin(d*1.6-.9))
        elif k in ('observe','gap'):
            if k=='observe':self.glass(x+30,600,scale,q,1.,-.15);self.ripple(x-109,695,185,q,.29,.52)
            else:self.bug(x,520,scale*.41,q,tilt=.05,movement=.43);self.ripple(x,604,scale*.48,q,.23,.80)
        elif k=='shoe':
            # Insert is framed about the lifted heel, not a scaled-down floating bust.
            self.draw('sill',x-16,798,w=920,z=-85,ang=-.013);self.actress('07',x,783,scale,q,(.54,.956),ang=-.032+.021*v,act=math.sin(d*1.3),z=0)
        elif k in ('entrybook','leaf','colophon'):
            leaf=ramp(t,a+.60,b-.30) if k=='leaf' else (ramp(t,a+3.5,a+6.9) if k=='entrybook' else 0.)
            self.book(x,566,scale,q,leaf,True)
        elif k in ('time','stop','fall','afterbell'):
            if k=='afterbell':
                self.draw('charm',x,256,h=scale*.63,z=8,anchor=(.5,.02),ang=.09*damp(d+.35,.54,4.1));self.draw('sill',x-12,227,w=scale*.49,z=-59,ang=.008,alpha=.45)
            else:
                self.clock(x,494,scale,t,q,k)
                if k=='fall' and d>.87:self.draw('thread',x,358,w=552,z=-55,ang=.36,alpha=ramp(t,a+.87,a+1.37)*(1-.70*v))
        elif k=='swing':
            self.draw('charm',x,120,h=scale*.62,z=5,anchor=(.5,.008),ang=.15*damp(d, .33,3.27)-.028);self.draw('sill',x-69,105,w=520,z=-72,alpha=.56)
        elif k=='memory':
            self.book(x,584,scale,q,ramp(t,a+.71,b-.40));self.bug(x+scale*.235,565-.20*scale*v,scale*.09,q,(1-ramp(t,a+1.0,b-.4))*.72,movement=.65)
        else:raise KeyError(k)

class Feature(Film):
    def __init__(self):
        super().__init__(8);self.letters=Ink(8);self.set=Scene(self,self.set);c=self.c
        self.pq.release();self.press.release();self.press=c.program(vertex_shader=base.source('screen.vert'),fragment_shader=COMPOSITE);self.pq=c.vertex_array(self.press,[]);u(self.press,scene=0,words=1)
        self.end=float(base.probe(base.AUDIO)['format']['duration']);self.frames=math.ceil(self.end*FPS)
    def draw(self,i,letters=True):
        if not 0<=i<self.frames:raise ValueError(i)
        t=i/FPS;c=self.c;self.artf.use();c.disable(gl.BLEND|gl.DEPTH_TEST);self.bgq.render(vertices=3);c.enable(gl.BLEND);c.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);self.set.frame(t,self.end);c.disable(gl.BLEND)
        key,op,dx,_,card,reveal=self.letters.state43(t);im=self.letters.page(key)
        if im is not None:self.words.write(im.tobytes())
        self.finalf.use();self.art.use(0);self.words.use(1);u(self.press,opacity=op if letters else 0.,offset=dx,card=card,reveal=reveal);self.pq.render(vertices=3)
