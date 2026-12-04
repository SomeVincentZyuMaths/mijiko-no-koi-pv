"""Checks on decoded deliverables, not just the timeline or encoder exit status."""
import itertools, os
import cv2,numpy as np
from encode83 import *
from camera83 import pose,ramp,Letters83
from check81 import Frames,sample_audio
from verify82 import preflight as typography82

def meta(path):
    return json.loads(ff('ffprobe','-v','error','-show_streams','-show_chapters','-of','json',path,capture_output=True).stdout)

def stream_checks(path,n):
    obj=meta(path);v,a=obj['streams'][:2]
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']),v['codec_name'],v['pix_fmt'])==(1920,1080,'60/1',n,'h264','yuv420p')
    assert [v[k] for k in ('color_space','color_transfer','color_primaries')]==['bt709']*3 and v['color_range']=='tv'
    assert a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='48000' and float(v['start_time'])==float(a['start_time'])==0
    with av.open(str(path)) as c:
        s=c.streams.video[0];assert s.time_base==TB and sorted(q.pts for q in c.demux(s) if q.size)==list(range(0,n*STEP,STEP))
    ff('ffmpeg','-nostdin','-v','error','-xerror','-threads','4','-i',path,'-map','0:v:0','-map','0:a:0','-f','null',os.devnull)
    return obj,dict(sha256=sha(path),frames=n,video_seconds=float(v['duration']),audio_seconds=float(a['duration']),raster=[1920,1080],fps=60,all_pts_on_grid=True,full_decode=True)

def packets(movie):
    spans=groups();identical=0;h=hashlib.sha256();snd=0
    with av.open(str(BASE)) as x,av.open(str(movie)) as y:
        a=x.streams.video[0];b=y.streams.video[0];assert a.codec_context.extradata==b.codec_context.extradata
        for i,(p,q) in enumerate(itertools.zip_longest((p for p in x.demux(a) if p.size),(p for p in y.demux(b) if p.size))):
            assert p and q and p.dts==q.dts
            if not any(lo<=i<hi for lo,hi in spans):
                assert (p.pts,p.duration,bytes(p))==(q.pts,q.duration,bytes(q));identical+=1
        assert i+1==N and identical+sum(b-a for a,b in spans)==N
    with av.open(str(BASE)) as x,av.open(str(movie)) as y:
        for p,q in itertools.zip_longest((p for p in x.demux(audio=0) if p.size),(p for p in y.demux(audio=0) if p.size)):
            assert p and q and (p.pts,p.dts,p.duration,bytes(p))==(q.pts,q.dts,q.duration,bytes(q));z=bytes(q);h.update(len(z).to_bytes(4,'big')+z);snd+=1
    prevcheck=js(prev.DEST/'全曲核验.json')['master'];assert snd==prevcheck['identical_AAC_packets'] and h.hexdigest()==prevcheck['audio_sha256']
    return dict(smart_gop_ranges=[list(s) for s in spans],unchanged_video_packets=identical,reencoded_frames=N-identical,identical_AAC_packets=snd,audio_sha256=h.hexdigest())

def area(rd,k,t):
    # Motion checks use the *decoded MP4*, cancel the camera push, then measure local action.
    t=first(t)/FPS;s=next(s for s in SHOTS if s['id']==k);cx,cy,w=pose(k,ramp(t,s['start'],s['end']));im=np.array(rd.at(t,1920));scale=w/768
    matrix=np.float32([[scale,0,cx-w*.5],[0,scale,cy-w/3]])
    return cv2.warpAffine(im,matrix,(768,512),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)

def moving(rd):
    measures={};z0=area(rd,'zero',33.15);z1=area(rd,'zero',34.25)
    # The foremost darkest ink at this height is the eye/antenna joint; centroid in a
    # small window avoids confusing it with the darker contour of the far glass rim.
    xx=[]
    for z,cx in [(z0,363),(z1,387)]:
        patch=z[254:269,cx-8:cx+9,1];y,x=np.where(patch<145);assert len(x)>=5,(cx,patch.min());xx.append(round(float(np.mean(x)+cx-8),2))
    assert 17<xx[1]-xx[0]<32;measures['animal_x_on_registered_768px_cel']=xx
    bottoms=[]
    for t in (112.40,115.04):
        im=area(rd,'drop',t);mask=np.uint8(im[348:462,309:344,1]<217)
        _,_,stats,_=cv2.connectedComponentsWithStats(mask);pieces=stats[1:]
        hanging=next(r for r in pieces if r[1]==0 and r[3]>40);bottom=int(348+hanging[1]+hanging[3]-1)
        surfaces=[348+int(r[1]) for r in pieces if 348+r[1]>bottom and r[4]>25];assert surfaces
        bottoms.append([bottom,min(surfaces)-bottom-1])
    assert bottoms[1][0]-bottoms[0][0]>=4 and min(g for b,g in bottoms)>=6,bottoms;measures['pipette_bottom_y_and_visible_air_gap']=bottoms
    # Remove reframing; the blank line stays put, the pencil moves, and the ear/wood
    # do not ripple along with the reflections/light. ROI coordinates on 768×512 paper.
    def diff(k,t,u,roi):
        x,y,X,Y=roi;a=area(rd,k,t)[y:Y,x:X].astype('i2');b=area(rd,k,u)[y:Y,x:X].astype('i2');return round(float(abs(a-b).mean()),4)
    measures['pencil']=diff('name',64.04,68.70,(540,260,639,303));measures['blank_name_line']=diff('name',64.04,68.70,(424,285,505,307))
    measures['wet_hair_reflection']=diff('listen',169.12,170.66,(128,428,490,471));measures['stationary_ear']=diff('listen',169.12,170.66,(420,185,491,271))
    measures['ruler_light']=diff('drawer',232.83,234.35,(157,415,201,438));measures['drawer_wall']=diff('drawer',232.83,234.35,(248,187,337,221))
    assert measures['pencil']>measures['blank_name_line']+1 and measures['wet_hair_reflection']>measures['stationary_ear'] and measures['ruler_light']>measures['drawer_wall'],measures
    return measures

def pictures(movie):
    src=Frames(BASE);dst=Frames(movie);delta={};protected={}
    try:
        for t,s in zip(SAMPLES,SHOTS):
            d=abs(np.asarray(src.at(t,1920),dtype='i2')-np.asarray(dst.at(t,1920),dtype='i2'))
            text,art=round(float(d[:,:792].mean()),4),round(float(d[:,812:].mean()),4)
            assert text<1.5 and art>2.,(s['id'],text,art);delta[s['id']]={'left_type_MAE':text,'right_picture_MAE':art}
        # Seam, original reverse, second lyric, aftershock, lower lid, pilot, empty doorway.
        for t in (46.42,60.78,63.18,86.42,137.52,157.94,190.0,218.91):
            d=abs(np.asarray(src.at(t,1920),dtype='i2')-np.asarray(dst.at(t,1920),dtype='i2'));err=round(float(d.mean()),5)
            assert err<(1.1 if t==63.18 else .00001),(t,err);protected[str(t)]=err
        action=moving(dst)
    finally:src.close();dst.close()
    return dict(changed_shots=delta,protected_decoded_MAE=protected,registered_motion=action)

def test_reel(movie,clip):
    n=sum(first(s['end'])-first(s['start']) for s in SHOTS);obj,r=stream_checks(clip,n);assert len(obj['chapters'])==0 and abs(r['audio_seconds']-n/FPS)<.002
    a=Frames(movie);b=Frames(clip);sa=sample_audio(BASE);sb=sample_audio(clip);off=0;tests=[]
    try:
        for s in SHOTS:
            lo,hi=first(s['start']),first(s['end']);j=(hi-lo)//2;errors=[]
            for k in [0,j,hi-lo-1]:
                d=abs(np.asarray(a.at((lo+k)/FPS,800),dtype='i2')-np.asarray(b.at((off+k)/FPS,800),dtype='i2'));errors.append(round(float(d.mean()),4))
            u,z=(off+j)*200,(lo+j)*200;coef=float(np.corrcoef(sb[u:u+4800],sa[z:z+4800])[0,1]);assert max(errors)<1.7 and coef>.95,(s,errors,coef)
            tests.append({'shot':s['id'],'start_mid_end_picture_MAE':errors,'audio_correlation':round(coef,6)});off+=hi-lo
    finally:a.close();b.close()
    return {**r,'five_joins':tests}

def audit(d):
    art=preflight();typ=typography82();p=Letters83(8);fix=js(ROOT/'edition43/reprise.json');row=next((i for i,r in enumerate(p.rows) if r['start']==fix['start']),None)
    assert row is not None and p.state43(86.42)[0][:2]==('lyric',row) and typ['rows']==63 and typ['groups']==170
    obj,master=stream_checks(d/MOVIE,N);assert abs(master['audio_seconds']-END)<.002 and [(float(x['start_time']),x['tags']['title']) for x in obj['chapters']]==CHAPTERS
    return dict(version='8.3',art=art,master={**master,**packets(d/MOVIE),'chapter_count':len(CHAPTERS)},pictures=pictures(d/MOVIE),lyrics=dict(rows=typ['rows'],groups=typ['groups'],restored_reprise=fix['start']),reel=test_reel(d/MOVIE,d/REEL))
