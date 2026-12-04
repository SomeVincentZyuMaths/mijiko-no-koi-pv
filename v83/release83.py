"""Offline release: test, render, verify. Never reads secrets or sends image requests."""
import argparse,html,tempfile
from PIL import Image,ImageDraw
from project83 import *
from encode83 import master,reel,base
from verify83 import audit,Frames

FILES=[MOVIE,REEL,'全曲封面.jpg','短片封面.jpg','全曲分镜实帧.jpg','原画时码索引.jpg','入选原画时码.md','全曲核验.json']
FG='#304b54';MUTE='#56706e';GOLD='#975c3c';PAPER='#faf9f3';LINE='#c5d0c3'
LANG=lambda n:base.cn(n);PAL=lambda n:base.font('pal',n)
NOTES=['左手按住玻片，右手把尺子推到水滴下方。','画得出它的样子，却不知道名字该写什么。','水珠变重。切走以前，仍然没有落下。','从玻片这侧看，女孩真的把耳朵凑了过来。','抽屉已经快合上了，零刻度还亮着。']
CONTACT=[(.96,'一见钟情'),(17.15,'调焦轮'),(33.24,'零刻度'),(46.4,'进门'),(61.51,'从水里看她'),(66.85,'名字那一栏'),(86.42,'再看一次'),(94.8,'词曲与制作'),(114.38,'快干了'),(137.52,'窗棂余震'),(157.94,'忍住的眼泪'),(170.20,'侧耳'),(205.2,'松手'),(219.7,'门缝亮着'),(235.45,'抽屉里的尺子'),(261.4,'玻片余痕')]

def gallery(d,movie):
    f=Frames(movie);pg=Image.new('RGB',(1480,1084),PAPER);g=ImageDraw.Draw(pg)
    g.text((32,14),'零刻度',font=LANG(49),fill=FG);g.text((238,30),'FIELD NOTES  /  FIVE EXPOSURES',font=PAL(26),fill=MUTE);g.text((1244,32),'08.03   /   05',font=PAL(24),fill=GOLD);g.line((32,86,1448,86),fill=LINE,width=2)
    try:
        f.at(33.28,1920).save(d/'全曲封面.jpg',quality=94,subsampling=0);f.at(169.73,1920).save(d/'短片封面.jpg',quality=93,subsampling=0)
        for i,(s,t,note) in enumerate(zip(SHOTS,SAMPLES,NOTES)):
            x=32+(i%2)*727;y=96+(i//2)*323
            im=f.at(t,1920).crop((825,103,1920,954));im.thumbnail((684,220),Image.Resampling.LANCZOS)
            # Deliberately show the finished zero, insect, pencil and drop instead of an empty generated ruler.
            pg.paste(im,(x+(683-im.width)//2,y));g.text((x+3,y+222),f'{i+1:02}',font=PAL(29),fill=GOLD);g.text((x+65,y+217),s['name'],font=LANG(32),fill=FG)
            g.text((x+65,y+261),stamp(s['start'])+' — '+stamp(s['end']),font=PAL(23),fill=MUTE);g.line((x+3,y+309,x+679,y+309),fill=LINE)
        g.text((805,804),'把话藏进袖口',font=LANG(47),fill=FG);g.text((807,880),'五张原画，在五处相遇。',font=LANG(29),fill=MUTE);g.text((808,940),'13 EXPOSURES REQUESTED   /   5 SELECTED' if LOCK['dispatches']==13 else f'{LOCK["dispatches"]} REQUESTED   /   5 SELECTED',font=PAL(20),fill=GOLD)
        pg.save(d/'原画时码索引.jpg',quality=93,subsampling=0)
        board=Image.new('RGB',(1800,1268),PAPER);g=ImageDraw.Draw(board);g.text((21,11),'把话藏进袖口',font=LANG(38),fill=FG);g.text((328,23),'V8.3  /  SIXTEEN FRAMES',font=PAL(25),fill=MUTE)
        for i,(t,name) in enumerate(CONTACT):
            x=i%4*450;y=i//4*298+74;board.paste(f.at(t,444),(x+3,y));g.text((x+8,y+252),stamp(t),font=PAL(23),fill=MUTE);g.text((x+136,y+248),name,font=LANG(25),fill=FG)
        board.save(d/'全曲分镜实帧.jpg',quality=92,subsampling=0)
    finally:f.close()
    text=['# V8.3 · 零刻度｜入选原画与时码','',f'本轮生图上限 {LOCK["limit"]} 次，实际派发 {LOCK["dispatches"]} 次，返回 {LOCK["returned"]} 张，选入 5 张独立原画。以下时间均为全曲原录音时间。','','| 入点—退点 | 原画 | 镜头 |','|---|---|---|']
    for s,note in zip(SHOTS,NOTES):text.append(f'| {stamp(s["start"])}—{stamp(s["end"])} | [{s["name"]} · {s["id"]}.png](<入选原画/{s["id"]}.png>) | {note} |')
    text+=['','PNG 是生成原件，没有烘入刻度、活动水蚤或三语字幕。索引图展示实际入片效果。',''];(d/'入选原画时码.md').write_text('\n'.join(text),'utf8')

def page():
    text=(HERE/'player.tpl.html').read_text('utf8');path='../exports/'+DEST.name+'/'
    def b(t,n,end=None):return f'<button class="jump" type="button" data-t="{t}"'+(f' data-end="{end}"' if end else '')+f'><time>{stamp(t)}</time><span>{html.escape(n)}</span></button>'
    ranges=[[first(s['start']),first(s['end']),s['name']] for s in SHOTS];seconds=sum(b-a for a,b,_ in ranges)/FPS
    v=dict(dir=path,movie=MOVIE,reel=REEL,shots=''.join(b(s['start'],s['name'],s['end']) for s in SHOTS),chapters=''.join(b(t,n) for t,n in CHAPTERS),count=str(len(CHAPTERS)),seconds=f'{seconds:.2f}',ranges=json.dumps(ranges,ensure_ascii=False),artlinks=''.join(f'<a href="{path}入选原画/{s["id"]}.png">{s["name"]} · PNG</a>' for s in SHOTS))
    for k,val in v.items():text=text.replace('@@'+k+'@@',val)
    assert '@@' not in text;return text

def publish(d,r,replace=False):
    if not replace and (any((DEST/n).exists() for n in FILES) or (HERE/'正片.html').exists()):raise FileExistsError('V8.3 exists; --replace only replaces V8.3.')
    assert r['version']=='8.3' and r['art']['assets']==5 and r['master']['full_decode'] and r['reel']['full_decode']
    assert sha(d/MOVIE)==r['master']['sha256'] and sha(d/REEL)==r['reel']['sha256']
    gallery(d,d/MOVIE);dump(d/'全曲核验.json',r);(d/'screen.html').write_text(page(),'utf8');assert all((d/f).is_file() for f in FILES)
    for f in FILES:os.replace(d/f,DEST/f)
    os.replace(d/'screen.html',HERE/'正片.html')

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['test','render','verify']);ap.add_argument('--replace',action='store_true');a=ap.parse_args()
    if a.action=='test':print(preflight());return
    if a.action=='verify':
        r=audit(DEST);assert r==js(DEST/'全曲核验.json') and (HERE/'正片.html').read_text('utf8')==page() and all((DEST/f).is_file() for f in FILES);print('Verified master, excerpts, audio, assets and page.');return
    if not a.replace and (any((DEST/n).exists() for n in FILES) or (HERE/'正片.html').exists()):raise FileExistsError('V8.3 already exists; use --replace to rebuild only this version.')
    preflight();WORK.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK,prefix='release-',ignore_cleanup_errors=True) as wd:
        d=Path(wd);master(d);reel(d,d/MOVIE);publish(d,audit(d),a.replace)
    print('Published:',DEST)

if __name__=='__main__':main()
