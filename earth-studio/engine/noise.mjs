// Redução de ruído de fundo contínuo por piso espectral (banda a banda).
// Estima o ruído nos trechos mais silenciosos da própria gravação — não usa
// nenhum perfil externo nem modelo treinado. Reescrito a partir do motor
// auditado em 2026-12 (antigo noise18.js), mesma matemática, nomes claros.

const FFT_SIZE = 2048
const HOP = FFT_SIZE / 4
const BINS = FFT_SIZE / 2 + 1

function makeFFT(n) {
  const cos = new Float64Array(n), sin = new Float64Array(n), rev = new Uint16Array(n)
  for (let i = 0; i < n; i++) {
    cos[i] = Math.cos((2 * Math.PI * i) / n)
    sin[i] = Math.sin((2 * Math.PI * i) / n)
    rev[i] = (rev[i >> 1] >> 1) | ((i & 1) * (n >> 1))
  }
  return function fft(re, im, direction) {
    for (let i = 0; i < n; i++) {
      const j = rev[i]
      if (j > i) { let a = re[i]; re[i] = re[j]; re[j] = a; a = im[i]; im[i] = im[j]; im[j] = a }
    }
    for (let half = 1; half < n; half *= 2) {
      for (let p = 0; p < n; p += 2 * half) {
        for (let j = p, w = 0; j < p + half; j++, w += n / (half * 2)) {
          const k = j + half, c = cos[w], s = direction * sin[w]
          const a = c * re[k] - s * im[k], b = c * im[k] + s * re[k]
          re[k] = re[j] - a; im[k] = im[j] - b; re[j] += a; im[j] += b
        }
      }
    }
  }
}

/**
 * @param {{samples: Float32Array, rate: number, depth: number}} input depth: redução máxima em dB (sugerido 4–30)
 * @param {(percent:number)=>void} progress
 * @returns {{main: Float32Array, lowActivity: boolean}}
 */
export function reduceNoise({ samples, rate, depth }, progress = () => {}) {
  const n = samples.length
  const N = FFT_SIZE, H = HOP, K = BINS
  const frames = Math.ceil(n / H) + 3
  const win = new Float64Array(N)
  for (let i = 0; i < N; i++) win[i] = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / N)
  const fft = makeFFT(N)
  const re = new Float64Array(N), im = new Float64Array(N)

  function forward(offset) {
    im.fill(0)
    for (let i = 0; i < N; i++) re[i] = (samples[offset + i] || 0) * win[i]
    fft(re, im, -1)
  }

  // 1) Mapeia a energia de cada janela para achar os trechos mais silenciosos.
  const windows = []
  let peakEnergy = 0
  for (let i = 0; i + N <= n; i += H) {
    let p = 0
    for (let j = i; j < i + N; j += 4) p += samples[j] * samples[j]
    peakEnergy = Math.max(p, peakEnergy)
    if (p > 1e-10) windows.push({ i, p })
  }
  if (windows.length < 4) throw new Error('Use uma gravação com pelo menos 0,1 segundo de som.')
  windows.sort((a, b) => a.p - b.p)

  // 2) Estima o piso de ruído por banda a partir das janelas mais silenciosas.
  const sampleCount = Math.min(350, Math.max(3, Math.ceil(windows.length * 0.18)))
  const floor = new Float64Array(K)
  for (let j = 0; j < sampleCount; j++) {
    const idx = Math.floor((j * Math.max(sampleCount, windows.length * 0.18)) / sampleCount)
    forward(windows[idx].i)
    for (let k = 0; k < K; k++) floor[k] += (re[k] ** 2 + im[k] ** 2) / sampleCount
  }
  const lowActivity = windows[sampleCount - 1].p > peakEnergy * 0.09
  const rawFloor = floor.slice()
  for (let k = 0; k < K; k++) {
    const neighborhood = rawFloor.slice(Math.max(0, k - 10), k + 11).sort()
    const median = neighborhood[neighborhood.length >> 1]
    if (lowActivity) floor[k] = Math.min(rawFloor[k], 1.7 * median)
    else if (k > 6) floor[k] = Math.min(rawFloor[k], Math.max(7 * median, rawFloor[k] * 0.45))
  }

  // 3) Aplica um ganho espectral suavizado no tempo, banda a banda (Wiener aproximado).
  const smoothed = new Float64Array(K).fill(1)
  const gain = smoothed.slice()
  const minGain = 10 ** (-depth / 20)
  const over = 1.1 + depth * 0.045
  const out = new Float32Array(n)

  for (let f = 0; f < frames; f++) {
    if (!(f % 35)) progress(Math.round((f / frames) * 100))
    const offset = (f - 3) * H
    forward(offset)
    for (let k = 0; k < K; k++) {
      const power = re[k] ** 2 + im[k] ** 2, noise = floor[k] + 1e-16
      let target = Math.max(minGain, 1 - (over * noise) / (power + noise * 0.1))
      if (power > noise * 12) target = Math.max(target, 0.97)
      if ((k * rate) / N < 50) target *= Math.max(minGain, ((k * rate) / N / 50) ** 2)
      smoothed[k] += (target - smoothed[k]) * (target > smoothed[k] ? 0.87 : 0.32)
    }
    for (let k = 0; k < K; k++) gain[k] = 0.6 * smoothed[k] + 0.2 * (smoothed[k - 1] ?? smoothed[k]) + 0.2 * (smoothed[k + 1] ?? smoothed[k])
    for (let k = 0; k < N; k++) { const g = gain[Math.min(k, N - k)]; re[k] *= g; im[k] *= g }
    fft(re, im, 1)
    for (let j = Math.max(0, -offset); j < Math.min(N, n - offset); j++) out[offset + j] += (re[j] * win[j]) / (1.5 * N)
  }

  let max = 0
  for (let i = 0; i < n; i++) max = Math.max(max, Math.abs(out[i]))
  if (max > 0.995) for (let i = 0; i < n; i++) out[i] *= 0.995 / max
  return { main: out, lowActivity }
}
