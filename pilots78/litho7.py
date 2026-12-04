"""Original ink separations. The water flea is built of a shell, an eye and two articulated biramous oars."""
from io import BytesIO
import math
from PIL import Image
import resvg_py

def drawing(w,h,s,mag=1.5):
    text=f'<svg xmlns="http://www.w3.org/2000/svg" width="{round(w*mag)}" height="{round(h*mag)}" viewBox="0 0 {w} {h}"><g stroke-linecap="round" stroke-linejoin="round">{s}</g></svg>'
    return Image.open(BytesIO(resvg_py.svg_to_bytes(svg_string=text,skip_system_fonts=True))).convert('RGBA')
def p(d,f='none',s='none',w=1,o=1):return f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{w}" opacity="{o}"/>'
def lines(ds,col,width,opacity=1):return ''.join(p(d,'none',col,width,opacity) for d in ds)
def circ(x,y,rx,ry,col):return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{col}"/>'

def hand():
    i='#43575d';skin='#f8e8df';cool='#d9d9cb';ss='#b2aaa1';a=''
    # Far fingers are individually articulated, not four parallel strokes attached to a glove.
    a+=p('M532 127 C496 145 459 169 432 197 Q403 239 367 254 L339 260 C329 264 329 274 338 278 Q355 285 377 276 L426 253 Q463 238 489 210 L552 177Z','#dfd2c7',i,2.8)
    a+=p('M482 137 C454 151 409 178 379 208 L338 243 Q321 252 297 255 Q287 256 286 263 Q286 272 300 275 C325 278 357 265 380 253 Q414 239 446 211 L503 170Z','#f1e0d4',i,2.7)
    a+=p('M443 147 C411 158 381 176 348 196 L297 223 Q274 234 253 239 C241 244 239 254 249 257 Q269 265 292 255 L358 233 Q392 222 418 202 L478 172Z',skin,i,2.9)
    a+=p('M588 76 C552 90 508 104 477 107 C430 107 408 107 378 119 Q333 136 292 148 C249 159 205 164 163 178 C130 188 83 196 51 200 C33 201 19 207 20 217 C20 229 35 235 55 232 Q101 230 154 223 Q208 217 259 204 Q297 197 325 192 C348 193 365 199 381 202 Q406 208 432 197 L496 168 Q543 157 585 135Z',skin,i,3.3)
    a+=p('M44 230 Q98 226 154 216 L251 195 Q294 185 324 184 Q351 184 382 195 Q405 201 431 190 L504 160 Q474 177 432 198 Q405 209 379 201 Q345 190 325 192 C279 197 253 209 199 216 Q104 233 44 230Z',cool)
    a+=p('M45 202 Q31 203 25 210 Q23 216 28 218 C38 221 52 218 62 213 Q59 207 59 204Z','#fff5ec','#b7aaa1',1.15)
    a+=lines(['M77 204 Q85 201 93 201','M138 199 Q146 194 156 194','M147 201 Q154 198 159 198','M248 169 Q260 166 268 168','M252 174 Q259 171 266 172','M322 156 Q331 153 342 154','M369 170 Q386 166 401 158','M475 121 Q491 117 506 116','M435 182 Q447 179 456 172','M334 239 Q340 234 347 234','M370 255 Q380 252 386 247','M288 241 Q294 240 300 236'],ss,1.45)
    a+=lines(['M31 224 Q37 227 46 227','M161 220 Q173 219 177 217','M249 254 Q253 256 259 256','M298 269 Q304 271 313 269'],i,1.25,.7)
    # Rib-knit band, its back edge and an oversized sleeve with a single blue-grey shadow.
    a+=p('M530 81 Q557 68 583 61 L632 144 Q601 164 571 177 Q563 180 558 171 L520 103 Q516 88 530 81Z','#d7e4de',i,3.0)
    for j in range(7):
        x=526+j*7; y=88-j*3.1;a+=p(f'M{x} {y} Q{x+9} {y+26} {x+41} {y+80}','none','#90a9a8',1.42)
    a+=p('M572 60 C625 31 676 25 722 -12 L826 -22 L827 170 Q765 177 716 169 C698 168 679 178 653 181 Q630 187 613 170 L590 135 Q575 118 566 91 Q559 69 572 60Z','#e8f0e8',i,3.5)
    a+=p('M590 128 Q609 133 633 158 Q650 172 677 169 Q716 154 744 159 L803 153 L813 170 Q756 174 715 169 C694 169 670 183 643 181 Q622 181 612 165Z','#bfceca')
    a+=lines(['M574 64 Q588 83 592 102','M602 58 C624 58 639 52 654 43','M605 118 Q619 140 645 152','M658 167 Q684 158 702 152','M694 72 Q718 87 748 85','M755 31 Q774 29 790 23'], '#819b9e',2)
    return drawing(815,298,a,1.65)

def flea(phase):
    ph=2*math.pi*phase/24; a='';ink='#45696d';cream='#eaf3df'; dull='#8eaba1'
    def antenna(x,y,angle,near):
        s='';dark='#78948d' if not near else ink; light='#a6bcb0' if not near else cream
        # Two segments, then two asymmetrical swimming rami; distinct feather barbs follow the paddle, not the glass.
        for d,pivot,rot in [(0,(0,0),0)]:
            s+=p('M0 0 Q4 -8 13 -16 L32 -38 Q35 -42 38 -40 Q41 -37 37 -32 L21 -7 Q18 -3 16 -1 L6 6Z',light,dark,1.72)
            elbow=(35,-37);branches='';sweep=(8*math.sin(ph+.7) if near else 7*math.sin(ph+.1))
            for j,(ex,ey) in enumerate([(49,-46),(69,-18)]):
                d=f'M0 0 Q12 -7 {ex*.48:.1f} {ey*.50:.1f} T{ex} {ey}';branches+=p(d,'none',light,2.95 if near else 2.35)
                branches+=p(f'M1 2 Q12 -3 {ex*.48:.1f} {ey*.50+1:.1f}','none',dark,1.0)
                for k in range(2,8):
                    u=k/8; xx=ex*u; yy=ey*u; dx=(3.5+k*.8); dy=(-13+k*.65 if j==0 else 8+k*.45)
                    branches+=p(f'M{xx:.2f} {yy:.2f} q{dx*.7:.2f} {dy*.27:.2f} {dx:.2f} {dy:.2f}','none',light,1 if near else .87)
            s+=f'<g transform="translate(35 -37) rotate({sweep})">{branches}</g>'
        return f'<g transform="translate({x} {y}) rotate({angle})">{s}</g>'
    a+=antenna(173,95,-13+11*math.sin(ph+.6),False)
    shell='M18 207 Q37 195 46 177 C53 146 60 111 85 89 Q112 65 147 69 C151 54 163 45 179 47 Q195 49 202 62 Q209 80 198 91 L186 100 C181 128 163 159 137 178 Q105 203 72 202 Q55 203 48 199 L22 212 Q14 215 18 207Z'
    a+=p(shell,'#d5e7d6',ink,2.9);a+=p('M24 208 Q52 187 71 174 C100 159 146 141 176 110 Q159 150 133 175 Q106 199 73 198 Q58 200 48 195Z','#9ebbb0')
    a+=p('M51 183 C58 151 67 111 95 90 C111 76 134 72 147 76 Q122 83 101 108 Q80 149 59 182Z','#f0f1d9')
    a+=p('M69 170 Q78 134 103 108 Q117 93 137 90 Q147 89 150 96 Q149 105 138 109 Q114 114 101 135 Q82 166 69 170Z','#b5ba8b', '#809a87',1.05)
    a+=p('M78 170 Q107 139 129 130 Q143 124 151 125 Q137 147 117 160 Q96 176 71 182Z','#c3c8a4')
    # Brood chamber, gill fans and a tiny warm organ. Avoid a shiny solid seed/leaf silhouette.
    a+=p('M91 105 Q101 86 123 80 Q131 79 133 82 Q131 85 123 90 Q112 99 103 109 Q95 119 90 118 Q86 117 91 105Z','#edebcd','#a6af99',.95)
    a+=p('M99 103 Q98 96 105 92 Q111 89 113 92 Q116 96 110 101 Q105 106 99 103Z','#c7ceaa','#98ab97',.8)
    a+=p('M115 91 Q115 85 122 84 Q128 83 129 86 Q126 91 120 92Z','#d4d6b9','#a0ae99',.75)
    a+=p('M133 102 Q133 97 138 96 Q142 96 144 99 Q143 104 139 106 Q135 107 133 102Z','#c79887','#a28e7f',.8)
    for j in range(5):
        x=91+j*11;y=165-j*6;a+=p(f'M{x} {y} q4 -12 12 -18 q-1 7 -5 12 q3 -3 7 -4 q-5 7 -14 10Z','#dcdfbc','#8da598',.85)
    a+=lines(['M44 192 C73 179 104 173 135 149','M53 190 C92 182 126 164 150 141','M64 150 Q70 116 95 98','M103 88 Q124 75 140 77','M141 86 Q145 79 151 77','M149 112 Q160 106 166 98','M182 95 Q190 92 194 89','M170 56 Q178 52 185 56'],ink,1.4,.86)
    for j in range(6):
        x=79+j*11; y=178-j*6;v=2.4*math.sin(ph+j*.29);a+=p(f'M{x} {y} q{8+v:.1f} -8 {12+v:.1f} -18','none',dull,1.6)
    a+=circ(185,69,7.3,8.6,'#314c54')+circ(182.2,66.4,1.45,1.7,'#ecedcd')
    a+=p('M196 82 Q200 84 200 89 L194 92','none',ink,1.35)
    a+=antenna(172,88,14+21*math.sin(ph),True)
    return drawing(302,224,a,2.05)

def field():
    s=p('M138 -50 C239 48 301 133 326 224 C377 411 284 526 305 684 C322 807 440 925 695 1017 L1280 1022 L1280 -50Z','#29494d')
    s+=p('M178 -40 C256 54 302 134 322 211 C354 346 315 473 298 552 Q280 637 306 710 C327 764 364 820 404 855 Q337 807 318 767 C253 681 268 621 282 532 C305 387 334 304 304 195 Q274 80 178 -40Z','#335556')
    s+=lines(['M308 268 C314 354 297 417 286 462','M272 583 C259 664 292 738 330 788','M398 866 Q473 925 567 959','M237 70 Q266 116 279 148','M430 104 C499 182 529 262 527 344','M548 789 Q626 907 790 953'], '#57746e',1.5,.69)
    return drawing(1220,1000,s,1.08)

def glint():
    s=p('M14 23 Q196 104 357 213 C586 368 729 526 895 812 L889 818 C692 542 531 388 340 258 Q166 140 10 53Z','#b0af78',o=.68)
    s+=p('M8 40 Q202 127 347 233 C533 357 684 526 805 700 C658 521 517 377 337 252 Q176 142 10 54Z','#f0db99',o=.95)
    s+=lines(['M76 86 Q190 137 280 200','M452 332 Q548 410 592 456','M653 530 Q710 595 728 618'],'#f5e4ac',2.1)
    return drawing(930,850,s,1.1)
def pane():
    s=p('M20 -20 Q101 243 152 495 Q195 684 297 1018 L327 1018 C249 794 190 570 164 459 L52 -20Z','#9abbb1',o=.33)
    s+=lines(['M21 -16 Q91 215 134 425','M141 456 Q160 540 179 616','M185 640 Q239 861 300 1011'],'#c6d3bb',2.25,.93)
    s+=lines(['M49 -14 Q130 280 159 442','M169 484 Q212 687 260 830','M266 852 Q292 943 322 1011'],'#87a69d',1.45)
    s+=p('M143 456 L160 453 L165 475 Q156 470 147 476Z','#dbe0b8',o=.40)
    return drawing(350,1000,s,1.42)
def ripple():
    s=lines(['M12 69 C34 47 67 36 91 30','M107 26 C151 16 197 17 232 26','M245 30 Q272 36 290 52','M270 73 Q237 92 193 96','M110 98 Q77 96 50 85'],'#d5dbb8',1.8)
    s+=lines(['M30 64 Q51 50 74 43','M260 78 Q243 85 226 88'],'#91aca0',1.1)
    return drawing(302,116,s,2.)
def mote():
    s=p('M7 23 Q7 15 20 8 Q24 7 23 11 Q20 19 10 25Z','#a9bdb0')+p('M8 22 Q10 17 18 12','none','#587a76',1)
    return drawing(32,32,s,1.3)
