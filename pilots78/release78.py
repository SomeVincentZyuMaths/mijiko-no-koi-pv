"""Release / verify the two 40s pilots offline. No paid client, credentials, or network requests in this program."""
import argparse,collections,hashlib,json,os,subprocess as sp,sys,tempfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw
from stage import Film,Letters,base,ROOT,OUT,DIR,NAME,START,STOP,N,FPS,W,H

WORK=Path(os.getenv('MIJIKO78_WORK','D:/temp/codex/mijiko-v78-pilots'));BOARD='V7 与 V8 - 后段40秒同刻对照.jpg';POSTER='封面实帧.jpg';REPORT='试片核验.json';SR=48000
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def command(*args,**kw):return sp.run([str(a) for a in args],check=True,**kw)
def preflight(v):
    fix=json.loads((ROOT/'edition43/reprise.json').read_text('utf8'));assert sha(base.AUDIO)==fix['audio_sha256'];ty=Letters(v);assert len(ty.rows)==63
    rows=[r for r in ty.rows if START<=r['start']<STOP];assert len(rows)==15 and rows[0]['start']==177.54 and rows[-1]['off']==216.5
    for r in rows:
        for t in r['on']:
            key,op,*_=ty.state43(t);assert key[0]=='lyric';ty.page(key)
            assert all(86<x0<=x1<714 and 135<y0<=y1<907 for _,_,boxes,_ in ty.traces for x0,y0,x1,y1 in boxes),(t,ty.traces)
    assert all(ty.state43(t)[0]==('blank',) for t in (209.90,210.62,211.36,216.505,217.50))
    if v==8:
        from cels8 import FILES,LOCK
        assert [sha(OUT/DIR[8]/'原画'/(n+'.png')) for n in FILES]==LOCK
    return rows
def sound(path):
    start=round(START*SR);stop=start+40*SR;af=f'aresample=48000,atrim=start_sample={start}:end_sample={stop},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.003,afade=t=out:st=39.996:d=0.004'
    command('ffmpeg','-v','error','-nostdin','-i',base.AUDIO,'-vn','-af',af,'-ac','2','-c:a','aac','-b:a','256k',path)
def encode(v,path,audio):
    film=Film(v);c=film.c;slots=[c.buffer(reserve=W*H*3//2,dynamic=True) for _ in range(3)];q=collections.deque();print(f'V{v}: {c.info["GL_RENDERER"]}; {N} frames',flush=True)
    cmd=['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pixel_format','nv12','-video_size',f'{W}x{H}','-framerate','60',*base.COL,'-i','pipe:0','-i',str(audio),'-map','0:v:0','-map','1:a:0',*base.encoder(base.has_nvenc()),'-g','120',*base.COL,'-c:a','copy','-metadata',f'title={path.stem}','-metadata','artist=いよわ feat. 役ついな','-movflags','+faststart',str(path)]
    try:
        with sp.Popen(cmd,stdin=sp.PIPE,bufsize=2**20) as proc:
            for i in range(N):
                film.draw(i);b=slots[i%3];film.nv12(b);q.append(b)
                if len(q)>=3:proc.stdin.write(q.popleft().read())
                if i and i%600==0:print(f'  V{v} {i}/{N}',flush=True)
            while q:proc.stdin.write(q.popleft().read())
            proc.stdin.close()
            if proc.wait():raise RuntimeError('FFmpeg encoder failed')
    finally:c.release()
def grab(p,t,width=1280):
    i=min(N-1,max(0,round(t*FPS)));return base.still(p,max(0.,(i-.24)/FPS),width)
def audio_mono(path):return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-nostdin','-i',str(path),'-map','0:a:0','-ac','1','-ar','12000','-f','f32le','pipe:1']),'<f4')
def check(v,p):
    base.verify(p,N,40.);vi,au=base.probe(p)['streams'];assert (vi['codec_name'],vi['pix_fmt'],vi['color_space'],vi['color_range'],au['codec_name'],int(au['sample_rate']),au['channels'])==('h264','yuv420p','bt709','tv','aac',SR,2)
    command('ffmpeg','-v','error','-xerror','-nostdin','-i',p,'-map','0:v:0','-map','0:a:0','-f','null',os.devnull)
    x=audio_mono(base.AUDIO);y=audio_mono(p);cc=[]
    for t in (.2,3.7,11.4,20.65,29.55,37.8):
        a=round((t+START)*12000);b=round(t*12000);cc.append(float(np.corrcoef(x[a:a+9600],y[b:b+9600])[0,1]))
    assert min(cc)>.977,cc
    aac=sp.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-c:a','copy','-f','adts','pipe:1']);audio_sha=hashlib.sha256(aac).hexdigest()
    def pixels(t):
        im=np.asarray(grab(p,t));region=im[130:600,58:465];return int((region.min(2)>161).sum()) if v==7 else int((region.max(2)<180).sum())
    counts={str(t):pixels(t) for t in (.65,2.85,24.0,29.1,32.60,33.54,34.77,39.5)};assert all(counts[str(t)]>800 for t in (.65,2.85,24.0,29.1,34.77)),counts;assert all(counts[str(t)]<65 for t in (32.60,33.54,39.5)),counts
    vis={}
    if v==7:
        for t in (2.85,5.40):
            a=np.asarray(grab(p,t)).astype('i2');r,g,b=a[:,:,0],a[:,:,1],a[:,:,2];yy,xx=np.indices(r.shape);roi=(xx>620)&(xx<1240)&(yy>225)&(yy<488)
            skin=roi&(r>215)&(g>191)&(b>187)&(r-g>5)&(r-g<35)&(g-b<19);finger=int(np.where(skin)[1].min())
            bug=roi&(xx<finger+2)&(g>138)&(g-r>1)&(g-b>4)&(g-b<62);joined=cv2.dilate(np.uint8(bug),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)));num,l,st,_=cv2.connectedComponentsWithStats(joined);j=1+int(np.argmax(st[1:,4]));xend=int(xx[(l==j)&bug].max());vis[str(t)]={'finger_x_720p':finger,'oar_tip_x_720p':xend,'gap_px':finger-xend}
        assert abs(vis['2.85']['gap_px'])<=6 and vis['5.4']['gap_px']>75,vis
    else:
        a=np.asarray(grab(p,2.82)).astype('f4');b=np.asarray(grab(p,3.12)).astype('f4');delta=np.abs(a-b);vis['decoded_eye_patch_p995']=round(float(np.quantile(delta[252:317,780:1060],.995)),3);assert vis['decoded_eye_patch_p995']>5,vis
        for t in (4.70,4.84):
            patch=np.asarray(grab(p,t))[249:333,754:1107];vis[f'eye_ink_{t}']=int((patch.max(2)<148).sum())
        assert vis['eye_ink_4.84']<vis['eye_ink_4.7']*.78,vis
    return {'source_seconds':[START,STOP],'duration':float(vi['duration']),'size':[W,H],'fps':60,'frames':N,'full_decode':'ok','timeline_cues':63,'excerpt_cues':15,'last_subtitle_off':216.5,'audio_correlation_min':round(min(cc),6),'audio_aac_packet_sha256':audio_sha,'subtitle_pixel_counts':counts,'acting_checks':vis,'image_requests_original_production':0 if v==7 else 5,'movie_sha256':sha(p)}

def comparison(pics,dest):
    w=695;h=391;gap=23;x0=34;top=144;row=h+64;sz=(x0*2+2*w+gap,top+5*row+10);b=Image.new('RGB',sz,'#f5f4ee');d=ImageDraw.Draw(b)
    def text(pos,txt,size,col='#324d55'):d.text(pos,txt,font=base.cn(size),fill=col,anchor='lm')
    text((34,37),'ミジ子の恋　／　同一段告白',41);d.text((sz[0]-32,46),'MOTION STUDIES     07  /  08',font=base.font('pal',22),fill='#7b8880',anchor='rm')
    text((35,99),'V7　逆光游泳',27);text((x0+w+gap,99),'V8　把话藏进袖口',27)
    for j,(t,label) in enumerate([(2.85,'相望 · 正面'),(5.40,'隔了一层玻璃'),(14.0,'停在半空'),(28.65,'手指终于松开'),(39.55,'字幕退净之后')]):
        yy=top+j*row;absolute=START+t;stamp=f'{int(absolute)//60:02d}:{absolute%60:05.2f}'
        for k,v in enumerate((7,8)):
            shot=grab(pics[v],t,1390).resize((w,h),Image.Resampling.LANCZOS);xx=x0+k*(w+gap);b.paste(shot,(xx,yy))
        d.text((x0+1,yy+h+26),stamp,font=base.font('pal',23),fill='#435c62',anchor='lm');text((x0+113,yy+h+26),label,21)
    b.save(dest,quality=94,subsampling=0)
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('test','pilot','verify'));parser.add_argument('--version',choices=('7','8','both'),default='both');parser.add_argument('--replace',action='store_true');args=parser.parse_args();vs=[7,8] if args.version=='both' else [int(args.version)]
    for v in vs:preflight(v)
    if args.action=='test':print('Locked audio/art/fonts, 63-row timeline, all 15 three-language rows and both blank intervals: OK');return
    published={v:OUT/DIR[v]/NAME[v] for v in vs}
    if args.action=='verify':
        checks={v:check(v,published[v]) for v in vs};assert len({r['audio_aac_packet_sha256'] for r in checks.values()})==1
        for v in vs:assert json.loads((OUT/DIR[v]/REPORT).read_text('utf8'))['movie_sha256']==checks[v]['movie_sha256']
        print(json.dumps(checks,indent=2,ensure_ascii=False));return
    targets=[p for v in vs for p in (published[v],OUT/DIR[v]/POSTER,OUT/DIR[v]/REPORT)]+([OUT/BOARD] if len(vs)==2 else [])
    if not args.replace and any(p.exists() for p in targets):raise FileExistsError('Already released; pass --replace only for an intentional recut.')
    WORK.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK,prefix='export-') as w:
        wd=Path(w);snd=wd/'master.m4a';sound(snd);renders={};checks={};moves=[]
        for v in vs:
            # One native OpenGL context per process. Old WGL textures must never be finalised in another cut's context.
            sub=wd/str(v);sub.mkdir();p=sub/NAME[v];command(sys.executable,'-B',Path(__file__).resolve(),'_encode',v,p,snd);checks[v]=check(v,p);renders[v]=p;grab(p,2.85 if v==7 else 39.55,1920).save(sub/POSTER,quality=95,subsampling=0);(sub/REPORT).write_text(json.dumps(checks[v],ensure_ascii=False,indent=2)+'\n',encoding='utf8');moves.extend((sub/n,OUT/DIR[v]/n) for n in (NAME[v],POSTER,REPORT))
        if len(vs)==2:
            assert checks[7]['audio_aac_packet_sha256']==checks[8]['audio_aac_packet_sha256'];comparison(renders,wd/BOARD);moves.append((wd/BOARD,OUT/BOARD))
        for tmp,dest in moves:dest.parent.mkdir(exist_ok=True,parents=True);os.replace(tmp,dest)
        print('Verified and published:',*[str(published[v]) for v in vs],sep='\n',flush=True)
if __name__=='__main__':
    if len(sys.argv)==5 and sys.argv[1]=='_encode':
        v=int(sys.argv[2]);path=Path(sys.argv[3]).resolve();audio=Path(sys.argv[4]).resolve();assert v in (7,8) and path.is_relative_to(WORK.resolve()) and audio.is_relative_to(WORK.resolve()) and not path.exists();encode(v,path,audio)
    else:main()
