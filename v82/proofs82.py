"""Publication stills and a five-cut synchronous split screen; the bottom pair are real crops."""
import math
from PIL import Image,ImageDraw
from project82 import *
from camera82 import base,art_image
from check81 import Frames
from encode82 import run
FG='#294851';M='#536e70';PAPER='#f6f6ef';HAIR='#becbc1';GOLD='#965639';pal=lambda n:base.font('pal',n)
STILLS=[(46.82,'同一张门口原画'),(49.82,'仰视物镜'),(61.67,'第一次对视'),(86.48,'再看一次'),(120.3,'并排的凳子'),(134.35,'窗棂还在晃'),(137.62,'水面复稳'),(141.3,'墙上的钟印'),(157.92,'第二次对视'),(159.98,'忍住的眼泪'),(190.99,'三语长句'),(204.92,'松开手'),(218.04,'袖口遮住门口'),(220.96,'门缝重新见光'),(223.64,'离开'),(229.68,'凳子归位')]
# Detail crop centres are allowed to differ between editions when both shots have been replaced.
PROOFS=[('进门与旧理科室','书包和门框不再错开；下一句切到玻片的高度。',(1080,408),(1080,408)),('窗棂的余震','看上面不动的窗棂，也看水下错开的那一截。',(900,305),(995,671)),('第二次对视','镜筒压在左侧，泪只留在下眼睑。',(1010,290),(1055,380)),('唱到哪个词','日文和罗马音的线在各自行内生长，中文只变色。',(80,438),(80,440)),('袖口撤走以后','水边的机位没有跟出去，门上的一线光重新露出来。',(1100,320),(1055,477))]

def compare(d,movie):
    clips=[];snd=[];ends=0;headerfont=base.cn
    for i,((start,end),(name,note,oldcrop,newcrop)) in enumerate(zip(COMPARE,PROOFS),1):
        a=first(start);b=first(end);length=b-a;ends+=length;sec=a//60;skip=a%60
        im=Image.new('RGB',(1920,1080),PAPER);g=ImageDraw.Draw(im)
        g.text((24,11),'水边的五次回看',font=headerfont(46),fill=FG);g.text((390,28),'REVERSE STUDIES   /   CAMERA & TYPE',font=pal(25),fill=M);g.text((1250,20),f'{i:02d}  /  05',font=pal(31),fill=GOLD);g.text((1447,13),name,font=headerfont(41),fill=FG);g.line((24,84,1896,84),fill=HAIR,width=2)
        for x,ver,lab in [(24,'V8.1','修订前'),(972,'V8.2','修订后')]:g.text((x,92),ver,font=pal(29),fill=GOLD);g.text((x+91,88),lab,font=headerfont(27),fill=M)
        g.text((24,665),'DETAIL  /  PAIR',font=pal(21),fill=M);g.text((275,657),'同一时刻的细部',font=headerfont(27),fill=FG);g.text((1514,658),stamp(start)+' — '+stamp(end),font=pal(28),fill=M);g.line((24,708,1896,708),fill=HAIR,width=1);g.text((24,1008),note,font=headerfont(33),fill=FG)
        img=d/f'ab-header{i}.png';im.save(img);p=d/f'ab{i:02d}.mp4';clips.append(p);(x,y),(xx,yy)=oldcrop,newcrop
        fs=f'[0:v]trim=start_frame={skip},setpts=PTS-STARTPTS,split=2[o][oc];[1:v]trim=start_frame={skip},setpts=PTS-STARTPTS,split=2[n][nc];[o]scale=924:520[o1];[n]scale=924:520[n1];[oc]crop=832:242:{x}:{y},scale=924:268[o2];[nc]crop=832:242:{xx}:{yy},scale=924:268[n2];[2:v]format=yuv420p[page];[page][o1]overlay=24:132[t1];[t1][n1]overlay=972:132[t2];[t2][o2]overlay=24:719[t3];[t3][n2]overlay=972:719,setsar=1[out]'
        run('ffmpeg','-v','error','-nostdin','-y','-filter_complex_threads','3','-ss',sec,'-i',BASE,'-ss',sec,'-i',movie,'-loop','1','-framerate','60','-i',img,'-filter_complex',fs,'-map','[out]','-frames:v',length,'-an',*base.encoder(base.has_nvenc()),'-g','120',*base.COL,'-video_track_timescale','15360',p)
        # Only the short proof fades between excerpts. No changes are made to the main film audio.
        dur=length/60;snd.append(f'[1:a]atrim=start_sample={a*800}:end_sample={b*800},asetpts=PTS-STARTPTS,afade=t=in:d=0.009,afade=t=out:st={dur-.009:.9f}:d=0.009[as{i}]')
    manifest=d/'preview.ffconcat';manifest.write_text('ffconcat version 1.0\n'+''.join('file '+p.name+'\n' for p in clips),'ascii');graph=';'.join(snd)+';'+''.join(f'[as{i}]' for i in range(1,len(clips)+1))+f'concat=n={len(clips)}:v=0:a=1[aout]'
    run('ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','1','-i',manifest,'-i',BASE,'-filter_complex',graph,'-map','0:v:0','-map','[aout]','-map_metadata','-1','-map_chapters','-1','-c:v','copy','-c:a','aac','-b:a','256k','-video_track_timescale','15360','-metadata','title=水边的五次回看 · V8.1 / V8.2','-movflags','+faststart',d/COMP)
    return ends

def stills(d,movie):
    rd=Frames(movie)
    try:
        rd.at(61.67,1920).save(d/'全曲封面.jpg',quality=94,subsampling=0)
        board=Image.new('RGB',(1800,4*298+75),PAPER);g=ImageDraw.Draw(board);g.text((19,9),'把话藏进袖口',font=base.cn(38),fill=FG);g.text((343,24),'V8.2   /   SIXTEEN EXPOSURES',font=pal(24),fill=M)
        for i,(t,name) in enumerate(STILLS):
            x=i%4*450;y=i//4*298+72;board.paste(rd.at(t,444),(x+3,y));g.text((x+8,y+252),stamp(t),font=pal(23),fill=M);g.text((x+140,y+251),name,font=base.cn(24),fill=FG)
        board.save(d/'全曲分镜实帧.jpg',quality=92,subsampling=0)
    finally:rd.close()
    lock=js(HERE/'art-lock.json');sheet=Image.new('RGB',(1360,1012),PAPER);g=ImageDraw.Draw(sheet);g.text((28,14),'从一滴水里看你',font=base.cn(43),fill=FG);g.text((423,35),'V8.2   /   THE REVERSE ANGLES',font=pal(25),fill=M);g.line((28,84,1330,84),fill=HAIR,width=2);md=['# V8.2 · 入选原画与时码','',f'本轮实际派发 {lock["dispatches"]} 次（含重试），返回 {lock["returned"]} 张 PNG。以下四张主画＋一张袖口动作层入片。','','| 入点—退点 | 原画 | 文件 |','|---|---|---|']
    for i,s in enumerate(SHOTS+[dict(id='cuff',name='近景袖口 · 独立动作层',start=217.54,end=222.20)]):
        k=s['id'];im=art_image(k).copy();box=im.getchannel('A').point(lambda z:255 if z>55 else 0).getbbox();im=im.crop(box);im.thumbnail((580,202),Image.Resampling.LANCZOS);x=(i%2)*680;y=(i//2)*302+95;sheet.paste(im,(x+(680-im.width)//2,y+(208-im.height)//2),im);g.text((x+25,y+211),f'{i+1:02d}',font=pal(27),fill=GOLD);g.text((x+90,y+208),s['name'],font=base.cn(27),fill=FG);tim=stamp(s['start'])+' — '+stamp(s['end']);g.text((x+90,y+252),tim,font=pal(22),fill=M);md.append(f'| {tim} | {s["name"]} | [{k}.png](<入选原画/{k}.png>) |')
    g.text((730,782),'01:00.44  /  V8.1',font=pal(26),fill=M);g.text((730,835),'第一次对视保留原画。',font=base.cn(37),fill=FG);sheet.save(d/'原画时码索引.jpg',quality=92,subsampling=0);(d/'入选原画时码.md').write_text('\n'.join(md)+'\n','utf8')
if __name__=='__main__':
    d=WORK/'proof';stills(d,d/MOVIE);print('Split-screen frames:',compare(d,d/MOVIE),flush=True)

