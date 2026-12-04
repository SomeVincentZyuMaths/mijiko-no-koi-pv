"""Register four original shot plates and their closed-eye correction. Rose is a matte, not a scene colour."""
from functools import lru_cache
import hashlib
import cv2
import numpy as np
from PIL import Image
from stage import OUT,DIR

FILES=['01-hold','02-look','03-open','04-distance','05-blink']
LOCK=['343df6e92b232bbcae3614e9d58b86a2ed455a69a9280340c9a62cb28d9a0dd5','c61fb5e973c4c97f03ac0111bd39d84f59b5a1c68bd65a1138bc4e138d28ad73','038aad3d6d1196292c81933107d07c74267fdfdb721a472c6f09cfb23da73349','9b2fb0bc358b6fc26f7b38bf8ee54825722a3be73ccad7e9e115d30bb6dc6766','3421eb453675bd36a6079c71bd757e075ac7db6d3977b844c120620079dd3614']
# Coordinates on the 380×570 registration sheets, measured on the actual returned images.
NEAR=[[(25,199),(61,197),(77,209),(86,205),(106,200),(128,198),(150,202),(171,211),(180,220),(188,224),(194,231),(196,247),(201,254),(191,269),(158,274),(145,282),(111,263),(72,265),(29,247)],
      [(5,267),(35,273),(58,283),(70,278),(92,266),(121,260),(154,257),(180,261),(207,272),(230,289),(242,301),(259,303),(274,309),(282,319),(288,348),(280,375),(255,371),(228,375),(195,385),(124,370),(81,353),(61,348),(4,341)],
      [(25,192),(61,196),(70,205),(88,199),(112,195),(135,194),(152,198),(174,207),(188,217),(191,233),(196,242),(197,259),(184,270),(152,282),(103,273),(66,260),(28,246)]]
CHARM=[(323,319,323,362),None,(322,316,323,359)]

@lru_cache(maxsize=1)
def lut():
    # Interpolate local colour corrections, not a five-bin posterisation; antialiased ink stays continuous.
    rules=[((217,219,211),(239,253,249)),((208,214,203),(228,247,242)),((196,203,193),(211,230,223)),((236,229,219),(253,253,248)),((232,214,202),(252,240,238)),((224,199,187),(246,221,217)),((217,173,164),(240,197,196)),((220,205,180),(235,226,202)),((201,183,153),(212,201,173)),((231,207,148),(251,219,140)),((88,108,115),(53,83,96)),((72,88,95),(49,72,84)),((115,127,127),(100,120,127)),((142,148,143),(145,158,156)),((168,155,173),(174,163,190)),((48,65,75),(42,63,76)),((248,243,233),(255,254,250))]
    g=np.indices((33,33,33),dtype=np.float32).transpose(1,2,3,0)*8; numerator=np.zeros_like(g);denom=np.zeros(g.shape[:-1],np.float32)
    for src,dst in rules:
        s=np.array(src,dtype='f4');d=g-s; chrom=(d[...,:2]-d[...,1:]);dist=(d*d).sum(axis=-1)+(chrom*chrom).sum(axis=-1)*2.3
        w=1/(dist+29.)**1.76;numerator+=w[...,None]*(np.array(dst)-s);denom+=w
    return numerator/denom[...,None]

def plate(path):
    a=np.asarray(Image.open(path).convert('RGB')).copy();h,w=a.shape[:2];af=a.astype('f4');edge=np.vstack((af[:6,::8].reshape(-1,3),af[::8,-3:].reshape(-1,3),af[::8,:3].reshape(-1,3)))
    rose=edge[(edge[:,0]-edge[:,1]>34)&(np.abs(edge[:,1]-edge[:,2])<11)];bg=np.median(rose,axis=0)
    d=af-bg;ch1=d[:,:,0]-d[:,:,1];ch2=d[:,:,1]-d[:,:,2];dist=np.sqrt(ch1**2+ch2**2*2+.048*np.sum(d*d,axis=-1));seed=np.uint8(dist>12.8)
    # Preserve skin and interior rosy hatching. Exact matte-colour holes (e.g. an opened palm) stay transparent.
    cc,lab,stats,_=cv2.connectedComponentsWithStats(seed);keep=(stats[:,4]>9).astype('uint8');keep[0]=0;seed=keep[lab];closed=cv2.morphologyEx(seed,cv2.MORPH_CLOSE,np.ones((3,3),'u1'))
    core=cv2.erode(closed,np.ones((3,3),'u1'));fringe=cv2.dilate(closed,np.ones((3,3),'u1'));alpha=np.maximum(core,np.clip((dist-4.3)/20,0,1)*fringe)
    clean=np.clip((af-(1-alpha[:,:,None])*bg)/np.maximum(alpha[:,:,None],.10),0,255);a8=clean.astype('u1');ix=((a8.astype('u2')+4)//8).astype('u1');diff=lut()[ix[:,:,0],ix[:,:,1],ix[:,:,2]];rgb=np.clip(clean+diff,0,255).astype('u1')
    return np.dstack((rgb,np.uint8(alpha*255+.5)))

def polygon(shape,points):
    h,w=shape[:2];m=np.zeros((h,w),'u1');pts=np.int32([[round(x*w/380),round(y*h/570)] for x,y in points]);cv2.fillPoly(m,[pts],255,lineType=cv2.LINE_AA);return m

def peel(a,m,radius=10):
    """Print near plate; only reconstruct the few pixels its motion can uncover, never invent a whole arm."""
    alpha=a[:,:,3];near=a.copy();near[:,:,3]=np.uint8(alpha.astype('u2')*m.astype('u2')//255);back=a.copy()
    # Inpaint a narrow rim straddling the separation; keep the hidden interior for stable covered pixels.
    binary=((m>96)&(alpha>12)).astype('u1');k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(radius*2+1,radius*2+1));rim=binary-cv2.erode(binary,k)
    q=cv2.inpaint(a[:,:,:3].copy(),rim*255,4,cv2.INPAINT_TELEA);back[:,:,:3]=q
    # Do not leave a duplicate outline at the exterior of the cut figure.
    ext=cv2.dilate(np.uint8(alpha<60),k)!=0;hide=ext&(binary!=0);back[:,:,3][hide]=0
    return back,near

def sm(x):z=np.clip(x,0,1);return z*z*(3-2*z)

def closed_exposure(body):
    # Locked original correction cel. 294 independent SIFT/RANSAC inliers around the *unchanged* drawing.
    # Inked hair, lids and skin are printed together, so no inpainted pixels cut through the fringe.
    path=OUT/DIR[8]/'原画'/(FILES[4]+'.png');assert hashlib.sha256(path.read_bytes()).hexdigest()==LOCK[4]
    src=plate(path);mat=np.float32([[.999975765,.0000280663,.127859],[-.0000280663,.999975765,.086057]])
    h,w=body.shape[:2];src=cv2.warpAffine(src,mat,(w,h),flags=cv2.INTER_CUBIC);mask=polygon(body.shape,[(68,204),(84,193),(123,194),(147,209),(169,200),(184,184),(236,181),(246,198),(244,236),(222,251),(190,251),(162,240),(147,241),(127,251),(87,252),(68,236)])
    m=cv2.GaussianBlur(mask,(0,0),3.0).astype('f4')[:,:,None]/255;out=body.copy();out[:,:,:3]=np.uint8(body[:,:,:3]*(1-m)+src[:,:,:3]*m+.5);return out

def glance_down(a):
    # Only the small core of each pupil changes fixation; upper lash, bangs and outer iris never get warped.
    im=a.copy();s=a.shape[1]/380
    for cx,cy in ((114.6,227.5),(212.4,219.8)):
        x0=round((cx-10)*s);x1=round((cx+10)*s);y0=round((cy-10)*s);y1=round((cy+10)*s);roi=a[y0:y1,x0:x1,:3].copy();gy,gx=np.indices(roi.shape[:2],dtype='f4');x=(gx+x0)/s;y=(gy+y0)/s
        radius=np.sqrt(((x-cx+1.6)/6.8)**2+((y-cy-1.5)/7.3)**2);z=1-sm((radius-.43)/.57)
        im[y0:y1,x0:x1,:3]=cv2.remap(roi,(gx+2.30*s*z).astype('f4'),(gy-2.50*s*z).astype('f4'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    return im

def prepare(f,n):
    path=OUT/DIR[8]/'原画'/(FILES[n]+'.png');assert hashlib.sha256(path.read_bytes()).hexdigest()==LOCK[n],f'Unregistered V8 cel: {path.name}'
    a=plate(path)
    if n==3:
        # Reverse the insert so the creature's whiskers still point to screen left. Split the open hand in true negative space.
        a=np.ascontiguousarray(a[:,::-1]);m=polygon(a.shape,[(0,570),(0,415),(66,357),(114,299),(164,307),(224,322),(247,375),(238,399),(194,444),(193,570)]);back,near=peel(a,m,12)
        return dict(main=[f.upload(Image.fromarray(back))],near=f.upload(Image.fromarray(near)),charm=None)
    body,near=peel(a,polygon(a.shape,NEAR[n]),14);ch=None
    if CHARM[n]:
        x,y,cx,cy=CHARM[n];m=polygon(a.shape,[(x-3,y),(x+4,y),(cx+4,cy-20),(cx+9,cy-15),(cx+12,cy-6),(cx+10,cy+9),(cx+4,cy+16),(cx-6,cy+16),(cx-12,cy+9),(cx-11,cy-13),(cx-3,cy-19)])
        # Reconstruct this very small patch of the bag completely so the charm can swing clear of its old ink.
        ch=a.copy();ch[:,:,3]=np.uint8(a[:,:,3].astype('u2')*m.astype('u2')//255);body[:,:,:3]=cv2.inpaint(body[:,:,:3].copy(),m,8,cv2.INPAINT_TELEA);ch=f.upload(Image.fromarray(ch))
    variants=[body,closed_exposure(body),glance_down(body)] if n==1 else [body]
    return dict(main=[f.upload(Image.fromarray(k)) for k in variants],near=f.upload(Image.fromarray(near)),charm=ch)
