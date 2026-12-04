"""Deterministic native-GPU frames -> BT.709 NV12 -> FFmpeg; only validated outputs become public."""
import argparse,collections,json,os,subprocess,tempfile,time
from pathlib import Path
from direction import END,FPS,NAMES,SAMPLE
from fonts import ROOT
from gpu import Film

WORK=Path(os.environ.get('MIJIKO_DUO_WORK','D:/temp/codex/mijiko-parallax-duo'))
AUDIO=ROOT/'music/3320782801.mp3'
def outputs(v):
    d=ROOT/'exports'/f'v{v}'
    return {'dir':d,'teaser':d/f'先看这28秒 - V{v}.mp4','full':d/f'ミジ子の恋 - V{v} {NAMES[v]}.mp4','720':d/f'先看这28秒 - V{v} 720p.mp4'}
def probe(p):return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-show_chapters','-of','json',str(p)]))
def inspect_video(p,n,w=1920,h=1080):
    data=probe(p);v=next(s for s in data['streams'] if s['codec_type']=='video');a=next(s for s in data['streams'] if s['codec_type']=='audio');sec=n/FPS
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']),v['codec_name'],v['color_space'])==(w,h,'60/1',n,'h264','bt709'),v
    assert a['codec_name']=='aac' and abs(float(a['duration'])-sec)<.038 and abs(float(v['duration'])-sec)<.005 and abs(float(v.get('start_time',0)))<.001 and abs(float(a.get('start_time',0)))<.005,(v,a)
    return dict(width=w,height=h,fps=60,frames=n,videoSeconds=float(v['duration']),audioSeconds=float(a['duration']),audioRate=int(a['sample_rate']),bytes=p.stat().st_size,chapters=len(data['chapters']))
def check_dest(p,replace):
    if p.exists() and not replace:raise FileExistsError(f'{p} exists; use --replace to rebuild only this edition.')
def publish(tmp,dst,replace):
    check_dest(dst,replace);dst.parent.mkdir(parents=True,exist_ok=True)
    if tmp.drive.lower()!=dst.drive.lower():raise ValueError('Choose scratch on the same drive for atomic publication.')
    os.replace(tmp,dst)
def has_nvenc():return subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=256x144:d=0.1','-frames:v','1','-c:v','h264_nvenc','-f','null','-'],capture_output=True).returncode==0
def encoder(hw):return ['-c:v','h264_nvenc','-preset','p4','-tune','hq','-rc','vbr','-cq','17','-b:v','0','-maxrate','28M','-bufsize','48M','-spatial-aq','1','-bf','3'] if hw else ['-c:v','libx264','-preset','veryfast','-crf','17','-threads','6']
COL=['-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709']
def encode(v,kind,replace):
    o=outputs(v);dest=o[kind];check_dest(dest,replace);WORK.mkdir(parents=True,exist_ok=True);start,end=SAMPLE if kind=='teaser' else (0.,END);sec=end-start;n=round(sec*FPS);hw=has_nvenc();film=Film(v);t0=time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix=f'v{v}-{kind}-',dir=WORK) as wd:
            wd=Path(wd);tmp=wd/'render.mp4';meta=wd/'chapters.txt';marks=[(0,'玻片' if v==4 else '水滴'),(31.18,'旧校舎' if v==4 else '薄膜'),(57.63,'等身大'),(106.57,'放課後' if v==4 else '屈折'),(144.76,'君に会いたい'),(180.24,'同じ目線'),(211.6,'最後のチャイム')]
            if kind=='teaser':marks=[(start,'等身大')]
            text=';FFMETADATA1\n'
            for i,(t,name) in enumerate(marks):text+=f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round((t-start)*1000)}\nEND={round(((marks[i+1][0] if i+1<len(marks) else end)-start)*1000)}\ntitle={name}\n'
            meta.write_bytes(text.encode('utf8'))
            cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','nv12','-video_size','1920x1080','-framerate','60',*COL,'-i','pipe:0','-i',str(AUDIO),'-f','ffmetadata','-i',str(meta),'-map','0:v:0','-map','1:a:0','-map_chapters','2','-af',f'atrim=start={start}:end={end},asetpts=PTS-STARTPTS','-t',str(sec),*encoder(hw),'-profile:v','high','-g','120',*COL,'-c:a','aac','-b:a','192k','-metadata',f'title=ミジ子の恋 | V{v} · {NAMES[v]}','-metadata','artist=いよわ feat. 役ついな','-movflags','+faststart',str(tmp)]
            slots=[film.ctx.buffer(reserve=film.w*film.h*3//2,dynamic=True) for _ in range(3)];q=collections.deque();p=subprocess.Popen(cmd,stdin=subprocess.PIPE,bufsize=2**20)
            print(f'V{v} {kind} | {film.renderer} | '+('NVENC' if hw else 'x264')+f' | {n} frames',flush=True)
            try:
                for i in range(n):
                    film.draw(start+i/FPS);b=slots[i%3];film.nv12(b);q.append(b)
                    if len(q)>=3:p.stdin.write(q.popleft().read())
                    if i and i%(FPS*20)==0:print(f'V{v} {kind} {i//FPS}/{sec:g}s, {i/(time.monotonic()-t0):.0f} frames/s',flush=True)
                while q:p.stdin.write(q.popleft().read())
                p.stdin.close()
                if p.wait():raise RuntimeError('FFmpeg encode failed')
            finally:
                if p.poll() is None:p.kill();p.wait()
                if not p.stdin.closed:p.stdin.close()
                for b in slots:b.release()
            report=inspect_video(tmp,n);publish(tmp,dest,replace);print('Verified',dest,report,flush=True)
    finally:film.close()

def small(v,replace):
    o=outputs(v);dst=o['720'];check_dest(dst,replace);WORK.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='share-',dir=WORK) as d:
        tmp=Path(d)/'share.mp4';subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(o['teaser']),'-map','0:v:0','-map','0:a:0','-map_chapters','0','-vf','scale=1280:720:flags=lanczos+accurate_rnd+full_chroma_int','-c:v','libx264','-preset','fast','-threads','6','-crf','16','-maxrate','6500k','-bufsize','13000k','-x264-params','chroma-qp-offset=-3','-g','120',*COL,'-c:a','copy','-movflags','+faststart',str(tmp)],check=True)
        inspect_video(tmp,1680,1280,720);publish(tmp,dst,replace)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['teaser','share','full','verify','all']);ap.add_argument('--version',choices=['4','5','both'],default='both');ap.add_argument('--replace',action='store_true');a=ap.parse_args();vs=(4,5) if a.version=='both' else (int(a.version),)
    for action in (('teaser','full','verify') if a.action=='all' else (a.action,)):
        for v in vs:
            if action=='teaser':encode(v,'teaser',a.replace);small(v,a.replace)
            elif action=='share':small(v,a.replace)
            elif action=='full':encode(v,'full',a.replace)
            else:
                from proof import verify
                verify(v,a.replace)
        if action=='verify' and len(vs)==2:
            from proof import compare
            compare(a.replace)
