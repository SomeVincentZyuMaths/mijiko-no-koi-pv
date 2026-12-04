"""Separate tests for layout, pre-encode registration, and the decoded delivered film."""
import itertools,subprocess as sp
from pathlib import Path
import av,numpy as np,cv2
from PIL import Image
from project82 import *
from letter82 import Letter82,AX,AY,AW,AH
from camera82 import Film82,gl,base,u
from paper81 import image
from check81 import Frames
from fontTools.ttLib import TTFont
from letterpress import font_file
from fonts import ROM_PUNCT

def preflight():
    prev=js(PREV/'全曲核验.json');assert sha(BASE)==prev['sha256'];fix=js(ROOT/'edition43/reprise.json');assert sha(base.AUDIO)==fix['audio_sha256'] and sha(ROOT/'data/v3-timing.json')==fix['baseline_sha256']
    lock=js(HERE/'art-lock.json');attempts={a['name']:a for a in lock['attempts']};assert sum(a['dispatches'] for a in attempts.values())==lock['dispatches']<=lock['limit']==25;assert lock['returned']==sum(a['status']=='returned' for a in attempts.values());assert set(lock['selection'])=={s['id'] for s in SHOTS}|{'cuff'}
    for k,name in lock['selection'].items():assert attempts[name]['status']=='returned' and sha(ART/(k+'.png'))==attempts[name]['sha256']
    pr=Letter82(8);assert len(pr.rows)==63 and pr.state43(85.904)[0]==('lyric',23,0); total=0;wraps=[];furthest=0;delta=0.;held=0
    faces={n:TTFont(font_file(n)).getBestCmap() for n in [pr.j,pr.c,pr.rom]}
    for idx,r in enumerate(pr.rows):
        ss,rr,counts=pr.layout(idx);maxj=len(r['on']);total+=maxj;assert len(r['j'])==len(r['r'])==len(r['map'])==maxj
        for name,f in [('j',pr.j),('c',pr.c),('r',pr.rom)]:
            for ch in ''.join(r[name]):assert ch.isspace() or ord(ch) in faces[pr.j if name=='r' and ch in ROM_PUNCT else f]
        for p in ss:
            l,t,h,b=p.box;assert 100<=l<h<800 and AY<t<b<AY+AH and p.size in (98,84,76,48,39);furthest=max(furthest,h)
        for q in rr:assert q.lane in (0,2) and q.thickness==(3 if q.lane==0 else 2) and AX<=q.x<q.end<800 and 0<=q.phase0<q.phase1<=1.000001
        for j,t in enumerate(r['on']):
            assert pr.state43(t)[0]==('lyric',idx,j);weights,_,_=pr.envelopes(idx,t);assert weights[j]==0
            for lane in (0,2):
                bits=[q for q in rr if q.lane==lane and q.group==j];assert bits and bits[0].phase0==0. and abs(bits[-1].phase1-1.)<1e-7
                if len(bits)>1:wraps.append([idx,j,lane])
            if j:
                for z in set(r['map'][j-1])&set(r['map'][j]):
                    for dt in (0,.02,.04,.06,.09):assert pr.envelopes(idx,t+dt)[1][z]>.999
                    held+=1
        prevw=None
        for frame in range(first(r['start'])-1,first(r['release']+.12)+1):
            w,cn,_=pr.envelopes(idx,frame/FPS);a=np.array(w+cn);assert np.min(a)>=0 and np.max(a)<=1.000001
            if prevw is not None:delta=max(delta,float(abs(a-prevw).max()))
            prevw=a
    for k,a,b,_ in CARDS:
        assert all(not(a<end and pre<b) for pre,end,_,_ in pr.intervals);assert pr.state43((a+b)/2)[0]==(k,)
    for t in (85.15,88.5,210.,216.87,260.1):assert pr.state43(t)[0]==('blank',)
    assert total==170 and held>0 and wraps and delta<.50
    return dict(rows=len(pr.rows),groups=total,max_text_x=round(furthest,2),crossline_groups=wraps,shared_translation_handoffs=held,largest_single_frame_colour_weight_delta=round(delta,5),reprise=85.904,cards=len(CARDS))

def camera_audit(f):
    c=f.c;stored=f.tex((1920,1080));snap=c.framebuffer([stored]);out=c.simple_framebuffer((1920,1080));v=base.source('screen.vert');cmp=c.program(vertex_shader=v,fragment_shader='''#version 330
uniform sampler2D left,right;out vec4 col;void main(){ivec2 p=ivec2(gl_FragCoord.xy);if(all(equal(texelFetch(left,p,0),texelFetch(right,p,0))))discard;col=vec4(1.);}''');quad=c.vertex_array(cmp,[]);u(cmp,left=0,right=1);qry=c.query(samples=True);ranges={}
    try:
        for a,b in [(60.44,63.35),(177.54,217.54)]:
            count=0
            for frame in range(first(a),first(b)):
                t=frame/FPS;f.scene(t);c.copy_framebuffer(snap,f.artf);f.scene(t,f.original);out.use();stored.use(0);f.art.use(1)
                with qry:quad.render(vertices=3)
                assert qry.samples==0,('unlettered V8.1 scene diverged',frame,qry.samples);count+=1
            ranges[str(a)]=count
    finally:quad.release();cmp.release();out.release();snap.release();stored.release()
    # Compare the fully opaque part of the physical seam to an unsplit, unwarped print of the source.
    im=image('enter');w0,h0=im.size;alpha=cv2.erode(np.array(im.getchannel('A')),np.ones((9,9),'u1'));worst=0;points=0;doorframes=0
    for i in range(first(45.55),first(48.55)):
        t=i/FPS;x,y,w=f.set.door_pose(t);h=w*h0/w0;x0=round(x+.008*w);x1=round(x+.22*w);y0=round(y-.265*h);y1=round(y+.418*h)
        def roi():return np.frombuffer(f.artf.read(viewport=(x0,1080-y1,x1-x0,y1-y0),components=3,alignment=1),'u1').reshape(y1-y0,x1-x0,3)[::-1]
        f.scene(t);actual=roi();f.artf.use();c.disable(gl.BLEND|gl.DEPTH_TEST);f.bgq.render(vertices=3);c.enable(gl.BLEND);c.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);f.cam();f.original.layer('enter',x,y,w);c.disable(gl.BLEND);ref=roi();xx,yy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5);m=alpha[((yy-y)/h*h0+.5*h0).astype(int),((xx-x)/w*w0+.5*w0).astype(int)]==255
        err=np.max(np.abs(actual.astype('i2')-ref.astype('i2')),axis=2)[m];assert len(err)>15000 and np.count_nonzero(err>5)==0,(i,int(err.max()),int((err>5).sum()));worst=max(worst,int(err.max()));points+=len(err);doorframes+=1
    def zone(t,x,y,w,h):f.scene(t);return np.frombuffer(f.artf.read(viewport=(x,1080-y-h,w,h),components=3,alignment=1),'u1').astype('i2')
    static=int(abs(zone(133.61,960,330,825,338)-zone(134.26,960,330,825,338)).max());wave=float(abs(zone(133.61,1000,740,680,112)-zone(134.26,1000,740,680,112)).mean());assert static==0 and wave>.30,(static,wave)
    return dict(unlettered_exact_frames=ranges,door_frames=doorframes,door_opaque_seam_pixels=points,door_max_channel_error=worst,still_upper_window_max_change=static,reflected_window_mean_change=round(wave,4))

def av_audit(m):
    m=Path(m);from encode82 import run
    vinfo=json.loads(run('ffprobe','-v','error','-show_streams','-show_chapters','-of','json',m,capture_output=True).stdout);v,a=vinfo['streams'][:2];assert (v['width'],v['height'],int(v['nb_frames']),v['avg_frame_rate'],v['codec_name'],v['pix_fmt'])==(1920,1080,N,'60/1','h264','yuv420p');assert v['color_space']==v['color_transfer']==v['color_primaries']=='bt709' and v['color_range']=='tv';assert a['codec_name']=='aac' and a['channels']==2 and int(a['sample_rate'])==48000 and abs(float(a['duration'])-END)<.002;assert v['start_time']==a['start_time']=='0.000000';assert [(float(x['start_time']),x['tags']['title']) for x in vinfo['chapters']]==CHAPTERS
    h=hashlib.sha256();n=0
    with av.open(str(m)) as ca,av.open(str(BASE)) as cb:
        for x,y in itertools.zip_longest((p for p in ca.demux(audio=0) if p.size),(p for p in cb.demux(audio=0) if p.size)):
            assert x and y and (x.pts,x.dts,x.duration,bytes(x))==(y.pts,y.dts,y.duration,bytes(y));b=bytes(x);h.update(len(b).to_bytes(4,'big')+b);n+=1
    assert n==js(PREV/'全曲核验.json')['audio_packets_identical'];run('ffmpeg','-v','error','-xerror','-nostdin','-threads','4','-i',m,'-map','0:v:0','-map','0:a:0','-f','null',os.devnull)
    rd=Frames(m);pr=Letter82(8);s,rr,_=pr.layout(0);lines=[q for q in rr if q.group==0];lengths={};row=pr.rows[0]
    try:
        for q in lines:
            checks=[];sizes=[]
            for phase in (.18,.50,.82):
                t=row['on'][0]+phase*(row['on'][1]-row['on'][0]);rgb=np.array(rd.at(t,1920),dtype='i2');yy=q.y+q.thickness//2;l=math.ceil(q.x);r=math.floor(q.end);strip=rgb[yy,l:r];warm=(strip[:,0]-strip[:,1]>18)&(strip[:,1]-strip[:,2]>5)&(strip[:,0]<219);size=int(warm.sum());sizes.append(size);expected=(q.end-q.x)*pr.envelopes(0,first(t)/FPS)[2][0];assert abs(size-expected)<max(10,(q.end-q.x)*.11),(q.lane,t,size,expected);checks.append({'t':round(t,4),'pixels':size})
            assert sizes[0]<sizes[1]<sizes[2];lengths['ja' if q.lane==0 else 'romaji']=checks
        comp=Frames(BASE);scene_changes={}
        try:
            for s in SHOTS:
                t=s['start']+(s['end']-s['start'])*.53;a0=np.asarray(rd.at(t,640),dtype='i2')[:,275:];b0=np.asarray(comp.at(t,640),dtype='i2')[:,275:];diff=float(abs(a0-b0).mean());assert diff>1.1,(s['id'],diff);scene_changes[s['id']]=round(diff,4)
        finally:comp.close()
    finally:rd.close()
    return dict(sha256=sha(m),v81_sha256=sha(BASE),frames=N,raster=[1920,1080],fps=60,audio_seconds=float(a['duration']),video_seconds=float(v['duration']),full_decode=True,identical_AAC_packets=n,audio_sha256=h.hexdigest(),chapter_count=len(CHAPTERS),encoded_underline_lengths=lengths,decoded_image_difference=scene_changes)

