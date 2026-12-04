"""Bake measured acoustic evidence, without uploading the recording. See README."""
import sys,pathlib,json,subprocess,numpy as np,openvino as ov
W=pathlib.Path(sys.argv[1]); ROOT=pathlib.Path(__file__).resolve().parents[1]
L=json.loads((ROOT/'data/film.json').read_text(encoding='utf-8'))['lines']
def audio():
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(ROOT/'music/3320782801.mp3'),'-ar','16000','-ac','2','-f','f32le','pipe:1'])
    a=np.frombuffer(raw,np.float32).reshape(-1,2); m=a.mean(axis=1); side=(a[:,0]-a[:,1])*.5
    win=np.hanning(1024); hop=256; out=np.zeros(len(m)); weight=np.zeros(len(m))
    for i in range(0,len(m)-1024,hop):
        M=np.fft.rfft(m[i:i+1024]*win);S=np.fft.rfft(side[i:i+1024]*win)
        mask=np.clip(1-1.4*np.abs(S)/(np.abs(M)+1e-7),.10,1)
        out[i:i+1024]+=np.fft.irfft(M*mask)*win;weight[i:i+1024]+=win**2
    return m,(out/np.maximum(weight,.01)).astype('f')
core=ov.Core();model=core.read_model(str(W/'align.onnx'));model.reshape([1,112000]);eng=core.compile_model(model,'CPU',{'INFERENCE_NUM_THREADS':4,'NUM_STREAMS':1});print('Compiled kana model.',flush=True)
mid,center=audio();v=json.loads((W/'vocab.json').read_text());inv={i:k for k,i in v.items()};data={}
for i,li in enumerate(L):
    a=max(0,li['t']-.27); b=min(L[i+1]['t']+.12 if i+1<len(L) else 217.9, {1:7.90,22:84.0,31:134.0,59:204.16,60:209.8,61:216.9}.get(i,999))
    signals=[]
    for stream in ((mid,center,np.fromfile(W/'voice16.f32',dtype='f')) if (W/'voice16.f32').is_file() else (mid,center)):
        s=stream[round(a*16000):round(b*16000)];s=((s-s.mean())/(s.std()+1e-6)).astype('f')
        n=len(s); padded=np.pad(s,(0,112000-n)); logits=eng([padded[None,:]])[eng.output(0)][0][:max(1,(n-400)//320+1)].astype(np.float32)
        logits-=logits.max(axis=1,keepdims=True);signals.append(logits-np.log(np.exp(logits).sum(axis=1,keepdims=True)))
    data['p%d'%i]=((.12*signals[0]+.18*signals[1]+.70*signals[2]) if len(signals)==3 else (.35*signals[0]+.65*signals[1])).astype('f');data['t%d'%i]=a+.0125+.02*np.arange(len(logits))
    if i%10==0: print('Acoustic cue',i,flush=True)
np.savez_compressed(W/'emissions.npz',**data);print('Audio inference finished.',flush=True)
