import { test } from 'node:test'
import assert from 'node:assert/strict'
import { transcribe, notesToMidi, parseMidi, encodeMidi } from '../midi.mjs'

test('transcribe: ignora notas curtas (<7 quadros) e junta quadros contíguos da mesma nota', () => {
  const rate = 44100
  const periodFor = (hz) => rate / hz
  const periods = [
    ...Array(10).fill(periodFor(220)), // nota longa o suficiente
    ...Array(3).fill(periodFor(440)), // curta demais, deve ser descartada
    0, 0,
    ...Array(8).fill(periodFor(330)),
  ]
  const notes = transcribe(periods, rate)
  assert.equal(notes.length, 2)
  assert.equal(notes[0].pitch, Math.round(69 + 12 * Math.log2(220 / 440)))
  assert.equal(notes[1].pitch, Math.round(69 + 12 * Math.log2(330 / 440)))
})

test('notesToMidi -> parseMidi: roundtrip preserva pitch e ordem das notas', () => {
  const notes = [{ pitch: 60, from: 0, to: 20 }, { pitch: 64, from: 25, to: 45 }, { pitch: 67, from: 50, to: 80 }]
  const bytes = notesToMidi(notes, 120)
  const parsed = parseMidi(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength))
  assert.equal(parsed.notes.length, 3)
  assert.deepEqual(parsed.notes.map((n) => n.pitch), [60, 64, 67])
})

test('parseMidi: rejeita cabeçalho inválido com mensagem clara', () => {
  const bad = new Uint8Array([1, 2, 3, 4]).buffer
  assert.throws(() => parseMidi(bad), /truncado ou formato não compatível/)
})

test('parseMidi: rejeita arquivo sem nenhuma nota', () => {
  // Cabeçalho SMF válido, 1 pista, só um evento de fim de pista — sem notas.
  const header = [77, 84, 104, 100, 0, 0, 0, 6, 0, 0, 0, 1, 0, 96]
  const trackData = [0, 255, 47, 0] // delta-time 0, end-of-track
  const trk = [77, 84, 114, 107, 0, 0, 0, trackData.length, ...trackData]
  const bytes = Uint8Array.from([...header, ...trk])
  assert.throws(() => parseMidi(bytes.buffer), /não contém notas/)
})

test('parseMidi -> encodeMidi -> parseMidi: roundtrip completo preserva notas e eventos', () => {
  const notes = [{ pitch: 60, from: 0, to: 20 }]
  const bytes1 = notesToMidi(notes, 90)
  const song = parseMidi(bytes1.buffer.slice(bytes1.byteOffset, bytes1.byteOffset + bytes1.byteLength))
  const bytes2 = encodeMidi(song)
  const song2 = parseMidi(bytes2.buffer.slice(bytes2.byteOffset, bytes2.byteOffset + bytes2.byteLength))
  assert.equal(song2.notes.length, 1)
  assert.equal(song2.notes[0].pitch, 60)
})
