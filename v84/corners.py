"""Corner HUD on the original song clock; both audition cuts remain non-destructive."""
import sys, json, subprocess
from bisect import bisect_right
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import dense, pilot as p

SECTIONS=[(0,'Intro'),(31.18,'Verse 1'),(57.63,'Chorus 1'),(88.164,'Interlude'),(106.57,'Verse 2'),(133.60,'Bridge'),(156.74,'Chorus 2'),(180.24,'Final Chorus'),(204.08,'Reprise'),(217.54,'Outro')]
START=[a for a,_ in SECTIONS]
FONT='C:/Windows/Fonts/georgia.ttf'
@lru_cache(None)
def font(size):return ImageFont.truetype(FONT,size)
def clock(t):return f'{int(t)//60:02}:{int(t)%60:02}'

def instruments():
    duration=float(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=duration','-of','csv=p=0',str(p.OLD/p.MOVIE)]))
    meter=dense.meter(); now=0
    def sample(sound,i):
        nonlocal now
        now=i/60
        return meter(sound,i)
    # Fixed coordinates keep both instruments in the title-safe strip, away from karaoke.
    left,right,base=862,1862,995
    xx=lambda t:round(left+(right-left)*t/duration)
    def paint(im,v,y,style):
        strip=Image.new('RGBA',(1416,208)); d=ImageDraw.Draw(strip)
        for k,value in enumerate(v):
            x=4+22*k
            if not style:
                h=5+round(175*value);top=192-h
                # Flat foot with a shallow pen-cut cap, like a small printed music rule.
                d.polygon([(x,top+2),(x+19,top),(x+19,192),(x,192)],fill=(119,143,140,169))
            else:
                for j in range(12):
                    top=182-j*16;lit=j==0 or value>=j/12
                    d.rectangle((x,top,x+19,top+10),fill=((186,157,139,175) if j>=9 else (119,143,140,169)) if lit else (124,155,151,17))
        strip=strip.resize((622,104),Image.Resampling.LANCZOS);im.paste(strip,(54,943),strip)
        d=ImageDraw.Draw(im); active=bisect_right(START,now)-1; pos=xx(now)
        ink=(65,88,89);muted=(102,120,118);rule=(179,193,187);accent=(142,91,67)
        d.text((left,base-14),f'{active+1:02}   /   {SECTIONS[active][1]}',font=font(25),anchor='ls',fill=ink)
        d.text((right,base-14),clock(now)+'  /  '+clock(duration),font=font(23),anchor='rs',fill=ink,stroke_width=1,stroke_fill=(247,246,237))
        d.line((left,base,right,base),fill=rule,width=2);d.line((left,base,pos,base),fill=muted,width=3)
        for j,(t,label) in enumerate(SECTIONS):
            x=xx(t);end=xx(START[j+1]) if j+1<len(START) else right
            d.line((x,base-5,x,base+6),fill=muted,width=2)
            d.text(((x+end)//2,base+10+(j%2)*15),label,font=font(15),fill=accent if j==active else muted,anchor='mt')
        d.line((right,base-5,right,base+6),fill=muted,width=2);d.ellipse((pos-4,base-4,pos+4,base+4),fill=accent)
    return sample,paint

def main():
    sample,paint=instruments()
    p.OUT=p.R/'exports/v8.4-双角段落样片';p.FILES=['A-圆头频谱.mp4','B-分段电平.mp4'];p.make('--replace' in sys.argv,sample,paint)
if __name__=='__main__':main()
