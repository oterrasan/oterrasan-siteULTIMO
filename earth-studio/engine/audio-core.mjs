// Matemática pura de edição de clipes e codificação WAV — a parte de
// audio.mjs que NÃO depende de AudioContext/OfflineAudioContext, portanto
// roda e testa em Node. A mixagem/renderização em si (que precisa do grafo
// de áudio do navegador) fica em audio.mjs, só testável em navegador real.
// Reescrito a partir do motor auditado em 2026-12.

/** Recorta a janela visível [l,r) de um clipe {at, len, off, speed, rev, fi, fo}, ou null se não houver sobreposição. */
export function sectionOf(c, l, r) {
  const a = Math.max(l, c.at), z = Math.min(r, c.at + c.len)
  if (z - a < 0.001) return null
  return {
    ...c,
    at: a,
    len: z - a,
    off: c.off + (c.rev ? c.at + c.len - z : a - c.at) * c.speed,
    fi: Math.max(0, c.fi - (a - c.at)),
    fo: Math.max(0, c.fo - (c.at + c.len - z)),
  }
}

/** Fim do projeto (instante do último clipe a terminar), em segundos. */
export function projectEnd(project) {
  return Math.max(0, ...project.tracks.flatMap((t) => t.clips.map((c) => c.at + c.len)))
}

export function makeTrack(name) {
  return { name, vol: 85, pan: 0, bass: 0, mid: 0, treble: 0, hp: 0, comp: 0, echo: 0, room: 0, auto: [], clips: [] }
}

/** @param {number} durationSeconds duração do áudio referenciado por id, para calcular `len` padrão */
export function makeClip(id, name, at, durationSeconds) {
  return { id, name, at, off: 0, len: durationSeconds, speed: 1, rev: false, fi: 0, fo: 0, gain: 100 }
}

/** Ganho (0–1) de um clipe num instante relativo x (segundos desde o início do clipe), aplicando fade-in/fade-out e `gain`. */
export function clipEnvelope(c, x) {
  return (c.gain / 100) * Math.max(0, Math.min(1, c.fi ? x / c.fi : 1, c.fo ? (c.len - x) / c.fo : 1))
}

/**
 * Codifica canais de áudio (Float32Array[]) como WAV PCM float32 de 32 bits
 * (sem perda — ideal para edição interna/backup, não para distribuir).
 * @param {Float32Array[]} channels
 * @param {number} rate
 */
export function encodeFloatWav(channels, rate) {
  const n = channels.length, len = channels[0].length
  const data = new Float32Array(len * n)
  for (let i = 0; i < len; i++) for (let j = 0; j < n; j++) data[i * n + j] = channels[j][i]
  const h = new DataView(new ArrayBuffer(44))
  for (const [off, t] of [[0, 'RIFF'], [8, 'WAVEfmt '], [36, 'data']]) for (let i = 0; i < t.length; i++) h.setUint8(off + i, t.charCodeAt(i))
  for (const [off, v] of [[4, 36 + data.byteLength], [16, 16], [24, rate], [28, rate * 4 * n], [40, data.byteLength]]) h.setUint32(off, v, true)
  for (const [off, v] of [[20, 3], [22, n], [32, n * 4], [34, 32]]) h.setUint16(off, v, true)
  const bytes = new Uint8Array(44 + data.byteLength)
  bytes.set(new Uint8Array(h.buffer), 0)
  bytes.set(new Uint8Array(data.buffer), 44)
  return bytes
}

/**
 * Codifica canais de áudio como WAV PCM inteiro de 16 bits — formato mais
 * compatível, usado para exportação/transporte (ex.: fila de voz do
 * conector Windows, que espera um WAV convencional iniciando em "RIFF").
 */
export function encodePCM16Wav(channels, rate) {
  const n = channels.length, len = channels[0].length
  const bytesPerSample = 2
  const data = new Int16Array(len * n)
  for (let i = 0; i < len; i++) for (let j = 0; j < n; j++) {
    const clamped = Math.max(-1, Math.min(1, channels[j][i]))
    data[i * n + j] = Math.round(clamped * (clamped < 0 ? 0x8000 : 0x7fff))
  }
  const h = new DataView(new ArrayBuffer(44))
  for (const [off, t] of [[0, 'RIFF'], [8, 'WAVEfmt '], [36, 'data']]) for (let i = 0; i < t.length; i++) h.setUint8(off + i, t.charCodeAt(i))
  for (const [off, v] of [[4, 36 + data.byteLength], [16, 16], [24, rate], [28, rate * n * bytesPerSample], [40, data.byteLength]]) h.setUint32(off, v, true)
  for (const [off, v] of [[20, 1], [22, n], [32, n * bytesPerSample], [34, 16]]) h.setUint16(off, v, true)
  const bytes = new Uint8Array(44 + data.byteLength)
  bytes.set(new Uint8Array(h.buffer), 0)
  bytes.set(new Uint8Array(data.buffer), 44)
  return bytes
}
