"""V7: the animal and the hand have separate z positions. Neutral projections meet only once."""
import math
from stage import ramp,curve
import litho7 as ink

def coord(t,keys):return tuple(curve(t,[(k,v[i]) for k,v in keys]) for i in range(len(keys[0][1])))
def phase(t):
    if 2.63<=t<=3.54:return 8
    if 12.0<t<14.1:return 18
    return int((math.floor(t*12)/12*1.13+0.175*math.sin(t*2.1))*24)%24
def oar_tip(scale=1.55,angle=-.13):
    a=math.tau*8/24;b=math.radians(8*math.sin(a+.7));x=35+69*math.cos(b)+18*math.sin(b);y=-37+69*math.sin(b)-18*math.cos(b)
    q=math.radians(14+21*math.sin(a));x,y=172+x*math.cos(q)-y*math.sin(q)-185,88+x*math.sin(q)+y*math.cos(q)-69
    return (1254+scale*(x*math.cos(angle)-y*math.sin(angle)),493+scale*(x*math.sin(angle)+y*math.cos(angle)))
TIP=oar_tip()
BODY=[(0,(1082,657,1.05,.07)),(.74,(1131,611,1.18,-.03)),(1.20,(1145,609,1.21,.03)),(1.65,(1187,549,1.36,-.18)),(2.24,(1206,542,1.42,-.09)),(2.70,(1254,493,1.55,-.13)),(3.63,(1254,493,1.55,-.13)),(5.77,(1250,502,1.53,-.075)),(6.48,(1229,521,1.40,-.04)),(7.56,(1193,553,1.38,.055)),(8.38,(1159,558,1.35,.03)),(9.33,(1201,522,1.42,-.11)),(10.45,(1241,509,1.48,-.14)),(11.84,(1231,530,1.40,.085)),(13.28,(1204,572,1.25,.09)),(14.49,(1173,602,1.20,.055)),(15.35,(1222,557,1.28,-.22)),(16.42,(1254,546,1.31,-.04)),(17.64,(1261,562,1.30,.08)),(18.29,(1307,509,1.38,-.12)),(19.90,(1332,506,1.44,.035)),(21.13,(1365,493,1.58,-.14)),(22.42,(1383,479,1.66,-.12)),(23.65,(1389,489,1.68,-.055)),(25.4,(1402,487,1.64,-.04)),(26.54,(1416,496,1.61,.025)),(28.0,(1430,486,1.56,-.04)),(32.,(1438,490,1.5,0)),(40,(1441,493,1.48,0))]
HAND=[(0,(1770,402,.83,-.105)),(1.28,(1623,436,.9,-.07)),(2.30,(1464,493,.96,-.038)),(2.70,(*TIP,.985,-.022)),(3.75,(*TIP,.985,-.022)),(5.86,(TIP[0]+4,TIP[1]-2,.98,.005)),(8.14,(1450,520,1.06,.02)),(10.57,(1454,532,1.14,-.01)),(12.90,(1429,550,1.19,-.06)),(14.90,(1465,532,1.10,-.06)),(16.50,(1497,498,1.00,-.01)),(18.48,(1505,491,.95,.04)),(21.10,(1493,500,.99,.02)),(26.54,(1498,505,.97,.01)),(31,(1501,509,.97,.02)),(34.06,(1501,509,.97,.02)),(35.60,(1615,428,.92,-.12)),(37.75,(2013,292,.85,-.18)),(40,(2170,270,.82,-.18))]

class Water:
    def __init__(self,film):
        self.f=film;self.plates={n:film.upload(getattr(ink,n)()) for n in ('hand','field','glint','pane','ripple','mote')};self.bugs=[film.upload(ink.flea(i)) for i in range(24)]
    def frame(self,t):
        f=self.f;L=f.layer;g=self.plates;tick=math.floor(t*12+.00001)/12
        if t<5.87: # A slow oblique track resolves two apparently coincident lines.
            yaw=curve(t,[(0,.09),(2.64,0),(3.05,0),(5.62,-.43)]);zoom=curve(t,[(0,.95),(2.6,1.09),(3.5,1.09),(5.87,1.15)]);fx=1327;fy=514;roll=-.012*ramp(t,3.1,5.6)
        elif t<13.17:
            yaw=curve(t,[(5.87,-.29),(10.1,-.17),(13.17,-.23)]);zoom=curve(t,[(5.87,1.10),(9.5,1.23),(13.17,1.19)]);fx=1342;fy=526;roll=-.022
        elif t<20.59:
            yaw=curve(t,[(13.17,.27),(15.8,.19),(20.59,.055)]);zoom=curve(t,[(13.17,.90),(17,.93),(20.59,1.035)]);fx=1300;fy=530;roll=.021
        elif t<26.54:
            yaw=curve(t,[(20.59,-.13),(26.54,-.22)]);zoom=curve(t,[(20.59,1.69),(23.65,1.78),(26.54,1.75)]);fx=1360;fy=500;roll=-.054
        elif t<34.06:
            yaw=curve(t,[(26.54,-.43),(28.8,-.57),(34.06,-.62)]);zoom=curve(t,[(26.54,1.12),(32.9,1.01)]);fx=1350;fy=526;roll=-.015
        else:yaw=-.05*(1-ramp(t,34.06,37.5));zoom=.94;fx=1319;fy=531;roll=0
        dx,dy=1344,527
        if 5.87<=t<13.17:dx=1185;dy=552;zoom*=.83;roll-=.045
        if 13.17<=t<20.59:dx=1262;dy=552;roll+=.032
        f.cam((fx,fy),(dx,dy),zoom,yaw,roll)
        L(g['field'],(830,-312),(1690,1720),-350,anchor=(0,0))
        opening=1.-.85*ramp(t,6.6,11.6)+.85*ramp(t,14.8,17.1)
        L(g['glint'],(758+37*math.sin(.19*t),-245+22*math.sin(t*.24)),(1310,1390),-285,anchor=(0,0),angle=-.11,alpha=(.12+.65*opening))
        for j in range(8):
            x=1028+(j*139)%856+17*math.sin(.19*t+j);y=93+(j*127)%823+16*math.cos(.17*t+j*.9);m=6+(j%3)*3
            L(g['mote'],(x,y),(m,m),-170+(j%3)*64,angle=j*.83+.11*math.sin(t*.3+j),alpha=.43)
        x,y,s,ang=coord(t,HAND);hand_size=.94 if not 5.87<=t<20.59 else .82
        L(g['hand'],(x,y),(815*hand_size*s,298*hand_size*s),-148,anchor=(20/815,217/298),angle=ang,warps=[((.45,.66,.27,.38),(0,.006*math.sin(tick*1.1)))])
        edge=.12+.63*ramp(t,3.13,5.24);L(g['pane'],(1250,-270),(345,1580),-44,anchor=(0,0),alpha=edge)
        x,y,s,ang=coord(t,BODY);hold=(1-ramp(t,2.31,2.63)+ramp(t,3.54,3.82))*(1-ramp(t,22.,25.));y+=3.4*math.sin(t*3.0)*hold
        # First the bare ends of the antennae lose ink. The shell remains well after their disappearance.
        loss=curve(t,[(0,0),(23.65,0),(24.63,.20),(25.32,.35),(26.42,.47),(27.53,.70),(28.65,1.)]);body_alpha=1-ramp(t,27.55,28.8)
        L(self.bugs[phase(t)],(x,y),(302*s,224*s),158,anchor=(185/302,69/224),angle=ang,loss=loss,alpha=body_alpha)
        for at,px,py,scale,duration in [(.2,1077,674,.37,.86),(1.18,1147,633,.44,1.23),(2.07,1186,583,.31,.85),(8.48,1140,612,.43,1.31),(15.04,1132,632,.52,1.53),(17.98,1214,600,.42,1.45),(20.40,1253,536,.48,1.38),(26.58,1370,527,.6,2.9),(28.25,1405,520,1.12,4.4),(31.0,1464,509,.48,2.37),(34.11,1498,511,.79,3.75)]:
            if at<=t<at+duration:
                q=(t-at)/duration;k=(.19+q*1.52)*scale;L(g['ripple'],(px+37*q,py+9*q),(302*k,116*k),90,angle=-.20+.07*q,alpha=(1-ramp(q,.15,1))*ramp(q,0,.08)*.84)
        L(g['pane'],(1248,-270),(356,1580),108,anchor=(0,0),alpha=.38*ramp(t,3.1,5.0)*(1-ramp(t,34,37.8)))
