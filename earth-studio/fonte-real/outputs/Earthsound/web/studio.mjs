export const local=location.protocol==='file:'?{}:await fetch('/local').then(r=>r.json()).catch(()=>({}))
export function stereo(left,right=left){
 const x=new Float32Array(2*left.length)
 for(let i=0;i<left.length;i++){x[i*2]=left[i];x[i*2+1]=right[i]}
 return x
}
export function channels(x){
 const l=new Float32Array(x.length/2),r=new Float32Array(l.length)
 for(let i=0;i<l.length;i++){l[i]=x[2*i];r[i]=x[2*i+1]}
 return [l,r]
}
export async function processLocal(op,body,params,signal,report){
 const timer=setInterval(async()=>{try{const {progress}=await (await fetch('/local',{signal})).json();if(progress)report(progress)}catch{}},1000)
 try{
 const r=await fetch('/process?'+new URLSearchParams({op,...params}),{method:'POST',headers:{'Content-Type':'application/octet-stream'},body,signal})
 if(!r.ok)throw Error(await r.text())
 if(op==='meter')return r.json()
 if(params.format)return r.blob()
 return new Float32Array(await r.arrayBuffer())
 }finally{clearInterval(timer)}
}
export function formatMeter(m){return m.input_i+' LUFS integrados · '+m.input_tp+' dBTP · faixa dinâmica '+m.input_lra+' LU'}
export function form(){
 return '<div class="row"><label>Andamento × <input id="tempoRatio" type="number" min="0.5" max="2" step="0.01" value="1"></label><label>Semitons <input id="pitchShift" type="number" min="-12" max="12" step="0.01" value="0"></label><label><input type="checkbox" id="preserve" checked> Preservar formantes</label></div><div class="row"><label>Redução de ruído (dB) <input id="noise" min="0" max="36" type="number" value="0"></label><label>Sibilância % <input id="deess" min="0" max="100" type="number" value="0"></label><label><input type="checkbox" id="clicks"> Remover estalos</label></div><div class="row"><button class="hot" id="applyStudio">Processar em nova pista</button><button id="fitAB">Ajustar duração para A–B</button></div><p>O resultado começa na posição do clipe. A pista de origem fica silenciada. Para preservar o tom, mantenha Semitons em 0. Use uma cópia com velocidade 1.</p>'
}
export function delivery(){
 return '<hr><h3>Finalização · EBU R128</h3><div class="row"><label>Alvo LUFS <input id="lufs" type="number" min="-30" max="-7" value="-14"></label><label>Teto dBTP <input type="number" id="ceiling" min="-6" max="-0.3" step=".1" value="-1.5"></label><button id="analyze">Medir LUFS</button><button class="hot" id="finalize">Criar master em nova pista</button></div><p id="ebureport">Mede a mixagem inteira. O alvo é ajustável. O limitador pode reduzir o nível final para controlar os picos.</p>'
}
