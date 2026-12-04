"""All cues use seconds on the uncut recording; never on a new clip's local clock."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEST = ROOT / 'exports/v8.1-把话藏进袖口'
BASE = ROOT / 'exports/v8-把话藏进袖口/溞子的爱恋 - V8 把话藏进袖口（全曲）.mp4'
MOVIE = '溞子的爱恋 - V8.1 把话藏进袖口（全曲）.mp4'
ART = DEST / '入选原画'
SHOTS = json.loads((HERE/'exposures.json').read_text('utf8'))['shots']
LOCK = json.loads((HERE/'art-lock.json').read_text('utf8'))
# role, entry, exit, per-line reveal delays (including first), in screen order
CARDS = [('title81',9.,16.35,(0,.22,.46)),('vocal81',16.35,24.35,(0.,1.30,0.)),
         ('author81',92.,102.,(0.,1.22,0.)),('festival81',139.80,143.80,(0.,0.,0.)),
         ('release81',232.15,237.80,(0.,.34,0.)),('translation81',244.,251.30,(0.,.32,0.)),
         ('notice81',251.30,258.50,(0.,.22,.46))]
CHAPTERS = [(0.,'玻片上的第一句话'),(9.,'歌名'),(16.35,'歌声与调焦轮'),(45.55,'从门缝挤进去'),
            (57.63,'第一次平视 · 水的反打'),(85.904,'再看一次'),(92.,'观察簿 · 词曲编与制作'),
            (118.22,'挪近的两张凳子'),(130.01,'钟落下'),(139.8,'无色透名祭'),(150.52,'差半拍的脚步'),
            (177.54,'把话藏进袖口 · 原表演'),(204.08,'松手'),(211.60,'最后的钟'),(222.20,'离开理科室'),
            (227.30,'把凳子推回去'),(232.15,'原曲发行'),(244.,'译词与片尾')]
def stamp(t):return f'{int(t)//60:02d}:{t%60:05.2f}'

