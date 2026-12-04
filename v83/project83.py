"""Offline version boundaries. All intervals are left-closed on the original 60 Hz picture."""
import hashlib, json, math, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT/'v82'))
import project82 as prev

BASE = prev.DEST/prev.MOVIE
DEST = ROOT/'exports/v8.3-把话藏进袖口'
ART = DEST/'入选原画'
WORK = Path(os.environ.get('MIJIKO83_WORK', 'D:/temp/codex/mijiko-v83-production'))
MOVIE = '溞子的爱恋 - V8.3 把话藏进袖口（全曲）.mp4'
REEL = '零刻度 - V8.3 五镜有声短片.mp4'
N, FPS, END = prev.N, prev.FPS, prev.END
first, stamp, sha, js, dump = prev.first, prev.stamp, prev.sha, prev.js, prev.dump
SPEC = js(HERE/'exposures.json'); SHOTS = SPEC['shots']; LOCK = js(HERE/'art-lock.json')
NOTICE = (251.30,258.50)
CHAPTERS = sorted([(a,n) for a,n in prev.CHAPTERS if a!=232.15] + [(s['start'], '原曲发行 · 抽屉没合严' if s['id']=='drawer' else s['name']) for s in SHOTS])
SAMPLES = [33.24,66.85,114.38,170.20,235.45]

def select_frame(i):
    return next((s for s in SHOTS if first(s['start'])<=i<first(s['end'])),None)

def preflight():
    assert sha(BASE)==js(prev.DEST/'全曲核验.json')['master']['sha256']
    refs={'v81':prev.PREV, 'v82':prev.DEST}; extra={r['n']:r for r in js(HERE/'refinements.json')}
    assert len({s['id'] for s in SHOTS})==len(SHOTS)==5 and all(s['end']<=u['start'] for s,u in zip(SHOTS,SHOTS[1:]))
    attempts=LOCK['attempts']; count=sum(a['sent'] for a in attempts)
    assert count==LOCK['dispatches']<=LOCK['limit']==SPEC['limit']==25 and len({a['slot'] for a in attempts})==len(attempts)
    assert sum(a['status']=='returned' for a in attempts)==LOCK['returned'] and len(LOCK['selection'])==5
    for a in attempts:
        s=next(s for s in SHOTS if s['id']==a['id']);ref,id=s['ref'].split('/'); assert sha(refs[ref]/'入选原画'/(id+'.png'))==a['ref_sha256']
        p=extra[a['slot']]['text'] if a['slot'] in extra else s[a['variant']]
        assert hashlib.sha256(('\n\n'.join([SPEC['shared'],s['prompt'],p])).encode()).hexdigest()==a['prompt_sha256']
    for s in SHOTS:
        k=s['id']; a=next(a for a in attempts if a['id']+'-'+a['variant']==LOCK['selection'][k]);assert a['status']=='returned' and sha(ART/(k+'.png'))==a['sha256']
    # Every reuse of the old string cel ('11' in both branches of the original actor stand) is covered, including the cut at 66.49.
    sys.path.insert(0,str(ROOT/'v8full'));from score8 import CUTS
    covered={}
    for r,nxt in zip(CUTS,CUTS[1:]):
        if r[1] not in ('measure','fingers'):continue
        lo,hi=first(r[0]),first(nxt[0]);assert all(select_frame(i) for i in range(lo,hi));covered[str(r[0])]=[lo,hi]
    assert len(covered)==5
    return {'assets':5,'dispatches':count,'returned':LOCK['returned'],'old_thread_ranges_fully_replaced':covered}
