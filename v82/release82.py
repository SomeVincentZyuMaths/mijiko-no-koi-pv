"""Offline release entrypoint: test | render | verify. This program never reads a key."""
import argparse,html,tempfile
from project82 import *
from encode82 import encode,run
from verify82 import preflight,camera_audit,av_audit,Frames,Film82,np
from proofs82 import stills,compare
from check81 import sample_audio
FILES=[MOVIE,COMP,'全曲封面.jpg','对照封面.jpg','全曲分镜实帧.jpg','原画时码索引.jpg','入选原画时码.md','全曲核验.json']
HIGHLIGHTS=[(45.55,'书包过门 · 修复'),(48.55,'在玻片上仰视'),(60.44,'第一次对视 · 原画'),(85.904,'再看一次 · 校订句'),(133.60,'落钟以后的水面'),(156.74,'水里的第二次对视'),(190.71,'三语长句与下划线'),(217.54,'袖口撤去，门还亮着')]
def page():
    def button(t,n):return f'<button type="button" data-t="{t:g}"><time>{stamp(t)[:5]}</time> <span>{html.escape(n)}</span></button>'
    path='../exports/'+DEST.name+'/';imgs=[(s['id'],s['name']) for s in SHOTS]+[('cuff','独立袖口')];links=' '.join(f'<a href="{path}入选原画/{k}.png">{html.escape(n)}</a>' for k,n in imgs);text=(HERE/'player82.tpl.html').read_text('utf8');vars=dict(dir=path,movie=MOVIE,comp=COMP,seconds=f'{sum(first(b)-first(a) for a,b in COMPARE)/FPS:.2f}',chapters='\n'.join(button(t,n) for t,n in CHAPTERS),highlights='\n'.join(button(t,n) for t,n in HIGHLIGHTS),art=links)
    for k,v in vars.items():text=text.replace('@@'+k+'@@',v)
    assert '@@' not in text;return text

def proof_check(d):
    m=d/COMP;movie=d/MOVIE;count=sum(first(b)-first(a) for a,b in COMPARE);meta=json.loads(run('ffprobe','-v','error','-show_streams','-of','json',m,capture_output=True).stdout);v,a=meta['streams'];assert (v['width'],v['height'],int(v['nb_frames']),v['avg_frame_rate'])==(1920,1080,count,'60/1');assert abs(float(a['duration'])-count/FPS)<.002;assert a['sample_rate']=='48000' and a['channels']==2
    run('ffmpeg','-v','error','-nostdin','-xerror','-threads','4','-i',m,'-map','0:v','-map','0:a','-f','null',os.devnull)
    r=Frames(m);o=Frames(BASE);n=Frames(movie);src=sample_audio(BASE);audio=sample_audio(m);pos=0;errs=[];cc=[]
    try:
        for a,b in COMPARE:
            i=first(a);j=first(b);k=min(77,(j-i)//2);frame=r.at((pos+k)/60,1920);expected=(i+k)/60
            vals=[]
            for x,ref in [(24,o),(972,n)]:
                got=np.asarray(frame.crop((x,132,x+924,652)).resize((462,260)),dtype='i2');want=np.asarray(ref.at(expected,1920).resize((462,260)),dtype='i2');vals.append(round(float(abs(got-want).mean()),4))
            assert max(vals)<3.5,(a,vals);errs.append(vals);u=(pos+k)*200;z=(i+k)*200;corr=float(np.corrcoef(audio[u:u+8800],src[z:z+8800])[0,1]);assert corr>.96,(a,corr);cc.append(round(corr,6));pos+=j-i
    finally:r.close();o.close();n.close()
    return dict(frames=count,seconds=count/FPS,sha256=sha(m),decoded_sync_pair_errors=errs,excerpt_audio_correlations=cc)

def report(p,c,v,d):return dict(version='8.2',typography=p,scene_checks=c,master=v,comparison=proof_check(d),generation={k:js(HERE/'art-lock.json')[k] for k in ('model','limit','dispatches','returned','selection')})

def publish(d,r):
    assert r['scene_checks']['unlettered_exact_frames']['177.54']==2400 and r['scene_checks']['door_frames']==180 and r['master']['full_decode'] and sha(d/MOVIE)==r['master']['sha256'] and sha(d/COMP)==r['comparison']['sha256']
    rd=Frames(d/COMP)
    try:rd.at(1.80,1440).save(d/'对照封面.jpg',quality=91,subsampling=0)
    finally:rd.close()
    dump(d/FILES[-1],r);(d/'screen.html').write_text(page(),'utf8');assert ART.is_dir() and all((d/f).is_file() for f in FILES)
    for f in FILES:os.replace(d/f,DEST/f)
    os.replace(d/'screen.html',HERE/'正片.html')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['test','verify','render']);ap.add_argument('--replace',action='store_true');args=ap.parse_args();p=preflight()
    if args.action=='test':print(json.dumps(p,ensure_ascii=False));return
    def check_camera():
        f=Film82()
        try:return camera_audit(f)
        finally:f.c.release()
    if args.action=='verify':
        got=report(p,check_camera(),av_audit(DEST/MOVIE),DEST);assert got==js(DEST/FILES[-1]);assert page()==(HERE/'正片.html').read_text('utf8');print('Verified: film, source registration, words, sound, comparison and local HTML.');return
    if not args.replace and ((HERE/'正片.html').exists() or any((DEST/f).exists() for f in FILES)):raise FileExistsError('V8.2 exists; pass --replace to replace only V8.2.')
    WORK.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK,prefix='build-',ignore_cleanup_errors=True) as folder:
        d=Path(folder);encode(d);stills(d,d/MOVIE);compare(d,d/MOVIE);publish(d,report(p,check_camera(),av_audit(d/MOVIE),d))
    print('Published',DEST)
if __name__=='__main__':main()

