// Persistência de projeto (IndexedDB) e backup/restauração em arquivo.
// Reescrito a partir do motor auditado (antigo store.mjs) para a nova
// arquitetura de audio.mjs: cada clipe carrega seu próprio AudioBuffer
// em `clip.buffer`, decodificado sob demanda — por isso aqui gravamos e
// restauramos os BYTES do áudio (WAV), nunca o AudioBuffer em si (que não
// é serializável). Testado de verdade com IndexedDB real em Chromium
// headless (test/store.browser.test.mjs).
import { encodeFloatWav } from './audio-core.mjs'

const DB_NAME = 'earthsound-83'
const DB_VERSION = 1

function openDb() {
  return new Promise((resolve, reject) => {
    const r = indexedDB.open(DB_NAME, DB_VERSION)
    r.onupgradeneeded = () => { for (const store of ['audio', 'projects']) r.result.createObjectStore(store) }
    r.onsuccess = () => resolve(r.result)
    r.onerror = () => reject(r.error)
  })
}

function readAll(db, store) {
  return new Promise((resolve, reject) => {
    const r = db.transaction(store).objectStore(store).getAll()
    r.onsuccess = () => resolve(r.result)
    r.onerror = () => reject(r.error)
  })
}

function readOne(db, store, id) {
  return new Promise((resolve, reject) => {
    const r = db.transaction(store).objectStore(store).get(id)
    r.onsuccess = () => resolve(r.result)
    r.onerror = () => reject(r.error)
  })
}

/** Todos os clipes (áudio) referenciados pelo projeto, sem repetição, por id. */
export function clipIds(project) {
  return [...new Set([
    ...project.tracks.flatMap((t) => t.clips.map((c) => c.id)),
    ...(project.pads || []).filter(Boolean).map((c) => c.id),
  ])]
}

/** Remove `buffer` (não serializável) de uma cópia do projeto, para salvar/exportar. */
function stripBuffers(project) {
  const copy = structuredClone({ ...project, tracks: project.tracks.map((t) => ({ ...t, clips: t.clips.map(({ buffer, ...c }) => c) })) })
  return copy
}

export function createStore() {
  const dbPromise = openDb()
  const written = new Set()

  async function list() {
    const db = await dbPromise
    return readAll(db, 'projects')
  }

  /** Salva o projeto e o áudio novo (ainda não gravado) de cada clipe. */
  async function save(project, key = 'draft') {
    const db = await dbPromise
    const ids = clipIds(project).filter((id) => !written.has(id))
    const wavByClip = new Map()
    for (const t of project.tracks) for (const c of t.clips) if (ids.includes(c.id) && c.buffer) {
      const channels = Array.from({ length: c.buffer.numberOfChannels }, (_, i) => c.buffer.getChannelData(i))
      wavByClip.set(c.id, encodeFloatWav(channels, c.buffer.sampleRate))
    }
    await new Promise((resolve, reject) => {
      const tx = db.transaction(['audio', 'projects'], 'readwrite')
      tx.oncomplete = resolve
      tx.onabort = () => reject(tx.error)
      for (const [id, wav] of wavByClip) tx.objectStore('audio').put(wav, id)
      tx.objectStore('projects').put({ key, time: Date.now(), p: stripBuffers(project) }, key)
    })
    ids.forEach((id) => written.add(id))
  }

  /**
   * Carrega um projeto salvo (por `key`) e decodifica o áudio de volta em
   * `clip.buffer` usando `ctx` (AudioContext/OfflineAudioContext).
   */
  async function load(key, ctx) {
    const db = await dbPromise
    const row = await readOne(db, 'projects', key)
    if (!row) return null
    const project = row.p
    const buffers = new Map()
    for (const id of clipIds(project)) {
      const wav = await readOne(db, 'audio', id)
      if (!wav) throw new Error('Áudio local indisponível para o clipe ' + id + '. Restaure o backup.')
      buffers.set(id, await ctx.decodeAudioData(wav.buffer.slice(wav.byteOffset, wav.byteOffset + wav.byteLength)))
      written.add(id)
    }
    for (const t of project.tracks) for (const c of t.clips) c.buffer = buffers.get(c.id)
    return project
  }

  /** Empacota o projeto inteiro (JSON + WAVs) num único arquivo de backup. */
  function backup(project) {
    const wavs = []
    for (const t of project.tracks) for (const c of t.clips) {
      if (!c.buffer) throw new Error('Clipe ' + c.id + ' sem áudio carregado — não é possível gerar backup.')
      const channels = Array.from({ length: c.buffer.numberOfChannels }, (_, i) => c.buffer.getChannelData(i))
      wavs.push(encodeFloatWav(channels, c.buffer.sampleRate))
    }
    const header = new TextEncoder().encode(JSON.stringify({ format: 'earth-1', p: stripBuffers(project), sizes: wavs.map((w) => w.length) }))
    const headerLen = new Uint32Array([header.length])
    const total = 4 + header.length + wavs.reduce((s, w) => s + w.length, 0)
    const out = new Uint8Array(total)
    let pos = 0
    out.set(new Uint8Array(headerLen.buffer), pos); pos += 4
    out.set(header, pos); pos += header.length
    for (const w of wavs) { out.set(w, pos); pos += w.length }
    return out
  }

  /** Restaura um projeto a partir dos bytes de `backup()`, decodificando com `ctx`. */
  async function restore(bytes, ctx) {
    const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
    const n = dv.getUint32(0, true)
    if (n > 16000000) throw new Error('Cabeçalho inválido.')
    let pos = 4 + n
    const header = JSON.parse(new TextDecoder().decode(bytes.subarray(4, 4 + n)))
    if (header.format !== 'earth-1' || header.sizes.reduce((s, v) => s + v, pos) !== bytes.length) throw new Error('Backup incompleto ou incompatível.')
    const project = header.p
    const ids = clipIds(project)
    const wavById = new Map()
    for (const id of ids) {
      const size = header.sizes.shift()
      wavById.set(id, bytes.subarray(pos, pos + size))
      pos += size
    }
    const decoded = new Map()
    for (const [id, wav] of wavById) decoded.set(id, await ctx.decodeAudioData(wav.buffer.slice(wav.byteOffset, wav.byteOffset + wav.byteLength)))
    for (const t of project.tracks) for (const c of t.clips) c.buffer = decoded.get(c.id)
    return project
  }

  return { list, save, load, backup, restore }
}
