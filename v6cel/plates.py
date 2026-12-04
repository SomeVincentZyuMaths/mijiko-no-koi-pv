"""Original, registered cel separations. All coordinates refer to B, not the requested API size."""
from pathlib import Path
from io import BytesIO
import math
import cv2
import numpy as np
import resvg_py
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / 'exports/v6-清爽赛璐璐'
B = ROOT / 'exports/v6-第一次平视/B - 清爽赛璐璐.png'
SOURCES = (B, OUT/'原画/approach.png', OUT/'原画/reply.png')
SW, SH = 1672, 941
EYERECT = (1048, 392, 1232, 521)

def rgb(p):
    with Image.open(p) as im:
        return np.asarray(im.convert('RGB').resize((SW, SH), Image.Resampling.LANCZOS)).copy()

def separate(im, original):
    # Every pose was designed on its own flat stock. Keep fine flyaways and the little
    # open spaces between them: an exterior-colour matte, not the convex hull of a head.
    bg = np.median(im[40:620:4, 50:620:4], axis=(0,1))
    dist = np.linalg.norm(im.astype('f4')-bg, axis=2)
    region = np.ones((SH,SW), 'uint8'); region[:,:643] = 0
    if original:
        region[:] = 0
        outline = [(648,0),(1671,0),(1671,842),(1510,804),(1390,775),(1280,760),
                   (1228,750),(1193,738),(1169,728),(1137,707),(1102,684),
                   (1066,664),(1053,679),(923,685),(874,668),(833,643),(796,636),
                   (734,637),(668,604),(648,568)]
        cv2.fillPoly(region,[np.array(outline,'i4')],1)
    # Strong ink prevents the background flood from invading the peach-toned face.
    seed = ((dist>10.5) & (region!=0)).astype('uint8')
    barrier = cv2.morphologyEx(seed,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))
    bgf = (1-barrier).copy(); cv2.floodFill(bgf,None,(0,0),2)
    hard = ((bgf!=2) & (region!=0)).astype('uint8')
    # Preserve disconnected ink strokes but not single-pixel compression specks.
    n, labels, stats, _ = cv2.connectedComponentsWithStats(hard)
    keep = np.where(stats[:,cv2.CC_STAT_AREA] >= 7,1,0).astype('uint8');keep[0]=0
    hard = keep[labels]
    inner = cv2.erode(hard,np.ones((3,3),'uint8')).astype(bool)
    edge = cv2.dilate(hard,np.ones((3,3),'uint8')).astype(bool)
    a = np.where(inner,1.0,np.where(edge,np.clip((dist-3)/24,0,1),0)).astype('f4')
    a[region==0]=0
    xx=np.arange(SW)[None,:]
    a[((xx<940)|(xx>1570))&(dist<5.6)]=0 # pockets enclosed by a stray hair are air, not peach paint
    # The input already has antialiasing against warm peach; recover its non-premultiplied edge.
    fg = bg+(im.astype('f4')-bg)/np.maximum(a[:,:,None],.05)
    return np.dstack((np.clip(fg,0,255).astype('uint8'),np.round(a*255).astype('uint8')))

def find_eye(base, target):
    # The second edit redrew only a few pixels. Align using the lashes, not the page bounds.
    x,y,rr,bb = EYERECT
    temp=cv2.cvtColor(base[y:bb,x:rr],cv2.COLOR_RGB2GRAY)
    area=cv2.cvtColor(target[210:565,930:1370],cv2.COLOR_RGB2GRAY)
    score=cv2.matchTemplate(area,temp,cv2.TM_CCOEFF_NORMED)
    _,val,_,loc=cv2.minMaxLoc(score)
    if val<.58: raise ValueError(f'Eye registration unreliable: {val:.3f}')
    return (930+loc[0],210+loc[1],rr-x,bb-y)

def cuff_plate(source,whole):
    # Contact insert: take the actually drawn sleeve, including its ochre stitch.
    # Reconstruct its dark outside edge, but never take the adjacent cheek with it.
    v=source.astype('i2');r,g,b=v.transpose(2,0,1); yy,xx=np.ogrid[:SH,:SW]
    white=((r>196)&(g>193)&(b>188)&(np.maximum.reduce([r,g,b])-np.minimum.reduce([r,g,b])<16))|((b>r+5)&(g>r)&(r>120))
    knit=(g>r+1)&(r>b+4)&(g>b+12)&(xx>1410)
    seed=((white|knit)&(xx>1150)&(yy>330)&(whole[:,:,3]>128)).astype('uint8');k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5));seed=cv2.morphologyEx(seed,cv2.MORPH_CLOSE,k)
    contours,_=cv2.findContours(seed,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);m=seed*0
    for q in contours:
        if cv2.contourArea(q)>1200:cv2.drawContours(m,[q],-1,255,cv2.FILLED)
    edge=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
    ink=np.max(v,axis=2)<160;m=np.maximum(m,np.where(ink,edge,0)).astype('uint8')
    dest=whole.copy();dest[:,:,3]=np.minimum(whole[:,:,3],cv2.GaussianBlur(m,(3,3),.48));return dest

def bezier(p,t):
    t=np.asarray(t)[:,None];return (1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]

def eyelids(im, rect):
    """Local replacement, full closure has no iris. Bits of fringe outside the ink stay put."""
    x,y,w,h=rect; orig=im[y:y+h,x:x+w].copy(); X,Y=np.meshgrid(np.arange(w,dtype='f4'),np.arange(h,dtype='f4'))
    poly=np.array([(1061,452),(1070,439),(1083,427),(1099,419),(1135,410),(1178,406),(1202,406),
                   (1214,406),(1223,406),(1224,412),(1216,416),(1210,432),(1205,437),
                   (1176,480),(1150,501),(1135,510),(1123,506),(1093,446),(1069,455)],'i4')-EYERECT[:2]
    mask=np.zeros((h,w),'uint8');cv2.fillPoly(mask,[poly.astype('i4')],255)
    mask=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))
    # A linear skin field, fitted outside the eye, removes the whites AND the ink.
    skin=(mask==0)&(orig[:,:,0]>236)&(orig[:,:,1]>195)&(orig[:,:,1]<242)&(orig[:,:,2]<226)
    M=np.stack((X/w,Y/h,np.ones_like(X)),axis=-1); coef=np.linalg.lstsq(M[skin],orig[skin],rcond=None)[0]
    clean=orig.copy();clean[mask>0]=np.clip((M@coef)[mask>0],0,255).astype('uint8')
    neutral=orig.copy(); arr=[]
    # A moving pupil is clipped to the eye; the outer lash is not shifted.
    ink=np.zeros((h,w),'uint8'); pts=np.array([(1097,434),(1100,429),(1110,429),(1144,489),(1145,499),(1137,500),(1127,485)],'i4')-EYERECT[:2]
    cv2.fillPoly(ink,[pts.astype('i4')],255); ink=cv2.dilate(ink,np.ones((3,3),'uint8'))
    patch=cv2.inpaint(neutral,ink,4,cv2.INPAINT_TELEA); mx=np.float32([[1,0,-3.5],[0,1,1.]])
    pi=cv2.warpAffine(neutral,mx,(w,h)); pa=cv2.warpAffine(ink,mx,(w,h)).astype('f4')[:,:,None]/255
    arr.append(np.clip(pi*pa+patch*(1-pa),0,255).astype('uint8'))
    shut=np.interp(X[0],[0,18,44,67,93,126,151,175,w],[57,59,64,68,67,57,39,18,15]).astype('f4')[None,:]
    for factor in (.54,.19):
        ym=shut+(Y-shut)/factor
        sampled=cv2.remap(orig,X,ym,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        alpha=cv2.remap(mask,X,ym,cv2.INTER_LINEAR).astype('f4')[:,:,None]/255
        arr.append(np.uint8(np.clip(sampled*alpha+clean*(1-alpha),0,255)))
    # A freshly inked closed lash, not a scaled-to-zero open eye.
    scale=4; closed=cv2.resize(clean,(w*scale,h*scale),interpolation=cv2.INTER_CUBIC)
    def line(pts,r0,r1,color):
        curve=bezier(np.array(pts)-EYERECT[:2],np.linspace(0,1,51)); v=np.gradient(curve,axis=0);v=v/np.maximum(np.linalg.norm(v,axis=1)[:,None],1e-6)
        wid=(r0+(r1-r0)*np.linspace(0,1,len(v)))*np.sin(np.linspace(.08,3.06,len(v)))**.43
        off=np.c_[-v[:,1],v[:,0]]*wid[:,None];poly=np.vstack((curve+off,(curve-off)[::-1]));cv2.fillPoly(closed,[(poly*scale).round().astype('i4')],color,lineType=cv2.LINE_AA)
    for pts,a,b in [([(1062,449),(1106,463),(1150,478),(1219,409)],2.0,.75), ([(1062,452),(1073,451),(1087,459),(1097,457)],1.15,.8), ([(1070,456),(1080,456),(1084,460),(1092,458)],.9,.6)]:line(pts,a,b,(47,43,48))
    arr.append(cv2.resize(closed,(w,h),interpolation=cv2.INTER_AREA))
    # At the crossing the original pixel contains BOTH the open lash and the hair.
    # Bridge the hair itself instead of copying the old black cross into a blink.
    for pic in arr[1:]:
        hi=cv2.resize(pic,(w*4,h*4),interpolation=cv2.INTER_CUBIC)
        pts=np.array([(143,0),(153,12),(163,24),(174,37),(183,48)],'i4')*4
        cv2.polylines(hi,[pts],False,(91,77,84),3,cv2.LINE_AA);pic[:]=cv2.resize(hi,(w,h),interpolation=cv2.INTER_AREA)
    return arr

def flea(phase):
    """A hand-inked, articulated version of B's single speck. The two feelers beat independently."""
    q=2*math.pi*phase/24
    ink='#474347'; twig='#555052'
    def whisk(top):
        pivot=(63,15) if top else (63,17); theta=(10*math.sin(q)+3*math.sin(2*q)) if top else (-8*math.sin(q-.72)+2*math.cos(2*q))
        path=('M63 15 Q74 5 89 7' if top else 'M63 17 Q75 16 86 28')
        branches=([('72,9','72,4','77,2'),('76,8','78,4','82,3'),('81,7','83,4','86,3'),('85,7','89,5','91,4'),('72,10','72,13','75,15'),('77,8','77,12','80,13'),('82,7','82,11','85,12'),('87,7','88,10','90,11')] if top else [('69,19','69,22','69,25'),('74,20','73,25','75,28'),('78,22','77,27','79,30'),('82,25','82,29','84,32'),('73,19','75,16','78,16'),('78,22','80,19','83,20'),('83,25','86,22','88,24')]); strokes=''.join(f'<path d="M{a} Q{b} {c}"/>' for a,b,c in branches)
        return f'<g transform="rotate({theta:.2f} {pivot[0]} {pivot[1]})" fill="none" stroke="{ink}" stroke-linecap="round"><path d="{path}" stroke-width="1.55"/><g stroke-width="1.02">{strokes}</g></g>'
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="576" height="360" viewBox="0 0 96 60">
    <path d="M4.6 47.7 Q10.9 46.5 14 40 C18 26 24 17 34 14 Q39 12.4 43 13 C45.4 5.9 54.4 3.9 60.2 7.1 Q67.1 11.5 64.2 18 Q62.8 22.3 57.8 23.6 C57.3 39.4 44 51.1 30 52 Q18.5 52.8 15 46.1 L6 49 Q3.7 50 4.6 47.7Z" fill="#cec5af" stroke="{ink}" stroke-width="1.53" stroke-linejoin="round"/>
    <path d="M17.1 44 C23 50 37 50 46 41 C40 49 27 53 18 47Z" fill="#b9af9d"/>
    <path d="M8 47.7 Q15.7 45 20.4 43.2" fill="none" stroke="{twig}" stroke-width=".82" stroke-linecap="round"/>
    <ellipse cx="60.5" cy="13.25" rx="2.45" ry="3.0" fill="#302d31"/><ellipse cx="56" cy="12.9" rx="1.25" ry="1.75" fill="#514a46"/><circle cx="61.1" cy="12.5" r=".53" fill="#ede8d5"/>
    {whisk(True)}{whisk(False)}</svg>'''
    return Image.open(BytesIO(resvg_py.svg_to_bytes(svg_string=svg,skip_system_fonts=True))).convert('RGBA')
