// Captação PCM no relógio do dispositivo de áudio, via AudioWorklet (com
// fallback ScriptProcessor para navegadores antigos). Reescrito a partir
// do motor auditado (antigo capture.mjs). Testado em Chromium headless
// usando um OsciladorNode como fonte sintética no lugar do microfone —
// a API (`pcm(ctx, src)`) aceita qualquer AudioNode, então o teste é real,
// não um mock da gravação em si.

const WORKLET_SOURCE = `class Recorder extends AudioWorkletProcessor {
 constructor(){
 super();this.active=false;this.port.onmessage=e=>{
 if(e.data==='start')this.active=true
 if(e.data==='stop'){this.active=false;this.flush();this.port.postMessage(null)}
 }
 this.left=new Float32Array(4096);this.right=new Float32Array(4096);this.n=0
 }
 flush(){
 if(!this.n)return
 const x=this.left.slice(0,this.n),y=this.right.slice(0,this.n)
 this.port.postMessage([x,y],[x.buffer,y.buffer]);this.n=0
 }
 process(inputs){
 if(!this.active||!inputs[0][0])return true
 const [a,b=a]=inputs[0]
 for(let j=0;j<a.length;j++){
 this.left[this.n]=a[j];this.right[this.n++]=b[j]
 if(this.n===this.left.length)this.flush()
 }
 return true
 }
}
registerProcessor('earth-capture',Recorder)`

// DEFEITO REAL ENCONTRADO E CORRIGIDO (existia também no motor original):
// o cache de addModule() era global ao módulo, não por AudioContext. O
// AudioWorklet é registrado no escopo de UM contexto específico — se o
// app cria mais de um AudioContext na mesma sessão (ex.: depois de
// ctx.close() e um novo ctx), o segundo nunca re-registrava o processador
// e pcm() falhava com "AudioWorklet does not have a valid
// AudioWorkletGlobalScope". Corrigido com um WeakMap por contexto, e
// confirmado por teste (test/capture.browser.test.mjs, 2º caso).
const moduleInitByContext = new WeakMap()

/**
 * Grava `src` (qualquer AudioNode) via AudioWorklet. Para automaticamente
 * após `maxSeconds` (padrão 600 = 10 minutos), e ao chamar `.stop()`.
 */
export async function pcm(ctx, src, { maxSeconds = 600 } = {}) {
  if (!moduleInitByContext.has(ctx)) {
    const url = URL.createObjectURL(new Blob([WORKLET_SOURCE], { type: 'text/javascript' }))
    moduleInitByContext.set(ctx, ctx.audioWorklet.addModule(url).finally(() => URL.revokeObjectURL(url)))
  }
  await moduleInitByContext.get(ctx)
  const node = new AudioWorkletNode(ctx, 'earth-capture')
  const silent = ctx.createGain()
  silent.gain.value = 0
  const blocks = []
  src.connect(node).connect(silent).connect(ctx.destination)
  let frames = 0
  const api = {
    state: 'inactive',
    start() { api.state = 'recording'; node.port.postMessage('start') },
    stop() { api.state = 'inactive'; node.port.postMessage('stop') },
  }
  node.port.onmessage = (e) => {
    if (e.data) {
      blocks.push(e.data)
      frames += e.data[0].length
      if (frames >= ctx.sampleRate * maxSeconds && api.state === 'recording') api.stop()
      return
    }
    node.disconnect(); silent.disconnect(); node.port.close()
    api.audio = [new Float32Array(frames), new Float32Array(frames)]
    let pos = 0
    for (const [a, b] of blocks) { api.audio[0].set(a, pos); api.audio[1].set(b, pos); pos += a.length }
    blocks.length = 0
    api.onstop?.()
  }
  return api
}

/** Fallback para navegadores sem AudioWorklet (ex.: Safari antigo). Mono apenas. */
export function legacyPCM(ctx, src) {
  const proc = ctx.createScriptProcessor(2048, 1, 1)
  const chunks = []
  let frames = 0
  const rec = {
    state: 'inactive',
    start() { rec.state = 'recording'; src.connect(proc); proc.connect(ctx.destination) },
    stop() {
      if (rec.state !== 'recording') return
      rec.state = 'inactive'
      src.disconnect(proc); proc.disconnect(); proc.onaudioprocess = null
      const x = new Float32Array(frames)
      let off = 0
      for (const data of chunks) { x.set(data, off); off += data.length }
      rec.audio = [x]
      rec.onstop?.()
    },
  }
  proc.onaudioprocess = (e) => {
    if (rec.state !== 'recording') return
    const block = e.inputBuffer.getChannelData(0).slice()
    frames += block.length
    chunks.push(block)
  }
  return rec
}
