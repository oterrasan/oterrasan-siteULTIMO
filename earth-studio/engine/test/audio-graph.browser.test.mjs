// Testa audio.mjs (schedule/render) de verdade, em Chromium headless via
// Playwright, usando OfflineAudioContext — não precisa de microfone nem de
// dispositivo de áudio real, por isso roda em servidor/CI. Fecha a lacuna
// que ficou documentada como "só testável em navegador real".
import { test, before, after } from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { join, extname } from 'node:path'
import { createRequire } from 'node:module'
// 'playwright' só resolve pelo CommonJS require() neste ambiente (hook do
// sandbox), não pelo resolvedor padrão de import ESM — por isso o require() aqui.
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
  browser = await chromium.launch()
  page = await browser.newPage()
  page.on('pageerror', (err) => console.error('pageerror:', err))
  page.on('console', (msg) => { if (msg.type() === 'error') console.error('console.error:', msg.text()) })
  await page.goto(`${baseUrl}/test/audio-harness.html`)
  await page.waitForFunction('window.__harnessReady === true')
})

after(async () => {
  await browser?.close()
  await new Promise((resolve) => server.close(resolve))
})

test('render(): projeto com um clipe de 1s a 440Hz produz 1s de áudio sem NaN e com nível coerente', async () => {
  const r = await page.evaluate(() => window.__runBasicRenderTest())
  assert.equal(r.hasNaN, false)
  assert.equal(r.length, 44100)
  assert.match(r.report, /Pico .* dBFS · RMS .* dBFS/)
})

test('render(): projeto sem clipes (silêncio) lança erro em vez de "sucesso" vazio', async () => {
  const r = await page.evaluate(() => window.__runSilentProjectThrows())
  assert.equal(r.threw, true)
  assert.match(r.message, /Saída silenciosa/)
})

test('render(): clipe com rev=true realmente inverte o áudio (não é só um sinalizador ignorado)', async () => {
  const r = await page.evaluate(() => window.__runReversedClipTest())
  // Rampa original sobe de 0 a 1; invertida, o INÍCIO deve ter energia alta
  // (perto de 1) e o FIM deve ter energia baixa (perto de 0).
  assert.ok(r.first > 0.5, `esperava início alto após inverter, obtido ${r.first}`)
  assert.ok(r.last < 0.5, `esperava fim baixo após inverter, obtido ${r.last}`)
})
