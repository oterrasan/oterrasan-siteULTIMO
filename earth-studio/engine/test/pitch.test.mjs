import { test } from 'node:test'
import assert from 'node:assert/strict'
import { tuneVoice } from '../pitch.mjs'

const RATE = 44100

function sine(freq, seconds, rate = RATE, amp = 0.24) {
  const n = Math.round(rate * seconds)
  return Float32Array.from({ length: n }, (_, i) => amp * Math.sin((i * 2 * Math.PI * freq) / rate))
}

function estimateHz(buf, rate) {
  let prev = -1, count = 0, first = 0
  const a = Math.round(rate * 0.25), b = buf.length - a
  for (let i = a; i < b; i++) {
    if (buf[i] < 0 && buf[i + 1] >= 0) {
      const at = i + buf[i] / (buf[i] - buf[i + 1])
      if (prev < 0) first = at
      else count++
      prev = at
    }
  }
  return (count * rate) / (prev - first)
}

test('tons puros: afinador cromático (root=-1) aproxima o semitom mais próximo (<=1 cent de erro)', () => {
  for (const f of [73, 98.9, 113, 133, 175.8, 216, 226, 320, 432, 449, 527]) {
    const x = sine(f, 2)
    const r = tuneVoice({ samples: x, rate: RATE, amount: 1, root: -1, dry: true }, () => {})
    const outHz = estimateHz(r.main, RATE)
    const cents = 1200 * Math.log2(outHz / 440)
    const expected = Math.round(12 * Math.log2(f / 440)) * 100
    assert.ok(Math.abs(cents - expected) < 1, `f=${f}: esperado ${expected}c, obtido ${cents.toFixed(2)}c`)
    assert.ok(r.voiced >= 99, `esperado >=99% vozeado, obtido ${r.voiced}%`)
  }
})

test('silêncio total gera erro explícito (nunca "sucesso" vazio)', () => {
  const x = new Float32Array(RATE)
  assert.throws(() => tuneVoice({ samples: x, rate: RATE, amount: 1, root: -1, dry: true }, () => {}), /Não detectei som/)
})

test('ruído branco puro (sem tom): não finge detectar nota (voiced baixo ou 0)', () => {
  let seed = 42
  const rand = () => ((seed = (16807 * seed) % 2147483647) / 2147483647 - 0.5)
  const x = Float32Array.from({ length: RATE }, () => 0.2 * rand())
  const r = tuneVoice({ samples: x, rate: RATE, amount: 1, root: -1, dry: true }, () => {})
  assert.ok(r.voiced < 15, `ruído branco não deveria soar "vozeado": voiced=${r.voiced}`)
})

test('LIMITAÇÃO CONHECIDA: voz sintética com harmônicos — grande correção de afinação distorce o timbre', () => {
  // Vogal sintética com vibrato e 5 harmônicos, desafinada de propósito (~-90 cents).
  const dur = 2.2, n = Math.round(RATE * dur)
  const x = new Float32Array(n)
  const f0base = 185
  for (let i = 0; i < n; i++) {
    const t = i / RATE
    const vibrato = Math.pow(2, (35 * Math.sin(2 * Math.PI * 5.5 * t)) / 1200)
    const f0 = f0base * vibrato
    let v = 0
    const amps = [1, 0.55, 0.33, 0.18, 0.09]
    for (let h = 1; h <= 5; h++) v += amps[h - 1] * Math.sin(2 * Math.PI * f0 * h * t)
    x[i] = 0.18 * v
  }
  const before = x.slice()
  const r = tuneVoice({ samples: x.slice(), rate: RATE, amount: 1, root: 7, minor: false, third: false, dry: true }, () => {})

  function goertzel(seg, freq, rate) {
    const N = seg.length, k = Math.round((N * freq) / rate), w = (2 * Math.PI * k) / N
    const cw = Math.cos(w), sw = Math.sin(w)
    let s0 = 0, s1 = 0, s2 = 0
    for (let i = 0; i < N; i++) { s0 = seg[i] + 2 * cw * s1 - s2; s2 = s1; s1 = s0 }
    const re = s1 - s2 * cw, im = s2 * sw
    return Math.sqrt(re * re + im * im)
  }
  const mid = Math.round(n / 2), win = 4096
  const seg = (buf) => buf.slice(mid - win, mid + win)
  const ratio = (buf, f0) => { const h1 = goertzel(seg(buf), f0, RATE); return [2, 3].map((h) => goertzel(seg(buf), f0 * h, RATE) / h1) }

  const beforeRatio = ratio(before, f0base)
  const afterRatio = ratio(r.main, f0base * Math.pow(2, 41 / 1200)) // aprox. pós-correção
  // Este teste documenta o problema, não valida uma correção ainda não implementada:
  // falha (diferença grande) é o comportamento atual esperado até o PSOLA ganhar
  // separação de envoltória formante. Se este teste passar a falhar por ficar
  // "bom demais", revise este comentário — pode indicar que o problema foi corrigido.
  const drift = Math.abs(afterRatio[0] - beforeRatio[0])
  assert.ok(drift > 0.1, `esperado desvio de timbre mensurável (drift=${drift.toFixed(3)}); se isto falhar, o PSOLA pode ter sido corrigido — atualize este teste e o comentário em pitch.mjs`)
})
