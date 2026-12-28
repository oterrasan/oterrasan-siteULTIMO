import { test } from 'node:test'
import assert from 'node:assert/strict'
import { detectPitchFrame, describeNote } from '../live-tuner.mjs'

const RATE = 44100

function toneFrame(freq, rate = RATE, samples = 4096, phase = 0) {
  return Float32Array.from({ length: samples }, (_, i) => 0.3 * Math.sin(phase + (i * 2 * Math.PI * freq) / rate))
}

test('reconhece tons puros dentro de 10 cents, após estabilizar (3 quadros)', () => {
  for (const f of [110, 196, 261.6, 440, 523.3]) {
    const state = { recent: [] }
    let last
    for (let k = 0; k < 4; k++) last = detectPitchFrame(toneFrame(f), RATE, state)
    assert.ok(last.hz > 0, `não detectou tom para ${f} Hz`)
    const cents = 1200 * Math.log2(last.hz / f)
    assert.ok(Math.abs(cents) < 10, `f=${f}: erro de ${cents.toFixed(1)} cents`)
  }
})

test('silêncio não produz nota (hz=0, mensagem de aguardando)', () => {
  const state = { recent: [] }
  const r = detectPitchFrame(new Float32Array(4096), RATE, state)
  assert.equal(r.hz, 0)
  assert.equal(describeNote(r), 'Aguardando nota estável')
})

test('ruído branco de baixa energia não gera nota falsa com frequência', () => {
  let seed = 9
  const rand = () => ((seed = (16807 * seed) % 2147483647) / 2147483647 - 0.5)
  const state = { recent: [] }
  let voiced = 0
  for (let k = 0; k < 5; k++) {
    const wave = Float32Array.from({ length: 4096 }, () => 0.15 * rand())
    if (detectPitchFrame(wave, RATE, state).hz) voiced++
  }
  assert.ok(voiced <= 1, `ruído branco não deveria soar como nota estável repetida (voiced=${voiced}/5)`)
})

test('mudança abrupta de tom reinicia o histórico de suavização (não trava na nota antiga)', () => {
  const state = { recent: [] }
  for (let k = 0; k < 3; k++) detectPitchFrame(toneFrame(220), RATE, state)
  const r = detectPitchFrame(toneFrame(440), RATE, state)
  const cents = 1200 * Math.log2(r.hz / 440)
  assert.ok(Math.abs(cents) < 60, `salto de oitava não deveria ficar preso na nota anterior (erro=${cents.toFixed(1)}c)`)
})
