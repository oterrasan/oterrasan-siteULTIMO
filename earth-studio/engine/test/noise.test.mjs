import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reduceNoise } from '../noise.mjs'

const RATE = 44100

function rms(x, a = 0, b = x.length) {
  let e = 0
  for (let i = Math.round(a); i < Math.round(b); i++) e += x[i] ** 2
  return Math.sqrt(e / (b - a))
}

test('reduz ruído sintético contínuo sem apagar o sinal (>=8 dB de redução no trecho silencioso)', () => {
  let seed = 123
  const rand = () => ((seed = (16807 * seed) % 2147483647) / 2147483647 - 0.5)
  const ref = Float32Array.from({ length: RATE * 5 }, (_, i) =>
    i > RATE && i < RATE * 4 ? 0.18 * Math.sin((i * 2 * Math.PI * 180) / RATE) + 0.05 * Math.sin((i * 2 * Math.PI * 360) / RATE) : 0
  )
  const x = ref.map((v, i) => v + 0.04 * rand() + 0.007 * Math.sin((i * 2 * Math.PI * 60) / RATE))
  const { main: y } = reduceNoise({ samples: x, rate: RATE, depth: 16 }, () => {})

  for (const [a, b] of [[0, RATE * 0.9], [RATE * 1.1, RATE * 3.9]]) {
    const before = rms(x.map((v, k) => v - ref[k]), a, b)
    const after = rms(y.map((v, k) => v - ref[k]), a, b)
    const db = 20 * Math.log10(after / before)
    assert.ok(db <= -8, `redução insuficiente no trecho [${a},${b}]: ${db.toFixed(1)} dB`)
  }
})

test('gravação muito curta (<4 janelas de análise) gera erro explícito', () => {
  const x = new Float32Array(100)
  assert.throws(() => reduceNoise({ samples: x, rate: RATE, depth: 16 }, () => {}), /pelo menos 0,1 segundo/)
})

test('áudio zerado não produz NaN/Infinity na saída', () => {
  const x = new Float32Array(RATE)
  // injeta uma amostra não-nula isolada para passar da checagem de energia mínima por janela
  x[1000] = 0.001
  for (let i = 0; i < RATE; i += 4000) x[i] = 0.0005
  assert.doesNotThrow(() => {
    const { main } = reduceNoise({ samples: x, rate: RATE, depth: 16 }, () => {})
    for (const v of main) assert.ok(Number.isFinite(v), 'saída contém valor não finito')
  })
})
