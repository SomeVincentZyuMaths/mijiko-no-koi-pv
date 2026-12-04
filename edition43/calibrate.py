"""Optional offline authoring for the reprise only. Needs the old OpenVINO kana model.
The release renderer only reads the saved decision, never a model or a lyrics service.
"""
from pathlib import Path
import argparse, hashlib, json, subprocess
import numpy as np

HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
def fit(c,lo,prior,letters):
    # Standard left-to-right CTC with local, soft mora priors. Final blank AFTER the last token.
    f=len(c);t=lo+.0125+.02*np.arange(f);s=2*len(letters)+1
    e=np.repeat((c[:,0]*.5)[:,None],s,axis=1);skip=np.zeros(s,dtype=bool)
    for j,(idx,centre) in enumerate(zip(letters,prior)):
        p=c[:,idx];e[:,2*j+1]=np.maximum(-10,p)-.53*np.minimum(36,((t-centre)/.145)**2)
        if j and idx!=letters[j-1]:skip[2*j+1]=True
    dp=np.full(s,-1e9);dp[0]=0.;back=np.zeros((f,s),dtype='i1')
    for i in range(f):
        v2=np.r_[-1e9,-1e9,dp[:-2]];v2[~skip]=-1e9;scores=np.stack([dp,np.r_[-1e9,dp[:-1]],v2]);back[i]=np.argmax(scores,axis=0);dp=scores.max(axis=0)+e[i]
    state=s-1;path=np.zeros(f,'i2')
    for i in range(f-1,-1,-1):path[i]=state;state-=int(back[i,state])
    return [(float(t[path==2*j+1][0]),float(t[path==2*j+1][-1])+.02) for j in range(len(letters))]
def main():
    import openvino as ov
    ap=argparse.ArgumentParser();ap.add_argument('model_dir',type=Path);ap.add_argument('--out',type=Path);args=ap.parse_args();w=args.model_dir
    song=ROOT/'music/3320782801.mp3';mixed=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(song),'-ar','16000','-ac','1','-f','f32le','pipe:1']),dtype='<f4');guide=np.memmap(w/'voice16.f32',dtype='<f4',mode='r');vocab=json.loads((w/'vocab.json').read_text('utf8'));shelf=json.loads((HERE/'source-audit.json').read_text('utf8'))['sources']['kugou'];grid=next(q for q in shelf['word_grid'] if 85<q['t']<87)
    beg=grid['t'];lo=beg-.36;n=round((grid['end']+.48-lo)*16000);groups=['かんそく','ぞっこう','あきらめちゃめ'];bounds=[beg+grid['offset_ms'][i]/1000 for i in (0,2,5)]+[grid['end']];prior=np.concatenate([np.linspace(a,b,len(g),endpoint=False)+(b-a)/len(g)*.36 for g,a,b in zip(groups,bounds,bounds[1:])]);ids=[vocab[x] for x in ''.join(groups)]
    core=ov.Core();model=core.read_model(w/'align.onnx');model.reshape([1,112000]);eng=core.compile_model(model,'CPU',{'NUM_STREAMS':1,'INFERENCE_NUM_THREADS':4});log=[]
    for audio in [mixed,guide]:
        z=audio[round(lo*16000):round(lo*16000)+n];z=np.pad((z-z.mean())/(z.std()+1e-6),(0,112000-n)).astype('f4');p=eng([z[None,:]])[eng.output(0)][0][:(n-400)//320+1].copy();p-=p.max(axis=1,keepdims=True);log.append(p-np.log(np.exp(p).sum(axis=1,keepdims=True)))
    spans=fit(.32*log[0]+.68*log[1],lo,prior,ids);on=[round(float(np.clip(spans[i][0]-.02,bounds[j]-.12,bounds[j]+.12)),3) for j,i in enumerate([0,len(groups[0]),len(groups[0])+len(groups[1])])];release=round(float(np.clip(spans[-1][1]+.10,bounds[-1]-.14,bounds[-1]+.16)),3)
    result={'basis':'KuGou KRC word priors + constrained kana CTC on local master and separate guide stem; editorial timing, not official','source_row_start':79.79,'baseline_sha256':hashlib.sha256((ROOT/'data/v3-timing.json').read_bytes()).hexdigest(),'audio_sha256':hashlib.sha256(song.read_bytes()).hexdigest(),'start':on[0],'on':on,'release':release,'off':round(release+.32,3),'krc_bounds':[round(x,3) for x in bounds],'measured_kana_spans':[[round(a,3),round(b,3)] for a,b in spans]};print(json.dumps(result,ensure_ascii=False));
    if args.out:args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
if __name__=='__main__':main()
