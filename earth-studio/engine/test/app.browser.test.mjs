// Testa o Ateliê (app/) de ponta a ponta em Chromium headless, com um
// dispositivo de áudio FALSO (gerado pelo próprio Chromium via
// --use-fake-device-for-media-stream), não um mock do fluxo — microfone
// -> gravação -> afinação -> limpeza de ruído -> exportação WAV real.
import { test, before, after } from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { readFile, writeFile, mkdtemp } from 'node:fs/promises'
import { join, extname } from 'node:path'
import { tmpdir } from 'node:os'
import { createRequire } from 'node:module'
import { encodePCM16Wav } from '../audio-core.mjs'
const { chromium } = createRequire(import.meta.url)('playwright')

const ENGINE_DIR = join(import.meta.dirname, '..')
const MIME = { '.html': 'text/html', '.mjs': 'text/javascript', '.js': 'text/javascript' }

let server, baseUrl, browser, page

/** Gera um tom sintético para alimentar o dispositivo de áudio falso do Chromium. */
async function makeFakeMicWav() {
  const dir = await mkdtemp(join(tmpdir(), 'earthsound-fakemic-'))
  const path = join(dir, 'fake-mic.wav')
  const rate = 48000, n = rate * 2
  const data = new Float32Array(n)
  for (let i = 0; i < n; i++) data[i] = 0.4 * Math.sin((i * 2 * Math.PI * 220) / rate)
  await writeFile(path, encodePCM16Wav([data], rate))
  return path
}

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
  // O dispositivo de áudio falso do Chromium é SILENCIOSO por padrão —
  // sem --use-file-for-fake-audio-capture, qualquer teste "de microfone"
  // aqui só gravaria zeros. Alimentamos com um tom sintético gerado agora,
  // num diretório temporário do sistema (não faz parte do repositório).
  const fakeMicWav = await makeFakeMicWav()
  browser = await chromium.launch({
    args: [
      '--use-fake-device-for-media-stream',
      '--use-fake-ui-for-media-stream', // auto-concede a permissão de microfone
      `--use-file-for-fake-audio-capture=${fakeMicWav}`,
      '--autoplay-policy=no-user-gesture-required',
    ],
  })
  const ctx = await browser.newContext()
  await ctx.grantPermissions(['microphone'], { origin: baseUrl })
  page = await ctx.newPage()
  page.on('pageerror', (err) => console.error('pageerror:', err))
  await page.goto(`${baseUrl}/app/index.html`)
  await page.waitForFunction('window.__appReady === true')
})

after(async () => {
  await browser?.close()
  await new Promise((resolve) => server.close(resolve))
})

test('Ateliê: fluxo completo gravar -> parar -> afinar -> limpar ruído -> exportar WAV', async () => {
  await page.click('#rec')
  await page.waitForFunction("document.getElementById('status').textContent === 'Gravando…'")
  await page.waitForTimeout(400) // ~0.4s de áudio sintético do dispositivo falso do Chromium
  await page.click('#stop')
  await page.waitForFunction("document.getElementById('status').textContent.startsWith('Gravado')")
  const gravado = await page.textContent('#status')
  assert.match(gravado, /Gravado: 0\.[0-9]+s/)

  await page.click('#tune')
  await page.waitForFunction("document.getElementById('status').textContent.startsWith('Afinado')")

  await page.click('#clean')
  await page.waitForFunction("document.getElementById('status').textContent === 'Ruído reduzido.'")

  await page.click('#export')
  await page.waitForFunction("window.__lastExportSize > 0")
  const size = await page.evaluate(() => window.__lastExportSize)
  assert.ok(size > 44, 'WAV exportado deve ter ao menos o cabeçalho + alguma amostra')

  const blobUrl = await page.evaluate(() => window.__lastExportBlobUrl)
  assert.match(blobUrl, /^blob:/)
}, { timeout: 20000 })
