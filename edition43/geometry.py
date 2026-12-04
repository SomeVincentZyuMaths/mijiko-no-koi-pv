"""A cut face catches the sun, an ink outline never does. All dimensions are world units."""
import itertools
import numpy as np
import room

class Millwork(room.Mesh):
    def box(self,x,y,z,w,h,d,m,k=0):
        if m not in (1,2,3,4,6,7,14,15):return super().box(x,y,z,w,h,d,m,k)
        half=np.array((w,h,d),float)*.5;orig=np.array((x,y,z));r=min(.014 if m in (1,2,4) else .008,min(half)*.40)
        def q(axis,sign):
            v=half-r;v[axis]+=r;return orig+v*np.array(sign)
        def normal(axes):
            v=np.zeros(3)
            for i,s in axes:v[i]=s
            return v/np.linalg.norm(v)
        for i in range(3):
            j,k2=(i+1)%3,(i+2)%3
            for a in (-1,1):
                corners=[]
                for b,c in ((-1,-1),(1,-1),(1,1),(-1,1)):
                    signs=[0]*3;signs[i],signs[j],signs[k2]=a,b,c;corners.append(q(i,signs))
                self.quad(*corners,m,k,normal([(i,a)]))
            for a,b in itertools.product((-1,1),repeat=2):
                lo=[0]*3;lo[i],lo[j],lo[k2]=a,b,-1;hi=lo.copy();hi[k2]=1
                self.quad(q(i,lo),q(i,hi),q(j,hi),q(j,lo),m,k,normal([(i,a),(j,b)]))
        for signs in itertools.product((-1,1),repeat=3):self.tri(*(q(j,signs) for j in range(3)),m,k,normal(enumerate(signs)))
