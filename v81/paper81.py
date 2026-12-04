"""Register new exposures in their source coordinates. No network, no generated text."""
from functools import lru_cache
import hashlib
import cv2
import numpy as np
from PIL import Image,ImageFilter,ImageDraw,ImageOps
from cels8 import lut,plate
from timeline81 import ART,LOCK

def raw(k):
    p=ART/(k+'.png'); assert hashlib.sha256(p.read_bytes()).hexdigest()==LOCK['selected'][k]['sha256'],k
    return p
def scar(p):
    # The relief in this drawing is nearly the same rose as the original backing. A chroma key
    # would throw away precisely the marks we need. Transfer the *local luminance residual* instead.
    rgb=np.asarray(Image.open(p).convert('RGB'),dtype='float32');h,w=rgb.shape[:2];y,x=np.ogrid[:h,:w];x=x/w;y=y/h
    l=rgb@np.array([.26,.57,.17],np.float32);ref=np.median(np.concatenate([l[:50].ravel(),l[-50:].ravel(),l[:,:65].ravel(),l[:,-65:].ravel()]))
    residual=l-ref;high=l-cv2.GaussianBlur(l,(0,0),8.);rr=np.sqrt(((x-.479)/.228)**2+((y-.444)/.296)**2)
    valid=(np.clip((1.23-rr)/.2,0,1)+np.exp(-((x-.505)/.16)**2-((y-.735)/.055)**2)).clip(0,1)
    native=np.clip((-residual-2.)*1.4+np.maximum(-high-.9,0)*5.4,0,178)*valid
    light=np.clip((residual-1.4)*3.,0,54)*valid;wash=19.*np.clip((1.02-rr)/.16,0,1)
    a=Image.new('RGBA',(w,h));paint=Image.new('RGBA',(w,h),'#bcba9d');paint.putalpha(Image.fromarray(np.uint8((wash+light).clip(0,100))));a.alpha_composite(paint)
    paint=Image.new('RGBA',(w,h),'#637979');paint.putalpha(Image.fromarray(np.uint8(native)));a.alpha_composite(paint)
    # Preserve the drawing of the nail, not a symbolic vector pin.
    top=plate(p);mask=((x>.47)&(x<.55)&(y>.105)&(y<.202));top[:,:,3]=np.uint8(top[:,:,3]*mask);a.alpha_composite(Image.fromarray(top));return a
@lru_cache(None)
def image(k):
    path=raw(k)
    if k=='scar':return scar(path)
    im=Image.open(path).convert('RGBA');a=np.array(im)
    if (a[:,:,3]<16).mean()>.08:
        # Remove generator's translucent matte haze outside the ink, not the ivory pages.
        z=np.clip((a[:,:,3].astype('f4')-30)/195,0,1);a[:,:,3]=np.uint8(255*z*z*(3-2*z));ix=((a[:,:,:3].astype('u2')+4)//8).astype('u1');a[:,:,:3]=np.uint8(np.clip(a[:,:,:3]+lut()[ix[:,:,0],ix[:,:,1],ix[:,:,2]],0,255));return Image.fromarray(a)
    return Image.fromarray(plate(path))
def mask(im,points,blur=1.1):
    w,h=im.size;m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[np.int32([(x*w,y*h) for x,y in points])],255,lineType=cv2.LINE_AA);return cv2.GaussianBlur(m,(0,0),blur) if blur else m
def extract(im,m):
    a=np.array(im);a[:,:,3]=np.uint8(a[:,:,3].astype('f4')*m/255+.5);return Image.fromarray(a)
def ellipse(im,x,y,rx,ry):
    w,h=im.size;yy,xx=np.ogrid[:h,:w];r=((xx/w-x)/rx)**2+((yy/h-y)/ry)**2;return np.uint8(255*np.clip((1-r)/.13,0,1))
def registered_tables():
    bef=image('seats');aft=image('returned');a=np.array(bef);b=np.array(aft);h,w=a.shape[:2];assert a.shape==b.shape
    # Match immutable corners on the top of the table, not points on the moving stool.
    def gray(src):
        im=Image.fromarray(src);white=Image.new('RGBA',im.size,'#faf9f5');white.alpha_composite(im);return cv2.cvtColor(np.array(white)[:,:,:3],cv2.COLOR_RGB2GRAY)
    g1,g2=gray(a),gray(b);top=np.zeros((h,w),np.uint8);top[:int(.45*h)]=255;sift=cv2.SIFT_create(nfeatures=1100);p,d=sift.detectAndCompute(g2,top);q,e=sift.detectAndCompute(g1,top)
    good=[m for m,n in cv2.BFMatcher().knnMatch(d,e,k=2) if m.distance<.71*n.distance];T,inliers=cv2.estimateAffinePartial2D(np.float32([p[m.queryIdx].pt for m in good]),np.float32([q[m.trainIdx].pt for m in good]),method=cv2.RANSAC,ransacReprojThreshold=2.5)
    assert T is not None and int(inliers.sum())>=18 and abs(T[0,0]-1)<.03 and max(abs(T[:,2]))<18,(len(good),T)
    b=cv2.warpAffine(b,T,(w,h),flags=cv2.INTER_LINEAR);zone=mask(bef,[(.315,.57),(.373,.55),(.427,.525),(.535,.524),(.569,.444),(.753,.427),(.790,.697),(.745,.764),(.608,.769),(.618,.938),(.327,.961)],3.)[:,:,None]/255.
    return Image.fromarray(np.uint8(a*(1-zone)+b*zone+.5)),{'features':int(inliers.sum()),'affine':T.round(6).tolist()}
def layers():
    out={k:image(k) for k in LOCK['selected']};out['returned'],registration=registered_tables()
    f=out['focus'];out['wheel']=extract(f,ellipse(f,.4718,.411,.056,.087));out['rack']=extract(f.filter(ImageFilter.GaussianBlur(2.9)),mask(f,[(.105,.557),(.42,.557),(.42,.78),(.102,.78)],6.))
    # Two independently exposed pieces of the door, preserving foreground overlap with the bag.
    im=out['enter'];m=mask(im,[(.556,.008),(.704,.008),(.704,.300),(.732,.3),(.732,.352),(.705,.352),(.705,.895),(.649,.914),(.618,.836),(.594,.793),(.56,.765)],.7);out['jamb']=extract(im,m);out['enterBody']=extract(im,255-m)
    # On the way out the girl is no longer in front of this door. Rebuild that previously
    # occluded strip out of its own uninterrupted paint, not a sliver of the earlier backpack.
    w,h=im.size;xx=lambda v:round(w*v);yy=lambda v:round(h*v);clean=Image.new('RGBA',im.size);strip=im.crop((xx(.664),yy(.022),xx(.692),yy(.277)));strip=strip.resize((xx(.137),yy(.232)),Image.Resampling.BICUBIC)
    for j in range(4):clean.alpha_composite(ImageOps.flip(strip) if j%2 else strip,(xx(.564),yy(.012+j*.232)))
    d=ImageDraw.Draw(clean);d.line([(xx(.564),yy(.012)),(xx(.562),yy(.54)),(xx(.565),yy(.938))],fill='#8e9b98',width=3);d.line([(xx(.581),yy(.016)),(xx(.578),yy(.65)),(xx(.58),yy(.934))],fill='#c4c7b9',width=2);d.line([(xx(.7),yy(.012)),(xx(.7),yy(.935)),(xx(.566),yy(.94))],fill='#a8afa3',width=3)
    handle=extract(im,mask(im,[(.615,.292),(.668,.29),(.671,.311),(.730,.311),(.730,.345),(.672,.346),(.67,.36),(.617,.36)],.65));clean.alpha_composite(handle);out['jambClean']=clean
    im=out['leave'];bag=mask(im,[(.348,.318),(.389,.292),(.432,.294),(.468,.303),(.526,.285),(.58,.293),(.623,.315),(.646,.342),(.653,.374),(.665,.424),(.65,.456),(.608,.473),(.414,.479),(.369,.46),(.336,.432),(.337,.365)],1.2);out['laggingBag']=extract(im,bag)
    im=out['book'];m=mask(im,[(.600,.719),(.641,.681),(.873,.551),(.887,.553),(.891,.583),(.876,.599),(.647,.713),(.601,.731)],1.4)
    a=np.array(im);m=cv2.dilate(m,np.ones((7,7),np.uint8));out['pencil81']=extract(im,m);a[:,:,:3]=cv2.inpaint(a[:,:,:3].copy(),np.uint8(m>8)*255,6.,cv2.INPAINT_TELEA);out['bookBase']=Image.fromarray(a)
    im=out['reverse'];m=mask(im,[(0,.63),(.075,.66),(.26,.675),(.45,.739),(.59,.744),(.78,.699),(.93,.66),(1,.64),(1,1),(0,1)],1.6);out['meniscus']=extract(im,m);out['through']=extract(im,255-m)
    im=out['scuff'];left=mask(im,[(0,0),(.56,0),(.565,1),(0,1)],.5);out['nearFoot']=extract(im,left);out['farFoot']=extract(im,255-left)
    return out,registration
