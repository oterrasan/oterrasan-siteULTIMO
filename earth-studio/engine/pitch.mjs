// Afinador de voz (correção de altura por PSOLA) e detector de pitch por
// autocorrelação. Reescrito a partir do motor auditado em 2026-12 (antigo
// vocalEngine.js), mesma matemática revisada, nomes e etapas claras.
//
// LIMITAÇÃO CONHECIDA (confirmada por teste em 2026-12, não é suposição):
// o PSOLA aqui realoca os ciclos de altura (pitch marks) sem separar
// envoltória formante da fonte glotal. Em testes com voz sintética
// harmônica (vibrato + 5 harmônicos), a correção de altura alterou a
// proporção dos harmônicos (timbre) de forma perceptível quando o desvio
// de afinação é grande (ex.: ~90 cents). Para desvios pequenos (vibrato
// natural, <40 cents) o efeito é bem menor. Antes de usar isto como
// "afinador final" em masters, validar com escuta em A/B real, não só
// com os testes automatizados.

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v))
const toMidi = (f) => 69 + 12 * Math.log2(f / 440)

/**
 * Detecta o período fundamental quadro a quadro por autocorrelação normalizada
 * (método "AMDF/YIN simplificado"), com downsample prévio para acelerar.
 * @returns {Float32Array} período em amostras originais por quadro (0 = não vozeado)
 */
export function detectPeriods(x, rate, { hopSeconds = 0.01, minHz = 55, maxHz = 650 } = {}) {
  const n = x.length
  const hop = Math.round(rate * hopSeconds)
  const frames = Math.ceil(n / hop)
  const step = Math.max(1, Math.floor(rate / 9000))
  const fs = rate / step
  const minLag = Math.floor(fs / maxHz)
  const maxLag = Math.ceil(fs / minHz)

  const reduced = new Float32Array(Math.ceil(n / step) + maxLag * 2 + 4)
  for (let i = 0; i < n; i++) reduced[Math.floor(i / step)] += x[i] / step

  const periods = new Float32Array(frames)
  const diff = new Float64Array(maxLag + 2)
  const win = Math.ceil(fs * 0.042)

  for (let f = 0; f < frames; f++) {
    const start = Math.max(0, Math.floor((f * hop) / step) - maxLag)
    let total = 0
    for (let lag = 1; lag <= maxLag + 1; lag++) {
      let sum = 0
      for (let j = start; j < start + win; j++) {
        const d = reduced[j] - reduced[j + lag]
        sum += d * d
      }
      total += sum
      diff[lag] = total > 1e-6 ? (sum * lag) / total : 1
      const t = lag - 1
      if (t >= minLag && diff[t] < 0.16 && diff[t] <= diff[t + 1] && diff[t] < diff[t - 1]) {
        const a = diff[t - 1] / (t - 1), b = diff[t] / t, c = diff[t + 1] / (t + 1)
        const offset = (0.5 * (a - c)) / (a + c - 2 * b || 1)
        periods[f] = (t + offset) * step
        break
      }
    }
  }

  // Preenche falhas curtas e isoladas de rastreamento (até 4 quadros) entre
  // períodos próximos (<1.2 semitom). Nunca inventa tom numa pausa longa.
  let previous = -1
  for (let f = 0; f < frames; f++) {
    if (!periods[f]) continue
    const gap = f - previous
    if (previous >= 0 && gap > 1 && gap <= 4 && Math.abs(12 * Math.log2(periods[f] / periods[previous])) < 1.2) {
      for (let j = 1; j < gap; j++) periods[previous + j] = periods[previous] + ((periods[f] - periods[previous]) * j) / gap
    }
    previous = f
  }
  return { periods, hop }
}

function closestScaleNote(note, root, minor, interval) {
  if (root < 0) return Math.round(note) + interval
  const scale = minor ? [0, 2, 3, 5, 7, 8, 10] : [0, 2, 4, 5, 7, 9, 11]
  let best = Infinity, degree = 0
  for (let k = -1; k <= 1; k++) {
    for (let j = 0; j < 7; j++) {
      const candidate = root + 12 * (Math.floor((note - root) / 12) + k) + scale[j]
      if (Math.abs(note - candidate) < Math.abs(note - best)) { best = candidate; degree = j }
    }
  }
  if (!interval) return best
  const third = scale[(degree + 2) % 7] + (degree > 4 ? 12 : 0) - scale[degree]
  return best + third
}

/**
 * Decide, quadro a quadro, quanto deslocar cada trecho vozeado (em semitons).
 * @param {Float32Array} periods de detectPeriods
 * @param {{rate:number, amount:number, root:number, minor:boolean, third:boolean, plan?: Float32Array}} opts
 */
export function planCorrection(periods, { rate, amount, root = -1, minor = false, third = false, plan = null }) {
  const frames = periods.length
  const valid = periods.slice()
  const shift = new Float32Array(frames)
  const harmonyShift = new Float32Array(frames)
  let voicedFrames = 0, totalCents = 0, target = null
  const pitches = []

  for (let f = 0; f < frames; f++) {
    if (!valid[f]) { target = null; continue }
    const window = []
    for (let j = Math.max(0, f - 4); j <= Math.min(f + 4, frames - 1); j++) if (valid[j]) window.push(toMidi(rate / valid[j]))
    window.sort((a, b) => a - b)
    const center = window[window.length >> 1], note = toMidi(rate / valid[f])
    if (Math.abs(center - note) > 2 || window.length < 3) { periods[f] = 0; target = null; continue }
    const nearest = closestScaleNote(center, root, minor, 0)
    // Histerese: só troca de nota-alvo se a nova estiver nitidamente mais perto,
    // evitando alternar a cada oscilação do vibrato.
    if (target === null || Math.abs(center - nearest) + 0.24 < Math.abs(center - target)) target = nearest
    const delta = plan ? (plan[f] < 0 ? 0 : clamp(plan[f] - center, -3, 3)) : clamp(target - center, -1.05, 1.05) * amount
    shift[f] = delta
    harmonyShift[f] = closestScaleNote(target, root, minor, 4) - target + delta
    pitches.push(center)
    voicedFrames++
    totalCents += Math.abs(delta)
  }
  pitches.sort((a, b) => a - b)
  return {
    shift, harmonyShift,
    voicedPercent: Math.round((voicedFrames / frames) * 100),
    averageCents: Math.round((100 * totalCents) / (voicedFrames || 1)),
    medianMidi: pitches[pitches.length >> 1] || 0,
  }
}

/**
 * Resíntese por PSOLA: sobrepõe grãos lidos nos ciclos de altura originais
 * em novas posições de escrita, deslocadas pelo plano de correção.
 */
export function resynthesize(x, periods, shiftSemitones, { rate, hop, dryWhenNoShift = false }) {
  const n = x.length
  const y = new Float32Array(n)
  const weight = new Float32Array(n)

  function at(values, pos) {
    const frame = pos / hop, i = Math.floor(frame), a = values[i], b = values[i + 1]
    if (!periods[i] || !periods[i + 1]) return values[Math.min(periods.length - 1, Math.round(frame))]
    return a + (b - a) * (frame - i)
  }

  let source = 0, dest = 0, smoothed = 0, tracking = false
  while (dest < n) {
    const period = at(periods, dest)
    if (!period) { dest += hop / 4; tracking = false; continue }
    const change = at(shiftSemitones, dest)
    if (!tracking) { source = dest; smoothed = change; tracking = true }
    let stride = at(periods, source) || period
    while (source + stride * 0.5 < dest) { source += stride; stride = at(periods, source) || period }
    const b = Math.round(dest), radius = Math.ceil(period * 1.18)
    const read = source + b - dest, a = Math.floor(read), fraction = read - a
    for (let j = Math.max(-radius, -a, -b); j < Math.min(radius, n - a - 1, n - b); j++) {
      const w = 0.5 + 0.5 * Math.cos((Math.PI * j) / radius)
      y[b + j] += (x[a + j] + fraction * (x[a + j + 1] - x[a + j])) * w
      weight[b + j] += w
    }
    smoothed += (1 - Math.exp(-period / (rate * 0.022))) * (change - smoothed)
    dest += period * 2 ** (-smoothed / 12)
  }

  // Esmaece nas bordas das regiões vozeadas para não cortar respiração/consoante.
  const fade = Math.round(rate * 0.012)
  let distance = 0
  for (let i = 0; i < n; i++) {
    const w = weight[i]
    if (w <= 0.08) { distance = 0; weight[i] = 0; continue }
    y[i] /= w
    weight[i] = Math.min(1, ++distance / fade)
  }
  distance = 0
  for (let i = n - 1; i >= 0; i--) {
    distance = weight[i] ? distance + 1 : 0
    const t = Math.min(weight[i], distance / fade), blend = t * t * (3 - 2 * t)
    const dry = dryWhenNoShift ? 0.76 * x[i] : x[i]
    y[i] = dry + (y[i] - dry) * blend
  }
  return y
}

/** Compressão/realce leve pós-afinação. Opcional — use dry:true para pular. */
export function polish(y, { energyPerSample, space = 0, clean = false }) {
  const n = y.length
  const trim = clamp(0.12 / Math.sqrt(energyPerSample), 0.15, 10)
  let env = 0, low = 0, bright = 0, gain = 1, peak = 0
  const delay = Math.round(44100 * 0.079), echo = Math.round(44100 * 0.113)
  for (let i = 0; i < n; i++) {
    let v = y[i] * trim
    low += 0.04 * (v - low)
    bright += 0.52 * (v - bright)
    v += 0.17 * (bright - low)
    env += (Math.abs(v) > env ? 0.008 : 0.00035) * (Math.abs(v) - env)
    const gate = clean ? clamp(env / 0.012, 0.15, 1) : 1
    const target = gate * Math.pow(0.21 / Math.max(0.21, env), 0.66)
    gain += (target < gain ? 0.005 : 0.00045) * (target - gain)
    v = v * gain + space * ((y[i - delay] || 0) * 0.13 + (y[i - echo] || 0) * 0.09)
    y[i] = Math.tanh(v * 1.25)
    peak = Math.max(peak, Math.abs(y[i]))
  }
  const level = Math.min(2, 0.89 / (peak || 1))
  for (let i = 0; i < n; i++) y[i] *= level
}

/**
 * API de alto nível equivalente ao antigo vocalEngine(): detecta, planeja e
 * resintetiza numa única chamada. Mantida por compatibilidade com o motor
 * em produção (crm.py/EARTH_PREVIEW) — módulos novos devem preferir as
 * funções separadas acima, que são testáveis isoladamente.
 */
export function tuneVoice({ samples: xIn, rate, amount, third = false, root = -1, minor = false, clean = false, space = 0, analysisOnly = false, plan: externalPlan = null, dry = false }, progress = () => {}) {
  const x = Float32Array.from(xIn)
  const n = x.length
  let dc = 0, energy = 0
  const highpass = 1 - Math.exp((-2 * Math.PI * 64) / rate)
  for (let i = 0; i < n; i++) { dc += highpass * (x[i] - dc); x[i] -= dc; energy += x[i] * x[i] }
  if (energy / n < 1e-10) throw new Error('Não detectei som. Verifique o volume da gravação.')

  const { periods, hop } = detectPeriods(x, rate)
  progress(55)
  if (analysisOnly) return { periods }

  const { shift, harmonyShift, voicedPercent, averageCents, medianMidi } = planCorrection(periods, {
    rate, amount, root, minor, third, plan: externalPlan,
  })
  progress(56)

  const voicedAny = voicedPercent > 0
  const main = amount ? resynthesize(x, periods, shift, { rate, hop }) : x
  progress(72)
  const backing = third && voicedAny ? resynthesize(x, periods, harmonyShift, { rate, hop, dryWhenNoShift: true }) : null

  if (!dry) polish(main, { energyPerSample: energy / n, space, clean })
  else {
    let peak = 0
    for (let i = 0; i < n; i++) peak = Math.max(peak, Math.abs(main[i]))
    if (peak > 0.995) for (let i = 0; i < n; i++) main[i] *= 0.995 / peak
  }
  if (backing) polish(backing, { energyPerSample: energy / n, space, clean })

  return { main, backing, voiced: voicedPercent, cents: averageCents, median: medianMidi }
}
