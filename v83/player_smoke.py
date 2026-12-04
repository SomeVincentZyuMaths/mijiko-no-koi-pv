"""Exercise the actual file: player in the installed Chrome; no server or browser download."""
import argparse,tempfile
from project83 import *
from playwright.sync_api import sync_playwright

def smoke():
    chrome=Path(os.environ.get('PROGRAMFILES','C:/Program Files'))/'Google/Chrome/Application/chrome.exe';assert chrome.is_file()
    WORK.mkdir(parents=True,exist_ok=True);outside=[];bad=[];jumps=[];url=(HERE/'正片.html').as_uri();seconds=sum(first(s['end'])-first(s['start']) for s in SHOTS)/FPS
    with tempfile.TemporaryDirectory(dir=WORK,prefix='chrome-',ignore_cleanup_errors=True) as tmp,sync_playwright() as pw:
        c=pw.chromium.launch_persistent_context(tmp,executable_path=str(chrome),headless=True,viewport={'width':1240,'height':860},args=['--no-first-run','--disable-sync','--disable-breakpad','--disable-crash-reporter','--disable-background-networking','--disable-component-update','--disable-gpu-shader-disk-cache','--mute-audio',f'--disk-cache-dir={tmp}/cache'])
        p=c.pages[0];p.on('pageerror',lambda e:bad.append(str(e)));p.on('request',lambda req:outside.append(req.url.split(':')[0]) if not req.url.startswith(('file:','about:','data:')) else None)
        w=lambda s,v=None:p.wait_for_function(s,arg=v,timeout=18000);p.goto(url);w('()=>player.readyState>=2&&player.videoWidth===1920');duration=p.locator('#player').evaluate('v=>v.duration');assert .0<=duration-END<.02
        for btn in p.locator('#shots button').all():
            t=float(btn.get_attribute('data-t'));btn.click();w('t=>!player.seeking&&player.paused&&Math.abs(player.currentTime-t)<.006',(first(t)+.5)/FPS);jumps.append(t)
        assert jumps==[s['start'] for s in SHOTS] and p.locator('#chapters button').count()==len(CHAPTERS)
        p.locator('#player').evaluate('v=>{v.muted=true;return v.play()}');w('()=>!player.paused&&player.currentTime>232.36');p.locator('#reel').click();w('n=>player.readyState>=2&&Math.abs(player.duration-n)<.012&&!player.paused&&player.currentTime>.16',seconds);p.locator('#player').evaluate('v=>v.pause()');p.locator('#shots button').nth(1).click();w('t=>player.duration>200&&!player.seeking&&player.paused&&Math.abs(player.currentTime-t)<.006',(first(SHOTS[1]['start'])+.5)/FPS)
        p.goto('about:blank');p.goto(url+'#reel');w('n=>player.readyState>=2&&Math.abs(player.duration-n)<.012&&player.paused',seconds);assert p.locator('#reel').get_attribute('aria-pressed')=='true';p.locator('#player').evaluate('v=>{v.muted=true;return v.play()}');w('()=>player.currentTime>.14&&!player.paused');p.locator('#player').evaluate('v=>v.pause()');p.locator('#plates summary').click();w('()=>gallery.complete&&gallery.naturalWidth===1480');assert p.locator('#plates a[href$=".png"]').count()==5
        p.set_viewport_size({'width':390,'height':844});w('()=>document.documentElement.scrollWidth<=391');assert p.locator('#player').bounding_box()['width']<390 and not p.locator('#error').inner_text();assert not outside and not bad,(outside,bad);c.close()
    return dict(scheme='file:',browser='Chrome',full_played=True,full_seconds=round(duration,6),reel_played=True,reel_seconds=seconds,fragment_reel=True,kept_playing_on_switch=True,paused_seek_returned_to_full=True,seek_times=jumps,chapter_count=len(CHAPTERS),gallery_loaded=True,png_links=5,viewport=390,horizontal_overflow=False,external_requests=0,page_errors=0)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--report',action='store_true');args=parser.parse_args();r=smoke();print(r)
    if args.report:dump(DEST/'本地播放器核验.json',r)
