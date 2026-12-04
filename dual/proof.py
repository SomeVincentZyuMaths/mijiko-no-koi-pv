"""Decode the actual releases. Validate audio against the MP3, word masks against burned-in pixels."""
import json,math,subprocess,tempfile
from pathlib import Path
from collections import defaultdict
from io import BytesIO
import numpy as np
from PIL import Image,ImageDraw,ImageColor
from fontTools.ttLib import TTFont
from direction import END,FPS,SAMPLE,shot,NAMES,TABLE4,TABLE5
from letterpress import Type,font,font_file
from fonts import ROOT
from release import AUDIO,WORK,outputs,inspect_video,check_dest,publish

RGB=lambda s:np.array(ImageColor.getrgb(s),dtype=float)
W,H=1280,720

def decoded_at(path,t,w=1280):
    r=subprocess.check_output(['ffmpeg','-v','error','-ss',f'{t:.8f}','-i',str(path),'-an','-frames:v','1','-vf',f'scale={w}:-2:flags=lanczos','-threads','1','-c:v','png','-f','image2pipe','pipe:1']);return Image.open(BytesIO(r)).convert('RGB')

def selected(path,indices):
    # Single streaming decode in presentation order, without seek/rounding ambiguities.
    ids=sorted(indices);l=len(ids);bits='+'.join(f'eq(n\\,{i})' for i in ids);filt=f'select={bits},scale={W}:{H}:flags=lanczos'
    cmd=['ffmpeg','-nostdin','-v','error','-threads','5','-i',str(path),'-an','-sn','-dn','-vf',filt,'-fps_mode','passthrough','-pix_fmt','rgb24','-threads','2','-f','rawvideo','pipe:1']
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    try:
        for n in ids:
            b=p.stdout.read(W*H*3)
            if len(b)!=W*H*3:raise ValueError(f'Truncated decode at requested frame {n}')
            yield n,np.frombuffer(b,np.uint8).reshape(H,W,3)
        if p.stdout.read(1) or p.wait():raise RuntimeError('Unexpected extra frames / decode error')
    finally:
        if p.poll() is None:p.kill();p.wait()
        p.stdout.close()

def cues(letters):
    plan={}
    for i,(l,src) in enumerate(zip(letters.rows,letters.data['lines'],strict=True)):
        assert all(''.join(l[k])==src[k] for k in ('j','r','c')) and l['start']==src['t'] and l['release']<=l['off']
        assert len(l['on'])==len(l['j'])==len(l['r'])==len(l['map'])
        for k,a in enumerate(l['on']):
            b=l['on'][k+1] if k+1<len(l['on']) else l['release'];n=round((a+b)*FPS*.5)
            assert a<=n/FPS<b and n not in plan,(i,k,a,b)
            plan[n]=(i,k)
    assert len(letters.rows)==62 and len(plan)==167
    return plan

def burned(typ,img,t,i,k):
    s=shot(typ.v,t);key=typ.state(t,s);assert key[:3]==('line',i,k),(t,key,i,k);typ.make(key)
    row=typ.rows[i];fg,sub,hot,_=typ.style(s.palette);hotc=RGB(hot);raster=np.asarray(typ.im.resize((W,H),Image.Resampling.LANCZOS));ns=0;checks=0;neutral=0;worst=0.
    for lane in ('j','r','c'):
        expected={k} if lane!='c' else set(row['map'][k]);tr=[v for v in typ.traces if v[0][0]==lane]
        assert {a[0][1] for a in tr if a[0][2]}==expected
        assert ''.join(a[1] for a in tr).strip()==''.join(row[lane]).strip(),(i,lane,'lost text')
        hits=defaultdict(list);offs=defaultdict(list);base=RGB(sub if lane=='r' else fg)
        for (_,idx,active),txt,boxes,color in tr:
            ce=RGB(color);new=[]
            for x0,y0,x1,y1 in boxes:
                assert 0<=x0<x1<=1920 and 0<=y0<y1<=1080,(i,k,lane,boxes)
                x0,y0,x1,y1=max(0,math.floor(x0*2/3)),max(0,math.floor(y0*2/3)),min(W,math.ceil(x1*2/3)),min(H,math.ceil(y1*2/3))
                a=raster[y0:y1,x0:x1];z=img[y0:y1,x0:x1];m=(a[:,:,3]>210)&(np.max(abs(a[:,:,:3].astype(float)-ce),axis=2)<16)
                if not m.any():m=(a[:,:,3]>136)&(np.max(abs(a[:,:,:3].astype(float)-ce),axis=2)<29)
                if m.any():new.append(z[m].astype(float))
            if new:(hits if active else offs)[idx].append(np.concatenate(new))
        for active,found in [(True,hits),(False,offs)]:
            if active:assert set(found)==expected,(i,k,lane,'glyph mask',set(found),expected)
            for idx,pixels in found.items():
                px=np.concatenate(pixels);correct=hotc if active else base;wrong=base if active else hotc
                good=np.linalg.norm(px-correct,axis=1);bad=np.linalg.norm(px-wrong,axis=1)
                fraction=float(np.mean(good+1.5<bad));best=float(np.percentile(good,22));worst=max(worst,best)
                # Chroma subsampling softens fine coloured stems. Require many correctly
                # classified pixels AND an independently near-exact interior ink sample.
                if fraction<.46 or best>85:raise AssertionError(('burned ink',round(t,4),lane,idx,active,round(fraction,3),round(best,2),np.median(px,axis=0).tolist(),correct.tolist()))
                if active:ns+=1
                else:neutral+=1
        checks+=1
    return checks,ns,neutral,worst

def audio(path,sec,dur=.95):
    b=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-ss',f'{sec:.6f}','-t',str(dur),'-ac','1','-ar','16000','-f','f32le','pipe:1']);return np.frombuffer(b,dtype='<f4').astype(float)
def corr(a,b):
    n=min(len(a),len(b));assert n>14000;a=a[:n]-np.mean(a[:n]);b=b[:n]-np.mean(b[:n]);return float(a@b/max(1.e-9,np.linalg.norm(a)*np.linalg.norm(b)))

def font_audit(typ):
    seen={}
    for lane,face in [('j',typ.j),('c',typ.c),('r',typ.rom)]:
        sets=defaultdict(set)
        for row in typ.rows:
            for text,k in typ.runs(''.join(row[lane]),face):sets[k].update(text)
        for f,chars in sets.items():
            cmap=TTFont(font_file(f)).getBestCmap();missing=sorted(c for c in chars if ord(c) not in cmap);assert not missing,(f,missing)
            seen[lane+':'+f]=len(chars)
    return seen

TIMES=[1.6,11.4,35.2,52.7,58.9,61.65,71.0,94.1,126.5,151.29,184.2,213.0]
def illustrated(v,wd):
    o=outputs(v);source=o['full'];theme=('#ede3ca','#2e2b2b','#923a31') if v==4 else ('#10282b','#efe7ce','#efa48e');bg,fg,accent=theme
    cover=decoded_at(source,11.4,1920);cover.save(wd/'封面.jpg',quality=96,subsampling=0)
    board=Image.new('RGB',(1584,1092),bg);d=ImageDraw.Draw(board);d.text((38,24),f'V{v}',font=font('pal',41),fill=accent);d.text((113,26),NAMES[v],font=font('SC'+str(v),42),fill=fg);d.text((1545,48),'MIJIKO NO KOI   /   SHOT INDEX',font=font('pal',21),fill=fg,anchor='rm')
    for j,t in enumerate(TIMES):
        x=36+(j%3)*508;y=95+(j//3)*246;im=decoded_at(source,t,640).resize((379,213),Image.Resampling.LANCZOS);# generous label beside each image, like a film contact print
        board.paste(im,(x,y));mins=int(t//60);secs=t%60;d.text((x+388,y+5),f'{j+1:02d}',font=font('pal',28),fill=accent);d.text((x+389,y+47),f'{mins:02d}:{secs:04.1f}',font=font('pal',19),fill=fg)
        d.line((x+391,y+80,x+456,y+80),fill=accent,width=1)
    board.save(wd/'分镜.jpg',quality=94,subsampling=0)
    sync=Image.new('RGB',(1400,726),bg);d=ImageDraw.Draw(sync);d.text((34,19),f'V{v}   /   '+ '01:05.15',font=font('pal',36),fill=fg)
    for n,t in enumerate([65.30,65.68,66.10]):
        raw=decoded_at(o['720'],t-SAMPLE[0],1280);y=80+211*n
        # Crop only the actual 720p text block, from the same region in each frame.
        crop=raw.crop((43,224,706,448));sync.paste(crop.resize((585,197),Image.Resampling.LANCZOS),(36,y));thumb=raw.resize((345,194),Image.Resampling.LANCZOS);sync.paste(thumb,(1016,y));d.text((654,y+56),['君の','名前も','知らない'][n],font=font('JP'+str(v),39),fill=fg);d.text((655,y+119),['你的','姓名也','可连　＋　不得而知'][n].replace('＋','+'),font=font('SC'+str(v),29),fill=accent)
    sync.save(wd/'三语同步校样.jpg',quality=96,subsampling=0)

def compare(replace=False):
    a,b=outputs(4),outputs(5);target=ROOT/'exports/V4-V5 同段对照.jpg';check_dest(target,replace)
    if not (a['720'].exists() and b['720'].exists()):return
    board=Image.new('RGB',(1512,1006),'#1c2425');d=ImageDraw.Draw(board)
    for col,(v,o) in enumerate(((4,a),(5,b))):
        x=24+col*744;d.text((x,18),f'V{v}  /  ',font=font('pal',33),fill='#eab089');d.text((x+115,18),NAMES[v],font=font('SC'+str(v),32),fill='#ece5d4')
        for j,t in enumerate((58.05,61.65,70.9)):
            im=decoded_at(o['720'],t-SAMPLE[0],1280).resize((537,302),Image.Resampling.LANCZOS);y=69+j*307;board.paste(im,(x,y));d.text((x+552,y+16),f'{int(t//60):02d}:{t%60:05.2f}',font=font('pal',23),fill='#eab089');d.line((x+555,y+61,x+687,y+61),fill='#87918c')
    with tempfile.TemporaryDirectory(prefix='compare-',dir=WORK) as q:
        tmp=Path(q)/'compare.jpg';board.save(tmp,quality=94,subsampling=0);publish(tmp,target,replace)

def verify(v,replace=False):
    o=outputs(v);check_dest(o['dir']/'核验.json',replace);WORK.mkdir(parents=True,exist_ok=True);typ=Type(v);marks=cues(typ);quiet=[round(t*FPS) for t in (22,91,140,225)]
    r={'edition':v,'film':inspect_video(o['full'],14640),'teaser':inspect_video(o['teaser'],1680),'720p':inspect_video(o['720'],1680,1280,720),'cameraShots':len(TABLE4 if v==4 else TABLE5),'fontCoverage':font_audit(typ),'cues':62,'groups':167,'masterBurnedLaneChecks':0,'masterActiveSpans':0,'masterNeutralSpans':0,'quietChecks':0,'previewBurnedLaneChecks':0,'audioCorrelation':{},'timing':'Japanese kana CTC + local recording + semantic Chinese spans; not official word times','720pFontPx':{'Chinese':(36 if v==4 else 37)*2/3,'romanization':(31 if v==4 else 32)*2/3}}
    for n,img in selected(o['full'],list(marks)+quiet):
        if n in quiet:
            key=typ.state(n/FPS,shot(v,n/FPS));assert key[0]!='line';r['quietChecks']+=1;continue
        h,sp,bg,err=burned(typ,img,n/FPS,*marks[n]);r['masterBurnedLaneChecks']+=h;r['masterActiveSpans']+=sp;r['masterNeutralSpans']+=bg
    assert r['masterBurnedLaneChecks']==501
    shift=round(SAMPLE[0]*FPS);pm={n-shift:x for n,x in marks.items() if shift<=n<round(SAMPLE[1]*FPS)}
    for n,img in selected(o['720'],pm):
        z,_,_,_=burned(typ,img,(n+shift)/FPS,*pm[n]);r['previewBurnedLaneChecks']+=z
    tests=[('full',0.35),('full',65.0),('full',148.5),('full',225.0),('teaser',.2),('teaser',9.2),('720',18.6)]
    for kind,t in tests:
        cc=corr(audio(AUDIO,t+(SAMPLE[0] if kind!='full' else 0)),audio(o[kind],t));assert cc>.965,(kind,t,cc);r['audioCorrelation'][kind+'@'+str(t)]=round(cc,5)
    original=typ.rows[next(i for i,l in enumerate(typ.rows) if l['start']==65.15)];assert original['map']==[[1],[2],[0,3]];r['splitCue01m05s']={'onsets':original['on'],'mappedCN':[[original['c'][a] for a in ids] for ids in original['map']]}
    tmpdiff=[]
    for t in (58.75,65.6,72.45):
        a=np.array(decoded_at(o['full'],t,640),dtype=float);b=np.array(decoded_at(o['teaser'],t-SAMPLE[0],640),dtype=float);tmpdiff.append(round(float(np.abs(a-b).mean()),3))
    assert max(tmpdiff)<4.,tmpdiff;r['previewVsMasterRGBMeanAbsDiff']=tmpdiff
    with tempfile.TemporaryDirectory(prefix=f'proof-{v}-',dir=WORK) as d:
        wd=Path(d);illustrated(v,wd);(wd/'核验.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8');
        for p in list(wd.iterdir()):publish(p,o['dir']/p.name,replace)
    print('V'+str(v),'passed:',r['masterBurnedLaneChecks'],'master lane checks;',r['previewBurnedLaneChecks'],'compressed preview lane checks; min audio corr',min(r['audioCorrelation'].values()),flush=True)
