"""Offline release: test | render | verify. The image service is never contacted here."""
import argparse,html,json,math,os,tempfile
from pathlib import Path
from PIL import Image,ImageDraw
from timeline81 import HERE,ROOT,DEST,MOVIE,BASE,LOCK,SHOTS,CARDS,CHAPTERS,stamp
from check81 import Frames,preflight,audit
from cut81 import encode
from paper81 import image
from feature import base

WORK=Path(os.environ.get('MIJIKO81_WORK','D:/temp/codex/mijiko-v81-production'))
FILES=['全曲封面.jpg','全曲分镜实帧.jpg','原画时码索引.jpg','入选原画时码.md','全曲核验.json',MOVIE]
STILLS=[(12.40,'初次片名'),(20.0,'调焦'),(46.4,'挤进门'),(61.9,'溞的反打'),(86.42,'再看一次'),(94.5,'观察簿'),(120.2,'挪近'),(141.25,'挂钟圆痕'),(151.92,'第一步'),(154.74,'第二步'),(205.1,'松手'),(223.55,'从同一扇门离开'),(229.70,'凳子推回去'),(234.35,'发行署名'),(246.40,'译词'),(261.5,'余痕')]
def page():
    def button(t,name):return f'<button type="button" data-t="{t:g}"><time>{stamp(t)[:5]}</time><span>{html.escape(name)}</span></button>'
    return (HERE/'watch.tpl.html').read_text('utf8').replace('@@dir@@','../exports/'+DEST.name+'/').replace('@@movie@@',MOVIE).replace('@@chapters@@','\n'.join(button(t,n) for t,n in CHAPTERS)).replace('@@shots@@','\n'.join(button(s['start'],s['name']) for s in SHOTS))
def assets(p,wd):
    rdr=Frames(p);paper='#f6f6ee';fg='#334e58';muted='#586e70';thin='#bbc9bf';pal=lambda n:base.font('pal',n)
    try:
        rdr.at(12.40,1920).save(wd/FILES[0],quality=94,subsampling=0)
        board=Image.new('RGB',(1720,4*291),paper);d=ImageDraw.Draw(board)
        for i,(t,name) in enumerate(STILLS):
            x=i%4*430;y=i//4*291;board.paste(rdr.at(t,424),(x+3,y+4));d.text((x+11,y+250),stamp(t),font=pal(21),fill=muted);d.text((x+118,y+250),name,font=base.cn(23),fill=fg)
        board.save(wd/FILES[1],quality=94,subsampling=0)
    finally:rdr.close()
    w,h=680,342;gallery=Image.new('RGB',(w*2,112+h*5),'#fafaf5');d=ImageDraw.Draw(gallery);d.text((35,22),'把话藏进袖口',font=base.cn(42),fill=fg);d.text((380,35),'V8.1   /   TEN NEW EXPOSURES',font=pal(26),fill=muted);d.line((35,90,1325,90),fill=thin,width=2)
    md=['# V8.1 入选原画 · 按原曲时码','',f'本轮 {LOCK["dispatches"]} 次出站、{LOCK["returned"]} 个 PNG、十张入片。原件保留接口返回的像素与字节；视频使用去底、分层后的原画。','','| # | 入点—退点 | 原画 | 原始 PNG |','|---|---|---|---|']
    for i,s in enumerate(SHOTS):
        k=s['id'];x=i%2*w;y=112+(i//2)*h;im=image(k);box=im.getchannel('A').point(lambda v:255 if v>75 else 0).getbbox()
        if k=='scar':box=(int(im.width*.23),int(im.height*.10),int(im.width*.75),int(im.height*.87))
        im=im.crop(box);im.thumbnail((590,240),Image.Resampling.LANCZOS);gallery.paste(im,(x+(w-im.width)//2,y+5+(245-im.height)//2),im);d.text((x+36,y+255),f'{i+1:02d}',font=pal(29),fill='#8a794d');d.text((x+96,y+251),s['name'],font=base.cn(32),fill=fg);timer=stamp(s['start'])+' — '+stamp(s['end']);d.text((x+98,y+299),timer,font=pal(23),fill=muted);d.line((x+34,y+338,x+w-30,y+338),fill=thin,width=1);md.append(f'| {i+1:02d} | {timer} | {s["name"]} | [{k}.png](<入选原画/{k}.png>) |')
    gallery.save(wd/FILES[2],quality=94,subsampling=0);(wd/FILES[3]).write_text('\n'.join(md)+'\n','utf8')
def publish(wd,report):
    assert report['full_decode'] and report['protected_frames_pixel_identical']==2400
    assets(wd/MOVIE,wd);(wd/FILES[4]).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8');(wd/'watch.html').write_text(page(),'utf8');DEST.mkdir(parents=True,exist_ok=True)
    for fn in FILES:os.replace(wd/fn,DEST/fn)
    os.replace(wd/'watch.html',HERE/'正片.html')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['test','render','verify']);p.add_argument('--replace',action='store_true');args=p.parse_args()
    if args.action=='test':preflight();print('OK: input hashes, ten PNGs, 63 trilingual lines/phrase bounds, seven cards, fades and glyphs.');return
    if args.action=='verify':
        assert audit(DEST/MOVIE)==json.loads((DEST/FILES[4]).read_text('utf8'));assert (HERE/'正片.html').read_text('utf8')==page();print('OK: decoded media, 2,400 protected frames, AAC payload/timing and offline release report match.');return
    if not args.replace and ((HERE/'正片.html').exists() or any((DEST/f).exists() for f in FILES)):raise FileExistsError('V8.1 exists; --replace is required. V8 is never modified.')
    preflight();WORK.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK,prefix='workprint-',ignore_cleanup_errors=True) as tmp:
        d=Path(tmp);encode(d/MOVIE,d);r=audit(d/MOVIE);publish(d,r)
    print('Published',DEST/MOVIE)
if __name__=='__main__':main()
