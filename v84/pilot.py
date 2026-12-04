"""Offline 10-second V8.4 pickup audition. Never opens credentials or generates images."""
import sys,os,subprocess as sp,json,math,tempfile,hashlib
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=H.parent;sys.path.insert(0,str(R/'v83'))
from camera83 import Film83,base,ramp
from project83 import DEST as OLD,MOVIE
from paper81 import image as old_image
from separations import cel
from check81 import Frames
OUT=R/'exports/v8.4-零刻度样片'; WORK=Path(os.environ.get('MIJIKO84_WORK','D:/temp/codex/mijiko-v84-pilot')); CUT=[(94,97),(104.5,108.5),(245,248)];FILES=['V8.4 样片 - 下方声纹.mp4','V8.4 样片 - 上方声纹.mp4']

def flatbook():
    im=old_image('book');a=np.array(im);h,w=a.shape[:2];y,x=np.mgrid[:h,:w];x=x*768/w;y=y*512/h
    # Source coordinates: match the sewn gutter, then the exposed edge under the lifted tip.
    # Remove ONLY the paper above the new edge. Keep the flea drawing, worn backing and pencil intact.
    edge=np.interp(x,[335,354,388,423,463,504,547,578,599,609,614],[100,93,87,82,78.8,75,72.6,71.2,70.4,70.1,70.9]);region=(x>335)&(x<614);old=a.copy();weight=np.clip((x-423)/24,0,1)*np.clip((615-x)/8,0,1)*np.clip((151-y)/9,0,1);weight*=1-np.clip((x-567)/10,0,1)*np.clip((y-85)/10,0,1)
    donor=np.roll(np.roll(a[:,:,:3],-round(h*.151),axis=0),round(w*.09),axis=1);weight=weight[:,:,None];a[:,:,:3]=np.uint8(old[:,:,:3]*(1-weight)+donor*weight)
    border=np.exp(-((y-edge)/.55)**2)*region*np.clip((x-335)/4,0,1)*np.clip((614-x)/3,0,1);a[:,:,:3]=np.uint8(a[:,:,:3]*(1-border[:,:,None])+np.float32([115,126,123])*border[:,:,None]);a[:,:,3]=np.uint8(a[:,:,3]*np.where(region,np.clip((y-edge+.57)/.96,0,1),1));return Image.fromarray(a)

def glassware():
    im=cel('08-bench');w,h=im.size;box=(145,90,534,286);a=np.array(im.crop(tuple(round(q*(w/900 if j%2==0 else h/600)) for j,q in enumerate(box))));yy,xx=np.mgrid[:a.shape[0],:a.shape[1]];x=xx/a.shape[1];y=yy/a.shape[0];sm=lambda z:np.clip(z,0,1)**2*(3-2*np.clip(z,0,1));mask=sm((x-.02)/.13)*sm((.99-x)/.13)*sm((.95+.035*np.sin(x*11)-y)/.12);a[:,:,3]=np.uint8(a[:,:,3]*mask);return Image.fromarray(a)

class Stand:
    def __init__(self,f):
        self.f=f;self.parent=f.set;self.pick=self.parent.prior.original;self.drawings=[flatbook(),glassware()];self.tex=[f.upload(im) for im in self.drawings];self.flash=Image.new('RGBA',self.drawings[1].size);p=ImageDraw.Draw(self.flash);w,h=self.flash.size
        for x in (.492,.55,.605):p.line((int(w*x),int(h*.368),int(w*x),int(h*.64)),fill=(255,252,225,160),width=2)
        self.ref=f.upload(self.flash)
    def art(self,ix,x,y,w):
        im=self.drawings[ix];self.f.layer(self.tex[ix],(x,y),(w,w*im.height/im.width))
    def frame(self,t,end):
        self.f.cam()
        if 92<=t<102:
            v=ramp(t,92,102);self.art(0,1364-12*v,558,1165+20*v);return
        if 102<=t<106.57:
            v=ramp(t,102,106.57);q=math.floor((t-102)*12)/12;w=1080+55*v;x=1360-11*v;y=536+2*v
            self.pick.layer('focus',x,y,w);self.pick.piece('wheel',x,y,w,(.4718,.411),ang=.13*ramp(q,1.2,3.55));return
        if 244<=t<251.30:
            v=ramp(t,244,251.30);w=920+16*v;x=1366-9*v;y=560;self.art(1,x,y,w);im=self.drawings[1];self.f.layer(self.ref,(x+3*v,y),(w,w*im.height/im.width),alpha=.56*math.sin(math.pi*v)**2);return
        self.parent.frame(t,end)

def pcm():
    b=sp.check_output(['ffmpeg','-v','error','-i',str(OLD/MOVIE),'-map','0:a:0','-ac','1','-ar','48000','-f','f32le','pipe:1']);return np.frombuffer(b,'<f4')

def trace(sound,i):
    # Phase trigger: nearest rising zero crossing within +/- 2 ms. 22 ms of real master PCM,
    # not animated sin/noise. No per-frame peak normalization; dynamics survive quiet passages.
    pos=i*800;sl=sound[pos-96:pos+97];cross=np.flatnonzero((sl[:-1]<0)&(sl[1:]>=0));pos+=int(cross[np.argmin(abs(cross-96))])-96 if len(cross) else 0
    s=sound[pos-528:pos+528].reshape(264,4).mean(1);return np.tanh(2.1*s)*np.sin(np.linspace(0,np.pi,264))**.45

def wave(im,s,y):
    # Supersample only the transparent strip. Width = 283 px, distinctly separated from karaoke underlines.
    patch=Image.new('RGBA',(870,116));d=ImageDraw.Draw(patch);pts=[(round(8+850*j/263),round(57-51*val)) for j,val in enumerate(s)];d.line(pts,fill=(86,115,115,215),width=5,joint='curve');patch=patch.resize((290,39),Image.Resampling.LANCZOS);im.paste(patch,(102,round(y)-19),patch)

def bands(f,t):
    key=f.letters.state43(t)[0];lo,hi=443,619
    if key[0]=='lyric':
        spans,rules,_=f.letters.layout(key[1]);lo=min(s.box[1] for s in spans);hi=max([s.box[3] for s in spans]+[r.y+r.thickness for r in rules])
    elif key[0]=='translation81':lo,hi=431,612
    return hi+53,lo-54

def make(replace=False, analyze=trace, paint=None):
    OUT.mkdir(exist_ok=True);WORK.mkdir(parents=True,exist_ok=True)
    if any((OUT/k).exists() for k in FILES) and not replace:raise FileExistsError('Use --replace for V8.4 pilot only')
    frames=sum(round((b-a)*60) for a,b in CUT);sound=pcm();f=Film83();f.set=Stand(f);assert frames==600
    with tempfile.TemporaryDirectory(dir=WORK,prefix='pilot-') as td:
        d=Path(td);parts=[d/f'picture{i}.mp4' for i in range(2)];ps=[];level=[]
        try:
            for p in parts:ps.append(sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',*base.encoder(base.has_nvenc()),*base.COL,'-g','120','-video_track_timescale','15360',str(p)],stdin=sp.PIPE))
            for a,b in CUT:
                for i in range(round(a*60),round(b*60)):
                    t=i/60;im=f.still(i);s=analyze(sound,i);ys=bands(f,t);level.append(float(np.max(abs(s))))
                    for j,(p,y) in enumerate(zip(ps,ys)):
                        pic=im.copy()
                        if paint is None:wave(pic,s,y)
                        else:paint(pic,s,ys[0],j)
                        p.stdin.write(pic.tobytes())
            for p in ps:p.stdin.close()
            assert all(p.wait()==0 for p in ps)
        finally:
            for p in ps:
                if p.poll() is None:p.kill();p.wait()
            f.c.release()
        graph=';'.join(f'[1:a]atrim=start_sample={round(a*48000)}:end_sample={round(b*48000)},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={b-a-.008:.3f}:d=0.008[a{j}]' for j,(a,b) in enumerate(CUT))+';[a0][a1][a2]concat=n=3:v=0:a=1[a]';reports=[]
        for j,p in enumerate(parts):
            out=d/FILES[j];sp.run(['ffmpeg','-v','error','-y','-i',str(p),'-i',str(OLD/MOVIE),'-filter_complex',graph,'-map','0:v:0','-map','[a]','-map_chapters','-1','-map_metadata','-1','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',str(out)],check=True)
            m=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out)]));v,au=m['streams'];assert (int(v['nb_frames']),v['avg_frame_rate'],v['width'],v['height'],au['sample_rate'],float(au['duration']))==(600,'60/1',1920,1080,'48000',10.)
            sp.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null',os.devnull],check=True);reports.append({'file':FILES[j],'frames':600,'audio_seconds':10,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()})
        rd=Frames(d/FILES[0]);sheet=Image.new('RGB',(960,540));
        try:
            for j,t in enumerate((1.,4.35,6.23,8.4)):sheet.paste(rd.at(t,480),((j%2)*480,(j//2)*270))
        finally:rd.close()
        sheet.save(d/'四格实帧.jpg',quality=93);(d/'核验.json').write_text(json.dumps({'source_seconds':CUT,'image_requests':0,'audio_wave_peak_range':[min(level),max(level)],'outputs':reports},ensure_ascii=False,indent=2),'utf8')
        for k in FILES+['四格实帧.jpg','核验.json']:os.replace(d/k,OUT/k)
if __name__=='__main__':make('--replace' in sys.argv)