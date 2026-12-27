import { test } from 'node:test'
import assert from 'node:assert/strict'
import { sectionOf, projectEnd, makeTrack, makeClip, clipEnvelope, encodeFloatWav, encodePCM16Wav } from '../audio-core.mjs'

test('sectionOf: recorte parcial ajusta at/len/off/fades corretamente', () => {
  const c = { id: 'x', at: 2, len: 4, off: 1, speed: 1, rev: false, fi: 0.5, fo: 0.5 }
  const s = sectionOf(c, 3, 5) // janela visível corta 1s do início e 1s do fim do clipe
  assert.ok(s)
  assert.equal(s.at, 3)
  assert.equal(s.len, 2)
  assert.equal(s.off, 2) // off original(1) + (a-c.at)=1 => 2
  assert.equal(s.fi, 0) // já passou do fade-in
})

test('sectionOf: sem sobreposição retorna null', () => {
  const c = { id: 'x', at: 10, len: 2, off: 0, speed: 1, rev: false, fi: 0, fo: 0 }
  assert.equal(sectionOf(c, 0, 5), null)
})

test('projectEnd: maior (at+len) entre todas as pistas/clipes', () => {
  const p = { tracks: [
    { clips: [{ at: 0, len: 3 }, { at: 5, len: 1 }] },
    { clips: [{ at: 2, len: 10 }] },
  ] }
  assert.equal(projectEnd(p), 12)
})

test('projectEnd: projeto vazio retorna 0, nunca negativo', () => {
  assert.equal(projectEnd({ tracks: [] }), 0)
})

test('makeClip/makeTrack: valores padrão coerentes', () => {
  const t = makeTrack('Voz')
  assert.equal(t.vol, 85)
  assert.deepEqual(t.clips, [])
  const c = makeClip('id1', 'Voz', 1.5, 3.2)
  assert.equal(c.len, 3.2)
  assert.equal(c.gain, 100)
})

test('clipEnvelope: fade-in/fade-out e gain combinados, sem passar de 1 nem de 0', () => {
  const c = { fi: 1, fo: 1, len: 4, gain: 50 }
  assert.equal(clipEnvelope(c, 0), 0)
  assert.ok(Math.abs(clipEnvelope(c, 0.5) - 0.25) < 1e-9) // meio do fade-in * 0.5 de gain
  assert.ok(Math.abs(clipEnvelope(c, 2) - 0.5) < 1e-9) // platô
  assert.ok(Math.abs(clipEnvelope(c, 3.5) - 0.25) < 1e-9) // meio do fade-out
})

function readWavHeader(bytes) {
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
  return {
    riff: String.fromCharCode(...bytes.slice(0, 4)),
    format: dv.getUint16(20, true),
    channels: dv.getUint16(22, true),
    rate: dv.getUint32(24, true),
    bits: dv.getUint16(34, true),
    dataSize: dv.getUint32(40, true),
  }
}

test('encodeFloatWav: cabeçalho RIFF correto e amostras preservadas exatamente (float32)', () => {
  const left = Float32Array.from([0, 0.5, -0.5, 1, -1])
  const right = Float32Array.from([0, -0.25, 0.25, -1, 1])
  const bytes = encodeFloatWav([left, right], 44100)
  const h = readWavHeader(bytes)
  assert.equal(h.riff, 'RIFF')
  assert.equal(h.format, 3) // IEEE float
  assert.equal(h.channels, 2)
  assert.equal(h.rate, 44100)
  assert.equal(h.bits, 32)
  const data = new Float32Array(bytes.buffer, bytes.byteOffset + 44, 10)
  assert.deepEqual(Array.from(data), [0, 0, 0.5, -0.25, -0.5, 0.25, 1, -1, -1, 1])
})

test('encodePCM16Wav: cabeçalho RIFF correto, comeca com "RIFF" (compatível com UklG.. em base64) e quantização dentro de 1 LSB', () => {
  const mono = Float32Array.from([0, 0.5, -0.5, 1, -1])
  const bytes = encodePCM16Wav([mono], 48000)
  const h = readWavHeader(bytes)
  assert.equal(h.riff, 'RIFF')
  assert.equal(h.format, 1) // PCM inteiro
  assert.equal(h.channels, 1)
  assert.equal(h.bits, 16)
  const b64 = Buffer.from(bytes).toString('base64')
  assert.ok(b64.startsWith('UklG'), 'esperava que o WAV completo em base64 comece com "UklG" (checagem usada em api/crm.py)')
  const data = new Int16Array(bytes.buffer, bytes.byteOffset + 44, 5)
  assert.equal(data[0], 0)
  assert.ok(Math.abs(data[1] - 16384) <= 1)
  assert.ok(Math.abs(data[3] - 32767) <= 1)
  assert.ok(Math.abs(data[4] + 32768) <= 1)
})
