// Detector de afinação EM TEMPO REAL (o mostrador que acompanha a voz
// enquanto você canta — diferente do afinador de gravação em pitch.mjs,
// que corrige o áudio depois de gravado).
//
// Separado deliberadamente em duas partes:
//  - detectPitchFrame(): matemática pura, testável em Node sem navegador.
//  - attachLiveTuner(): a parte que só existe em navegador (AnalyserNode,
//    setInterval). Fininha de propósito, para sobrar pouco código não
//    testável automaticamente.
//
// HONESTIDADE SOBRE COBERTURA DE TESTE: attachLiveTuner() não tem teste
// automatizado nesta sessão porque depende de AudioContext/AnalyserNode,
// que não existem fora do navegador. Isto não foi testado em navegador
// real nesta sessão — precisa de verificação manual (ver pendências).

/**
 * Detecta a frequência fundamental de um quadro de áudio por autocorrelação
 * de diferença normalizada (mesmo método de capture.mjs original), com
 * suavização por mediana de 3 quadros e corte por energia mínima.
 *
 * @param {Float32Array} wave bloco de amostras no domínio do tempo (ex.: de getFloatTimeDomainData)
 * @param {number} rate taxa de amostragem original
 * @param {{recent: number[]}} state estado mutável entre chamadas (histórico p/ suavização); crie com {recent: []}
 * @param {{minHz?: number, maxHz?: number, silenceThreshold?: number}} [opts]
 * @returns {{hz: number, midi: number, cents: number, peak: number}} hz=0 quando não há nota estável
 */
export function detectPitchFrame(wave, rate, state, opts = {}) {
  const minHz = opts.minHz ?? 52, maxHz = opts.maxHz ?? 1050, silenceThreshold = opts.silenceThreshold ?? 0.0025
  const stride = Math.max(1, Math.round(rate / 12000))
  const effectiveRate = rate / stride
  const hiLag = Math.ceil(effectiveRate / minHz), loLag = Math.floor(effectiveRate / maxHz)
  const win = Math.ceil(effectiveRate * 0.042)
  const x = new Float32Array(win + hiLag + 2)
  const diff = new Float64Array(hiLag + 2)

  let peak = 0, dc = 0
  for (let i = 0; i < x.length; i++) {
    let sum = 0
    for (let j = 0; j < stride; j++) sum += wave[wave.length - (x.length - i) * stride + j] || 0
    x[i] = sum / stride
    dc += x[i]
  }
  dc /= x.length
  for (let i = 0; i < x.length; i++) { x[i] -= dc; peak = Math.max(peak, Math.abs(x[i])) }

  let hz = 0, sum = 0, best = 0
  if (peak > silenceThreshold) {
    for (let lag = 1; lag <= hiLag + 1; lag++) {
      let d = 0
      for (let j = 0; j < win; j++) d += (x[j] - x[j + lag]) ** 2
      sum += d
      diff[lag] = sum ? (lag * d) / sum : 1
      const k = lag - 1
      if (k < loLag || diff[k] > 0.24 || diff[k] > diff[k + 1] || diff[k] >= diff[k - 1]) continue
      if (!best || diff[k] < diff[best] * 0.38) best = k
      if (diff[best] < 0.055) break
    }
  }
  if (best) {
    const k = best, a = diff[k - 1] / (k - 1), b = diff[k] / k, c = diff[k + 1] / (k + 1)
    hz = effectiveRate / (k + (0.5 * (a - c)) / (a + c - 2 * b || 1))
    if (state.recent.length && Math.abs(Math.log2(hz / state.recent[state.recent.length - 1])) > 0.07) state.recent.length = 0
    state.recent.push(hz)
    if (state.recent.length > 3) state.recent.shift()
    if (state.recent.length === 3) hz = state.recent.slice().sort((a, b) => a - b)[1]
  } else state.recent.length = 0

  const midi = hz ? 69 + 12 * Math.log2(hz / 440) : 0
  const nearest = Math.round(midi)
  const cents = hz ? Math.round(100 * (midi - nearest)) : 0
  return { hz, midi: nearest, cents, peak }
}

export const NOTE_NAMES_PT = ['Dó', 'Dó♯', 'Ré', 'Ré♯', 'Mi', 'Fá', 'Fá♯', 'Sol', 'Sol♯', 'Lá', 'Lá♯', 'Si']

export function describeNote({ hz, midi, cents }) {
  if (!hz) return 'Aguardando nota estável'
  const name = NOTE_NAMES_PT[((midi % 12) + 12) % 12] + (Math.floor(midi / 12) - 1)
  return `${name} · ${hz.toFixed(1)} Hz · ${cents > 0 ? '+' : ''}${cents} cents`
}

/**
 * Liga o afinador ao vivo a uma fonte de áudio do navegador. Só roda em
 * navegador (AnalyserNode). Não testado automaticamente nesta sessão.
 * @param {AudioContext} ctx
 * @param {AudioNode} src
 * @param {(seconds:number, label:string, peak:number, hz:number, cents:number, midi:number)=>void} display
 */
export function attachLiveTuner(ctx, src, display) {
  const tap = ctx.createAnalyser()
  tap.fftSize = ctx.sampleRate > 58000 ? 8192 : 4096
  src.connect(tap)
  const wave = new Float32Array(tap.fftSize)
  const state = { recent: [] }
  const begin = ctx.currentTime
  const timer = setInterval(() => {
    tap.getFloatTimeDomainData(wave)
    const r = detectPitchFrame(wave, ctx.sampleRate, state)
    display(ctx.currentTime - begin, describeNote(r), r.peak, r.hz, r.cents, r.midi)
  }, 60)
  return () => { clearInterval(timer); src.disconnect(tap) }
}
