// Testa store.mjs (persistência em IndexedDB real, backup/restauração)
// em Chromium headless via Playwright — sem mocks de IndexedDB.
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
  browser = await chromium.launch()
  page = await browser.newPage()
  page.on('pageerror', (err) => console.error('pageerror:', err))
  await page.goto(`${baseUrl}/test/store-harness.html`)
  await page.waitForFunction('window.__harnessReady === true')
})

after(async () => {
  await browser?.close()
  await new Promise((resolve) => server.close(resolve))
})

test('save() + load(): projeto e áudio são persistidos e restaurados de IndexedDB real', async () => {
  const r = await page.evaluate(() => window.__saveAndLoad())
  assert.equal(r.bpm, 120)
  assert.equal(r.clipId, 'c1')
  assert.equal(r.hasBuffer, true)
  assert.equal(r.bufferLength, 44100)
  assert.ok(Math.abs(r.firstSample) <= 0.3 + 1e-6)
})

test('load(): chave inexistente retorna null, nunca lança erro genérico', async () => {
  const r = await page.evaluate(() => window.__loadMissingReturnsNull())
  assert.equal(r.loaded, null)
})

test('backup()/restore(): roundtrip em arquivo preserva o áudio sem depender de IndexedDB', async () => {
  const r = await page.evaluate(() => window.__backupRoundtrip())
  assert.ok(r.byteLength > 44100 * 4, 'arquivo de backup muito pequeno para conter o áudio')
  assert.equal(r.hasBuffer, true)
  assert.equal(r.bufferLength, 44100)
})

test('list(): projeto salvo aparece na listagem', async () => {
  const r = await page.evaluate(() => window.__listIncludesSaved())
  assert.ok(r.keys.includes('teste-list'))
})
