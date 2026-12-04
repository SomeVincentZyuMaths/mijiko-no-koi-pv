"""Pilot cut. All cues and acting beats in original recording seconds."""
from dataclasses import dataclass
import math
from bisect import bisect_right

START,STOP,FPS=56.5,90.5,60
def ease(x):
    x=min(1.,max(0.,x));return x*x*(3-2*x)
def ramp(t,a,b):return ease((t-a)/(b-a))
def mix(a,b,v):return tuple(x+(y-x)*v for x,y in zip(a,b))
def curve(t,keys):
    i=max(0,bisect_right([p[0] for p in keys],t)-1)
    return keys[i][1] if i+1==len(keys) else keys[i][1]+(keys[i+1][1]-keys[i][1])*ramp(t,keys[i][0],keys[i+1][0])

@dataclass
class Shot:
    name:str; pose:int; focus:tuple; dest:tuple; zoom:float; travel:tuple; roll:float=0.; scope:bool=False; solo:bool=False

def shot(t):
    if t<57.02:
        # At tabletop scale the front edge really occludes the visitor; reveal it BEFORE
        # cutting to the girl. No face or painted-over duplicate rim in this insert.
        e=ramp(t,56.48,57.02);return Shot('glass lip',0,mix((767,618),(767,677),e),mix((1130,718),(1138,637),e),2.60-.23*e,mix((-40,1130),(16,207),e),.009*(1-e),solo=True)
    if t<57.86:
        e=ramp(t,57.02,57.86);return Shot('approach',1,(829,440),mix((881,468),(849,465),e),1.055+.035*e,mix((-126,-176),(-41,-39),e),-.006*(1-e),True)
    if t<63.35:
        e=ramp(t,57.63,60.57);return Shot('level',0,(836,470.5),mix((856,466),(836,470.5),e),1.09-.09*e,mix((-43,-43),(0,0),e),0)
    if t<65.15:
        e=ramp(t,63.35,65.15);return Shot('almost speaks',2,(1128,483),mix((1332,470),(1314,470),e),1.34+.025*e,mix((44,-22),(69,-12),e))
    if t<67.86:
        e=ramp(t,65.15,67.86);return Shot('one glass apart',0,(888,594),mix((951,576),(954,564),e),1.13+.07*e,mix((-70,78),(4,41),e))
    if t<72.29:
        e=ramp(t,67.86,72.29);return Shot('water',0,(773,678),mix((1158,522),(1127,525),e),2.84+.22*e,mix((-102,-125),(45,-45),e),-.018+.016*e,solo=True)
    if t<75.19:
        e=ramp(t,72.29,75.19);return Shot('near eye',0,(1136,455),mix((1441,476),(1417,468),e),1.75+.045*e,mix((17,-25),(56,-34),e),-.008)
    if t<76.84:
        e=ramp(t,75.19,76.84);return Shot('cuff',2,(1256,690),mix((1097,560),(1082,549),e),2.42+.12*e,mix((-10,65),(-77,96),e),-.026)
    if t<79.79:
        e=ramp(t,76.84,78.59);return Shot('meet again',0,(850,488),mix((921,494),(871,481),e),1.13-.1*e,mix((-102,76),(2,4),e))
    if t<85.904:
        e=ramp(t,79.79,83.42);u=ramp(t,83.42,85.90);return Shot('the first call',0,(891,569),mix((990,562),(975,568),e),1.19+.045*e-.016*u,mix((22,63),(-63,4),e))
    e=ramp(t,85.904,88.164);return Shot('the reply',2,(841,487),mix((907,507),(861,488),e),1.105-.055*e,mix((-68,-36),(0,0),e))

def blink(t):
    # Slow enough to read at normal speed. Never blink both protagonists on the same beat.
    for at in (58.02,64.76,73.31,77.48,82.16,85.95):
        dt=t-at
        if 0<=dt<.30:
            if dt<.050:return 1
            if dt<.095:return 2
            if dt<.177:return 3
            if dt<.222:return 2
            if dt<.273:return 1
    if any(a<=t<b for a,b in [(65.7,67.55),(74.05,75.19),(80.68,82.12),(86.40,87.97)]):return 0
    return -1

def act(t,s):
    k=math.floor(t*12+1e-6)/12; head=side=cuff=mouth=0.
    if s.name=='approach':
        e=ramp(k,57.07,57.85);head=96*e;side=-22*e;cuff=-24*e
    elif s.name=='level':
        e=1-ramp(k,57.86,58.51);head=-43*e;side=13*e;cuff=6*e
    if s.pose==2:
        mouth=.58*(ramp(k,63.35,63.86)*(1-ramp(k,64.22,65.1))+ramp(k,85.9,86.33)*(1-ramp(k,86.72,87.35)))
        cuff+=-3.6*ramp(k,75.19,75.65)*(1-ramp(k,76.22,76.84))
    # The actual approved drawing holds still for the reference frame.
    rest=0. if 60.70<=t<=61.12 else 1.
    breath=rest*(1.55*math.sin((k-60.95)*2.05)+.35*math.sin(k*3.3))
    loose=rest*(1.8*math.sin((k-61)*2.6)+.7*math.sin(k*5.1))
    return head,side,cuff,breath,loose,mouth,blink(t)

def swimmer(t):
    k=math.floor(t*12+1e-6)/12
    # Position and strokes are separately choreographed. The second call starts with
    # the animal still looking back; motion follows the girl's blink, not vice versa.
    keys=[(56.5,-14),(57.6,-12),(59.,-5),(60.63,0),(61.4,0),(63.35,6),(64.4,15),(65.12,10),
          (66.0,5),(67.7,4),(68.21,13),(68.50,17),(69.13,8),(70.25,2),(71.8,-4),
          (74.38,1),(76.82,-8),(78.45,-3),(79.80,-2),(80.15,10),(80.48,14),(81.18,8),
          (82.,3),(83.44,1),(85.92,1),(86.39,1),(86.72,12),(87.08,15),(88.3,4),(89.9,2)]
    x=curve(k,keys);rest=1-ramp(t,60.56,60.83)*(1-ramp(t,61.13,61.38))
    touch=ramp(t,67.90,68.32)*(1-ramp(t,68.75,69.36))+ramp(t,86.33,86.67)*(1-ramp(t,87.11,87.7))
    y=-.26*x+5.1*touch+rest*(1.55*math.sin(k*2.55)+.6*math.sin(k*5.2));phi=rest*.047*math.sin(k*2.7)-x*.003
    keys2=[(56.5,0),(57.8,13),(60.6,25),(61.12,25),(62.15,42),(63.4,48),(64.2,74),(66.5,87),
           (67.86,96),(68.55,133),(69.24,151),(71.5,177),(74.3,188),(77.,216),(79.79,224),
           (80.61,261),(82.58,273),(83.44,280),(85.90,280),(86.38,280),(87.15,315),(88.24,333),(90.50,339)]
    return (x,y),phi,round(curve(k,keys2))%24
