"""Register marks in the selected native 1536x1024 drawings. PNG masters remain untouched."""
from functools import lru_cache
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from project83 import ART, LOCK

PAPER = np.float32([251.5,251.6,248.])

def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)

def unpaper(im,k):
    # Estimate the blank backing from quiet unpainted areas, not a skin/green chroma key.
    a=np.array(im.convert('RGB'),dtype='f4'); h,w=a.shape[:2]
    bg=np.float32({'zero':[250,246,240],'name':[249,246,239],'drop':[248,246,240],
                   'listen':[250,246,239],'drawer':[250,246,239]}[k]);d=a-bg
    mag=np.maximum(np.abs(d).max(axis=2)-2.5,0);coverage=smooth((mag-1.)/20.)
    lum=d@np.float32([.25,.57,.18]); chrom=.71 if k in ('zero','drawer') else .83
    delta=chrom*d+(1-chrom)*lum[:,:,None]; delta*=1.09 if k in ('drop','name') else 1.02
    pigment=np.clip(PAPER+delta/np.maximum(coverage[:,:,None],.07),0,255)
    y,x=np.ogrid[:h,:w];x=(x+.5)/w;y=(y+.5)/h
    # The two drawings with an arm cropped by the *original* cel edge print into the paper,
    # rather than showing a vertical rectangular cut in the centre of the film.
    edge=.048 if k in ('zero','name') else .023
    edgefade=smooth(x/edge)*smooth((1-x)/edge)*smooth(y/(edge*.9))*smooth((1-y)/(edge*.95))
    if k=='name':
        # Fade the open ends of the hair and shoulder like a graphite vignette, not a rectangular crop.
        edgefade*=smooth((y-(.032+.020*np.sin(19*x)+.018*np.cos(43*x)))/.12)
        edgefade*=smooth(((1-y)-(.015+.027*np.sin(21*x)))/.10)
    return Image.fromarray(np.dstack((pigment,255*coverage*edgefade)).round().astype('uint8'))

def gauge(im,k):
    # One transparent scale, projected onto both illustrations. Its zero is measured from the
    # pictured end, rather than stamped under the moving animal independently of the ruler.
    iw,ih=im.size;pw,ph=1500,145;plate=Image.new('RGBA',(pw,ph));dr=ImageDraw.Draw(plate)
    for i in range(61):
        u=26+i*24;length=46 if i%10==0 else 31 if i%5==0 else 14
        dr.line((u,5,u,5+length),fill=(71,91,92,211 if i%5==0 else 160),width=4 if i%5==0 else 3)
    font=ImageFont.truetype('C:/Windows/Fonts/pala.ttf',64)
    if k=='zero':dr.text((29,65),'0',font=font,fill=(62,83,85,234),anchor='lt')
    # Order: reading edge near zero -> far end, opposite edge far -> near.
    if k=='zero': corners=[(.450,.590),(.816,.585),(.816,.627),(.450,.634)]
    else: corners=[(.186,.824),(.721,.506),(.782,.512),(.337,.870)]
    F=cv2.getPerspectiveTransform(np.float32([[0,0],[pw-1,0],[pw-1,ph-1],[0,ph-1]]),np.float32(corners)*np.float32([iw,ih]))
    # Interpolate premultiplied data to keep fine ticks from acquiring dark fringes.
    layer=np.array(plate,dtype='f4');layer[:,:,:3]*=layer[:,:,3:]/255
    src=cv2.warpPerspective(layer,F,(iw,ih),flags=cv2.INTER_LINEAR);alpha=src[:,:,3:]/255
    rgb=np.array(im.convert('RGB'),dtype='f4');result=Image.fromarray(np.uint8(np.clip(rgb*(1-alpha)+src[:,:,:3]+.5,0,255)))
    if k=='drawer':
        # At this grazing angle a literal homography collapses the glyph to a black slot.
        # A hand-lettered perspective correction keeps the oblique near-end zero legible.
        glyph=Image.new('RGBA',(69,81));gg=ImageDraw.Draw(glyph);gg.text((5,6),'0',font=font,fill=(62,84,86,198),anchor='lt')
        glyph=glyph.crop(glyph.getbbox()).resize((19,24),Image.Resampling.LANCZOS).rotate(21,Image.Resampling.BICUBIC,expand=True)
        result.paste(glyph,(round(.245*iw),round(.821*ih)),glyph)
    return result

@lru_cache(None)
def specimen():
    # A reduction print of V8's SAME animal. At ~70 screen pixels its native single hairline
    # vanishes under mipmapping; thicken the actual silhouette/eye rather than drawing a new icon.
    from separations import cel as oldcel,swimmer_layers
    a=np.array(oldcel('10-swimmer'));m=np.uint8(a[:,:,3]>118);h,w=m.shape
    disk=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
    rim=cv2.dilate(m,disk(15));inside=cv2.erode(m,disk(11));rgb=a[:,:,:3].astype('f4');l=rgb@np.float32([.25,.57,.18]);local=cv2.GaussianBlur(l,(0,0),10)-l
    strokes=cv2.dilate(np.uint8((local>14)&(inside>0)),disk(9));ink=np.maximum(rim-inside,strokes).astype(bool)
    body=np.uint8(np.clip(rgb*.62+np.float32([203,217,204])*.38,0,255));body[ink]=[76,96,96];alpha=np.uint8(np.where(ink,247,205)*rim)
    # Pin the spot to the dark eye in this drawing, not to the centre of the bounding box.
    rx,ry=int(.379*w),int(.475*h);cv2.circle(body,(rx,ry),14,(50,68,75),-1,cv2.LINE_AA);cv2.circle(alpha,(rx,ry),14,254,-1,cv2.LINE_AA)
    return swimmer_layers(Image.fromarray(np.dstack((body,alpha))))

@lru_cache(None)
def cel(k):
    im=Image.open(ART/(k+'.png')).convert('RGB');assert im.size==(1536,1024)
    if k in ('zero','drawer'): im=gauge(im,k)
    if k=='name':
        # Lock the actual blank line to its page while the pencil/hand moves. Its original
        # pixels are exposed on a second texture; only this narrow strip is repaired below.
        a=np.array(im);m=np.zeros(a.shape[:2],'u1');cv2.line(m,(823,601),(1069,564),255,10,cv2.LINE_AA)
        cleared=cv2.inpaint(a,m,5,cv2.INPAINT_TELEA);diff=np.max(np.abs(cleared.astype('i2')-a),axis=2)
        keep=((m>0)&(diff>2)).astype('u1')*255;mask=cv2.GaussianBlur(cv2.dilate(keep,np.ones((3,3),'u1')),(3,3),.55)
        ink=unpaper(im,k);rgba=np.array(ink);rgba[:,:,3]=(rgba[:,:,3].astype('u2')*mask//255).astype('u1')
        return unpaper(Image.fromarray(cleared),k),Image.fromarray(rgba)
    return unpaper(im,k),None
