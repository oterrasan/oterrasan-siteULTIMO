"""Demucs local. Entrada estéreo float32 intercalada a 44100 Hz. Saída por fonte e canal."""
import sys, time
import numpy as np
import onnxruntime as ort
from numpy.lib.stride_tricks import sliding_window_view
start=time.monotonic()
length, hop, stride=343980,1024,257985
audio=np.frombuffer(sys.stdin.buffer.read(),'<f4').reshape(-1,2).T
n=audio.shape[1]
assert 0<n<=44100*600
opts=ort.SessionOptions()
opts.enable_cpu_mem_arena=False
opts.enable_mem_pattern=False
opts.intra_op_num_threads=4
opts.inter_op_num_threads=1
opts.add_session_config_entry("session.intra_op.allow_spinning","0")
model=ort.InferenceSession("modelos/demucs.onnx",opts,providers=["CPUExecutionProvider"])
win=np.hanning(4097)[:-1].astype('f')
weights=np.zeros(n,'f')
out=np.zeros((4,2,n),'f')
def frames(x):
    return sliding_window_view(x,4096,axis=-1)[...,::hop,:]
def separate(x):
    z=np.pad(x,((0,0),(1536,1536+336*hop-length)),mode="reflect")
    spec=np.fft.rfft(frames(z)*win,norm='ortho')[:,:,:2048].transpose(0,2,1)
    features=np.stack([spec.real,spec.imag],axis=1).reshape(1,4,2048,336)
    freq,base=model.run(None,{'input':x[None],'x':np.ascontiguousarray(features,dtype='f')})
    freq=freq.reshape(4,2,2,2048,336)
    spec=(freq[:,:,0]+1j*freq[:,:,1]).transpose(0,1,3,2)
    vals=np.fft.irfft(spec,n=4096,norm='ortho')*win
    total=np.zeros((4,2,339*hop),'f')
    norm=np.zeros(total.shape[-1],'f')
    for j in range(336):
        a=j*hop
        total[:,:,a:a+4096]+=vals[:,:,j]
        norm[a:a+4096]+=win**2
    region=slice(1536,1536+length)
    return base[0]+total[:,:,region]/norm[region]
for i in range(0,n,stride):
    stop=min(n,i+length)
    m=stop-i
    x=np.zeros((2,length),'f')
    x[:,:m]=audio[:,i:stop]
    result=separate(x)
    ramp=np.minimum(np.arange(1,m+1),np.arange(m,0,-1)).clip(max=length-stride).astype('f')
    out[:,:,i:stop]+=result[:,:,:m]*ramp
    del result
    weights[i:stop]+=ramp
    print(f"{stop}/{n} {time.monotonic()-start:.1f}s",file=sys.stderr,flush=True)
    if stop==n: break
for k in [3,0,1,2]:
    out[k]/=weights
    if not np.isfinite(out[k]).all(): raise ValueError("Sinal inválido")
    sys.stdout.buffer.write(memoryview(out[k]).cast('B'))
