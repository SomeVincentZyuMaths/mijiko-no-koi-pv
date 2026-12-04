"""Check the actual new MP4 as well as the edit decision list. No service or credentials."""
import hashlib,itertools,json,math,os,subprocess as sp
from functools import lru_cache
from pathlib import Path
import av
import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image
from camera81 import Film81
from ink81 import Ink81,TEXT,face,facepath
from feature import base
from timeline81 import BASE,SHOTS,CARDS,LOCK,CHAPTERS,ART,ROOT
from cut81 import groups,sha,N,END,FPS,STEP,ff

def preflight():
    fix=json.loads((ROOT/'edition43/reprise.json').read_text('utf8'));old=json.loads((BASE.parent/'全曲核验.json').read_text('utf8'))
    assert sha(BASE)==old['sha256'] and sha(base.AUDIO)==fix['audio_sha256']==old['audio_master_sha256'];assert sha(ROOT/'data/v3-timing.json')==fix['baseline_sha256']
    attempts=LOCK['attempts'];assert LOCK['dispatches']==len(attempts)<=LOCK['limit']==50;assert len(set(a['slot'] for a in attempts))==len(attempts) and all(a['sent'] for a in attempts)
    assert LOCK['returned']==sum(a['result']=='returned PNG' for a in attempts);assert len(SHOTS)==len(LOCK['selected'])==10
    for r in SHOTS:
        k=r['id'];s=LOCK['selected'][k];a=next(x for x in attempts if x['slot']==s['slot']);assert a['selected'] and a['shot']==k and s['sha256']==a['png_sha256']==sha(ART/(k+'.png'))
        assert Image.open(ART/(k+'.png')).size==tuple(s['size']) and 0<=r['start']<r['end']<=END
    assert all(a['end']<=b['start'] for a,b in zip(SHOTS,SHOTS[1:]));assert all(a[2]<=b[1] for a,b in zip(CARDS,CARDS[1:]))
    press=Ink81(8);assert len(press.rows)==63 and press.rows[0]['start']==.25 and press.rows[-1]['off']==216.5
    for i,r in enumerate(press.rows):
        for j,t in enumerate(r['on']):
            key,op,*_=press.state43(t); assert key==('lyric',i,j) and op>.72,(t,key);press.page(key);assert {'j','c','r'}=={tag[0] for tag,_,_,_ in press.traces}
            assert all(92<=l<=rr<707 and 220<top<bottom<832 for _,_,boxes,_ in press.traces for l,top,rr,bottom in boxes)
    for t in (85.18,88.50,210.,216.85,260.1):assert press.state43(t)[0]==('blank',)
    assert press.state43(85.904)[0]==('lyric',23,0)
    cm={k:TTFont(facepath(k),fontNumber=0).getBestCmap() for k in {run[0] for rows in TEXT.values() for run in rows}};assert ord('溞') in cm['cn'] and ord('℗') in cm['phon']
    for k,a,b,_ in CARDS:
        # Entire including the PRE-onset part of every lyric fade, and the tails of short lines.
        assert not any(a<off and pre<b for pre,off,_,_ in press.intervals);assert press.state43((a+b)/2)[0]==(k,);press.page((k,));assert press.im.getbbox()
        for f,s,x,y,text,_ in TEXT[k]:
            assert all(ord(ch) in cm[f] for ch in text),(k,f,text);l,tp,r,bt=face(f,s).getbbox(text,anchor='ls');assert x+l>=90 and x+r<748 and 260<y+tp<y+bt<760,(k,text,x+r);assert not any(y+tp<h<y+bt for h in (521,621)),(k,text)
    return press

class Frames:
    def __init__(self,p):self.c=av.open(str(p));self.s=self.c.streams.video[0];self.s.codec_context.thread_type='FRAME';self.s.codec_context.thread_count=3
    def at(self,t,width=960):
        i=math.ceil(t*FPS-1.e-7);pts=i*STEP;self.c.seek(pts,stream=self.s)
        for fr in self.c.decode(self.s):
            if fr.pts<pts:continue
            assert fr.pts==pts,(fr.pts,pts);im=fr.to_image();return im if width==im.width else im.resize((width,int(width*9/16)),Image.Resampling.LANCZOS)
        raise AssertionError(t)
    def close(self):self.c.close()
def packet_checks(movie):
    spans=groups();copied=0;au=hashlib.sha256();ac=0
    with av.open(str(BASE)) as ca,av.open(str(movie)) as cb:
        s1=ca.streams.video[0];s2=cb.streams.video[0];assert s1.codec_context.extradata==s2.codec_context.extradata
        for i,(a,b) in enumerate(itertools.zip_longest((p for p in ca.demux(s1) if p.size),(p for p in cb.demux(s2) if p.size))):
            assert a and b and a.dts==b.dts,(i,a,b)
            if not any(x<=i<y for x,y in spans):assert a.pts==b.pts and bytes(a)==bytes(b),(i,a.pts,b.pts);copied+=1
        assert i+1==N and copied+sum(b-a for a,b in spans)==N
    with av.open(str(BASE)) as a,av.open(str(movie)) as b:
        for u,v in itertools.zip_longest((p for p in a.demux(audio=0) if p.size),(p for p in b.demux(audio=0) if p.size)):
            assert u and v and u.pts==v.pts and u.dts==v.dts and u.duration==v.duration and bytes(u)==bytes(v),'Audio timing or compressed payload differs';z=bytes(u);au.update(len(z).to_bytes(4,'big')+z);ac+=1
    return copied,ac,au.hexdigest()
def protected_hashes(p):
    # Seek to the common closed-GOP IDR at 176; include ALL exposures in [177.540,217.540).
    start=math.ceil(177.54*60)-176*60;end=math.ceil(217.54*60)-176*60
    text=ff('ffmpeg','-v','error','-xerror','-nostdin','-ss','176','-threads','4','-i',p,'-map','0:v:0','-an','-vf',f'trim=start_frame={start}:end_frame={end}','-frames:v','2400','-pix_fmt','yuv420p','-f','framemd5','pipe:1',capture_output=True).stdout.decode('ascii');vals=[l.rsplit(',',1)[1].strip() for l in text.splitlines() if l and not l.startswith('#')];assert len(vals)==2400,len(vals);return vals
def sample_audio(p):return np.frombuffer(ff('ffmpeg','-v','error','-nostdin','-i',p,'-map','0:a:0','-ar','12000','-ac','1','-f','f32le','pipe:1',capture_output=True).stdout,'<f4')
def audit(p):
    preflight();p=Path(p);meta=json.loads(ff('ffprobe','-v','error','-show_format','-show_streams','-show_chapters','-of','json',p,capture_output=True).stdout);v,a=meta['streams'][:2]
    assert (v['width'],v['height'],v['avg_frame_rate'],v['codec_name'],int(v['nb_frames']),v['pix_fmt'])==(1920,1080,'60/1','h264',N,'yuv420p');assert v['color_space']==v['color_transfer']==v['color_primaries']=='bt709';assert v['color_range']=='tv' and v['start_time']==a['start_time']=='0.000000'
    assert (a['codec_name'],a['sample_rate'],a['channels'])==('aac','48000',2) and abs(float(a['duration'])-END)<.002 and abs(float(v['duration'])-END)<1/60
    assert [(float(x['start_time']),x['tags']['title']) for x in meta['chapters']]==CHAPTERS
    ff('ffmpeg','-v','error','-xerror','-nostdin','-threads','5','-i',p,'-map','0:v:0','-map','0:a:0','-f','null',os.devnull)
    copied,packets,au=packet_checks(p);orig_hashes=protected_hashes(BASE);new_hashes=protected_hashes(p);assert new_hashes==orig_hashes,'Protected picture changed'
    src=sample_audio(base.AUDIO);dst=sample_audio(p);cc={}
    for t in (.30,4.5,31.9,57.83,85.94,114.5,130.1,158.5,177.8,204.2,216.64,227.3,235.1):
        n=round(t*12000);cc[str(t)]=round(float(np.corrcoef(src[n:n+9600],dst[n:n+9600])[0,1]),6)
    assert min(cc.values())>.975
    actual=Frames(p);old=Frames(BASE);counts={};diffs={}
    try:
        for t in [11.2,20.,94.6,141.,234.4,247.,254.4,80.4,86.4,85.16,88.6,210.1,216.85,241.,260.5]:
            ar=np.asarray(actual.at(t));counts[str(t)]=int((ar[135:401,45:350].max(2)<178).sum());
            if t in (85.16,88.6,210.1,216.85,241.,260.5):assert counts[str(t)]<45,(t,counts[str(t)])
            else:assert counts[str(t)]>120,(t,counts[str(t)])
        for s in SHOTS:
            t=s['start']+.45*(s['end']-s['start']);x=np.asarray(actual.at(t,640),dtype='f4')[:,245:];y=np.asarray(old.at(t,640),dtype='f4')[:,245:];val=round(float(np.abs(x-y).mean()),3);assert val>.55,(s['id'],val);assert (x.min(2)<210).sum()>55,s['id'];diffs[s['id']]=val
    finally:actual.close();old.close()
    return dict(full_decode=True,sha256=sha(p),master_sha256=sha(base.AUDIO),base_movie_sha256=sha(BASE),raster=[1920,1080],fps=60,frames=N,audio_seconds=float(a['duration']),picture_seconds=float(v['duration']),color='BT.709 TV / H.264 yuv420p',audio='AAC-LC 48 kHz stereo',audio_packets_identical=packets,audio_payload_framed_sha256=au,audio_correlations=cc,unchanged_video_packets=copied,reencoded_video_frames=N-copied,protected_frames_pixel_identical=len(new_hashes),protected_range_seconds=[177.54,217.54],protected_framemd5_list_sha256=hashlib.sha256('\n'.join(new_hashes).encode()).hexdigest(),lyric_rows=63,reprise_seconds=85.904,lyric_last_off=216.50,card_count=len(CARDS),chapter_count=len(CHAPTERS),ink_at_test_times=counts,shot_pixel_changes_vs_v8=diffs,gpt_dispatches=LOCK['dispatches'],gpt_pngs=LOCK['returned'],new_plates=len(SHOTS))
