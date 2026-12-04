"""Unlettered GL scene + 60 Hz lyric master; remux the exact V8.1 sound packets."""
from collections import deque
import subprocess as sp,time
from project82 import *
from camera82 import Film82,base

def run(*args,**kw):return sp.run(list(map(str,args)),check=True,**kw)
def encode(d):
    f=Film82();assert f.frames==N;hw=base.has_nvenc();print('Scene:',f.c.info['GL_RENDERER'],'NVENC:',hw,flush=True)
    raw=d/'picture.mp4';meta=d/'chapters.ffmeta';meta.write_text(';FFMETADATA1\n'+''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(a*1000)}\nEND={round(b*1000)}\ntitle={n}\n' for (a,n),b in zip(CHAPTERS,[x[0] for x in CHAPTERS[1:]]+[END])),'utf8');p=sp.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','nv12','-video_size','1920x1080','-framerate','60',*base.COL,'-i','pipe:0','-an',*base.encoder(hw),'-g','120',*base.COL,'-video_track_timescale','15360',str(raw)],stdin=sp.PIPE,bufsize=2**20)
    buffers=[f.c.buffer(reserve=1920*1080*3//2,dynamic=True) for _ in range(3)];q=deque();t=time.monotonic()
    try:
        for i in range(N):
            f.draw(i);buf=buffers[i%3];f.nv12(buf);q.append(buf)
            if len(q)==3:p.stdin.write(q.popleft().read())
            if i%1800==0:print(f'{i}/{N} frames, {time.monotonic()-t:.1f}s',flush=True)
        while q:p.stdin.write(q.popleft().read())
        p.stdin.close();assert p.wait()==0
    finally:
        if p.poll() is None:p.kill();p.wait()
        for b in buffers:b.release()
        f.c.release()
    run('ffmpeg','-v','error','-nostdin','-y','-i',raw,'-i',BASE,'-f','ffmetadata','-i',meta,'-map','0:v','-map','1:a:0','-map_metadata','2','-map_chapters','2','-c','copy','-video_track_timescale','15360','-metadata','artist=いよわ feat. 役ついな','-metadata','title=ミジ子の恋 — 把话藏进袖口（V8.2）','-movflags','+faststart',d/MOVIE)
if __name__=='__main__':
    d=WORK/'proof';d.mkdir(parents=True,exist_ok=True);encode(d)

