// Mixagem (EQ, compressão, eco/reverb simples, automação, render offline),
// usando AudioContext/OfflineAudioContext do navegador. Depende da parte
// pura em audio-core.mjs. Reescrito a partir do motor auditado em 2026-12.
// Testado em Chromium headless via Playwright (test/audio-graph.browser.test.mjs)
// usando OfflineAudioContext — não precisa de microfone nem de dispositivo
// de áudio real, por isso roda em CI/servidor sem gambiarra.
import { sectionOf, clipEnvelope } from './audio-core.mjs'

function gainNode(ac, v) { const g = ac.createGain(); g.gain.value = v; return g }

/** Recorta e, se c.rev, inverte o trecho de um AudioBuffer original para a janela `s` (de sectionOf). */
function reversedSlice(ac, originalBuffer, c, s, rate) {
  const a = Math.round(s.off * rate), n = Math.round(s.len * c.speed * rate)
  const channels = Array.from({ length: Math.min(2, originalBuffer.numberOfChannels) }, (_, i) => {
    const x = originalBuffer.getChannelData(i).slice(a, a + n)
    return c.rev ? x.reverse() : x
  })
  const buf = ac.createBuffer(channels.length, channels[0].length, rate)
  channels.forEach((d, i) => buf.copyToChannel(d, i))
  return buf
}

function eq(ac, node, type, freq, v) {
  const e = ac.createBiquadFilter()
  e.type = type; e.frequency.value = freq; e.gain.value = v
  node.connect(e)
  return e
}

function compressor(ac, node, amount) {
  const e = ac.createDynamicsCompressor()
  e.threshold.value = -amount; e.ratio.value = 4; e.attack.value = 0.008; e.release.value = 0.19
  node.connect(e)
  return e
}

function automate(param, points, from, to, now) {
  if (!points.length) return
  const valueAt = (t) => {
    const b = points.findIndex((p) => p[0] >= t)
    if (b < 0) return points.at(-1)[1]
    if (!b) return points[0][1]
    const [x, y] = points[b - 1], [u, v] = points[b]
    return y + ((v - y) * (t - x)) / (u - x)
  }
  param.setValueAtTime(valueAt(from) / 100, now)
  for (const [t, v] of points) if (t > from && t < to) param.linearRampToValueAtTime(v / 100, now + t - from)
  param.linearRampToValueAtTime(valueAt(to) / 100, now + to - from)
}

/**
 * Agenda a reprodução de um projeto num AudioContext/OfflineAudioContext
 * entre [from, to), a partir do instante `now` do contexto, no destino `dest`.
 * @param {number} [only] índice de uma única pista a isolar (ex.: pré-escuta); -1/omitido = todas
 */
export function schedule(ac, project, from, to, now, dest, only = -1) {
  const master = gainNode(ac, project.master / 100)
  const solo = project.tracks.some((t) => t.solo)
  const stops = []
  let out = master
  if (project.color) out = eq(ac, out, 'highshelf', 3600, project.color)
  if (project.compress) out = compressor(ac, out, 15)
  out.connect(dest)

  const buses = only >= 0 ? [] : Array.from({ length: 4 }, (_, i) => {
    const settings = project.groups?.[i] || { vol: 100, pan: 0 }
    const vol = gainNode(ac, settings.vol / 100), pan = ac.createStereoPanner()
    pan.pan.value = settings.pan / 100
    const fx = settings.comp ? compressor(ac, vol, settings.comp) : vol
    fx.connect(pan).connect(master)
    return { vol, pan }
  })

  project.tracks.forEach((t, i) => {
    if (only >= 0 ? i !== only : t.mute || (solo && !t.solo)) return
    const input = gainNode(ac, 1), vol = gainNode(ac, t.vol / 100), pan = ac.createStereoPanner(), auto = gainNode(ac, 1)
    pan.pan.value = t.pan / 100
    let fx = input
    if (!t.bypass) {
      if (t.hp) fx = eq(ac, fx, 'highpass', t.hp, 0)
      for (const [k, f, type] of [['bass', 150, 'lowshelf'], ['mid', 1200, 'peaking'], ['treble', 5600, 'highshelf']]) if (t[k]) fx = eq(ac, fx, type, f, t[k])
      if (t.comp) fx = compressor(ac, fx, t.comp)
      for (const [delay, v] of [[30 / project.bpm, t.echo], [60 / project.bpm, t.echo * 0.5], [0.031, t.room], [0.047, t.room * 0.7], [0.082, t.room * 0.5], [0.113, t.room * 0.3]]) {
        if (v) { const d = ac.createDelay(3); d.delayTime.value = delay; fx.connect(d).connect(gainNode(ac, v / 100)).connect(vol) }
      }
    }
    fx.connect(vol).connect(auto).connect(pan).connect(buses[t.group - 1]?.vol || master)
    automate(auto.gain, t.auto, from, to, now)

    for (const c of t.clips) {
      const s = sectionOf(c, from, to)
      if (!s) continue
      const src = ac.createBufferSource(), g = gainNode(ac, 1), start = now + s.at - from
      src.buffer = s.rev ? reversedSlice(ac, c.buffer, c, s, ac.sampleRate) : c.buffer
      src.playbackRate.value = c.speed
      const a = s.at - c.at, b = a + s.len
      g.gain.setValueAtTime(clipEnvelope(c, a), start)
      for (const x of [c.fi, c.len - c.fo, (c.len * c.fi) / (c.fi + c.fo)].sort((x, y) => x - y)) {
        if (x > a && x < b) g.gain.linearRampToValueAtTime(clipEnvelope(c, x), start + x - a)
      }
      g.gain.linearRampToValueAtTime(clipEnvelope(c, b), start + s.len)
      src.connect(g).connect(input)
      src.start(start, s.rev ? 0 : s.off)
      src.stop(start + s.len)
      stops.push(src)
    }
  })

  return { stop() { master.disconnect(); for (const s of stops) s.stop() } }
}

/**
 * Renderiza [a,b) do projeto num buffer offline e devolve o relatório de
 * nível. Lança erro em saída totalmente silenciosa — nunca "sucesso vazio".
 */
export async function render(project, a, b, only, normalize) {
  if (!(b > a) || b - a > 1800) throw new Error('Escolha um intervalo de até 30 minutos.')
  const rate = 44100
  const ac = new OfflineAudioContext(2, Math.ceil(rate * (b - a)), rate)
  schedule(ac, project, a, b, 0, ac.destination, only)
  const buf = await ac.startRendering()
  const channels = [buf.getChannelData(0), buf.getChannelData(1)]
  let peak = 0, sum = 0
  for (const x of channels) for (let i = 0; i < x.length; i++) { peak = Math.max(peak, Math.abs(x[i])); sum += x[i] * x[i] }
  if (!peak) throw new Error('Saída silenciosa. Verifique as pistas e o intervalo.')
  const k = normalize ? 0.89125 / peak : 1
  if (normalize) for (const x of channels) for (let i = 0; i < x.length; i++) x[i] *= k
  const db = (v) => (20 * Math.log10(v)).toFixed(1)
  const report = `Pico ${db(peak * k)} dBFS · RMS ${db(k * Math.sqrt(sum / (2 * buf.length)))} dBFS` + (peak * k > 1 ? ' · Há saturação. Reduza o master.' : '')
  return { channels, buffer: buf, report }
}
