"""Smart-render only affected closed GOPs. Unchanged picture & the AAC stream are copied, not encoded again."""
import collections,hashlib,json,math,os,subprocess as sp,time
from fractions import Fraction
from pathlib import Path
import av
from timeline81 import BASE,SHOTS,CARDS,CHAPTERS
from camera81 import Film81
from feature import W,H,FPS,base

TB=Fraction(1,15360); STEP=256; N=15823; END=263.703708
def sha(p):
    with p.open('rb') as fh:return hashlib.file_digest(fh,'sha256').hexdigest()
def ff(*args,**kw):return sp.run([str(x) for x in args],check=True,**kw)
def groups():
    with av.open(str(BASE)) as c:
        s=c.streams.video[0];assert s.time_base==TB and s.frames==N
        keys=[q.pts//STEP for q in c.demux(s) if q.size and q.is_keyframe]
    assert keys==list(range(0,N,120)),'V8 GOP structure changed';windows=[(r['start'],r['end']) for r in SHOTS]+[(a,b) for _,a,b,_ in CARDS]; spans=[]
    for a,b in zip(keys,keys[1:]+[N]):
        if any(a<math.ceil(y*FPS-1e-7) and math.ceil(x*FPS-1e-7)<b for x,y in windows):
            if spans and spans[-1][1]==a:spans[-1]=(spans[-1][0],b)
            else:spans.append((a,b))
    assert not any(a<math.ceil(217.54*60) and b>math.ceil(177.54*60) for a,b in spans)
    return spans
def pickups(f,a,b,p):
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pixel_format','nv12','-video_size','1920x1080','-framerate','60',*base.COL,'-i','pipe:0','-an',*base.encoder(True),'-g','120',*base.COL,'-video_track_timescale','15360',str(p)]
    slots=[f.c.buffer(reserve=W*H*3//2,dynamic=True) for _ in range(3)];q=collections.deque();proc=sp.Popen(cmd,stdin=sp.PIPE,bufsize=2**20)
    try:
        for i in range(a,b):
            f.draw(i);buf=slots[(i-a)%len(slots)];f.nv12(buf);q.append(buf)
            if len(q)==len(slots):proc.stdin.write(q.popleft().read())
        while q:proc.stdin.write(q.popleft().read())
        proc.stdin.close();assert proc.wait()==0,'NVENC encode failed'
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
        for buf in slots:buf.release()
def stitch(parts,p):
    with av.open(str(BASE)) as src,av.open(str(p),'w',options={'video_track_timescale':'15360'}) as dst:
        stream=src.streams.video[0];out=dst.add_stream_from_template(stream);out.time_base=TB;params=stream.codec_context.extradata;processed=0;skip=0
        for i,pkt in enumerate(q for q in src.demux(stream) if q.size):
            if i in parts:
                end,clip=parts[i];skip=end;assert pkt.is_keyframe and pkt.pts==i*STEP
                with av.open(str(clip)) as inc:
                    sub=inc.streams.video[0];assert sub.codec_context.extradata==params,'H.264 encoder settings differ from V8; not splicing incompatible SPS/PPS';assert sub.time_base==TB and sub.frames==end-i
                    for j,q in enumerate(q for q in inc.demux(sub) if q.size):
                        assert q.dts==(j-3)*STEP and 0<=q.pts<(end-i)*STEP,(i,j,q.dts,q.pts)
                        q.pts+=i*STEP;q.dts+=i*STEP;q.stream=out;dst.mux(q);processed+=1
            if i>=skip:
                assert pkt.dts==(i-3)*STEP,(i,pkt.dts);pkt.stream=out;dst.mux(pkt);processed+=1
        assert processed==N,processed
def encode(p,wd):
    assert base.has_nvenc(),'The original is an NVENC closed-GOP master; a compatible NVENC encoder is required.'
    f=Film81();parts={};tick=time.monotonic()
    try:
        for a,b in groups():
            clip=wd/f'pickup-{a}-{b}.mp4';pickups(f,a,b,clip);parts[a]=(b,clip);print(f'camera {a/60:.0f}..{b/60:.0f}s  ({time.monotonic()-tick:.0f}s elapsed)',flush=True)
    finally:f.c.release()
    vid=wd/'picture.mp4';stitch(parts,vid);chap=wd/'chapters.ffmeta';text=';FFMETADATA1\n'
    for (a,n),b in zip(CHAPTERS,[r[0] for r in CHAPTERS[1:]]+[END]):text+=f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(a*1000)}\nEND={round(b*1000)}\ntitle={n}\n'
    chap.write_text(text,'utf8');ff('ffmpeg','-v','error','-nostdin','-y','-i',vid,'-i',BASE,'-f','ffmetadata','-i',chap,'-map','0:v:0','-map','1:a:0','-map_metadata','2','-map_chapters','2','-c','copy','-video_track_timescale','15360','-metadata','title=ミジ子の恋 — 把话藏进袖口（V8.1）','-metadata','artist=いよわ feat. 役ついな','-movflags','+faststart',p)
