"""Optional Playwright run with the installed Chrome; no CDN, driver or browser download."""
import argparse,tempfile
from project82 import *
from playwright.sync_api import sync_playwright

def smoke():
    chrome=Path(os.environ.get('PROGRAMFILES','C:/Program Files'))/'Google/Chrome/Application/chrome.exe';assert chrome.is_file();WORK.mkdir(parents=True,exist_ok=True);bad=[];outside=[];jumps=[]
    with tempfile.TemporaryDirectory(dir=WORK,prefix='local-chrome-',ignore_cleanup_errors=True) as profile,sync_playwright() as pw:
        ctx=pw.chromium.launch_persistent_context(profile,executable_path=str(chrome),headless=True,viewport={'width':1250,'height':860},args=['--no-first-run','--disable-sync','--disable-breakpad','--disable-crash-reporter','--disable-background-networking','--disable-component-update','--disable-gpu-shader-disk-cache','--mute-audio',f'--disk-cache-dir={profile}/cache']);pg=ctx.pages[0];pg.on('pageerror',lambda ex:bad.append(str(ex)));pg.on('request',lambda req:outside.append(req.url.split(':')[0]) if not req.url.startswith(('file:','data:','about:')) else None);pg.goto((HERE/'正片.html').as_uri());wait=lambda expr,arg=None:pg.wait_for_function(expr,arg=arg,timeout=15000)
        wait('()=>movie.readyState>=2 && movie.videoWidth===1920');assert pg.locator('#highlights button').count()==8 and pg.locator('#chapters button').count()==len(CHAPTERS);duration=pg.locator('#movie').evaluate('v=>v.duration');pg.locator('#movie').evaluate('v=>{v.muted=true;return v.play()}');wait('()=>movie.currentTime>.16 && !movie.paused');pg.locator('#movie').evaluate('v=>v.pause()')
        for but in pg.locator('#highlights button').all():
            t=float(but.get_attribute('data-t'));but.click();target=(first(t)+.5)/60;wait('v=>!movie.seeking && movie.paused && Math.abs(movie.currentTime-v)<.007',target);jumps.append(t)
        pg.locator('#proof summary').click();pg.locator('#compare').evaluate('v=>{v.muted=true;return v.play()}');wait('()=>compare.currentTime>.18 && movie.paused && compare.videoWidth===1920');proof_time=pg.locator('#compare').evaluate('v=>v.duration');assert abs(proof_time-26.35)<.015;pg.locator('#movie').evaluate('v=>v.play()');wait('()=>compare.paused && !movie.paused');pg.locator('#movie').evaluate('v=>v.pause()');pg.locator('#plates summary').click();wait('()=>gallery.complete && gallery.naturalWidth===1360');assert pg.locator('#plates a[href$=".png"]').count()==5
        pg.set_viewport_size({'width':390,'height':844});wait('()=>document.documentElement.scrollWidth<=393');assert pg.locator('#movie').bounding_box()['width']<390 and not pg.locator('#status').inner_text() and not outside and not bad;ctx.close()
    return dict(scheme='file:',browser='Chrome',full_played=True,full_seconds=round(duration,6),comparison_played=True,comparison_seconds=round(proof_time,6),mutual_pause=True,chapters=len(CHAPTERS),seek_times=jumps,gallery_loaded=True,raw_art_links=5,mobile_viewport=390,mobile_horizontal_overflow=False,external_requests=0,page_errors=0)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--report',action='store_true');args=ap.parse_args();r=smoke();print(r)
    if args.report:dump(DEST/'本地播放器核验.json',r)

