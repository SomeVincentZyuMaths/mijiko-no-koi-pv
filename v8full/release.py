"""Offline full-length release. Nothing here can make a paid request. Run `test`, `render`, `verify`."""
import argparse,collections,hashlib,json,math,os,subprocess as sp,sys,tempfile,time
from pathlib import Path
from PIL import Image,ImageDraw
import cv2
import numpy as np

# Existing dual/release.py is imported by the original pilot. When this entry point is __main__,
# feature's imports resolve the original release helper on the original project's search path.
from feature import Feature,Ink,base,ROOT,W,H,FPS
from separations import HERE,ART,locked_files
from score8 import CUTS,CHAPTERS,SHEET
from stage import DIR,OUT,NAME,START,STOP

DEST=OUT/DIR[8];MOVIE='溞子的爱恋 - V8 把话藏进袖口（全曲）.mp4';COVER='全曲封面.jpg';BOARD='全曲分镜实帧.jpg';REPORT='全曲核验.json';GALLERY='全曲原画索引.jpg'
WORK=Path(os.environ.get('MIJIKO8_WORK','D:/temp/codex/mijiko-v8-feature'));NAMES=(MOVIE,COVER,BOARD,REPORT,GALLERY)
def run(*args,**kwargs):return sp.run([str(x) for x in args],check=True,**kwargs)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def duration():return float(base.probe(base.AUDIO)['format']['duration'])
def frame(m,t,w=960):return base.still(m,max(0.,t-.00003),w)
def mono(p):return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-nostdin','-i',str(p),'-map','0:a:0','-ar','12000','-ac','1','-f','f32le','pipe:1']),'<f4')
def preflight():
    ledger=json.loads((HERE/'art-lock.json').read_text('utf8'));assert 0<ledger['round_attempts']==len(ledger['attempts'])<=25;assert ledger['returned']==len(locked_files())==sum(j['result']=='200' for j in ledger['attempts'])
    for name,r in locked_files().items():assert sha(ART/(name+'.png'))==r['sha256']
    from cels8 import FILES,LOCK
    assert [sha(DEST/'原画'/(n+'.png')) for n in FILES]==LOCK
    assert sha(base.AUDIO)==json.loads((ROOT/'edition43/reprise.json').read_text('utf8'))['audio_sha256'];assert CUTS[0][0]==0 and all(a[0]<b[0] for a,b in zip(CUTS,CUTS[1:]));assert [x[0] for x in CUTS if x[1] in ('pilot','afterbell')]==[START,STOP]
    a=Ink(8);assert len(a.rows)==63 and a.rows[0]['start']==.25 and a.rows[-1]['off']==216.5
    for i,r in enumerate(a.rows):
        for j,t in enumerate(r['on']):
            key,op,*_=a.state43(t);assert key==('lyric',i,j) and op>.72,(t,key,op);a.page(key)
            assert {'j','c','r'}=={tag[0] for tag,_,_,_ in a.traces};assert all(92<=l<=rr<707 and 220<top<btm<832 for _,_,boxes,_ in a.traces for l,top,rr,btm in boxes)
    assert a.state43(85.904)[0]==('lyric',23,0);assert [a.state43(t)[0] for t in (85.2,88.4,211.15,216.51)]==[('blank',)]*4
    for t,k in [(9.6,'title'),(93.5,'author'),(245.,'translation'),(254.,'notice')]: assert a.state43(t)[0]==(k,);a.page((k,))
    return ledger

def chapters(path,end):
    text=';FFMETADATA1\n'
    for (a,n),b in zip(CHAPTERS,[v[0] for v in CHAPTERS[1:]]+[end]):text+=f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(a*1000)}\nEND={round(b*1000)}\ntitle={n}\n'
    path.write_text(text,'utf8')

def encode(path,work):
    f=Feature();c=f.c;slots=[c.buffer(reserve=W*H*3//2,dynamic=True) for _ in range(3)];queue=collections.deque();cp=work/'chapters.ffmeta';chapters(cp,f.end);hw=base.has_nvenc();t0=time.monotonic()
    cmd=['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pixel_format','nv12','-video_size','1920x1080','-framerate','60',*base.COL,'-i','pipe:0','-i',str(base.AUDIO),'-f','ffmetadata','-i',str(cp),'-map','0:v:0','-map','1:a:0','-map_metadata','2','-map_chapters','2',*base.encoder(hw),'-g','120',*base.COL,'-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-metadata','title=ミジ子の恋 — 把话藏进袖口（V8 全曲）','-metadata','artist=いよわ feat. 役ついな','-movflags','+faststart',str(path)]
    print('render',f.frames,c.info['GL_RENDERER'],'NVENC' if hw else 'x264',flush=True)
    try:
        with sp.Popen(cmd,stdin=sp.PIPE,bufsize=2**20) as pr:
            for i in range(f.frames):
                f.draw(i);b=slots[i%len(slots)];f.nv12(b);queue.append(b)
                if len(queue)>=len(slots):pr.stdin.write(queue.popleft().read())
                if i and i%1800==0:print(f'{i}/{f.frames}  {time.monotonic()-t0:.0f}s elapsed',flush=True)
            while queue:pr.stdin.write(queue.popleft().read())
            pr.stdin.close()
            if pr.wait():raise RuntimeError('FFmpeg failed')
    finally:c.release()

def audit(p,ledger):
    end=duration();n=math.ceil(FPS*end);meta=json.loads(run('ffprobe','-v','error','-show_format','-show_streams','-show_chapters','-of','json',p,capture_output=True).stdout)
    v,= [k for k in meta['streams'] if k['codec_type']=='video'];a,=[k for k in meta['streams'] if k['codec_type']=='audio'];assert (v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],v['pix_fmt'],v['color_space'],v['color_range'],int(v['nb_frames']))==('h264',W,H,'60/1','yuv420p','bt709','tv',n)
    assert (a['codec_name'],int(a['sample_rate']),int(a['channels']))==('aac',48000,2) and v['start_time']==a['start_time']=='0.000000';vd=float(v['duration']);ad=float(a['duration']);assert abs(vd-ad)<1/FPS and abs(ad-end)<1/FPS
    assert [(round(float(c['start_time']),3),c['tags']['title']) for c in meta['chapters']]==CHAPTERS
    run('ffmpeg','-v','error','-xerror','-nostdin','-i',p,'-map','0:v:0','-map','0:a:0','-f','null',os.devnull)
    src=mono(base.AUDIO);dst=mono(p);cc={}
    for sec in (.30,4.5,31.9,57.83,85.94,114.50,130.1,158.5,177.8,204.2,216.64,227.3,235.1):
        i=round(sec*12000);r=np.corrcoef(src[i:i+9600],dst[i:i+9600])[0,1];cc[str(sec)]=round(float(r),6)
    assert min(cc.values())>.975,cc
    rms=lambda y:float(np.sqrt(np.mean(np.square(y.astype('f8')))))
    tail=[rms(k[244*12000:263*12000]) for k in (src,dst)];assert max(tail)<.00025
    def ink(t):
        ar=np.asarray(frame(p,t));return int((ar[130:423,42:340].max(axis=2)<174).sum())
    on=[.85,11.87,32.15,57.91,80.32,86.49,94.13,147.3,161.1,182.31,205.,212.7,246.,254.3];off=[85.16,88.65,210.1,216.85,241.,260.6]
    counts={str(t):ink(t) for t in on+off};assert all(counts[str(t)]>180 for t in on),counts;assert all(counts[str(t)]<38 for t in off),counts
    # The audience-approved segment is recomposited on the full clock, not retimed or replaced with a different take.
    pilot=DEST/NAME[8];diffs={}
    for t in (.74,3.72,7.36,15.21,24.46,29.06,35.71,39.4):
        im1=np.asarray(frame(p,START+t,640)).astype('f4');im2=np.asarray(frame(pilot,t,640)).astype('f4');delta=np.abs(im1-im2)
        diffs[str(t)]=round(float(delta.mean()),3)
    assert max(diffs.values())<3.,diffs
    # Even the unlettered instrumental shots must contain pigment; a valid but blank white GPU frame is not sufficient.
    amounts={}
    for t in (2.1,10.4,25.8,54.6,58.2,89.3,103.1,128.,135.,144.3,157.4,178.33,218.31,226.15,230.1,239.9,253.8,262.8):
        im=np.asarray(frame(p,t,640));npx=int((im[:,235:].min(2)<196).sum());amounts[str(t)]=npx;assert npx>60,(t,npx);assert float(im.mean())>172.
    return dict(full_decode=True,sha256=sha(p),audio_master_sha256=sha(base.AUDIO),frames=n,fps=60,picture='1920x1080 · H.264 / yuv420p / BT.709 TV',audio='AAC-LC · 48000 Hz · stereo',master_seconds=end,video_seconds=vd,audio_seconds=ad,chapters=len(CHAPTERS),lyric_rows=63,reprise_seconds=85.904,last_lyric_off=216.5,pilot_interval=[START,STOP],pilot_sample_rgb_mae=diffs,audio_correlations=cc,tail_rms_source_output=tail,subtitle_region_ink=counts,picture_region_ink=amounts,round_image_attempts=ledger['round_attempts'],round_new_art=ledger['returned'],pilot_original_art=5)

def outputs(p,folder):
    frame(p,14.35,1920).save(folder/COVER,quality=94,subsampling=0)
    sheet=Image.new('RGB',(1680,4*278),'#f3f3ed');d=ImageDraw.Draw(sheet)
    for i,(t,title) in enumerate(SHEET):
        x=i%4*420;y=i//4*278;im=frame(p,t,416);sheet.paste(im,(x+2,y+2));d.text((x+10,y+240),f'{int(t)//60:02d}:{int(t)%60:02d}',font=base.font('pal',19),fill='#4d6670');d.text((x+83,y+239),title,font=base.cn(20),fill='#3b525c')
    sheet.save(folder/BOARD,quality=94,subsampling=0)
    from separations import cel
    entries=list(locked_files());cols=3;g=Image.new('RGB',(1200,math.ceil(len(entries)/cols)*306),'#f8f8f2');d=ImageDraw.Draw(g)
    names={'07':'门口','08':'理科室','10':'游泳的溞','11':'丈量','12':'藏进袖口','17':'忍泪','21':'玻片余痕','25':'闭眼修稿','26':'第一次平视'}
    for i,key in enumerate(entries):
        im=cel(key);im.thumbnail((372,249),Image.Resampling.LANCZOS);x=(i%cols)*400;y=(i//cols)*306;g.paste(im,(x+(400-im.width)//2,y+10+(249-im.height)//2),im);d.text((x+20,y+265),key[:2],font=base.font('pal',20),fill='#7f806c');d.text((x+69,y+262),names[key[:2]],font=base.cn(22),fill='#405961')
    g.save(folder/GALLERY,quality=94,subsampling=0)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['test','render','verify']);ap.add_argument('--replace',action='store_true');args=ap.parse_args();ledger=preflight()
    if args.action=='test':print('OK: all art hashes, 63 trilingual lines, all phrase bounds, reprise, credits, chapter order; requests',ledger['round_attempts']);return
    if args.action=='verify':
        report=audit(DEST/MOVIE,ledger);assert report==json.loads((DEST/REPORT).read_text('utf8'));print('Full decode and measurements match the release report.');return
    if not args.replace and any((DEST/q).exists() for q in NAMES):raise FileExistsError('Full edition already exists. Use --replace only to replace the full edition, not the pilot.')
    WORK.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='workprint-',dir=WORK,ignore_cleanup_errors=True) as temp:
        wd=Path(temp);p=wd/MOVIE;encode(p,wd);print('encoded; testing full video, sound, pilot and typography',flush=True)
        try:r=audit(p,ledger);outputs(p,wd)
        except Exception:
            failed=WORK/('unpublished-'+wd.name+'.mp4');os.replace(p,failed);print('Unpublished workprint retained for diagnosis:',failed,flush=True);raise
        (wd/REPORT).write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n','utf8')
        for out in (COVER,BOARD,GALLERY,REPORT,MOVIE):os.replace(wd/out,DEST/out)
        print('Published:',DEST/MOVIE,flush=True)
if __name__=='__main__':main()
