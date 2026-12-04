"""Release only the approved 34-second pilot. All image inputs are locked local files."""
import argparse,hashlib,json,math,os,subprocess as sp,tempfile
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from film6 import Film,base,Ink,ROOT,HERE,SOURCES,START,STOP,FPS
from plates import OUT
from direction6 import shot

WORK=Path('D:/temp/codex/mijiko-v6cel-pilot'); N=round((STOP-START)*FPS)
MOVIE='溞子的爱恋 - V6 隔着一滴水（34秒试片）.mp4'; STILL='01分01秒 - 第一次平视（无字）.png'; BOARD='B原画与两遍重唱 - 实帧对照.jpg'; REPORT='试片核验.json'
LOCKS=['0026b4064fbab26dbdcc39c47cd1e515f94cb976b34d478285f3fc2c4a6270e8','e6172767d4ef4dd848424989aded2d2e1cd896f34ccdb3bb923f53abef1ca714','c91bd8eca05cd6a3b4a2d4f8e400b8ae761710b8dcc25d1c211cdc703d73105c']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def preflight():
    assert [sha(p) for p in SOURCES]==LOCKS,'A cel has changed; re-register before release.'
    fix=json.loads((ROOT/'edition43/reprise.json').read_text('utf8'));assert sha(base.AUDIO)==fix['audio_sha256'];ink=Ink();assert len(ink.rows)==63
    rows=[r for r in ink.rows if r['off']>START and r['start']<STOP];assert len(rows)==14 and rows[-2]['start']==79.79 and rows[-1]['start']==85.904
    for row in rows:
        for t in row['on']:
            k,_,_,*_=ink.state43(t);ink.paint6(k);assert all(92<=x<=xx<703 and 185<y<=yy<885 for _,_,bx,_ in ink.traces for x,y,xx,yy in bx),f'type safety at {t}'
    assert all(ink.state43(t)[0]==('blank',) for t in (83.421,85.20,88.165,90.483));assert ink.state43(85.904)[1]>.72

def decoded(p,abs_time,width):
    f=round((abs_time-START)*FPS);return base.still(p,max(0.,(f-.23)/FPS),width)

def make_board(d):
    # Top pair: reference and a separate lossless no-ink pass. The rest MUST come from the MP4.
    movie=d/MOVIE;st=d/STILL;f=Film()
    try: f.still(61,False).save(st)
    finally:f.c.release()
    w,h=740,416;pad,gap=34,22;top=115;row=478
    board=Image.new('RGB',(2*pad+2*w+gap,top+row*3+35),'#fff6ef');draw=ImageDraw.Draw(board)
    def text(pos,s,size,col='#413641'):draw.text(pos,s,font=base.cn(size),fill=col,anchor='lm')
    text((pad,39),'隔着一滴水',39);text((pad,84),'ミジ子の恋  ／  V6 · 清爽赛璐璐     原画与试片实帧',23,'#715b64')
    draw.text((board.width-pad,57),'B   /   CEL STUDY     00:34',font=base.font('pal',24),fill='#855b65',anchor='rm')
    pics=[(SOURCES[0],'01   B · 已选原画'),(st,'02   01:01.00 · 同机位无字定格'),(decoded(movie,68.62,1280),'03   01:08.62 · 喜欢什么水质'),(decoded(movie,80.32,1280),'04   01:20.32 · 第一遍，溞先动'),(decoded(movie,86.083,1280),'05   01:26.08 · 第二遍，她先眨眼'),(decoded(movie,86.78,1280),'06   01:26.78 · 触角回看')]
    for j,(p,label) in enumerate(pics):
        if isinstance(p,Path):
            with Image.open(p) as read:im=read.convert('RGB')
        else:im=p
        x=pad+(j%2)*(w+gap);y=top+(j//2)*row;board.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y));text((x+2,y+h+27),label,21)
    board.save(d/BOARD,quality=94,subsampling=0)

def audio(p):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-nostdin','-i',str(p),'-map','0:a:0','-ac','1','-ar','12000','-f','f32le','pipe:1']),'<f4')

def verify(d):
    p=d/MOVIE;base.verify(p,N,STOP-START);v,a=base.probe(p)['streams'];assert (v['codec_name'],v['pix_fmt'],v['color_space'],a['codec_name'],int(a['sample_rate']),a['channels'])==('h264','yuv420p','bt709','aac',48000,2)
    sp.run(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(p),'-map','0:v:0','-map','0:a:0','-f','null',os.devnull],check=True)
    master,clip=audio(base.AUDIO),audio(p);cc=[];sr=12000
    for t in (.15,7.,13.,23.4,29.4,32.):
        i=round(t*sr);j=round((t+START)*sr);cc.append(float(np.corrcoef(master[j:j+sr],clip[i:i+sr])[0,1]))
    assert min(cc)>.975,cc
    def glyphs(t):
        q=np.asarray(decoded(p,t,1280));return int(np.sum(q[155:510,55:423].max(axis=2)<174))
    counts={str(t):glyphs(t) for t in (80.32,83.55,85.2,85.95,86.50,87.65,88.23,89.35)}
    assert all(counts[str(t)]>1000 for t in (80.32,85.95,86.50,87.65)),counts
    assert all(counts[str(t)]<35 for t in (83.55,85.2,88.23,89.35)),counts
    with Image.open(d/STILL) as im:
        assert im.size==(1920,1080);anchor=np.asarray(im.resize((1280,720),Image.Resampling.LANCZOS)).astype('f4')
    with Image.open(SOURCES[0]) as im:ref=np.asarray(im.convert('RGB').resize((1280,720),Image.Resampling.LANCZOS)).astype('f4')
    live=np.asarray(decoded(p,61.,1280)).astype('f4');roi=np.s_[138:508,748:1200,:];b_err=float(np.abs(anchor[roi]-ref[roi]).mean());v_err=float(np.abs(anchor[roi]-live[roi]).mean());assert b_err<2.4 and v_err<4,(b_err,v_err)
    with Image.open(d/BOARD) as im:assert im.size==(1570,1584) and im.format=='JPEG';im.verify()
    # Check the actual artwork beneath each lyric, including cut boundaries and the rapid passage.
    film=Film();checks=[56.55,57.7,60.55,63.55,65.4,66.65,68.1,69.5,72.45,75.35,77.0,78.4,80.32,86.5];max_collision=0.;delta=[]
    try:
        for t in checks:
            i=round(t*FPS);time=i/FPS;clean=film.still(time,False);key=film.type.state43(time)[0];assert key[0]=='lyric';glyph=np.asarray(film.type.im)[:,:,3]>218
            arr=np.asarray(clean);coll=float(np.mean(np.max(arr[glyph],axis=1)<200));max_collision=max(max_collision,coll)
            expected=np.asarray(film.still(time).resize((640,360),Image.Resampling.LANCZOS)).astype('f4');actual=np.asarray(decoded(p,time,640)).astype('f4');delta.append(float(np.abs(expected-actual).mean()))
    finally:film.c.release()
    assert max_collision<.005 and max(delta)<4.,(max_collision,delta)
    return {'source_span_seconds':[START,STOP],'duration':float(v['duration']),'encoded_frames':int(v['nb_frames']),'frame_rate':v['avg_frame_rate'],'audio':'AAC stereo 48 kHz','audio_alignment_min_correlation':round(min(cc),6),'verified_rows_full_axis':63,'visible_rows_pilot':14,'second_reprise_sung':85.904,'second_reprise_off':88.164,'decoded_subtitle_dark_pixels_720p':counts,'face_MAE_vs_B_720p':round(b_err,4),'encoded_face_MAE_vs_clean_720p':round(v_err,4),'max_dark_background_under_glyphs':round(max_collision,5),'max_decoded_frame_MAE':round(max(delta),4),'verified_frame_samples':len(delta),'paid_edit_calls_this_pilot':2,'source_image_sha256':dict(zip([x.name for x in SOURCES],LOCKS)),'video_sha256':sha(p)}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('pilot','verify','test'));parser.add_argument('--replace',action='store_true');args=parser.parse_args();preflight()
    if args.action=='test': print('3 source hashes, master audio, 63 rows, 14 pilot rows, type margins and reprise gap: OK');return
    if args.action=='verify':print(json.dumps(verify(OUT),ensure_ascii=False,indent=2));return
    names=[MOVIE,STILL,BOARD,REPORT];OUT.mkdir(parents=True,exist_ok=True)
    if not args.replace and any((OUT/n).exists() for n in names):raise FileExistsError('V6 already exists; use --replace intentionally')
    WORK.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='export-',dir=WORK) as wd:
        d=Path(wd);base.encode(d/MOVIE,START,N,STOP,True,Film);make_board(d);checks=verify(d);(d/REPORT).write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        for n in names:os.replace(d/n,OUT/n)
    print(json.dumps(checks,ensure_ascii=False,indent=2));print(OUT)
if __name__=='__main__': main()
