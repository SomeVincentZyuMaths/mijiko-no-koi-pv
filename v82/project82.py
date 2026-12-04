"""Shared offline paths and cues. Original audio time, not local shot time."""
import hashlib,json,math,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'v81'))
from timeline81 import DEST as PREV, MOVIE as OLDNAME, CARDS, CHAPTERS as PRE_CHAPTERS, stamp
BASE=PREV/OLDNAME; DEST=ROOT/'exports/v8.2-把话藏进袖口'; ART=DEST/'入选原画'
WORK=Path(os.environ.get('MIJIKO82_WORK','D:/temp/codex/mijiko-v82-production')); MOVIE='溞子的爱恋 - V8.2 把话藏进袖口（全曲）.mp4'; COMP='水边的五次回看 - V8.1与V8.2有声对照.mp4'
SPEC=json.loads((HERE/'exposures.json').read_text('utf8')); SHOTS=SPEC['shots']; N=15823; FPS=60; END=263.704
CHAPTERS=sorted(PRE_CHAPTERS+[(48.55,'一滴水里的旧校舍'),(133.60,'窗的倒影动了一下'),(156.74,'水边的第二次对视'),(217.54,'袖口撤走以后')]);COMPARE=[(45.0,51.9),(132.8,139.5),(156.35,160.2),(173.9,177.5),(217.25,222.55)]
def first(t):return math.ceil(t*FPS-1e-7)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(p):return json.loads(Path(p).read_text('utf-8'))
def dump(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')

