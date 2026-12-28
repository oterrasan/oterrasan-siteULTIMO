import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { makeZip } from '../zip.mjs'

test('makeZip produz um .zip válido, lido pelo unzip do sistema (não pela nossa própria lógica)', () => {
  const files = [
    ['voz.txt', new TextEncoder().encode('conteúdo de teste da voz')],
    ['pasta/base.txt', new TextEncoder().encode('base')],
  ]
  const zipBytes = makeZip(files)
  const dir = mkdtempSync(join(tmpdir(), 'earthsound-zip-'))
  const zipPath = join(dir, 'teste.zip')
  writeFileSync(zipPath, zipBytes)
  try {
    const listing = execFileSync('unzip', ['-l', zipPath], { encoding: 'utf8' })
    assert.match(listing, /voz\.txt/)
    assert.match(listing, /pasta\/base\.txt/)
    execFileSync('unzip', ['-o', zipPath, '-d', dir])
    const content = readFileSync(join(dir, 'voz.txt'), 'utf8')
    assert.equal(content, 'conteúdo de teste da voz')
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
})

test('makeZip: lança erro explícito acima de 4 GB em vez de gerar arquivo corrompido', () => {
  const big = { length: 4000000001, [Symbol.iterator]: function* () { yield 0 } }
  // Simula um arquivo gigante sem alocar memória real: sobrescreve .length lido pelo makeZip.
  const fakeBytes = new Uint8Array(1)
  Object.defineProperty(fakeBytes, 'length', { value: 4000000001 })
  assert.throws(() => makeZip([['grande.bin', fakeBytes]]), /acima de 4 GB/)
})
