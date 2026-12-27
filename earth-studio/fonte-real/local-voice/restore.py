"""Local peak reconstruction for a clipped mono reference. Does not touch source."""
import numpy as np
from scipy.fft import rfft,irfft

def reconstruct(x,ceiling=.999,iterations=32):
    # Project a sparse spectral estimate onto known samples and clipping bounds.
    if not 0<ceiling<=1 or iterations<1: raise ValueError('Parâmetros inválidos')
    x=np.asarray(x,dtype=np.float64)
    if x.ndim!=1 or not np.isfinite(x).all(): raise ValueError('Áudio mono inválido')
    hit=abs(x)>=ceiling
    if not hit.any(): return x.copy()
    size=2048
    hop=size//4
    clipped=np.pad(hit,(size,size+(-len(x))%hop))
    base=np.pad(x,(size,size+(-len(x))%hop))
    out=base.copy()
    window=np.sqrt(np.hanning(size+1)[:-1])
    offsets=np.arange(0,len(base)-size+1,hop)
    offsets=offsets[np.lib.stride_tricks.sliding_window_view(clipped,size)[::hop].any(axis=1)]
    bins=offsets[:,None]+np.arange(size)
    for fraction in np.geomspace(.025,.00003,iterations):
        spec=rfft(out[bins]*window)
        mag=abs(spec)
        spec*=np.maximum(0,1-fraction*mag.max(axis=1,keepdims=True)/np.maximum(mag,1e-12))
        frames=irfft(spec)*window*.5
        projected=np.bincount(bins.ravel(),frames.ravel(),minlength=len(base))
        sign=np.sign(base[clipped])
        out[clipped]=sign*np.clip(projected[clipped]*sign,abs(base[clipped]),ceiling*2.5)
    return out[size:size+len(x)]

if __name__=='__main__':
    from pathlib import Path
    import soundfile as sf
    root=Path(__file__).resolve().parent
    with sf.SoundFile(root/'../../plate/take.aifc') as f:
        f.seek(round(16.5*f.samplerate))
        clean=f.read(round(3.26*f.samplerate))[:,0]
        limit=np.quantile(abs(clean),.96)
        original=clean/limit
        clipped=original.clip(-1,1)
        restored=reconstruct(clipped,.999999)
        err=lambda a: np.sqrt(np.mean((a-original)**2))
        print('RMS before/after',err(clipped),err(restored))
        assert err(restored)<err(clipped)
        assert np.array_equal(restored[abs(clipped)<.999999],original[abs(clipped)<.999999])
        f.seek(round(76.36*f.samplerate))
        z=f.read(round(3.36*f.samplerate))[:,0]
        y=reconstruct(z)
        print('Samples affected',np.sum(z!=y),'max',abs(y).max())
        sf.write(root/'recovered.wav',.88*y/abs(y).max(),f.samplerate,subtype='PCM_24')
