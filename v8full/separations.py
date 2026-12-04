"""New exposure plates: preserve source pixels, remove matte, register in subject space.

The matching figure and props live in different planes. No model or network is used here.
"""
from pathlib import Path
import hashlib,json,math
import cv2
import numpy as np
from PIL import Image
from cels8 import lut,plate
from litho7 import drawing,p,lines,circ

HERE=Path(__file__).resolve().parent
ART=HERE.parent/'exports/v8-把话藏进袖口/全曲原画'

def locked_files():
    return json.loads((HERE/'art-lock.json').read_text('utf8'))['art']

def cel(name):
    entry=locked_files()[name];path=ART/(name+'.png')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('Unregistered cel: '+name)
    im=Image.open(path).convert('RGBA');a=np.array(im);ms=a[:,:,3]
    if np.mean(ms<12)>.08:
        # Some edits returned genuine alpha. Lift the faint fringe of matte haze, NOT skin highlights.
        # No rose keying inside the body: cheeks, blush marks and paper highlights survive.
        z=np.clip((ms.astype('f4')-37)/188,0.,1.);z=z*z*(3.-2.*z)
        solid=np.uint8(z>.45);num,labels,stats,_=cv2.connectedComponentsWithStats(solid)
        include=np.array([False]+[v>=9 for v in stats[1:,4]]);core=include[labels].astype('u1');edge=cv2.dilate(core,np.ones((5,5),'u1'))
        alpha=(255*z*edge+.5).astype('u1');rgb=a[:,:,:3];ix=((rgb.astype('u2')+4)//8).astype('u1');cor=lut()[ix[:,:,0],ix[:,:,1],ix[:,:,2]]
        a=np.dstack((np.clip(rgb.astype('f4')+cor,0,255).astype('u1'),alpha))
    else:
        a=plate(path)
    out=Image.fromarray(a);box=out.getchannel('A').point(lambda x:255 if x>=96 else 0).getbbox()
    if not box:raise ValueError('Empty cel: '+name)
    x0,y0,x1,y1=box;pad=max(5,round(max(x1-x0,y1-y0)*.016));return out.crop((x0-pad,y0-pad,x1+pad,y1+pad))

def lid_patch(open_im,closed_im):
    a=np.array(open_im);h,w=a.shape[:2]
    # 56 SIFT/RANSAC inliers outside the eyes, on the hair, collar and knit. Only emulsion inside the two windows changes.
    mat=np.float32([[.999292526,-.000298699,-4.70341345],[.000298699,.999292526,-.13753172]])
    shut=cv2.warpAffine(np.array(closed_im),mat,(w,h),flags=cv2.INTER_CUBIC);mask=np.zeros((h,w),'u1')
    for poly in [[(.167,.45),(.231,.444),(.30,.463),(.316,.481),(.308,.539),(.23,.544),(.179,.509)],[(.408,.447),(.49,.427),(.577,.437),(.573,.493),(.53,.528),(.43,.525),(.399,.487)]]:
        cv2.fillPoly(mask,[np.int32([(x*w,y*h) for x,y in poly])],255)
    m=cv2.GaussianBlur(mask,(0,0),2.1)[:,:,None]/255.;a[:,:,:3]=np.uint8((1-m)*a[:,:,:3]+m*shut[:,:,:3]+.5);return Image.fromarray(a)

def swimmer_layers(im):
    a=np.array(im);h,w=a.shape[:2];m=np.zeros((h,w),'u1')
    pts=[(0,0),(.33,0),(.331,.41),(.315,.495),(.285,.532),(0,.56)]
    cv2.fillPoly(m,[np.int32([(x*w,y*h) for x,y in pts])],255,lineType=cv2.LINE_AA)
    fore=a.copy();back=a.copy();fore[:,:,3]=np.uint8(a[:,:,3].astype('u2')*m//255);back[:,:,3]=np.uint8(a[:,:,3].astype('u2')*(255-m)//255)
    return Image.fromarray(back),Image.fromarray(fore)

INK='#697f86';PALE='#c2cfc9';DEEP='#415d66';BRASS='#ecd28c';PAPER='#f8f7ed'
def ink_layers():
    out={}
    def make(key,w,h,s,mag=2.):out[key]=drawing(w,h,s,mag)
    # An old riveted dial, minute and hour drawings rotate about the same physical pin.
    s=p('M153 12 C234 7 290 73 290 151 C291 223 235 286 152 288 C72 289 12 232 12 151 C10 76 71 12 153 12Z','#d7e1da',DEEP,2.4)
    s+=p('M151 20 C225 15 283 80 281 152 C280 225 225 279 151 280 C75 278 19 224 20 150 C21 79 75 21 151 20Z','#fbf9ef',INK,1.15)
    s+=lines(['M191 19 Q245 35 270 89','M26 190 Q39 231 69 252','M250 248 l7 -6 -1 -4 5 0'], '#93a6a2',1.3)
    for i in range(60):
        a=i*math.tau/60-math.pi/2;dx,dy=math.cos(a),math.sin(a);r=121.5+(i%7)*.23;length=10 if i%5==0 else 3.1
        s+=p(f'M{150+dx*r:.2f} {150+dy*r:.2f} l{-length*dx:.2f} {-length*dy:.2f}',s=DEEP if i%5==0 else '#b9c5bd',w=2.1 if i%5==0 else 1.)
    make('dial',300,300,s,3)
    for k,end,col in [('hour',53,DEEP),('minute',22,INK),('sweep',15,'#bb955f')]:
        if k=='sweep':s=p(f'M150 168 L150 {end}',s=col,w=1.5)+circ(150,167,2.2,3.8,col)
        else:s=p(f'M147.7 155 L148.6 {end+5} L150 {end} L151.7 {end+4} L152.2 155Z',col)
        make(k,300,300,s,3)
    make('rivet',20,20,circ(10,10,5,5,'#d3c18b')+circ(10.5,9.6,2,2,DEEP),3)
    # Converging window rails, no enclosing room or hard compositing panel.
    make('window',560,390,lines(['M24 344 L518 284','M26 350 L523 290','M75 338 L72 103 Q72 99 75 97 L311 68','M79 333 L77 104 L309 75','M265 313 L261 77','M269 313 L265 78','M72 204 L441 160','M73 207 L405 167'],'#bdcac5',1.4)+lines(['M346 71 L464 57','M23 355 L196 336'],'#d6dad2',1.1))
    # Notebook viewed almost from above. The turned leaf is printed on a separate exposure.
    s=p('M16 62 Q108 29 198 59 Q285 21 399 38 L411 213 Q294 202 207 237 Q100 211 26 235Z','#dfd6b9',INK,2)
    s+=p('M18 53 Q110 20 197 51 L207 230 Q113 202 26 225Z','#fbf9ec',INK,1.35)+p('M197 51 Q294 17 399 27 L405 201 Q291 199 207 230Z','#f3f4e9',INK,1.35)
    s+=lines(['M201 60 Q204 124 208 218','M30 229 Q124 209 199 232','M222 228 Q295 205 392 207','M45 168 Q60 164 83 164','M46 174 Q60 171 73 171'],'#c5c5b0',1.4)
    s+=p('M91 111 C70 93 98 77 122 84 C150 91 143 110 126 114 M120 116 Q109 119 100 114',s='#aebfba',w=1.5)
    s+=p('M291 143 Q285 125 298 125 Q314 124 320 138 Q317 148 300 148Z',s=INK,w=1.4)+lines(['M293 131 Q278 121 278 110 M281 121 l-9 -5','M293 130 Q282 127 277 128','M319 138 l7 5'],INK,1.)+circ(294,132,1.8,1.8,INK)
    make('book',430,250,s,3)
    make('leaf',430,250,p('M197 51 Q240 24 302 23 Q318 61 314 108 Q290 150 207 230 Q205 149 197 51Z','#faf8e9',INK,1.25)+p('M204 66 Q239 47 281 43',s='#c6cbbd',w=1.),3)
    make('pencil',246,26,p('M10 16 L29 6 L231 5 Q237 5 238 10 L237 14 L31 17Z','#e1ce9f',INK,1.2)+p('M10 16 L17 12 L18 15Z',DEEP)+p('M32 11 L226 10',s='#b39a70',w=.9),3)
    # Three open waterlines, one thin rolling mark, and a small drop with a single white rim.
    make('ripple',280,96,lines(['M9 54 C31 28 98 14 158 18 C208 20 250 31 261 43','M255 51 C221 78 126 80 68 66','M36 60 Q24 56 22 51'],'#9eb7b4',1.9)+p('M195 68 Q212 67 227 61',s='#d1c79e',w=1.4))
    make('bubble',90,66,p('M9 38 C9 23 29 9 46 10 C65 10 81 22 80 36 Q71 53 47 54 C27 55 13 48 9 38Z','#e6f2ec','#96b1b2',1.6)+p('M20 29 Q26 20 35 18',s='#ffffff',w=3.1)+circ(54,42,2,1.7,'#a799ab'),3)
    make('thread',340,100,p('M8 15 C69 19 86 81 152 80 C230 79 224 15 328 24',s='#b29c69',w=1.6)+p('M318 23 q8 -3 12 2',s='#d6bd82',w=1.))
    make('sill',780,36,lines(['M5 24 Q307 17 576 12 L773 9','M28 27 Q209 24 400 19','M609 14 L759 11'],'#adbbb4',1.45))
    make('glint',94,66,lines(['M10 45 Q25 37 38 34','M35 19 L47 26','M51 8 l3 13'],'#b89e6b',1.65),3)
    return out
