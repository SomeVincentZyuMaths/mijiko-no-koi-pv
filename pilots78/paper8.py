"""V8: pencil-cel acting at 12 fps within a 60 fps multiplane camera and type track."""
import math
from stage import curve,ramp
from cels8 import prepare
from litho7 import drawing,lines,p

def uv(x,y):return (x/380,y/570)
def blink(t):return int(math.floor(t*12+.00001) in (57,58,121,122,238,239,305,306))
def pose(t):
    # width of source plate on the stage, anchor within plate, projected anchor. Cuts, not crossfades between drawings.
    if t<2.70:return 0,curve(t,[(0,690),(1.8,700),(2.7,733)]),(.50,.5),(1370,546),'wide'
    if t<5.87:return 1,curve(t,[(2.7,1080),(3.18,1080),(5.87,1115)]),uv(155,223),(1368,426),'eyes'
    if t<9.72:return 0,curve(t,[(5.87,1300),(9.72,1385)]),uv(146,250),(1397,520),'clasp'
    if t<13.17:return 1,curve(t,[(9.72,1070),(13.17,1020)]),uv(154,238),(1373,448),'brow'
    if t<17.64:return 0,curve(t,[(13.17,598),(15.1,598),(17.64,627)]),(.50,.50),(1394,563),'small'
    if t<20.59:return 1,curve(t,[(17.64,1180),(18.5,1200),(20.59,1190)]),uv(155,220),(1382,446),'brow'
    if t<23.65:return 0,curve(t,[(20.59,940),(23.65,1060)]),uv(120,223),(1301,497),'clasp'
    if t<26.54:return 1,curve(t,[(23.65,1220),(26.54,1320)]),uv(94,293),(1280,570),'thread'
    if t<27.64:return 2,1100,uv(123,164),(1350,457),'reply'
    if t<30.86:return 3,curve(t,[(27.64,1560),(30.86,1615)]),(.50,.5),(1445,764),'palm'
    if t<34.06:return 2,curve(t,[(30.86,1110),(34.06,1040)]),uv(129,181),(1353,441),'reply'
    return 2,690,(.50,.5),(1370,546),'wide'

class Paper:
    def __init__(self,film):
        self.f=film;self.art=[prepare(film,i) for i in range(4)]
        # Sparse contact marks under the shoes, not a studio drop shadow or a decorative layout.
        s=p('M9 33 Q54 25 111 26 Q129 28 157 26 Q196 22 230 27 Q197 30 174 30 Q151 32 128 30 Q92 32 63 31Z','#d2dad3',o=.72)
        s+=lines(['M16 35 Q37 32 51 33','M85 33 Q112 31 126 33','M167 31 Q194 30 209 30'],'#83999a',1.2,.69);self.ground=film.upload(drawing(245,60,s,2))
    def frame(self,t):
        f=self.f; q=math.floor(t*12+.00001)/12;n,w,anchor,at,shot=pose(t);a=self.art[n];is_wide=shot in ('wide','small');h=w*(2/3 if n==3 else 1.5)
        turn={'eyes':.022,'small':-.035,'clasp':-.034,'brow':-.017,'thread':.026,'reply':-.028,'palm':.033,'wide':0.}[shot];turn*=.70+.30*math.sin(t*.38);roll=.008*math.sin(t*.34) if not is_wide else 0.
        f.cam(turn=turn,roll=roll)
        if is_wide:
            gx=at[0]+(.39-anchor[0])*w;gy=at[1]+(.947-anchor[1])*h;f.layer(self.ground,(gx,gy+1),(w*.53,w*.13),-75)
        if n==3:
            # This shot actually contains negative space, rather than hiding touching fingers with a dissolve.
            u=ramp(q,27.64,29.52);f.layer(a['main'][0],at,(w,h),-15,anchor=anchor)
            f.layer(a['near'],(at[0]-3*u,at[1]+9*u),(w,h),26,anchor=anchor,warps=[((.40,.68,.23,.20),(-.004*u,.006*u))]);return
        breath=math.sin(q*1.54+.8)*.0021; flinch=ramp(q,17.64,18.02)*(1-ramp(q,18.45,19.0));tight=ramp(q,5.87,7.0)*(1-ramp(q,11.15,13.17));letgo=ramp(q,26.54,27.46)
        st=blink(t) if n==1 else 0
        if n==1 and 2.7<=t<3.02:st=2
        if n==1:head=(.43,.32,.34,.28);tail=(.84,.29,.16,.19);brow=(.54,.350,.11,.054);sleeve=(.64,.62,.24,.21)
        else:head=(.34,.24,.27,.21);tail=(.63,.23,.14,.14);brow=(.40,.267,.095,.040);sleeve=(.48,.46,.16,.11)
        settle=(ramp(q,3.04,3.62)*(1-ramp(q,5.25,5.8)) if n==1 else 0.)
        warps=[(head,(breath*.28,-.0042*settle+breath*.40)),(tail,(.004*math.sin(q*1.11+.49),breath*.8)),(brow,(0,.0085*flinch)),(sleeve,(-.002*tight,.0015*math.sin(q*1.5)))]
        fade=ramp(q,23.65,25.95) if shot=='thread' else 0.;zone=(.080,.528,.081,.064) if n==1 else (.115,.407,.065,.040)
        f.layer(a['main'][st],at,(w,h),-14,anchor=anchor,warps=warps,toyfade=fade,toyzone=zone)
        if a['charm'] is not None:
            bell=max(0.,q-34.06);swing=(.020*math.sin(bell*7.9)*math.exp(-.87*bell) if t>=34.06 else .0018*math.sin(q*1.1));f.layer(a['charm'],at,(w,h),-14,anchor=anchor,warps=[((.852,.637,.060,.060),(swing,abs(swing)*-.13))])
        grip=(.43,.435,.125,.080) if n!=1 else (.62,.606,.16,.11)
        f.layer(a['near'],at,(w,h),22,anchor=anchor,warps=[(grip,(-.0050*tight+.0044*letgo,-.0025*tight+.0028*letgo)),(head,(breath*.28,-.0042*settle+breath*.40)),(sleeve,(-.002*tight,.0015*math.sin(q*1.5)))],toyfade=fade,toyzone=zone)
