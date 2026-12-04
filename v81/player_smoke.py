"""Optional test with Playwright + an installed Chrome. Isolated temporary profile on D:."""
import argparse,json,math,os,tempfile,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from timeline81 import HERE,DEST

def run():
    home=Path(os.environ.get('MIJIKO81_WORK','D:/temp/codex/mijiko-v81-production'));home.mkdir(parents=True,exist_ok=True)
    chrome=Path(os.environ.get('PROGRAMFILES','C:/Program Files'))/'Google/Chrome/Application/chrome.exe';errors=[];outside=[];jumps=[]
    with tempfile.TemporaryDirectory(dir=home,prefix='browser-',ignore_cleanup_errors=True) as profile,sync_playwright() as pw:
        ctx=pw.chromium.launch_persistent_context(profile,executable_path=str(chrome),headless=True,args=['--no-first-run','--disable-sync','--disable-breakpad','--disable-crash-reporter','--disable-background-networking','--disable-component-update','--disable-gpu-shader-disk-cache','--mute-audio',f'--disk-cache-dir={profile}/cache']);pg=ctx.pages[0];pg.on('pageerror',lambda e:errors.append(str(e)));pg.on('request',lambda r:outside.append(r.url.split(':',1)[0]) if not r.url.startswith(('file:','data:','about:')) else None)
        def until(expr,arg=None):
            end=time.monotonic()+12
            while time.monotonic()<end:
                if pg.evaluate(expr,arg):return
                time.sleep(.04)
            raise AssertionError(expr)
        pg.goto((HERE/'正片.html').as_uri());until('()=>movie.readyState>=2 && movie.videoWidth===1920');meta=pg.locator('#movie').evaluate('(v)=>[v.videoWidth,v.videoHeight,v.duration]');assert meta[:2]==[1920,1080] and 263.69<meta[2]<263.74
        pg.locator('#movie').evaluate('(v)=>{v.muted=true;return v.play()}');until('()=>movie.currentTime>.16 && !movie.paused');pg.locator('#movie').evaluate('v=>v.pause()');assert pg.locator('#chapters button').count()==18
        def jump(sel,t):
            pg.locator(sel+f' button[data-t="{t:g}"]').click();target=math.ceil(t*60-1e-7)/60+1/120
            until('x=>!movie.seeking && Math.abs(movie.currentTime-x)<.006 && movie.readyState>=2',target);assert pg.locator('#movie').evaluate('v=>v.paused');jumps.append(t)
        for t in (85.904,177.54,139.8,232.15):jump('#chapters',t)
        pg.locator('#plates summary').click();until('()=>gallery.complete && gallery.naturalWidth>1000');assert pg.locator('#cuts button').count()==10
        for t in (60.44,118.22,153.67,222.2,227.3):jump('#cuts',t)
        assert not pg.locator('#problem').inner_text() and not errors and not outside;ctx.close()
    return {'scheme':'file','browser':'Chrome','played':True,'dimensions':meta[:2],'duration_seconds':round(meta[2],6),'chapter_buttons':18,'art_buttons':10,'paused_seeks_checked':jumps,'gallery_loaded':True,'external_page_requests':0,'page_errors':0}
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--report',action='store_true');args=ap.parse_args();result=run();s=json.dumps(result,ensure_ascii=False,indent=2)+'\n';print(s)
    if args.report:(DEST/'本地播放器核验.json').write_text(s,'utf8')
