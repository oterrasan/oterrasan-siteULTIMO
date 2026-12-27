"""Inferência local de voz cantada. Recebe um pedido pelo stdin e entrega WAV pelo stdout."""
import io,sys,json,hashlib,re,contextlib,gc
from pathlib import Path
import numpy as np
from sing import encode,model,mel,decode,sample,cmudict,sf,resample_poly

import parselmouth as pm

def require(test,message):
    if not test: raise ValueError(message)

def reference():
    path=Path(__file__).resolve().parent/'profile-excluded.npz'
    with np.load(path,allow_pickle=False) as data:
        return data['voice'],json.loads(str(data['tokens']))

def enroll():
    origin=Path('EXCLUDED.aifc')
    raise ValueError('Private enrollment disabled in review copy')
    ref=[]
    n=sum(a[2] for a in ref)
    with sf.SoundFile(origin) as stream:
        r=stream.samplerate
        stream.seek(round(91.78*r))
        x=stream.read(round(n*r/50),always_2d=True).mean(1)
    from restore import reconstruct
    x=reconstruct(x)
    x=resample_poly(x,24000,r)[:n*480]
    require(len(x)==n*480 and np.isfinite(x).all() and abs(x).max()>.01,'Referência sem voz.')
    profile=Path(__file__).with_name('profile-excluded.npz')
    with profile.open('xb') as f: np.savez(f,voice=x*.88/abs(x).max(),tokens=json.dumps(ref))

def lyrics(text):
    require(isinstance(text,str) and 0<len(text.strip())<=250,'Escreva até 250 caracteres.')
    text=text.lower().replace('’',"'")
    require(not re.search(r"[^a-z' ,.!?\n\-]",text),'Use palavras em inglês, sem números ou marcações.')
    lex=cmudict.dict()
    parts=[]
    for group in re.split(r'[,!?.\n]+',text):
        line=[]
        for word in re.findall("[a-z]+(?:'[a-z]+)?",group):
            require(word in lex,'Pronúncia ausente para “'+word+'”. Experimente uma grafia fonética.')
            phon=lex[word][0]
            vowels=[i for i,p in enumerate(phon) if p[-1].isdigit()]
            require(vowels,'Sem vogais para '+word)
            cuts=[0]+[max(a+1,b-1) for a,b in zip(vowels,vowels[1:])]+[len(phon)]
            line.extend([(word if j==0 else '+'+word,phon[a:b]) for j,(a,b) in enumerate(zip(cuts,cuts[1:]))])
        if line:parts.append(line)
    require(0<sum(map(len,parts))<=32,'Use de 1 a 32 sílabas por tomada.')
    return parts

def plan(lines,bpm,shift,guide):
    seq=[x for line in lines for x in line]
    pron={}
    for w,ph in seq:
        k=w.lstrip('+')
        if not w.startswith('+'):pron[k]=[]
        pron[k].append(' '.join(ph))
    if guide:
        import base64
        raw=np.frombuffer(base64.b64decode(guide,validate=True),dtype='<f4')
        require(12000<=len(raw)<=24000*20 and np.isfinite(raw).all(),'A guia deve ter de 0,5 a 20 segundos.')
        pitch=pm.Sound(raw,24000).to_pitch(.01,65,600)
        ticks=np.arange(round(len(raw)/480))*.02+.01
        hz=np.interp(ticks,pitch.xs(),pitch.selected_array['frequency'])
        voiced=np.flatnonzero(hz>60)
        require(len(voiced)>=max(12,5*len(seq)),'Não encontrei canto suficiente na guia.')
        left=max(0,voiced[0]-3); right=min(len(hz),voiced[-1]+4)
        edges=[left]
        power=np.array([np.mean(s*s) for s in np.array_split(raw,len(hz))])
        for i in range(1,len(seq)):
            mid=voiced[int(i*len(voiced)/len(seq))]
            span=max(1,int(.32*len(voiced)/len(seq)))
            lo=max(edges[-1]+10,mid-span);hi=min(right-10*(len(seq)-i),mid+span)
            require(hi>=lo,'A guia é curta para essa letra.')
            edges.append(lo+int(np.argmin(power[lo:hi+1])))
        edges.append(right)
        score=[]
        if left>=3:score.append(['',0,int(left)])
        else:edges[0]=0
        if len(hz)-right<3:edges[-1]=len(hz)
        for (w,ph),a,b in zip(seq,edges,edges[1:]):
            h=hz[a:b];good=np.flatnonzero(h>60)
            require(len(good)>0,'Há uma pausa longa. Divida a guia em frases.')
            note=round(69+12*np.log2(np.median(h[good])/440))+shift
            require(30<=note<=88 and b-a>=len(ph)+3,'Revise a duração ou a altura da guia.')
            dur=int(b-a);rest=int(b-a-good[-1]-1)
            if rest>=9 and dur-rest>=len(ph)+4:
                score.extend([[w,note,dur-rest],['',0,rest]])
            else:score.append([w,note,dur])
        if len(hz)-right>=3:score.append(['',0,int(len(hz)-right)])
    else:
        beat=3000/bpm
        score=[['',0,9]]
        for j,line in enumerate(lines):
            for i,(w,ph) in enumerate(line):
                strong=any(p.endswith('1') for p in ph)
                last=i==len(line)-1
                steps=[0,3,5,7,5,3,2,0] if j%2==0 else [5,3,2,0,3,2,0,-2]
                note=52+shift+(0 if last else steps[i%8])
                dur=max(len(ph)+5,round(beat*(1.32 if last else .88 if strong else .55)))
                score.append([w,note,dur])
            score.append(['',0,round(.52*beat)])
    require(sum(e[2] for e in score)<=1000,'Passe uma frase menor ou aumente o andamento. Limite de 20 segundos.')
    return score,pron

def main(req):
    voice,ref=reference()
    bpm=int(req['bpm']);shift=int(req['shift'])
    require(60<=bpm<=160 and -7<=shift<=7,'Parâmetros inválidos.')
    score,pron=plan(lyrics(req['text']),bpm,shift,req.get('guide'))

    inputs=encode(ref,score,pron)
    p=mel(voice)
    cond=model('frontend').run(None,inputs)[0]
    steps=18 if req.get('quality') else 10
    z=sample(model('dit'),p,cond,steps,int(req['seed']),2.5)
    gc.collect()
    y=decode(model('vocos'),z)
    require(np.isfinite(y).all() and np.mean(y*y)>1e-6,'Renderização sem áudio útil.')
    out=io.BytesIO()
    sf.write(out,y,24000,subtype='PCM_16',format='WAV')
    return out.getvalue()
if __name__=='__main__':
    if '--enroll' in sys.argv:enroll()
    else:
        try:
            with contextlib.redirect_stdout(sys.stderr): blob=main(json.load(sys.stdin))
            sys.stdout.buffer.write(blob)
        except ValueError as err:
            print('AVISO '+str(err),file=sys.stderr);sys.exit(2)

