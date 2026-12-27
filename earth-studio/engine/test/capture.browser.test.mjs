// Testa capture.mjs (gravação via AudioWorklet + fallback legado) em
// Chromium headless, usando um OscillatorNode como fonte sintética no
// lugar do microfone — a API aceita qualquer AudioNode, então valida a
// gravação de verdade, sem mock da captura em si.
import { test, before, after } from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { join, extname } from 'node:path'
import { createRequire } from 'node:module'
const { chromium } = createRequire(import.meta.url)('playwright')

const ENGINE_DIR = join(import.meta.dirname, '..')
const MIME = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript' }

let server, baseUrl, browser, page

before(async () => {
  server = createServer(async (req, res) => {
    try {
      const path = join(ENGINE_DIR, decodeURIComponent(req.url.split('?')[0]))
      const body = await readFile(path)
      res.writeHead(200, { 'Content-Type': MIME[extname(path)] || 'application/octet-stream' })
      res.end(body)
    } catch {
      res.writeHead(404); res.end()
    }
  })
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve))
  baseUrl = `http://127.0.0.1:${server.address().port}`
  browser = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] })
  page = await browser.newPage()
  page.on('pageerror', (err) => console.error('pageerror:', err))
  await page.goto(`${baseUrl}/test/capture-harness.html`)
  await page.waitForFunction('window.__harnessReady === true')
})

after(async () => {
  await browser?.close()
  await new Promise((resolve) => server.close(resolve))
})

test('pcm(): grava um oscilador por ~300ms e captura sinal real (não silêncio)', async () => {
  const r = await page.evaluate(() => window.__recordFromOscillator(300))
  assert.equal(r.state, 'inactive')
  assert.equal(r.hasSignal, true)
  // 300ms com alguma folga de agendamento do worklet/timer
  const expected = r.sampleRate * 0.3
  assert.ok(r.frames > expected * 0.5 && r.frames < expected * 2, `frames=${r.frames}, esperado próximo de ${expected}`)
}, { timeout: 10000 })

test('pcm(): para sozinho ao atingir maxSeconds, sem precisar chamar stop()', async () => {
  // O worklet só reporta frames em blocos de 4096 amostras (~93ms a 44.1kHz);
  // por isso a checagem de maxSeconds só é avaliada nessa granularidade —
  // a tolerância aqui reflete essa quantização real, não imprecisão do teste.
  const r = await page.evaluate(() => window.__autoStopsAtMaxSeconds(0.2))
  assert.equal(r.state, 'inactive')
  assert.ok(Math.abs(r.frames - r.expected) < 4096 + r.expected * 0.1, `frames=${r.frames}, esperado próximo de ${r.expected} (±1 bloco de 4096)`)
}, { timeout: 10000 })

test('legacyPCM(): fallback ScriptProcessor também captura sinal real', async () => {
  const r = await page.evaluate(() => window.__legacyRecordFromOscillator(300))
  assert.equal(r.hasSignal, true)
  assert.ok(r.frames > 0)
}, { timeout: 10000 })
