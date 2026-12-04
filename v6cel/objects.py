"""Small physical set, painted to meet the projected edges of a single animation drawing."""
import math
import numpy as np

def rgb(s): return tuple(int(s[i:i+2],16)/255 for i in (0,2,4))
INK='343343'; GLASS='32394a'; PALE='fce3d9'

class Mesh:
    def __init__(self): self.v=[]
    def tri(self,a,b,c,col):
        color=rgb(col);self.v.extend([(*p,*color) for p in (a,b,c)])
    def fan(self,points,col):
        for i in range(1,len(points)-1):self.tri(points[0],points[i],points[i+1],col)
    def line(self,p,width,col=INK,taper=.4):
        p=np.array(p,dtype='f4');v=np.gradient(p[:,:2],axis=0);v/=np.maximum(np.linalg.norm(v,axis=1)[:,None],1e-5)
        u=np.linspace(0,1,len(p));w=width*.5*((1-taper)+taper*np.sin(np.pi*u)**.65)*(1+.055*np.sin(7*u))
        off=np.c_[-v[:,1]*w,v[:,0]*w,np.zeros(len(v))];a=p+off;b=p-off
        for i in range(len(p)-1):self.tri(a[i],b[i],a[i+1],col);self.tri(b[i],b[i+1],a[i+1],col)
    def curve(self,p,width,col=INK,taper=.65,n=31):
        a,b,c,d=np.array(p,'f4'); t=np.linspace(0,1,n)[:,None];self.line(a*(1-t)**3+b*3*t*(1-t)**2+c*3*t*t*(1-t)+d*t**3,width,col,taper)
    def data(self):return np.array(self.v,'f4')

def furniture():
    m=Mesh()
    # Sparse marks that used to live in the painting, now on the table at their own distances.
    for points,w,col in [([(1,749,170),(102,740,163),(235,737,164),(394,734,154)],1.65,'63575b'),
        ([(106,742,169),(154,738,163),(222,739,160),(277,737,158)],1.2,'3c3943'),
        ([(41,768,213),(92,765,203),(135,765,203),(182,763,203)],1.15,'94827c'),
        ([(1028,745,163),(1102,740,159),(1168,744,158),(1249,744,151)],1.05,'897871'),
        ([(1081,750,167),(1132,748,162),(1185,750,165),(1257,753,168)],.80,'ad978d'),
        ([(1082,832,245),(1120,829,245),(1150,830,245),(1179,827,245)],1.25,'807475'),
        ([(1180,847,265),(1216,845,265),(1252,846,265),(1302,843,265)],.95,'a4948c')]:m.curve(points,w,col,taper=.92)
    return m

def slide():
    m=Mesh();a=(392,725,164);b=(1124,725,164);c=(1072,697,5);d=(454,697,5)
    bot=lambda p:(p[0],p[1]+7.4,p[2]);m.fan([a,b,c,d],'fae4dc');m.fan([a,bot(a),bot(b),b],'e4d8d5');m.fan([b,bot(b),bot(c),c],'d4d7d7')
    for p,q,w in [(a,d,1.8),(d,c,1.75),(c,b,1.7),(a,b,2.0),(bot(a),bot(b),1.8),(a,bot(a),1.6),(b,bot(b),1.6)]:
        path=np.linspace(p,q,36);path[:,2]+=.65;m.line(path,w,GLASS,.18)
    m.curve([(397,728,165),(576,727.6,165),(733,727.8,165),(973,727,165)],.94,'faf2e9',.91)
    m.curve([(881,730,165),(960,730.7,165),(1021,728.5,165),(1115,730,165)],.7,'99969e')
    return m

RX, CX, CY, Z = 113.3,770.1,705.8,98.
def cap(r,theta):
    co,si=math.cos(theta),math.sin(theta)
    return (CX+RX*r*co,CY-60.6*(max(0.,1-r*r)**1.08)+4.9*r*si,Z+34*r*si)

def water():
    m=Mesh(); n=112; layers=15
    for j in range(layers):
        for i in range(n):
            aa=2*math.pi*i/n;bb=2*math.pi*(i+1)/n
            a=cap(j/layers,aa);b=cap((j+1)/layers,aa);c=cap((j+1)/layers,bb);d=cap(j/layers,bb)
            m.tri(a,b,c,'d1e9e9');m.tri(a,c,d,'d1e9e9')
    # Draw the upper envelope and the near rim with deliberately interrupted ink strokes.
    for a,b,w in [(-1,-.375,1.8),(-.342,-.10,1.6),(-.064,.55,1.7),(.60,.82,1.5),(.85,1,1.74)]:
        path=[]
        for u in np.linspace(a,b,55):
            path.append((CX+RX*u,CY-60.6*(max(0,1-u*u)**1.08)-.12,Z+1))
        m.line(path,w,'303a4e',.27)
    for a,b in [(-1,.68),(.735,1)]:
        pts=[]
        for u in np.linspace(a,b,80):
            v=math.sqrt(max(0,1-u*u));pts.append((CX+RX*u,CY+4.9*v,Z+34*v+1.2))
        m.line(pts,1.8,'334255',.25)
    return m

def ripple():
    m=Mesh()
    for start,end in [(-.77,1.12),(1.55,4.23),(4.59,5.06)]:
        a=np.linspace(start,end,42);m.line([(12.7*np.cos(t)-1.5*np.sin(t),6.2*np.cos(t)+3.1*np.sin(t),0.) for t in a],1.06,'739b9e',.9)
    return m

def scope():
    # A turned barrel, not a grey rectangular wipe. The foreshortened iris at the
    # near end and one ochre identification ring are sufficient to read an objective.
    m=Mesh();axis=np.array([.40,-.9165]);lat=np.array([.9165,.40]);ctr=np.array([821.,124.]);N=72
    def p(s,r,phi,bias=0):
        cs,sn=math.cos(phi),math.sin(phi);v=ctr+axis*(s-.30*r*sn)+lat*r*cs
        return (*v,465.-s*.35+.67*r*sn+bias)
    rings=[(0,32,'626475','545666'),(6,37,'c6c2c5','a4a2b0'),(17,39,'ece1d8','c7bcc3'),(23,39,'ba9b7d','9e8277'),(29,40,'ded6d6','b8aeb9'),(49,46,'e2dcdb','b5afb9'),(62,50,'aeaab6','918b9c'),(280,54,'b3aeb9','968fa2')]
    for (s,r,col,shade),(ss,rr,*_) in zip(rings,rings[1:]):
        for j in range(N):
            a=2*math.pi*j/N;b=2*math.pi*(j+1)/N;co=shade if math.cos((a+b)*.5)>.47 else col
            m.fan([p(s,r,a),p(ss,rr,a),p(ss,rr,b),p(s,r,b)],co)
        for phi in (0.,math.pi):m.line([p(s+(ss-s)*u,r+(rr-r)*u,phi,1.3) for u in np.linspace(0,1,10)],1.7,'494754',.25)
    for s,r,_,_ in rings[:7]:m.line([p(s,r,a,1.65) for a in np.linspace(.04,math.pi-.04,64)],1.35,'595664',.42)
    for rad,col,bias in [(32.,'626270',2.),(27.,'ded7d2',3.),(23.,'414354',4.),(16.,'889497',5.)]:
        for j in range(N):m.tri(p(0,0,0,bias),p(0,rad,2*math.pi*j/N,bias),p(0,rad,2*math.pi*(j+1)/N,bias),col)
    return m
