"""Ten short additions on V8's camera stand. All artwork coordinates stay registered."""
import sys,math
from timeline81 import ROOT,SHOTS
sys.path[:0]=[str(ROOT/'v8full'),str(ROOT/'pilots78')]
from feature import Feature,ramp,u
from ink81 import Ink81,COMPOSITE81
from paper81 import layers

class PickupStand:
    def __init__(self,f,old):
        self.f=f;self.old=old;ims,self.registration=layers()
        self.tex={k:(f.upload(im),im.width/im.height) for k,im in ims.items()};self.shots=SHOTS
    def layer(self,k,x,y,width,*,pin=(.5,.5),z=0,ang=0,alpha=1.,warps=()):
        tex,asp=self.tex[k];self.f.layer(tex,(x,y),(width,width/asp),z,anchor=pin,angle=ang,alpha=alpha,warps=warps)
    def piece(self,k,x,y,w,pin,**kw):
        self.layer(k,x+(pin[0]-.5)*w,y+(pin[1]-.5)*w/self.tex[k][1],w,pin=pin,**kw)
    def frame(self,t,end):
        s=next((it for it in self.shots if it['start']<=t<it['end']),None)
        if s is None:return self.old.frame(t,end)
        k=s['id'];d=t-s['start'];v=ramp(t,s['start'],s['end']);q=math.floor(d*12+1e-6)/12.;si=math.sin;pi=math.pi;f=self.f;o=self.old;self.f.cam()
        if k=='focus':
            x=1394-14*v;y=533+7*v;w=1250+60*v;touch=ramp(q,.20,.97);settle=ramp(q,1.04,2.25);turn=.29*touch-.055*settle
            wps=[((.555,.426,.083,.102),(-.0032*touch,.0055*touch)),((.488,.296,.067,.086),(-.003*touch,-.0026*touch))]
            self.layer(k,x,y,w,warps=wps);self.piece('wheel',x,y,w,(.4718,.411),ang=turn);self.layer('rack',x,y,w,alpha=1-ramp(d,1.10,2.6))
            if d>1.1:o.ripple(x-.23*w,y+.135*w,w*.115,q,.47,.18*(1-ramp(d,2.3,3.4)))
        elif k=='enter':
            x,y,w=1376.,512.,705.;push=ramp(q,.05,1.20);catch=si(pi*ramp(q,.63,1.20));slip=ramp(q,1.28,2.66)
            o.draw('sill',1375,981,w=770,z=-70,alpha=.82);o.draw('window',1501,436,w=726,z=-180,alpha=.38)
            self.layer('enterBody',x+9-14*push+5*catch-13*slip,y-2*push+2*catch,w,warps=[((.49,.36,.16,.18),(.009*catch,-.004*push)),((.38,.16,.13,.13),(-.006*slip,.004*push))]);self.layer('jamb',x,y,w,ang=.002*catch)
        elif k=='reverse':
            x=1395-14*v;y=547+11*v;w=1156+70*v;breath=si(q*1.3)
            self.layer('through',x,y,w,warps=[((.658,.43,.23,.21),(-.003*ramp(q,.23,1.18),.0018*breath)),((.25,.25,.17,.3),(.0024*breath,0.))]);
            self.layer('meniscus',x-.9*breath,y+1.2*breath,w,warps=[((.64,.799,.30,.13),(.0038*si(q*2.4),.0041*breath))]);o.ripple(x+46,y+.13*w,w*.28,q,.60,.22)
        elif k=='book':
            x=1364-12*v;y=558.;w=1165+20*v;roll=ramp(q,.12,1.10);rebound=si(pi*ramp(q,1.10,1.72));corner=si(pi*ramp(q,.0,1.43))
            self.layer('bookBase',x,y,w,warps=[((.705,.12,.13,.16),(.003*corner,-.011*corner))]);self.piece('pencil81',x+2*(1-roll),y-18*(1-roll)-2.5*rebound,w,(.746,.641),ang=-.038*(1-roll)+.004*rebound)
        elif k in ('seats','returned'):
            # Exactly the same world-space camera and unaltered table pixels on both sides of the cut.
            self.layer(k,1347,528,1052)
            if k=='seats':o.bug(1128,411,31,q,.77,tilt=-.08,movement=.41)
        elif k=='scar':
            x=1338-6*v;y=556;w=1200+15*v;self.layer(k,x,y,w);o.draw('light',x-74+42*v,540,w=460,z=22,alpha=.10*si(pi*v))
        elif k=='stride':
            shift=ramp(d,.08,2.9);reach=ramp(q,.15,1.0);dip=si(pi*ramp(q,.5,2.1));x=1438-94*shift;y=546-10*dip;w=854+17*v
            o.draw('sill',1278,957,w=698,z=-70,alpha=.56);self.piece(k,x,y,w,(.50,.58),ang=-.011*reach+.012*ramp(q,1.36,2.83),warps=[((.17,.32,.20,.16),(-.008*reach,.003*reach)),((.74,.43,.20,.21),(.012*dip,-.006*dip)),((.80,.78,.22,.2),(.007*reach,-.005*dip))]);
        elif k=='scuff':
            # The intentional cuts at the calves go ABOVE the physical film frame; never float on paper.
            w=1375.;x=1387.;y=292.;skid=ramp(q,.06,.94);catch=ramp(q,.72,1.72);drag=si(pi*ramp(q,.80,2.55))
            o.draw('sill',1213,612,w=786,z=-90,alpha=.50);self.piece('farFoot',x-8*skid-21*catch,y-11+20*catch,w,(.694,.765),ang=.030*drag,warps=[((.80,.53,.18,.20),(-.005*catch,.004*drag))]);self.piece('nearFoot',x-31*skid+5*catch,y,w,(.104,.816),ang=-.028*skid+.017*catch,warps=[((.37,.79,.14,.07),(.009*drag,-.010*drag))])
        elif k=='leave':
            jamb=1254;edge=jamb+9;walk=ramp(d,.45,4.50);trail=si(pi*ramp(q,.88,3.95));x=1467-355*walk;y=528+4*si(q*4.1)*(1-ramp(d,3.5,4.2));w=408-32*walk
            o.draw('window',1460,421,w=756,z=-170,alpha=.34);o.draw('sill',1375,981,w=770,z=-70,alpha=.82)
            f.c.scissor=(edge,0,1920-edge,1080)
            try:
                self.layer('leave',x,y,w,warps=[((.57,.41,.28,.22),(.014*trail,.003*si(q*2))),((.52,.17,.19,.12),(.007*si(q*2.2),.002*trail))]);delay=ramp(d,2.03,2.84)*(1-ramp(d,3.24,4.12));width=w*(1+.015*delay)
                # The leading shoulder passes the *far* edge of the thick jamb first. Let the
                # oatmeal canvas pivot on its strap for a few extra exposures before it follows.
                if d>=2.0:self.layer('laggingBag',x+84*delay,y+2*delay,width,ang=.016*delay,alpha=ramp(d,2.0,2.27))
            finally:f.c.scissor=None
            self.layer('jambClean',jamb,513,705.,pin=(.566,.5))

class Film81(Feature):
    def __init__(self):
        super().__init__();self.letters=Ink81(8);self.set=PickupStand(self,self.set);self.pq.release();self.press.release()
        from feature import base
        self.press=self.c.program(vertex_shader=base.source('screen.vert'),fragment_shader=COMPOSITE81);self.pq=self.c.vertex_array(self.press,[]);u(self.press,scene=0,words=1)
