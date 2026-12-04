"""Original low-relief woodcut set. Every piece below is depth-tested geometry, not a camera plate."""
import math
import numpy as np

TAU=2*math.pi
sin,cos=math.sin,math.cos

class Mesh:
    def __init__(self):self.vertices=[]
    def tri(self,a,b,c,mat,k=0,n=None):
        if n is None:
            n=np.cross(np.subtract(b,a),np.subtract(c,a));nn=np.linalg.norm(n);n=n/(nn or 1)
        for p in (a,b,c):self.vertices.append((*p,*n,mat,k))
    def quad(self,a,b,c,d,mat,k=0,n=None):self.tri(a,b,c,mat,k,n);self.tri(a,c,d,mat,k,n)
    def box(self,x,y,z,w,h,d,m,k=0):
        x0,x1=x-w/2,x+w/2;y0,y1=y-h/2,y+h/2;z0,z1=z-d/2,z+d/2
        A=(x0,y0,z0);B=(x1,y0,z0);C=(x1,y0,z1);D=(x0,y0,z1);E=(x0,y1,z0);F=(x1,y1,z0);G=(x1,y1,z1);H=(x0,y1,z1)
        for q,n in [((E,H,G,F),(0,1,0)),((A,B,C,D),(0,-1,0)),((D,C,G,H),(0,0,1)),((A,E,F,B),(0,0,-1)),((A,D,H,E),(-1,0,0)),((B,F,G,C),(1,0,0))]:self.quad(*q,m,k,n)
    def rod(self,a,b,r,m,k=0,n=7,r2=None):
        a=np.asarray(a);b=np.asarray(b);axis=b-a;ax=axis/np.linalg.norm(axis);v=np.cross(ax,[0,1,0] if abs(ax[1])<.89 else [1,0,0]);v/=np.linalg.norm(v);w=np.cross(ax,v);top=r if r2 is None else r2
        for i in range(n):
            u=cos(i*TAU/n)*v+sin(i*TAU/n)*w;j=cos((i+1)*TAU/n)*v+sin((i+1)*TAU/n)*w
            self.quad(a+r*u,a+r*j,b+top*j,b+top*u,m,k,(u+j)/np.linalg.norm(u+j));self.tri(b,b+top*u,b+top*j,m,k,ax)
    def sphere(self,x,y,z,rad,mat,k=0,droplet=False):
        rx,ry,rz=rad;ns,nt=(96,35) if droplet else (24,12)
        def vertex(i,j):
            a=TAU*i/ns;theta=j/nt*(1.68 if droplet else math.pi);st=sin(theta);ct=cos(theta)
            n=np.array([cos(a)*st/rx,ct/ry,sin(a)*st/rz]);n/=np.linalg.norm(n)
            return ((x+rx*cos(a)*st,y+ry*ct,z+rz*sin(a)*st),n)
        for j in range(nt):
            for i in range(ns):
                q=[vertex(i,j),vertex(i+1,j),vertex(i+1,j+1),vertex(i,j+1)]
                for h in (0,1,2,0,2,3):p,n=q[h];self.vertices.append((*p,*n,mat,k))
    def arc(self,c,r,y,m,thick=.013,start=0,end=TAU,zscale=1,steps=70):
        pts=[(c[0]+r*cos(a),y,c[1]+r*zscale*sin(a)) for a in np.linspace(start,end,steps)]
        for a,b in zip(pts,pts[1:]):self.rod(a,b,thick,m,n=4)
    def data(self):return np.asarray(self.vertices,dtype='f4')

def desk(g,x,z,k,chair=True,teacher=False):
    w,d,h=(2.28,.96,.97) if teacher else (1.48,.76,.84)
    # Dark lip and polished top have different silhouettes even when seen from the floor.
    g.box(x,h-.035,z,w+.025,.095,d+.025,2);g.box(x,h+.019,z,w,.044,d,1,k)
    for dx in (-w*.39,w*.39):
        for dz in (-d*.37,d*.37):
            g.rod((x+dx*1.09,.035,z+dz*1.12),(x+dx,h-.07,z+dz),.027,2,n=6,r2=.032)
            g.rod((x+dx*1.09,.024,z+dz*1.12),(x+dx*1.09,.08,z+dz*1.12),.035,4,n=6)
        g.rod((x+dx,.22,z-d*.37),(x+dx,.22,z+d*.37),.017,2,n=5)
    g.box(x,h-.21,z-.01,w*.86,.035,d*.82,1,k-.13);g.box(x,h-.14,z-.325,w*.85,.126,.042,1,k)
    for dx in (-w*.39,w*.39):g.box(x+dx,h-.13,z,.035,.14,d*.78,2)
    if int((k+1)*33)%3==0:
        g.box(x-.22,h+.054,z+.03,.37,.019,.265,3);g.box(x-.22,h+.066,z+.035,.36,.007,.255,5)
    if not chair:return
    cz=z+.72;g.box(x,.451,cz,.55,.042,.48,1,k);g.box(x,.423,cz,.56,.025,.48,2)
    for a in [-.205,.205]:
        for b in [-.155,.155]:g.rod((x+a*1.18,.027,cz+b*1.25),(x+a,.446 if b<0 else .82,cz+b*1.25),.021,2,n=5)
    g.box(x,.723,cz+.20,.57,.148,.048,1,k);g.box(x,.802,cz+.20,.56,.015,.052,4,k)

def clock(g,x,y,z):
    g.rod((x,y,z-.06),(x,y,z+.06),.57,2,n=72);g.rod((x,y,z+.062),(x,y,z+.083),.535,4,n=72);g.rod((x,y,z+.085),(x,y,z+.093),.50,15,n=72)
    for i in range(60):
        a=TAU*i/60; r=.406 if i%5==0 else .46
        g.rod((x+r*sin(a),y+r*cos(a),z+.102),(x+.474*sin(a),y+.474*cos(a),z+.102),.016 if i%5==0 else .007,2,n=4)
    for a,r,th in [(1.80,.26,.027),(-.64,.407,.018),(2.92,.435,.008)]:g.rod((x-.065*sin(a),y-.065*cos(a),z+.113),(x+r*sin(a),y+r*cos(a),z+.113),th,6 if th<.01 else 2,n=5,r2=th*.45)
    g.rod((x,y,z+.114),(x,y,z+.132),.036,4,n=16)

def classroom(mesh_factory=Mesh):
    g=mesh_factory();box=g.box
    box(0,-.14,-.8,12.45,.26,16.6,12);box(0,4.46,-.8,12.45,.15,16.6,0)
    box(0,2.2,-8.78,12.45,4.5,.16,0);box(-6.22,2.15,-.8,.15,4.5,16.6,0)
    for z in (-8.63,):box(0,.42,z,12.42,.84,.10,1,-.43);box(0,.86,z+.022,12.4,.08,.16,2)
    box(-6.105,.46,-.8,.10,.92,16.6,1,-.45);box(-6.08,.97,-.8,.13,.07,16.6,2)
    box(6.18,.56,-.8,.19,1.12,16.6,0);box(6.18,4.10,-.8,.19,.57,16.6,0);box(6.05,1.14,-.8,.46,.11,16.6,1)
    # Long window facing the setting sun: exterior is drawn on the fenestration, never a person/reflection.
    box(6.315,2.48,-.8,.04,2.75,16.6,10);box(6.10,2.49,-.8,.12,.065,16.6,2)
    for z in np.arange(-8.95,7.51,1.4):
        box(6.03,2.50,z,.18,2.72,.071,2);box(5.998,2.50,z+.043,.13,2.72,.018,4)
        box(6.009,1.64,z+.1,.08,.12,.024,2)
    for z in np.arange(-7.90,7.51,4.2):
        # Pleated cloth catchlights and scalloped hem rendered from both sides.
        def cloth(a,b):
            width=.74+.31*b+.12*sin(b*math.pi);return (5.86-.14*cos(a*9*math.pi)-.13*b*b,3.88-2.23*b+.14*b*sin(a*5+.8),z+a*width+.21*sin(b*3.6))
        for i in range(21):
            for j in range(9):g.quad(cloth(i/21,j/9),cloth((i+1)/21,j/9),cloth((i+1)/21,(j+1)/9),cloth(i/21,(j+1)/9),9,i/21)
    # Recessed blackboard and runners, without tiny fake UI labels.
    box(-1.44,2.24,-8.56,5.82,1.77,.16,1);box(-1.44,2.24,-8.445,5.61,1.57,.06,5);box(-1.44,1.38,-8.38,5.88,.09,.27,4)
    for j in range(2):box(-2.65+j*.25,1.45,-8.35,.16,.023,.03,3)
    clock(g,1.58,3.08,-8.4)
    box(4.24,1.55,-8.54,2.15,3.12,.18,2);box(4.24,1.52,-8.42,1.99,2.95,.08,1,-.35);box(4.24,2.03,-8.36,1.62,1.29,.055,7)
    for x in (3.74,4.26,4.77):box(x,2.04,-8.314,.035,1.29,.03,2)
    box(4.24,2.03,-8.312,1.68,.045,.03,2);box(4.91,1.12,-8.32,.058,.24,.035,4)
    for x in (-4.3,-.5,3.3):
        for z in (-6.3,-1.3,3.7):
            g.rod((x,4.38,z),(x,3.75,z),.014,2,n=5);g.rod((x,3.59,z),(x,3.77,z),.38,2,n=32,r2=.11);g.rod((x,3.572,z),(x,3.591,z),.367,4,n=32)
    for xi,x in enumerate((-4.48,-2.31, .0,2.42,4.52)):
        for zi,z in enumerate((-4.52,-2.30,-.08,2.14,4.36)):
            if (xi,zi) in ((2,0),(1,2),(4,4)):continue
            desk(g,x,z,((xi*13+zi*19)%17)/17-.41)
    desk(g,-1.16,-6.72,-.18,False,True)
    # Microscope silhouette repeated across scales: foot, stand, stage, objective & eyepiece.
    def scope(x,y,z):
        box(x,y+.032,z,.44,.064,.33,2);g.rod((x-.12,y+.065,z),(x-.12,y+.52,z),.045,2)
        g.rod((x-.12,y+.51,z),(x+.13,y+.67,z),.052,2);g.rod((x+.12,y+.62,z),(x+.20,y+.90,z),.056,2,n=10)
        g.rod((x+.189,y+.855,z),(x+.21,y+.925,z),.069,4);box(x+.038,y+.28,z,.32,.028,.245,2);box(x+.038,y+.30,z,.21,.009,.095,7)
        g.rod((x+.12,y+.60,z),(x+.085,y+.43,z),.046,4);g.rod((x-.116,y+.48,z-.06),(x-.116,y+.48,z+.06),.08,4,n=20)
    scope(-1.13,1.015,-6.68);scope(2.62,.888,-2.3)
    # The actual macro prop, in schoolroom scale on the desk nearest the reveal camera.
    g.box(2.38,.897,2.11,.216,.009,.092,7);g.box(2.38,.903,2.11,.216,.004,.092,14);g.box(2.297,.907,2.11,.042,.002,.091,3);g.box(2.28,.909,2.11,.004,.002,.091,6)
    g.sphere(2.405,.909,2.11,(.030,.027,.029),8,0,True)
    # Oak specimen cupboard: real, open shelves, amber apothecary bottles and pale ceramic stoppers.
    box(-5.92,1.48,-3.36,.12,2.85,3.6,5)
    for zz in (-5.20,-3.36,-1.52):box(-5.67,1.47,zz,.58,2.88,.075,1,-.35)
    for yy in (.12,.86,1.49,2.14,2.91):
        box(-5.67,yy,-3.36,.64,.075,3.78,1,-.25);box(-5.32,yy-.018,-3.36,.024,.032,3.82,4)
    def flask(x,y,z,r,h,m):
        g.rod((x,y,z),(x,y+h*.50,z),r,m,n=14);g.rod((x,y+h*.50,z),(x,y+h*.72,z),r,m,n=14,r2=r*.41);g.rod((x,y+h*.70,z),(x,y+h*.94,z),r*.40,m,n=14);g.rod((x,y+h*.92,z),(x,y+h,z),r*.49,4,n=14)
    for j,yy in enumerate((.16,.90,1.53,2.18)):
        for l,zz in enumerate((-4.90,-4.58,-3.89,-3.03,-2.68,-2.08,-1.78)):
            if (l+j*2)%5==0:continue
            rr=.073+.024*((j*3+l)%3);flask(-5.52,yy,zz,rr,.25+.068*((l*2+j)%4),(4,7,3,5)[(j+l)%4]);box(-5.52+rr,yy+.12,zz,.014,.063,.062,3)
    flask(2.16,.889,-2.38,.082,.35,7);flask(-1.85,1.013,-6.71,.088,.32,4)
    box(5.62,.98,-5.05,.89,.13,1.84,3);box(5.71,.56,-5.05,.68,.78,1.66,1,-.22);box(5.55,1.052,-5.07,.54,.018,.83,5)
    g.rod((5.9,1.045,-5.53),(5.9,1.36,-5.53),.024,4);g.rod((5.90,1.36,-5.53),(5.60,1.36,-5.53),.024,4)
    for x in (-4.65,-4.02):
        box(x,2.2,-8.54,.48,.67,.06,3);box(x,2.58,-8.51,.11,.053,.04,4)
    return g.data()

def slide(mesh_factory=Mesh):
    g=mesh_factory();g.box(0,-.45,0,28,.45,23,3);g.box(.07,-.185,.055,4.08,.08,2.45,1,-.12)
    g.box(.04,-.12,.025,4.01,.048,2.37,3);g.box(0,.013,0,3.75,.116,1.57,7);g.box(0,.085,0,3.74,.021,1.55,14)
    for z in (-.779,.779):g.box(0,.060,z,3.744,.018,.013,4);g.box(0,.027,z,3.745,.009,.015,2)
    g.box(-1.50,.102,0,.67,.014,1.54,3);g.box(-1.74,.11,0,.028,.01,1.53,6)
    # A hand-drawn little frond on the specimen slip: pigment, not lettering or a chart.
    for j in range(8):
        z=-.32+.084*j;x=-1.52+.046*sin(j*.31)
        g.rod((x,.116,z),(x+.052*sin(j*.54)+.066,.116,z+.095),.0065,5,n=4,r2=.002)
        g.rod((x,.116,z),(x-.05-.03*cos(j*.42),.116,z+.086),.006,5,n=4,r2=.002)
        if j<7:g.rod((x,.116,z),(-1.52+.046*sin((j+1)*.31),.116,z+.084),.0065,5,n=4)
    g.box(.51,.120,-.05,1.54,.035,1.18,7);g.box(.51,.145,-.05,1.53,.012,1.17,14)
    for z in (-.635,.535):g.box(.51,.146,z,1.54,.012,.014,4)
    g.sphere(.51,.195,-.05,(.55,.50,.52),8,0,True);g.arc((.51,-.05),.555,.152,2,.010,zscale=.94)
    g.sphere(-.41,.123,.32,(.086,.073,.081),8,.2,True);g.sphere(.99,.147,.41,(.054,.041,.055),8,0,True)
    for j in range(4):g.arc((.51,-.05),.61+.042*j,.153,4,.004,3.31+j*.07,5.02-j*.24,.91,32)
    return g.data()
