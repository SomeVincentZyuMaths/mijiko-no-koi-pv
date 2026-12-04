"""64-band, extended-range alternative to the wide pilot. Run from project root."""
import sys
import numpy as np
from PIL import Image, ImageDraw
import pilot as p

EDGES = np.geomspace(20, 20000, 65)

def meter(edges=EDGES, bass_window=32768):
    banks = []
    for n, low, high in [(bass_window,0,160),(8192,160,1000),(2048,1000,24000)]:
        win = np.hanning(n); bins = np.fft.rfftfreq(n, 1/48000)
        ids = np.flatnonzero((edges[:-1]>=low)&(edges[:-1]<high))
        ranges = [np.searchsorted(bins, edges[j:j+2]) for j in ids]
        assert all(b>a for a,b in ranges)
        banks.append((n,win,ids,ranges))
    last = -1; prev = np.zeros(len(edges)-1)
    def read(sound,i):
        nonlocal prev,last
        raw = np.zeros(len(edges)-1); mid = i*800
        for n,win,ids,ranges in banks:
            a,b=mid-n//2,mid+n//2
            block=sound[max(0,a):min(len(sound),b)]
            if len(block)!=n: block=np.pad(block,(max(0,-a),max(0,b-len(sound))))
            power = (abs(np.fft.rfft(block*win))/(win.sum()/2))**2
            raw[ids] = [np.sqrt(power[a:b].sum()) for a,b in ranges]
        target = np.clip((20*np.log10(raw+1e-10)+65)/60,0,1)**1.22
        prev = target if i!=last+1 else prev+np.where(target>prev,.72,.17)*(target-prev)
        last=i
        return prev
    return read

def paint(im,values,y,style):
    patch=Image.new('RGBA',(1416,208)); d=ImageDraw.Draw(patch)
    for k,v in enumerate(values):
        x=4+22*k
        if not style:
            h=5+round(175*v);d.rounded_rectangle((x,192-h,x+19,192),radius=min(5,h//2),fill=(65,101,102,210))
        else:
            for j in range(12):
                top=182-j*16; lit=j==0 or v>=j/12
                color=((143,87,65,220) if j>=9 else (74,110,110,215)) if lit else (89,115,114,22)
                d.rounded_rectangle((x,top,x+19,top+10),radius=2,fill=color)
    patch=patch.resize((708,104),Image.Resampling.LANCZOS); im.paste(patch,(102,round(y)-20),patch)

if __name__=='__main__':
    p.OUT=p.R/'exports/v8.4-高密度柱形样片'; p.FILES=['A-圆头频谱.mp4','B-分段电平.mp4']; p.make('--replace' in sys.argv,meter(),paint)
