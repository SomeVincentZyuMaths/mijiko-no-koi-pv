"""Two frequency-meter treatments on identical V8.4 footage."""
import sys
import numpy as np
from PIL import Image, ImageDraw
import pilot as p

WIDE = '--wide' in sys.argv
COUNT = 48 if WIDE else 24
N = 16384 if WIDE else 4096
window = np.hanning(N)
edges = np.geomspace(48, 13000, COUNT+1)
freq = np.fft.rfftfreq(N, 1/48000)

def meter():
    prev = np.zeros(COUNT); last = -1
    def read(sound, i):
        nonlocal last, prev
        spec = abs(np.fft.rfft(sound[i*800-N//2:i*800+N//2]*window)) / (window.sum()/2)
        energy = np.array([np.linalg.norm(spec[(freq>=a)&(freq<b)]) for a,b in zip(edges,edges[1:])])
        target = np.clip((20*np.log10(energy + 1e-9) + 62)/56,0,1)**1.4
        if i != last+1: prev=target
        else: prev=prev+np.where(target>prev,.67,.13)*(target-prev)
        last=i
        return prev
    return read

def paint(im, values, y, style):
    strip=Image.new('RGBA',(1352 if WIDE else 600,120)); d=ImageDraw.Draw(strip)
    for k,v in enumerate(values):
        x=4+k*(28 if WIDE else 24); h=3+int(86*v)
        if style==0:
            d.rounded_rectangle((x,102-h,x+(23 if WIDE else 13),102),radius=5,fill=(65,101,102,210))
        else:
            for j in range(7):
                top=96-j*13
                lit=j==0 or v>=j/7
                d.rounded_rectangle((x,top,x+(23 if WIDE else 16),top+7),radius=2,fill=((143,87,65,220) if j>=5 else (74,110,110,215)) if lit else (89,115,114,24))
    strip=strip.resize((676 if WIDE else 300,60),Image.Resampling.LANCZOS);im.paste(strip,(102,round(y)-24),strip)

if __name__=='__main__':
    p.OUT=p.R/('exports/v8.4-宽幅柱形样片' if WIDE else 'exports/v8.4-柱形样片');p.FILES=['A-圆头频谱.mp4','B-分段电平.mp4'];p.make('--replace' in sys.argv, meter(), paint)
