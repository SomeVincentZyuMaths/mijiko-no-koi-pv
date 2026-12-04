"""Both editions share recording time, never a camera track. World units are metres (V4) or droplet radii (V5)."""
from bisect import bisect_right
from dataclasses import dataclass
import math
import numpy as np

END, FPS, SAMPLE = 244., 60, (56.5,84.5)
NAMES={4:'玻片后的旧校舍',5:'一滴水的距离'}
EN={4:'AFTER SCHOOL, UNDER GLASS',5:'THE DISTANCE OF A DROP'}
cl=lambda x: min(1.,max(0.,x))
def ease(x): x=cl(x);return x*x*(3.-2.*x)
def mix(a,b,t): return (1-t)*np.asarray(a)+t*np.asarray(b)
def norm(a):return a/np.linalg.norm(a)

# A camera can cross a desk, not a lyric. The column side only changes on a new cue or a rest.
TABLE4=[(0,'lip','L'),(4.1,'bead','L'),(8.1,'slide','L'),(17.6,'high','L'),(25.2,'window','R'),(31.18,'aisle','L'),(39.46,'slide','R'),(45.55,'through','R'),(51.55,'lip','L'),(57.63,'edge','L'),(60.44,'high','L'),(63.35,'sill','L'),(69.24,'low','R'),(75.19,'diagonal','L'),(79.79,'bead','R'),(84.5,'window','R'),(92.4,'slide','L'),(99.3,'low','L'),(106.57,'sill','L'),(118.22,'aisle','R'),(124.1,'clock','L'),(132.4,'bell','L'),(139.6,'empty','R'),(144.76,'empty','L'),(150.52,'bead','R'),(156.74,'edge','R'),(162.57,'through','L'),(168.93,'window','L'),(174.46,'slide','R'),(180.24,'lip','L'),(183.41,'high','L'),(187.99,'sill','R'),(192.30,'low','L'),(198.13,'bead','R'),(202.78,'slide','L'),(204.08,'empty','L'),(211.60,'clock','R'),(217.9,'high','L'),(226.0,'bead','L'),(235.0,'window','L')]
# shape, framing side, background palette. The pair is actually separated in the third dimension.
TABLE5=[(0,'seed','L',0),(8.10,'shell','L',0),(20.8,'wave','R',1),(31.18,'pair','L',1),(42.51,'bridge','R',0),(51.55,'wave','L',0),(57.63,'pair','L',0),(60.44,'align','L',0),(63.35,'alignhold','L',0),(69.24,'tilt','R',1),(78.21,'bridge','L',1),(84.5,'shell','R',3),(97.5,'wave','L',1),(106.57,'lens','R',2),(118.22,'bridge','L',2),(124.1,'chime','R',2),(135.0,'lens','L',2),(144.76,'ripple','L',2),(150.52,'shell','R',0),(156.74,'pair','L',0),(164.38,'alignhold','R',0),(168.93,'wave','L',1),(177.54,'bridge','R',1),(180.24,'pair','L',3),(183.41,'align','L',3),(187.99,'alignhold','L',3),(192.30,'shell','R',1),(199.94,'seed','L',0),(204.08,'lens','L',0),(211.60,'ripple','R',0),(222.0,'ripple','L',0),(235.0,'echo','L',0)]
@dataclass(frozen=True)
class Shot:
    i:int; start:float; end:float; name:str; side:str; palette:int; u:float
def shot(v,t):
    tab=TABLE4 if v==4 else TABLE5
    k=max(0,bisect_right([a[0] for a in tab],t)-1); a=tab[k];end=tab[k+1][0] if k+1<len(tab) else END
    return Shot(k,a[0],end,a[1],a[2],0 if v==4 else a[3],cl((t-a[0])/(end-a[0])))

# eye, eye at end, gaze, gaze at end, vertical field of view. x right, y up, -z into room.
CAM4={
 'high':((3.95,3.47,5.55),(2.84,2.89,3.65),(0,.82,-3.0),(-.3,.84,-3.1),59),
 'aisle':((-.65,1.82,5.8),(-.72,1.50,1.6),(-.75,1.4,-7.0),(-.7,1.58,-7.5),57),
 'through':((-.48,.50,3.8),(-.45,.77,-2.9),(-.7,.98,-7),(-.8,1.45,-8.1),69),
 'low':((.50,.36,3.5),(.66,.51,-3.2),(.75,.68,-4.3),(.6,1.28,-7.9),67),
 'diagonal':((-3.65,2.15,3.9),(-2.72,1.83,2.3),(2.2,1.63,-4.8),(2.7,1.64,-5.3),55),
 'sill':((-2.84,1.94,-.82),(-2.46,1.94,-1.13),(4.6,1.8,-4.66),(4.72,1.82,-4.74),53),
 'window':((1.52,1.45,1.58),(2.73,1.74,.41),(5.9,2.05,-2.0),(5.97,2.13,-2.38),62),
 'empty':((-3.3,2.3,4.45),(-3.05,2.15,4.05),(.52,1.55,-6.5),(.82,1.65,-6.7),59),
 'clock':((.25,2.52,-3.99),(.52,2.85,-4.99),(1.58,3.08,-8.41),(1.58,3.08,-8.41),38),
 'bell':((1.15,2.0,-5.92),(1.74,2.5,-6.22),(1.58,3.08,-8.41),(1.58,3.08,-8.41),46),
 'lip':((-2.9,.42,3.18),(-1.82,.48,2.62),(.2,.26,0),(.42,.31,-.1),34),
 'edge':((-3.1,.20,2.38),(-1.15,.30,1.98),(.56,.29,-.09),(.56,.35,-.09),31),
 'bead':((2.32,1.36,3.66),(1.58,1.49,3.12),(.5,.38,0),(.50,.37,0),34),
 'slide':((-1.86,2.07,4.65),(-.85,2.79,4.25),(.15,.24,.0),(.12,.19,.0),47)}
MACRO={'lip','edge','bead','slide'}

def camera(v,s,t):
    u=ease(s.u); side=1 if s.side=='L' else -1
    if v==4:
        a,b,c,d,f=CAM4[s.name];eye=mix(a,b,u);target=mix(c,d,u)
        eye[1]+=.018*math.sin(t*.54);shift=side*(.45 if s.name in MACRO or s.name in ('clock','bell') else .22)
        roll=(.014*math.sin(s.i*1.9)*(1-u)) if s.name in ('through','low','edge') else 0
    else:
        views={'seed':(-.64,.56,.35,3.92),'shell':(-.8,1.05,.36,4.15),'wave':(-.5,.7,.68,4.42),'pair':(.06,.99,.145,4.25),'align':(.99,.13,.145,4.25),'alignhold':(.13,.18,.145,4.25),'tilt':(-.85,.66,.56,4.46),'bridge':(-.62,.88,.26,4.46),'chime':(-.48,1.1,.37,4.28),'lens':(-.65,.75,.18,4.35),'ripple':(-.46,.4,.60,4.6),'echo':(.4,.02,.55,4.72)}
        a,b,p,r=views[s.name];ang=a+(b-a)*u; pit=p+.06*math.sin(t*.15) if s.name not in ('pair','align','alignhold') else p
        eye=np.array([r*math.sin(ang)*math.cos(pit),r*math.sin(pit),r*math.cos(ang)*math.cos(pit)]);target=np.array([0.,0.,0.]);f=37.;shift=side*.485;roll=.012*math.sin(t*.21)
    z=norm(eye-target); x=norm(np.cross([0.,1.,0.],z));y=np.cross(z,x)
    xx=x*math.cos(roll)+y*math.sin(roll);yy=y*math.cos(roll)-x*math.sin(roll)
    view=np.eye(4);view[:3,:3]=[xx,yy,z];view[:3,3]=-view[:3,:3]@eye
    near=.035;far=95.;k=1/math.tan(math.radians(f)*.5);p=np.zeros((4,4));p[0,0]=k*9/16;p[1,1]=k;p[0,2]=-shift;p[1,2]=-.045;p[2,2]=(far+near)/(near-far);p[2,3]=2*far*near/(near-far);p[3,2]=-1
    return (p@view).astype('f4'),eye,np.linalg.norm(eye-target)

# Editorial title islands are only permitted during actual instrumental gaps.
CARDS={4:[(8.3,17.35,'title'),(25.3,29.9,'旧校舎','THE OLD SCHOOLHOUSE'),(91.8,97.5,'水際','AT THE WATERLINE'),(134.2,140.1,'放課後','AFTER THE BELL'),(221.4,228.6,'余光','LAST LIGHT'),(234.6,243.65,'credits')],5:[(8.3,19.2,'title'),(23.4,28.8,'屈折','REFRACTION'),(85.0,93.0,'薄膜','A THIN MEMBRANE'),(134.5,142.3,'残響','AFTERTONE'),(222.4,229.8,'波紋','A SINGLE RIPPLE'),(234.6,243.65,'credits')]}
