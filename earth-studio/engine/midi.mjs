// Leitura e escrita de arquivos MIDI (SMF 0/1), e transcrição de um contorno
// de períodos (do afinador) para notas. Pura matemática/bytes — sem
// dependência de navegador, roda e testa em Node normalmente.
// Reescrito a partir do motor auditado (antigo notes.mjs/files.mjs).

/** Converte um contorno de períodos (amostras, de detectPeriods) em notas MIDI. */
export function transcribe(periods, rate) {
  const notes = []
  let last
  for (let i = 0; i < periods.length; i++) {
    if (!periods[i]) continue
    const pitch = Math.round(69 + 12 * Math.log2(rate / periods[i] / 440))
    if (last && last.pitch === pitch && i - last.to <= 3) last.to = i + 1
    else { last = { pitch, from: i, to: i + 1 }; notes.push(last) }
  }
  return notes.filter((n) => n.to - n.from >= 7)
}

/** Gera um arquivo .mid de uma faixa a partir de notas {pitch, from, to} (em quadros de 10ms do afinador). */
export function notesToMidi(notes, bpm) {
  const tempo = Math.round(60000000 / bpm)
  const data = [0, 255, 81, 3, tempo >> 16, (tempo >> 8) & 255, tempo & 255]
  let time = 0
  function stamp(frame) {
    const tick = Math.max(time, Math.round((frame * bpm * 480) / 6000))
    let v = tick - time
    time = tick
    const a = [v & 127]
    while ((v >>>= 7)) a.unshift(128 | (v & 127))
    data.push(...a)
  }
  for (const n of notes) { stamp(n.from); data.push(144, n.pitch, 88); stamp(n.to); data.push(128, n.pitch, 0) }
  data.push(0, 255, 47, 0)
  const k = data.length
  return new Uint8Array([
    ...[77, 84, 104, 100, 0, 0, 0, 6, 0, 0, 0, 1, 1, 224, 77, 84, 114, 107, k >>> 24, k >>> 16, k >>> 8, k],
    ...data,
  ])
}

/** Lê um arquivo SMF 0 ou 1, mantendo eventos não musicais e controladores. Lança erro em formatos não suportados. */
export function parseMidi(bytes) {
  const dv = new DataView(bytes)
  const raw = new Uint8Array(bytes)
  let i = 0
  const int = () => { i += 4; return dv.getUint32(i - 4) }
  const short = () => { i += 2; return dv.getUint16(i - 2) }
  const check = (ok, msg) => { if (!ok) throw new Error(msg || 'Arquivo MIDI truncado ou formato não compatível. Use SMF 0 ou 1 em pulsos por semínima.') }
  const vlq = () => {
    let v = 0
    for (let j = 0; j < 4; j++) { const b = dv.getUint8(i++); v = 128 * v + (b & 127); if (b < 128) return v }
    check(false)
  }
  check(int() === 0x4d546864)
  const len = int(), format = short(), count = short(), ppq = short()
  check(len >= 6 && format <= 1 && count > 0 && count <= 256 && ppq > 0 && ppq < 32768)
  i = len + 8
  const tracks = [], notes = []
  for (let track = 0; track < count; track++) {
    check(int() === 0x4d54726b)
    const length = int(), end = i + length, events = [], waiting = new Map()
    check(end <= raw.length)
    let tick = 0, status = 0
    while (i < end) {
      tick += vlq()
      const start = i
      if (raw[i] >= 128) status = raw[i++]
      check(status >= 128)
      if (status >= 240) {
        check([240, 247, 255].includes(status))
        const meta = status === 255 ? raw[i++] : -1
        const n = vlq(); i += n; check(i <= end)
        if (meta !== 47) events.push({ tick, d: Array.from(raw.subarray(start, i)) })
        status = 0; continue
      }
      const kind = status >> 4, channel = status & 15, a = raw[i++], b = kind === 12 || kind === 13 ? null : raw[i++]
      check(i <= end && a < 128 && b < 128)
      const id = 128 * channel + a
      if (kind === 9 && b) {
        const note = { track, channel, pitch: a, velocity: b, tick, end: tick + 1 }
        notes.push(note)
        if (!waiting.has(id)) waiting.set(id, [])
        waiting.get(id).push(note)
      } else if (kind === 8 || kind === 9) {
        const note = waiting.get(id)?.shift()
        if (note) { note.end = Math.max(note.tick + 1, tick); note.release = b }
      } else events.push({ tick, d: b === null ? [status, a] : [status, a, b] })
      check(notes.length <= 50000 && events.length <= 100000)
    }
    tracks.push({ events, tick })
  }
  check(notes.length > 0, 'O arquivo não contém notas.')
  return { ppq, tracks, format, notes }
}

/** Reencoda uma estrutura lida por parseMidi() de volta a bytes .mid. */
export function encodeMidi(song) {
  const header = [77, 84, 104, 100, 0, 0, 0, 6, 0, song.format, song.tracks.length >> 8, song.tracks.length & 255, song.ppq >> 8, song.ppq & 255]
  const chunks = [Uint8Array.from(header)]
  song.tracks.forEach((track, t) => {
    const events = track.events.slice()
    for (const n of song.notes) {
      if (n.track === t) events.push(
        { tick: n.tick, order: 2, d: [144 + n.channel, n.pitch, n.velocity] },
        { tick: n.end, order: 1, d: [128 + n.channel, n.pitch, n.release || 0] }
      )
    }
    events.sort((a, b) => a.tick - b.tick || (a.order || 0) - (b.order || 0))
    let now = 0
    const data = []
    function put(tTick, d) {
      let delta = tTick - now
      now = tTick
      if (delta > 268435455) throw new Error('Intervalo entre eventos muito longo.')
      const seq = [delta & 127]
      while ((delta >>>= 7)) seq.unshift(128 | (delta & 127))
      data.push(...seq)
      for (const v of d) data.push(v)
    }
    for (const e of events) put(e.tick, e.d)
    put(Math.max(now, track.tick), [255, 47, 0])
    const n = data.length
    chunks.push(Uint8Array.from([77, 84, 114, 107, n >>> 24, n >>> 16, n >>> 8, n]), Uint8Array.from(data))
  })
  const total = chunks.reduce((s, c) => s + c.length, 0)
  const out = new Uint8Array(total)
  let pos = 0
  for (const c of chunks) { out.set(c, pos); pos += c.length }
  return out
}
