"""Original ink cels. Local joint rotations, head replacement and articulated fingers, not a translated still."""
from io import BytesIO
from functools import lru_cache
import math
import resvg_py
from PIL import Image
I='#263138'; L='#515756'; W='#faf8ed'; S='#eeeade'; M='#b7d6d6'; K='#b3ab95'; D='#454d50'
def p(d,f='none',s=I,w=2.2):return f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
def g(t,*s):return '<g transform="'+t+'">'+''.join(s)+'</g>'
def spot(x,y,r,col):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"/>'
def leg(a,other):
    return g(f'rotate({a} 210 402)',p('M192 395 Q188 438 178 474 L174 535 Q172 553 174 566 L193 571 Q197 558 199 539 L213 480 Q225 448 230 406Z',S),p('M176 526 Q185 532 201 528 L193 576 171 572Z',D),p('M173 558 Q183 563 196 559 L194 573 Q190 578 191 584 L184 590 143 589 Q138 586 145 579 L164 572Z',I),p('M143 586 Q162 589 189 583',s='#9caaa5',w=1.4))
def head(blink,mouth):
    back=p('M141 103 C137 55 176 34 210 43 Q246 39 266 68 Q287 91 273 130 Q265 166 279 179 L267 174 276 192 Q258 184 248 165 Q250 194 228 206 Q218 199 220 179 Q201 203 179 200 L189 177 Q166 188 154 180 Q161 170 159 157 Q145 147 141 103Z',D)
    neck=p('M202 166 Q214 187 206 203 L194 215 Q204 239 229 231 L243 206 Q221 196 224 164Z',S)
    face=p('M155 97 Q168 72 209 72 Q246 77 250 111 L241 148 Q234 158 221 162 Q211 181 186 185 Q177 184 165 173 L152 166 Q149 163 154 159 L144 153 Q140 151 143 147 L150 137 Q148 119 155 97Z',W)
    ear=p('M223 137 Q230 121 240 130 Q248 140 236 151 Q231 156 226 153',S)+p('M231 144 Q238 132 240 139',w=1.3)
    eye=p('M154 135 Q164 126 174 132 Q167 142 157 140Z',W,w=1.5)+p('M155 133 Q164 127 174 131 L171 134 Q162 131 155 136Z',I,w=1)+p('M159 133 Q162 130 166 133 Q168 140 161 140 Q158 139 159 133Z',I,w=1)+spot(162,134,1.5,W)
    eye2=p('M182 132 Q193 121 208 126 Q202 140 188 140 Q184 138 182 132Z',W,w=1.6)+p('M180 132 Q190 120 204 124 L211 121 208 127 Q194 124 181 134Z',I,w=1)+p('M187 129 Q191 125 197 127 Q200 137 193 139 Q186 140 187 129Z',I,w=1)+spot(191,129,2,W)
    if blink:eye=p('M154 136 Q162 140 172 134',w=2.4);eye2=p('M182 133 Q194 141 207 129',w=2.7)
    features=p('M153 124 Q162 119 171 121 M185 116 Q195 111 205 116',s=L,w=1.7)+eye+eye2+p('M156 146 L153 151 157 152 M169 149 l-2 4 m6 -5 -2 4 m29 -7 -2 4 m6 -5 -2 4',s='#af9d8e',w=1.3)
    mouthShape=['M162 163 Q167 161 172 162','M162 163 Q168 159 173 161 Q169 169 165 168Z','M161 163 Q169 158 175 161 Q172 175 165 171Z'][mouth]
    hair=p('M141 112 Q135 88 147 68 C164 42 202 39 219 48 Q251 43 264 68 Q276 92 258 118 L245 136 245 117 Q233 144 213 151 Q222 130 222 111 Q203 124 181 128 Q194 111 196 97 Q180 115 162 120 L168 108 147 125 152 109 139 119Z',D)+p('M143 90 Q159 59 195 55 M158 102 Q177 70 194 67 M199 112 Q210 94 213 69 M225 124 Q249 101 246 78 M259 140 Q255 163 262 173',s='#737a76',w=1.5)
    pin=p('M227 87 l18 6 -1 4 -18 -6Z',M,w=1.4)+p('M225 92 l17 8 -2 3 -17 -8Z','#ebe0a9',w=1.3)
    tuft=p('M195 49 Q187 30 166 31 Q183 24 202 43 Q207 24 222 21 Q208 32 207 47',D,w=1.8)
    return back+neck+face+ear+features+p(mouthShape,I if mouth else 'none',w=1.5)+hair+pin+tuft

def clothes():
    skirt=p('M169 316 Q200 307 250 318 Q258 356 283 418 Q254 439 220 433 Q186 447 146 424 L139 418 Q163 351 169 316Z',D)+p('M184 337 Q177 390 158 423 M207 339 Q206 399 196 430 M232 337 Q241 392 249 427 M242 341 Q260 394 272 418',s='#919792',w=1.5)+p('M147 415 Q205 442 278 412',s='#b8b8aa',w=1.2)
    coat=p('M196 200 Q186 205 163 216 Q154 224 156 252 L161 275 Q153 307 146 332 Q165 344 195 338 L209 327 216 343 Q244 349 266 332 Q254 309 254 277 Q273 236 253 217 L233 202Z',S)+p('M190 208 L206 233 225 226 232 207 241 210 Q235 226 226 241 L211 252 199 234 180 215Z',W)+p('M205 228 L216 230 225 224 222 234 216 238 218 268 210 278 204 266 211 237Z',M)+p('M196 222 L209 247 191 238 185 245 177 218 M234 216 L227 240 214 255 M212 255 L204 323 M162 306 L185 310 184 317 161 314Z M239 304 l13 -4 2 5 -14 4Z',s=L,w=1.7)
    coat+=p('M157 328 Q175 337 194 330 M218 334 Q240 338 257 329',s=L,w=1.3)+spot(201,289,2.1,I)+spot(199,315,2.1,I)
    bag=p('M242 211 L248 214 Q231 269 185 319 L180 315 Q223 263 242 211Z',K,w=1.6)+p('M158 307 Q174 304 187 312 L189 348 Q184 357 158 351 L152 344Z',K)+p('M153 315 L184 318 181 330 154 328Z',S,w=1.5)+spot(169,325,2,I)
    return skirt+coat+bag

def arm(upper,fore,prop,fingers,hand_only=False):
    # Sleeve, cuff and hand rotate about different joints. Raised bottle stays vertical in the grip.
    sh=p('M-10 -4 Q-1 -11 10 -3 Q17 10 16 29 L19 56 Q14 69 -10 66 L-16 55 Q-12 28 -14 17Z',S)+p('M-9 16 Q-9 38 -13 47 M6 48 l8 8',s='#a09e91',w=1.4)
    lower=p('M-12 -4 Q-2 -13 12 -6 Q20 10 13 29 L11 53 Q4 58 -12 54 L-18 47 Q-16 21 -12 -4Z',S)+p('M-17 45 Q-4 51 14 46 L13 56 Q4 61 -14 56Z',M)+p('M-12 47 Q-5 49 1 50',s=W,w=1.3)
    if prop:
        obj=g(f'rotate({-(upper+fore)} 0 64)',p('M-6 39 L-6 52 Q-15 55 -15 61 L-15 83 Q-14 87 -9 88 L9 88 Q15 86 15 80 L14 60 Q13 55 6 52 L6 39Z','#e2efea',w=1.8),p('M-14 66 Q-5 69 3 66 Q10 64 14 66 L14 81 Q14 86 8 86 L-9 86 Q-14 86 -14 81Z',M,s='none'),p('M-8 35 L8 35 8 43 -8 43Z','#e7d396',w=1.8),p('M-9 72 L9 72 9 80 -9 80Z',W,w=1),p('M-5 76 h8',w=1))
        hand=p('M-9 55 Q-2 53 5 56 L10 62 Q10 65 5 65 L0 61 6 67 Q7 70 3 70 L-2 66 1 70 Q0 74 -4 71 L-11 65Z',W,w=1.6)
    else:
        obj=''; hand=p('M-10 55 Q-3 53 7 55 L9 63 16 73 Q17 77 13 76 L7 69 13 80 Q13 83 10 82 L2 72 8 83 Q7 85 4 82 L-4 73 -1 80 Q-2 83 -6 79 L-13 66Z' if fingers else 'M-10 55 Q-2 54 7 55 L10 62 9 72 Q7 76 4 72 L4 67 2 74 Q0 76 -2 72 Q-6 76 -10 69 L-13 63Z',W,w=1.6)
    return g(f'rotate({upper})','' if hand_only else sh,g(f'translate(2 58) rotate({fore})','' if hand_only else lower,obj,hand))
# lean, head, forward upper / forearm, rear upper / forearm, ankle, mouth, bottle
POSE=[(-5,-10,8,13,-4,-13,2,0,0),(-2,-4,24,76,-10,44,1,0,0),(1,-7,17,58,-6,28,-13,0,0),(1,0,43,80,-22,12,-7,1,0),(0,-3,63,81,-19,22,-3,1,1),(-1,5,24,70,-12,19,-4,0,0),(1,-5,51,77,-8,13,-6,2,0)]
@lru_cache(96)
def raster(idx,step,blink,layer):
    a,b,frac=idx; q=[x+(y-x)*frac/3 for x,y in zip(POSE[a],POSE[b])];lean,hd,up,fo,ru,rf,ank=q[:7];mouth,prop=POSE[b if frac>=2 else a][7:];breath=(step-1)*1.15
    body=g('translate(19 -3)',leg(-ank*.65+3,True))+leg(ank,False)+g(f'rotate({lean} 209 336) translate(0 {breath})',g('translate(175 224)',arm(ru,rf,False,False)),clothes(),g(f'rotate({hd+breath*.7} 209 198)',head(blink,mouth)))
    front=g(f'rotate({lean} 209 336) translate(0 {breath})',g('translate(246 227)',arm(up,fo,prop,b>=3,layer==2)))
    svg='<svg xmlns="http://www.w3.org/2000/svg" width="800" height="1200" viewBox="15 1 400 600">'+(front if layer else body)+'</svg>'
    return Image.open(BytesIO(resvg_py.svg_to_bytes(svg_string=svg,skip_system_fonts=True))).convert('RGBA').tobytes()
