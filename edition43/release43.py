"""Offline release entrypoint. Never writes to earlier editions; temp work is on D:."""
import argparse,hashlib,json,math,os,tempfile
from pathlib import Path
from film import Film43,base,HERE
from type43 import Press, CARDS
from full_daylight import ROOT,AUDIO,FPS,Image,ImageDraw,cn,font,probe,encode,verify,still,TTFont,font_file,ROM_PUNCT,CNFONT

OUT=ROOT/'exports/v4.3';WORK=Path('D:/temp/codex/mijiko-v43-daylight');FULL='溞子的爱恋 - V4.3 白昼理科室.mp4';BOARD='窗边同刻对照 - 4.1A 与 4.3.jpg';SAMPLES=[('校样 01 - 开唱与片名.mp4',0,32),('校样 02 - 窗边的第二遍.mp4',77,30)]
def audit():
    w=Press();fix=json.loads((HERE/'reprise.json').read_text('utf8'));assert hashlib.sha256(AUDIO.read_bytes()).hexdigest()==fix['audio_sha256'];assert len(w.rows)==63 and len(w.starts)==len(set(w.starts));faces={n:TTFont(font_file(n)).getBestCmap() for n in [w.j,w.c,w.rom,'Title4']};assert ord('溞') in TTFont(CNFONT).getBestCmap();assert all(ord(q) in faces['Title4'] for q in 'ミジ子の恋')
    for i,r in enumerate(w.rows):
        assert r['start']==r['on'][0] and r['on']==sorted(r['on']) and r['on'][-1]<r['release']<=r['off'];assert all(0<=u<len(r['c']) for z in r['map'] for u in z)
        k,opacity,dx,*_=w.state43(r['start']);assert k==('lyric',i,0) and opacity>=.75,(i,k,opacity);w.paint(k)
        for lane,n in [('j',w.j),('c',w.c),('r',w.rom)]:assert all(ch.isspace() or ord(ch) in faces[w.j if lane=='r' and ch in ROM_PUNCT else n] for ch in ''.join(r[lane]))
        for _,text,boxes,_ in w.traces:
            for x,y,xx,yy in boxes:assert 90<x<=xx<945 and 127<y<=yy<978,(text,x,y,xx,yy)
    assert w.state43(85.2)[0]==('blank',) and w.state43(86.5)[0][0]=='lyric' and w.state43(92.4)[0]==('author',);assert w.state43(10.)[-1][0]==0. and w.state43(15.)[-1][0]==1.;assert w.state43(93.5)[-1]==(1.,1.,1.)
    for r in w.rows:
        for t in r['on'][1:]:
            if t-r['start']>.17 and r['off']-t>.23:assert abs(w.state43(t)[2])<1e-6
    for start, stop, entry, exit_ in w.intervals:
        assert start + entry <= stop - exit_, 'No time at full opacity'
        opacity = lambda t: w.state43(t)[1]
        assert opacity(start) == 0 and 0 < opacity(start+entry/2) < opacity(start+entry)
        assert opacity(stop-exit_) > opacity(stop-exit_/2) > opacity(stop-1e-6)
        assert all(stop <= a or b <= start for a,b,_ in CARDS), 'Card would cover a lyric'
def compare(new,old,path):
    cues=[(78.95,'同一视线 · 玻片与水'),(85.20,'人声间隙 · 窗帘透光'),(86.72,'第二次唱起 · 三语歌词'),(98.20,'真正的间奏 · 作者署名')];sheet=Image.new('RGB',(1632,4*489+128),'#f0efe9');d=ImageDraw.Draw(sheet);d.text((30,16),'溞子的爱恋　／　窗边同刻对照',font=cn(34),fill='#233237');d.text((30,75),'V4.1A　白昼理科室',font=cn(24),fill='#435254');d.text((828,75),'V4.3　白昼理科室',font=cn(24),fill='#435254')
    for j,(t,caption) in enumerate(cues):
        y=114+j*489;when=round(t*FPS)/FPS;sheet.paste(still(old,when,784),(30,y));sheet.paste(still(new,when,784),(825,y));d.text((32,y+446),f'{int(t)//60}:{t%60:05.2f}   {caption}',font=cn(22),fill='#364747')
    sheet.save(path,quality=93,subsampling=0)
def make(which,replace):
    items=SAMPLES if which=='samples' else [(FULL,0,None)];names=[a[0] for a in items]+([BOARD] if which=='full' else []);OUT.mkdir(exist_ok=True,parents=True);WORK.mkdir(exist_ok=True,parents=True)
    if not replace and any((OUT/n).exists() for n in names):raise FileExistsError('Existing V4.3 release: use --replace intentionally')
    old=base.OUT/base.FULL
    if which=='full' and not old.is_file():raise FileNotFoundError('Required for the V4.1A comparison: '+str(old))
    end=float(probe(AUDIO)['format']['duration']);
    with tempfile.TemporaryDirectory(prefix='render-',dir=WORK) as wd:
        d=Path(wd)
        for name,start,seconds in items:
            frames=round(seconds*FPS) if seconds else math.ceil(end*FPS);encode(d/name,start,frames,end,seconds is not None,Film43);verify(d/name,frames,seconds or end)
        if which=='full':compare(d/FULL,old,d/BOARD)
        for n in names:os.replace(d/n,OUT/n)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['test','samples','full','all','verify']);p.add_argument('--replace',action='store_true');a=p.parse_args();audit();print('63 rows / glyphs / safe margins / contact frames: OK',flush=True)
    if a.action=='verify':
        from postflight import check_release
        return check_release(OUT, FULL, BOARD, SAMPLES)
    for step in (['samples','full'] if a.action=='all' else [a.action]):
        if step!='test':make(step,a.replace)
if __name__=='__main__':main()
