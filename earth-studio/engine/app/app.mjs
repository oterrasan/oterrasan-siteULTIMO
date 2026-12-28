// Ateliê mínimo: grava, afina, limpa ruído e exporta — ligando os módulos
// do Nível 1/2 já reescritos e testados. Fundo branco, botões funcionais,
// sem o recurso visual completo do Ateliê antigo (isso é a próxima etapa).
import { pcm } from '../capture.mjs'
import { tuneVoice } from '../pitch.mjs'
import { reduceNoise } from '../noise.mjs'
import { encodePCM16Wav } from '../audio-core.mjs'

const $ = (id) => document.getElementById(id)
let ctx, stream, source, recorder, lastAudio = null, lastProcessed = null

function setStatus(text) { $('status').textContent = text; window.__lastStatus = text }

async function ensureContext() {
  if (!ctx) ctx = new AudioContext()
  if (!stream) {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    source = ctx.createMediaStreamSource(stream)
  }
}

async function record() {
  await ensureContext()
  $('rec').disabled = true
  $('stop').disabled = false
  setStatus('Gravando…')
  recorder = await pcm(ctx, source, { maxSeconds: 600 })
  recorder.start()
}

async function stop() {
  $('stop').disabled = true
  const done = new Promise((resolve) => { recorder.onstop = resolve })
  recorder.stop()
  await done
  lastAudio = recorder.audio[0] // mono (canal esquerdo)
  lastProcessed = null
  let peak = 0, sum = 0
  for (let i = 0; i < lastAudio.length; i++) { const v = Math.abs(lastAudio[i]); if (v > peak) peak = v; sum += v * v }
  window.__lastAudioStats = { peak, rms: Math.sqrt(sum / lastAudio.length), length: lastAudio.length }
  $('rec').disabled = false
  $('tune').disabled = $('clean').disabled = $('export').disabled = false
  setStatus(`Gravado: ${(lastAudio.length / ctx.sampleRate).toFixed(2)}s`)
}

function tune() {
  const r = tuneVoice({ samples: lastProcessed || lastAudio, rate: ctx.sampleRate, amount: 1, root: -1, dry: true }, () => {})
  lastProcessed = r.main
  setStatus(`Afinado: ${r.voiced}% vozeado · correção média ${r.cents} cents`)
}

function clean() {
  const { main } = reduceNoise({ samples: lastProcessed || lastAudio, rate: ctx.sampleRate, depth: 16 }, () => {})
  lastProcessed = main
  setStatus('Ruído reduzido.')
}

function exportWav() {
  const wav = encodePCM16Wav([lastProcessed || lastAudio], ctx.sampleRate)
  const blob = new Blob([wav], { type: 'audio/wav' })
  window.__lastExportSize = wav.length
  window.__lastExportBlobUrl = URL.createObjectURL(blob)
  setStatus(`Exportado: ${wav.length} bytes`)
}

$('rec').onclick = () => record().catch((e) => setStatus('Erro: ' + e.message))
$('stop').onclick = () => stop().catch((e) => setStatus('Erro: ' + e.message))
$('tune').onclick = () => { try { tune() } catch (e) { setStatus('Erro: ' + e.message) } }
$('clean').onclick = () => { try { clean() } catch (e) { setStatus('Erro: ' + e.message) } }
$('export').onclick = () => { try { exportWav() } catch (e) { setStatus('Erro: ' + e.message) } }

window.__appReady = true
