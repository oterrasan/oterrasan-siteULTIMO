"""Earth Studio local CPU singing engine. SoulX-Singer ONNX, score mode."""
from pathlib import Path
import time, json, gc, argparse
import numpy as np
import onnxruntime as rt
import soundfile as sf
from scipy.signal import resample_poly
from scipy.signal.windows import hann
import cmudict

ROOT=Path(__file__).resolve().parent
WIN=hann(1920,sym=False)
HOP=480
RATE=24000
PHONES=json.loads((ROOT/'ref/utils/phoneme/phone_set.json').read_text(encoding='utf8'))

def model(name):
    opt=rt.SessionOptions()
    opt.intra_op_num_threads=4
    opt.enable_cpu_mem_arena=False
    opt.add_session_config_entry('session.intra_op.allow_spinning','0')
    opt.add_session_config_entry('session.disable_prepacking','1')
    opt.graph_optimization_level=rt.GraphOptimizationLevel.ORT_ENABLE_BASIC
    return rt.InferenceSession(str(ROOT/'models'/(name+'.onnx')),opt,providers=['CPUExecutionProvider'])

def mel(wave):
    frames=np.lib.stride_tricks.sliding_window_view(np.pad(wave,720,mode='reflect'),1920)[::HOP]
    mag=np.sqrt(abs(np.fft.rfft(frames*WIN))**2+1e-9)
    m=np.linspace(0,15+27*np.log(12)/np.log(6.4),130)
    hz=np.where(m<15,m*1000/15,1000*np.exp((m-15)*np.log(6.4)/27))
    d=np.diff(hz)
    r=hz[:,None]-np.arange(961)*12.5
    bank=np.maximum(0,np.minimum(-r[:-2]/d[:-1,None],r[2:]/d[1:,None]))*2/(hz[2:]-hz[:-2])[:,None]
    return ((np.log(np.maximum(mag@bank.T,1e-5))+4.92)/np.sqrt(8.14)).astype('f')[None]

def encode(prompt,score,pronunciation=None):
    lex=cmudict.dict()
    pronunciation=pronunciation or {}
    pitch=[];kind=[];text=[];idx=[]
    for part,overrides in ((prompt,{}),(score,pronunciation)):
        base=len(text)
        text.append(0);pitch.append(0);kind.append(1)
        current=None
        syllable=0
        for word,note,length in part:
            w=word.lstrip('+').lower().replace('’',"'")
            continuation=word.startswith('+')
            if continuation and w!=current:
                raise ValueError('Continuação sem palavra inicial: '+word)
            syllable=syllable+1 if continuation else 0
            current=w
            custom=overrides.get(w)
            if custom:
                if syllable>=len(custom):
                    raise ValueError('Falta pronúncia para '+word)
                phonemes=custom[syllable].split()
                if not phonemes or any('en_'+ph not in PHONES for ph in phonemes):
                    raise ValueError('Som inválido em '+word)
            elif w:
                phonemes=lex[w][0]
            symbols=['en_'+p for p in phonemes]+['<SEP>'] if w else ['<SP>']
            count=len(symbols)
            if length<count+2 or not 0<=note<=127:
                raise ValueError((word,note,length))
            first=len(text)
            text.extend(PHONES.index(p) for p in ['<BOW>',*symbols,'<EOW>'])
            kind.extend([1 if not w else 3 if continuation and not custom else 2]*(count+2))
            pitch.extend([note]*(count+2))
            loops=(length-2)//count
            idx.extend([first]+list(range(first+1,first+count+1))*loops+[base]*((length-2)%count)+[first+count+1])
    return {k:np.array([v],dtype=np.int64) for k,v in dict(note_pitch=pitch,note_type=kind,note_text=text,mel2note=idx,f0_coarse=[0]*len(idx)).items()}

def prepare(cfg,ref):
    prompt=cfg['reference']
    n=sum(e[2] for e in prompt)
    with sf.SoundFile(ref) as audio:
        rate=audio.samplerate
        audio.seek(round(rate*cfg['start']))
        x=audio.read(round(n*rate/50),always_2d=True).mean(axis=1)
    if len(x)<round(n*rate/50) or abs(x).max()<.001:
        raise ValueError('Referência curta ou silenciosa')
    if cfg.get('recover_peaks'):
        from restore import reconstruct
        x=reconstruct(x)
        x*=min(1,.94/np.max(np.abs(x)))
    p=mel(resample_poly(x,RATE,rate)[:n*HOP])
    inputs=encode(prompt,cfg['score'],cfg.get('pronunciation'))
    if cfg.get('control')=='melody':
        from expression import apply_melody
        apply_melody(inputs,x,rate,n,cfg)
    cond=model('frontend').run(None,inputs)[0]
    return p,cond

def sample(net,p,c,steps,seed,guidance=3.0):
    if not 0 <= guidance <= 5: raise ValueError("Influência inválida")
    n=c.shape[1]-p.shape[1]
    x=np.random.default_rng(seed).standard_normal((1,n,128),dtype='f')
    null=np.zeros_like(c[:,:n])
    for i in range(steps):
        start=time.monotonic()
        t=np.array([(i+.5)/steps],dtype='f')
        pos=net.run(None,dict(x=np.concatenate([p,x],axis=1),t=t,cond=c))[0][:,-n:]
        neg=net.run(None,dict(x=x,t=t,cond=null))[0]
        guided=pos+guidance*(pos-neg)
        x+=guided*(.25+.75*pos.std()/max(guided.std(),1e-8))/steps
        if not np.isfinite(x).all(): raise ValueError('Instabilidade numérica')
        print(i+1,round(time.monotonic()-start,2),round(float(x.std()),3),flush=True)
    return x

def decode(net,x):
    re,im=net.run(None,{'mel':x.transpose(0,2,1).copy()})
    frames=np.fft.irfft((re+1j*im)[0].T)*WIN
    wave=np.zeros((len(frames)+3)*HOP)
    weights=np.zeros_like(wave)
    for i,frame in enumerate(frames):
        sl=slice(i*HOP,i*HOP+1920)
        wave[sl]+=frame
        weights[sl]+=WIN**2
    y=wave[720:-720]/weights[720:-720]
    peak=np.abs(y).max()
    if not np.isfinite(peak) or peak<.00001: raise ValueError('Saída inválida')
    return y*(.88/peak)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('config',type=Path)
    parser.add_argument('reference',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--steps',type=int,default=24,choices=range(4,65))
    args=parser.parse_args()
    cfg=json.loads(args.config.read_text(encoding='utf-8-sig'))
    p,c=prepare(cfg,args.reference)
    print('Preparado',p.shape,c.shape,flush=True)
    net=model('dit')
    print('Modelo carregado',flush=True)
    result=sample(net,p,c,args.steps,cfg.get('seed',83),cfg.get('guidance',3.0))
    del net
    gc.collect()
    np.save(args.output.with_suffix('.npy'),result)
    output=decode(model('vocos'),result)
    if cfg.get('quiet_rests'):
        from pauses import quiet_rests
        output=quiet_rests(output,cfg['score'])
    if cfg.get('echoes_from_take_06'):
        from comping import patch_echoes
        from desktop import DICTION
        donor,sr=sf.read(DICTION)
        output=patch_echoes(output,donor,sr)
    if cfg.get('velvet'):
        from velvet import studio, RATE as mix_rate
        sf.write(args.output,studio(output),mix_rate,subtype='PCM_24')
    else:
        sf.write(args.output,output,RATE,subtype='PCM_24')

