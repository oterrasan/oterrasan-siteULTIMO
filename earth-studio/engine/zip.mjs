// ZIP sem compressão (armazenamento puro), nomes em UTF-8. Pura manipulação
// de bytes — roda e testa em Node. Reescrito a partir do motor auditado
// (antigo files.mjs). Em navegador, envolva o resultado em `new Blob([...])`.

const CRC_TABLE = Uint32Array.from({ length: 256 }, (_, i) => {
  for (let j = 0; j < 8; j++) i = i & 1 ? 0xedb88320 ^ (i >>> 1) : i >>> 1
  return i >>> 0
})

function crc32(bytes) {
  let x = -1
  for (const b of bytes) x = CRC_TABLE[(x ^ b) & 255] ^ (x >>> 8)
  return ~x
}

/**
 * @param {[string, Uint8Array][]} files pares [nome, bytes]
 * @returns {Uint8Array} conteúdo completo do .zip
 */
export function makeZip(files) {
  const parts = []
  const dir = []
  let offset = 0, dirSize = 0

  for (const [name, bytes] of files) {
    const n = new TextEncoder().encode(name)
    const crc = crc32(bytes)
    const l = new DataView(new ArrayBuffer(30))
    l.setUint32(0, 0x04034b50, true); l.setUint16(4, 20, true); l.setUint16(6, 2048, true); l.setUint16(12, 33, true)
    l.setUint32(14, crc, true); l.setUint32(18, bytes.length, true); l.setUint32(22, bytes.length, true); l.setUint16(26, n.length, true)
    const d = new DataView(new ArrayBuffer(46))
    d.setUint32(0, 0x02014b50, true); d.setUint16(4, 20, true)
    new Uint8Array(d.buffer, 6, 26).set(new Uint8Array(l.buffer, 4))
    d.setUint32(42, offset, true)
    parts.push(new Uint8Array(l.buffer), n, bytes)
    dir.push(new Uint8Array(d.buffer), n)
    dirSize += 46 + n.length
    offset += 30 + n.length + bytes.length
    if (offset + dirSize > 4000000000) throw new Error('Exporte pistas isoladas. ZIP acima de 4 GB.')
  }

  const end = new DataView(new ArrayBuffer(22))
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true)
  end.setUint32(12, dirSize, true); end.setUint32(16, offset, true)

  const all = [...parts, ...dir, new Uint8Array(end.buffer)]
  const total = all.reduce((s, a) => s + a.length, 0)
  const out = new Uint8Array(total)
  let pos = 0
  for (const a of all) { out.set(a, pos); pos += a.length }
  return out
}
