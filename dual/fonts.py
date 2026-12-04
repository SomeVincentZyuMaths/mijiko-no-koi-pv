"""Rebuild the local, song-specific OFL faces; no system font is copied."""
import hashlib
import json
import os
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONTS = HERE / 'assets' / 'fonts'
JP_BASE = 'https://raw.githubusercontent.com/google/fonts/8a7c74854f766ae441c7584925cc0ec626fc5aa6/ofl/notoserifjp/'
SH_BASE = 'https://raw.githubusercontent.com/fontdasu/ShipporiMincho/63431fee6c2cfea772325d6251d2935b7cfa7c6d/'
TITLE = 'ミジ子の恋'
JP_EXTRA = TITLE + '旧校舎理科室放課後水面水脈屈折残響水際薄膜余光波紋最後のチャイムいよわ役ついな作詞・作曲編曲歌唱非公式静かな予鈴手紙余白第一幕第二幕第三幕四終透明距離机端鐘ひとつ昼下がり光の速度'
CN_EXTRA = '玻片后的旧校舍一滴水的距离中文翻译非官方非盈利二创娱乐原作演唱歌词来源字体日文罗马音同帧对照版本分镜试映片名校样全曲取景'
ROM_PUNCT = '▼、「」　'

def digest(b): return hashlib.sha256(b).hexdigest()

def checked(url, sha):
    with urlopen(url, timeout=60) as rsp: b = rsp.read()
    if digest(b) != sha: raise ValueError('Unexpected upstream font: ' + url)
    return b

def build(data, chars, weight, name, path):
    f = TTFont(BytesIO(data), recalcTimestamp=False)
    chars |= set(map(chr, range(32,127))) | {'　'}
    required = {ord(c) for c in chars}
    missing = required - set(f.getBestCmap())
    if missing: raise ValueError((name, ''.join(map(chr, sorted(missing)))))
    opt = subset.Options(); opt.name_IDs = ['*']; opt.name_languages = ['*']; opt.layout_features = ['*']
    sub = subset.Subsetter(options=opt); sub.populate(unicodes=required); sub.subset(f)
    if 'fvar' in f: f = instantiateVariableFont(f, {'wght':weight}, inplace=True)
    for rec in f['name'].names:
        names={1:name,2:'Regular',3:name+'-1.0',4:name,6:name,16:name,17:'Regular',25:name}
        if rec.nameID in names: rec.string=names[rec.nameID].encode(rec.getEncoding(), errors='replace')
    f.save(path); return dict(file=path.name, weight=weight, sha256=digest(path.read_bytes()), glyphCoverage=len(required))

def main():
    rows=json.loads((ROOT/'data/v3-timing.json').read_text('utf8'))['lines']
    chars=lambda k:set(''.join(''.join(l[k]) for l in rows))
    jp=checked(JP_BASE+'NotoSerifJP%5Bwght%5D.ttf','2fd527ba12b6a44ec30d796d633360da0aeba6c5d4af1304ce12bb4dc15a7dfc')
    sh=checked(SH_BASE+'fonts/ttf/ShipporiMinchoB1-ExtraBold.ttf','f17b9e99b5aec7beca1be9a5914ea57f53c18d82c3010b1d11526bc06d566013')
    sc=(Path(os.getenv('WINDIR','C:/Windows'))/'Fonts/NotoSerifSC-VF.ttf').read_bytes()
    if digest(sc)!='a4aed9985a5916fbf6690456f8732a9fccd517938e353165d4142b4f11a39280': raise ValueError('Unexpected SC font binary')
    FONTS.mkdir(parents=True,exist_ok=True)
    manifest=[]
    for n,b,ch,w in [('Title4',sh,set(TITLE),800),('JP4',jp,chars('j')|set(JP_EXTRA+ROM_PUNCT),650),('JP5',jp,chars('j')|set(JP_EXTRA+ROM_PUNCT),565),('Title5',jp,set(TITLE+JP_EXTRA),680),('SC4',sc,chars('c')|set(CN_EXTRA),620),('SC5',sc,chars('c')|set(CN_EXTRA),580)]:
        manifest.append(build(b,ch,w,'Droplet'+n,FONTS/(n+'.ttf')))
    with urlopen(JP_BASE+'OFL.txt',timeout=40) as r: jp_lic=r.read().decode('utf8')
    (FONTS/'OFL-Noto-JP.txt').write_text(jp_lic,encoding='utf8')
    sc_f=TTFont(BytesIO(sc)); assert 'Open Font License' in sc_f['name'].getDebugName(13)
    (FONTS/'OFL-Noto-SC.txt').write_text(sc_f['name'].getDebugName(0)+'\n\n'+jp_lic[jp_lic.index('This Font Software is licensed'):],encoding='utf8')
    # Take the copyright and OFL from the actual upstream face, not an unrelated font.
    f=TTFont(BytesIO(sh)); copyright=f['name'].getDebugName(0); assert 'Open Font License' in f['name'].getDebugName(13)
    (FONTS/'OFL-Shippori.txt').write_text(copyright+'\n\n'+jp_lic[jp_lic.index('This Font Software is licensed'):],encoding='utf8')
    (FONTS/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    print('Prepared',len(manifest),'verified song-specific faces;',sum(p.stat().st_size for p in FONTS.glob('*.ttf')),'bytes')

if __name__=='__main__': main()
