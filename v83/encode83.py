"""Splice closed GOPs, without transcoding the sound or unaffected V8.2 video packets."""
import itertools, os, subprocess, time
from fractions import Fraction
import av
from project83 import *
from camera83 import Film83, base
from cut81 import pickups

TB=Fraction(1,15360); STEP=256
def ff(*args,**kw):return subprocess.run([str(a) for a in args],check=True,**kw)

def groups():
    ranges=[(first(s['start']),first(s['end'])) for s in SHOTS]+[(first(NOTICE[0]),first(NOTICE[1]))]
    with av.open(str(BASE)) as src:
        st=src.streams.video[0];assert st.frames==N and st.time_base==TB
        keys=[p.pts//STEP for p in src.demux(st) if p.size and p.is_keyframe]
    assert keys==list(range(0,N,120))
    spans=[]
    for a,b in zip(keys,keys[1:]+[N]):
        if not any(a<y and x<b for x,y in ranges):continue
        if spans and spans[-1][1]==a:spans[-1]=(spans[-1][0],b)
        else:spans.append((a,b))
    return spans

def stitch(segments,outfile):
    with av.open(str(BASE)) as orig,av.open(str(outfile),'w',options={'video_track_timescale':'15360'}) as dst:
        st=orig.streams.video[0];out=dst.add_stream_from_template(st);out.time_base=TB;resume=count=0
        for i,p in enumerate(q for q in orig.demux(st) if q.size):
            if i in segments:
                resume,path=segments[i];assert p.is_keyframe and p.pts==i*STEP
                with av.open(str(path)) as seg:
                    sub=seg.streams.video[0];assert sub.codec_context.extradata==st.codec_context.extradata,'Encoder SPS/PPS mismatch; unsafe to splice.'
                    assert sub.frames==resume-i and sub.time_base==TB
                    for j,q in enumerate(x for x in seg.demux(sub) if x.size):
                        assert q.dts==(j-3)*STEP and 0<=q.pts<(resume-i)*STEP
                        q.pts+=i*STEP;q.dts+=i*STEP;q.stream=out;dst.mux(q);count+=1
            if i>=resume:
                assert p.dts==(i-3)*STEP;p.stream=out;dst.mux(p);count+=1
        assert count==N

def master(d):
    assert base.has_nvenc(),'A matching NVENC encoder is required for packet-copy release.'
    f=Film83();assert f.frames==N;parts={};start=time.monotonic();print(f.c.info['GL_RENDERER'],flush=True)
    try:
        for a,b in groups():
            p=d/f'g{a}.mp4';pickups(f,a,b,p);parts[a]=(b,p);print(f'GOP {a}..{b}: {time.monotonic()-start:.0f} s',flush=True)
    finally:f.c.release()
    tmp=d/'silent.mp4';stitch(parts,tmp)
    meta=d/'chapters.txt';meta.write_text(';FFMETADATA1\n'+''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(t*1000)}\nEND={round(b*1000)}\ntitle={n}\n' for (t,n),b in zip(CHAPTERS,[t for t,n in CHAPTERS[1:]]+[END])),'utf8')
    ff('ffmpeg','-v','error','-nostdin','-y','-i',tmp,'-i',BASE,'-f','ffmetadata','-i',meta,'-map','0:v:0','-map','1:a:0','-map_metadata','2','-map_chapters','2','-c','copy','-video_track_timescale','15360','-metadata','title=ミジ子の恋 — 把话藏进袖口（V8.3）','-metadata','artist=いよわ feat. 役ついな','-movflags','+faststart',d/MOVIE)

def reel(d,movie):
    """One native-size, lyric-bearing excerpt per new shot with its original song time."""
    parts=[];audio=[]
    for i,s in enumerate(SHOTS):
        a,b=first(s['start']),first(s['end']);sec=a//60;lo=a%60;n=b-a;part=d/f'cut{i}.mp4';parts.append(part)
        ff('ffmpeg','-v','error','-nostdin','-y','-ss',sec,'-threads','3','-i',movie,'-map','0:v:0','-map_metadata','-1','-map_chapters','-1','-vf',f'trim=start_frame={lo}:end_frame={lo+n},setpts=PTS-STARTPTS','-frames:v',n,'-an',*base.encoder(True),'-g','120',*base.COL,'-video_track_timescale','15360',part)
        audio.append(f'[1:a]atrim=start_sample={a*800}:end_sample={b*800},asetpts=PTS-STARTPTS,afade=t=in:d=.009,afade=t=out:st={n/60-.009:.8f}:d=.009[a{i}]'.replace('d=.009','d=0.009'))
    # ffconcat rounds each MP4's duration to milliseconds. Even a 10-tick drift makes
    # an exact 60 Hz seek ambiguous. Rebase decoded-order timestamps by *integer frames*.
    joined=d/'reel-picture.mp4';offset=0;out=None;params=None
    with av.open(str(joined),'w',options={'video_track_timescale':'15360'}) as dst:
        for p,s in zip(parts,SHOTS):
            with av.open(str(p)) as c:
                st=c.streams.video[0];n=first(s['end'])-first(s['start']);assert st.frames==n and st.time_base==TB
                if out is None:out=dst.add_stream_from_template(st);out.time_base=TB;params=st.codec_context.extradata
                assert st.codec_context.extradata==params
                for j,q in enumerate(x for x in c.demux(st) if x.size):
                    assert q.dts==(j-3)*STEP;q.pts+=offset*STEP;q.dts+=offset*STEP;q.stream=out;dst.mux(q)
                offset+=n
    graph=';'.join(audio)+';'+''.join(f'[a{i}]' for i in range(len(parts)))+f'concat=n={len(parts)}:v=0:a=1[snd]'
    ff('ffmpeg','-v','error','-nostdin','-y','-i',joined,'-i',BASE,'-filter_complex',graph,'-map','0:v:0','-map','[snd]','-map_metadata','-1','-map_chapters','-1','-c:v','copy','-c:a','aac','-b:a','256k','-video_track_timescale','15360','-metadata','title=零刻度 · V8.3 五镜有声短片','-movflags','+faststart',d/REEL)
