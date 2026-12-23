/** 'soup' as a number: the first word of a packed file. */
const MAGIC = 0x70756f73;
/**
 * Triangles without any looks, for collisions. Two kinds of files, both gzipped: plain (numbers of vertices and indices, floats, indices) and packed by tools/buildings/pack/soup.mjs,
 * a third of the size: (magic, vertices, indices, steps in a metre), then x, y, z as differences from vertex to vertex and the indices counted back from the newest vertex, all
 * sorted by the rank of their bytes. Returns positions (three numbers per vertex) and indices.
 */
export function readSoup(buf: ArrayBuffer): [Float32Array, Uint32Array] {
  const h = new Uint32Array(buf, 0, 2); if (h[0] !== MAGIC) { if (8 + h[0] * 12 + h[1] * 4 !== buf.byteLength) throw new Error('not a triangle soup'); return [new Float32Array(buf, 8, h[0] * 3), new Uint32Array(buf, 8 + h[0] * 12, h[1])]; }
  const [, n, m, step] = new Uint32Array(buf, 0, 4), b = new Uint8Array(buf, 16); if (b.length !== n * 9 + m * 3) throw new Error('not a triangle soup'); const pos = new Float32Array(n * 3), idx = new Uint32Array(m), k = 1 / step;
  for (let c = 0; c < 3; c++) { const o = c * 3 * n; let v = 0; for (let i = 0; i < n; i++) { const z = b[o + i] | (b[o + n + i] << 8) | (b[o + 2 * n + i] << 16); v += (z >>> 1) ^ -(z & 1); pos[i * 3 + c] = v * k; } }
  const o = n * 9; let next = 0; for (let i = 0; i < m; i++) { const d = b[o + i] | (b[o + m + i] << 8) | (b[o + 2 * m + i] << 16); idx[i] = next - d; if (d === 0) next++; } return [pos, idx];
}
