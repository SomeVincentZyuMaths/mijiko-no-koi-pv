"""Render V8.6 from original artwork and mux the untouched full-length master audio."""
import sys, subprocess as sp, json, os, hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'v84'))
import layout86 as c, pilot as p
OUT=R/'exports/v8.6-左上刻度';NAME='ミジ子の恋 - V8.6 左上刻度（全曲）.mp4'
def probe(path):return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',str(path)]))
def audiohash(path):return sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-c','copy','-f','hash','-']).strip().decode()
def main():
    src=p.OLD/p.MOVIE; m=probe(src);v,a=m['streams'][:2];n=int(v['nb_frames']);duration=float(a['duration']); OUT.mkdir(exist_ok=True);w=Path(os.environ.get('MIJIKO86_WORK','D:/temp/codex/mijiko86-release'));w.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=w) as td:
        d=Path(td);meta=d/'chapters.txt';meta.write_text(';FFMETADATA1\n'+''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(t*1000)}\nEND={round((c.START[j+1] if j+1<len(c.START) else duration)*1000)}\ntitle={label}\n' for j,(t,label) in enumerate(c.SECTIONS)),encoding='utf8'); tmp=d/'film.mp4'
        sound=p.pcm();sample,paint=c.instruments();f=p.Film83();f.set=p.Stand(f)
        enc=sp.Popen(['ffmpeg','-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-i',str(src),'-f','ffmetadata','-i',str(meta),'-map','0:v','-map','1:a:0','-map_metadata','2','-map_chapters','2','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',*p.base.encoder(p.base.has_nvenc()),*p.base.COL,'-g','120','-c:a','copy','-movflags','+faststart',str(tmp)],stdin=sp.PIPE)
        try:
            for i in range(n):
                im=f.still(i);paint(im,sample(sound,i),0,0);enc.stdin.write(im.tobytes());
                if i%1800==0:print(f'{i}/{n}',flush=True)
            enc.stdin.close();assert enc.wait()==0
        finally:
            if enc.poll() is None:enc.kill();enc.wait()
            f.c.release()
        report=probe(tmp);vo,au=report['streams'][:2];assert (vo['nb_frames'],vo['avg_frame_rate'],vo['width'],vo['height'])==(str(n),'60/1',1920,1080);assert au['duration']==a['duration'] and [x['tags']['title'] for x in report['chapters']]==[s[1] for s in c.SECTIONS];ah=audiohash(tmp);assert ah==audiohash(src);sp.run(['ffmpeg','-v','error','-xerror','-i',str(tmp),'-f','null',os.devnull],check=True)
        (OUT/'核验.json').write_text(json.dumps(dict(frames=n,audio_seconds=duration,chapters=c.SECTIONS,audio_hash=ah),ensure_ascii=False,indent=2),'utf8');os.replace(tmp,OUT/NAME);print('Verified:',n,flush=True)
if __name__=='__main__':main()
