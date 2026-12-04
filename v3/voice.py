"""Temporary guide stem only. Model: UVR-MDX-NET-Voc_FT (official UVR parameters)."""
import numpy as np,openvino as ov,subprocess,pathlib,sys
w=pathlib.Path(sys.argv[1]);root=pathlib.Path(__file__).resolve().parents[1]
a=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(root/'music/3320782801.mp3'),'-ac','2','-ar','44100','-t','218','-f','f32le','pipe:1']),np.float32).reshape(-1,2).T
n=7680;hop=1024;F=3072;K=256;size=(K-1)*hop;pad=16384;stride=size-2*pad
opt=ov.Core();m=opt.read_model(str(w/'vocal.onnx'));m.reshape([1,4,F,K]);engine=opt.compile_model(m,'CPU',{'NUM_STREAMS':1,'INFERENCE_NUM_THREADS':5})
win=np.hanning(n+1)[:-1].astype('f');result=np.zeros(a.shape[1],np.float32)
for start in range(0,a.shape[1],stride):
    ix=np.arange(start-pad,start-pad+size);chunk=a[:,np.clip(ix,0,a.shape[1]-1)];chunk=np.pad(chunk,((0,0),(n//2,n//2)),mode='reflect')
    frames=np.lib.stride_tricks.sliding_window_view(chunk,n,axis=-1)[:,::hop]*win;spec=np.fft.rfft(frames,axis=-1).transpose(0,2,1)
    inpt=np.stack([spec[0].real,spec[0].imag,spec[1].real,spec[1].imag])[:,:F,:].astype('f');inpt[:,:3,:]=0
    pred=engine([inpt[None]])[engine.output(0)][0]
    vs=np.zeros((n//2+1,K),np.complex64);vs[:F]=(pred[0]+pred[2])*.5+1j*(pred[1]+pred[3])*.5
    sig=np.fft.irfft(vs.T,n=n);y=np.zeros(size+n);den=np.zeros_like(y)
    for b in range(K):
        pos=b*hop;y[pos:pos+n]+=sig[b]*win;den[pos:pos+n]+=win**2
    take=min(stride,len(result)-start);s=n//2+pad;result[start:start+take]=y[s:s+take]/np.maximum(den[s:s+take],1e-4)
    if (start//stride)%10==0:print('Guide stem:',round(start/44100),'s',flush=True)
p=subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','44100','-ac','1','-i','pipe:0','-ar','16000','-f','f32le',str(w/'voice16.f32')],input=result.tobytes());p.check_returncode()
