// Glass without a room behind it: canopies, rails, bus shelters, the sides of footbridges. All of it goes into one file for the whole campus, drawn with one call (src/world/buildings/clear.glsl.ts).
// Window glass belongs here as well when it is drawn from both sides.

/**
 * Which triangles of one level are such sheets? `drop` holds the first index of every triangle that leaves the level, `keep` those that stay as a pane: a pane drawn from both sides (or a thin box of
 * glass) counts once, narrow edges of boxes not at all.
 */
export function sheets(F, pos, em, all) {
  const T = []; for (let i = 0; i < all.length; i += 3) { const m = em[all[i] * 4]; if (m === F.CLEAR || (F.GLASS.has(m) && !F.BLIND.has(m))) T.push(i); } const drop = new Set(), keep = []; if (!T.length) return { drop, keep };
  const up = new Map(), find = (v) => { let r = v; while (up.get(r) !== r) r = up.get(r); while (up.get(v) !== r) { const n = up.get(v); up.set(v, r); v = n; } return r; };
  for (const i of T) { for (let k = 0; k < 3; k++) if (!up.has(all[i + k])) up.set(all[i + k], all[i + k]); const a = find(all[i]); up.set(find(all[i + 1]), a); up.set(find(all[i + 2]), a); }
  const P = new Map(); // connected pieces: area, middle, normal
  for (const i of T) {
    const [p, q, r] = [all[i] * 3, all[i + 1] * 3, all[i + 2] * 3], e = [0, 1, 2].map((k) => pos[q + k] - pos[p + k]), f = [0, 1, 2].map((k) => pos[r + k] - pos[p + k]), c = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], a = Math.hypot(...c) / 2, root = find(all[i]);
    let s = P.get(root); if (!s) P.set(root, (s = { clear: em[all[i] * 4] === F.CLEAR, area: 0, c: [0, 0, 0], n: [0, 0, 0], long: 0, tris: [], gone: false })); s.area += a; s.tris.push(i); for (let k = 0; k < 3; k++) { s.c[k] += ((pos[p + k] + pos[q + k] + pos[r + k]) / 3) * a; s.n[k] += c[k] / 2; } s.long = Math.max(s.long, Math.hypot(...e), Math.hypot(...f));
  }
  const L = [...P.values()].filter((s) => s.area > 1e-6); for (const s of L) for (let k = 0; k < 3; k++) { s.c[k] /= s.area; s.n[k] /= s.area; } L.sort((a, b) => a.c[0] - b.c[0]);
  for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length && L[j].c[0] - L[i].c[0] < 0.06; j++) {
    const a = L[i], b = L[j]; if (a.gone || b.gone || a.clear !== b.clear || Math.hypot(a.c[1] - b.c[1], a.c[2] - b.c[2]) > 0.06 || Math.abs(a.area - b.area) > 0.05 * a.area || a.n[0] * b.n[0] + a.n[1] * b.n[1] + a.n[2] * b.n[2] > -0.8 || a.area < 0.03) continue; b.gone = true; a.sheet = b.sheet = true;
  }
  for (const s of L) { if (!s.clear && !s.sheet) continue; for (const t of s.tris) drop.add(t); if (!s.gone && s.area / s.long > 0.03) keep.push(...s.tris); } for (const s of P.values()) if (s.clear) for (const t of s.tris) drop.add(t);
  return { drop, keep };
}

/** The panes in the runtime's vertex format, in the axes of their building (fr); window glass turns into clear glass. */
export function encodeSheets(F, own, keep, fr) {
  const { pos, nrm, em, all } = own, seen = new Map(), rec = [], idx = []; for (const i of keep) for (let k = 0; k < 3; k++) { const v = all[i + k]; let q = seen.get(v); if (q === undefined) { seen.set(v, (q = rec.length)); rec.push(v); } idx.push(q); }
  const n = rec.length, P = new Float32Array(n * 3), N = new Float32Array(n * 3), E = new Uint8Array(n * 4), box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], O = F.ORIGIN;
  rec.forEach((v, i) => {
    const x = pos[v * 3] - fr.x, z = pos[v * 3 + 2] - fr.z, a = nrm[v * 3], b = nrm[v * 3 + 2]; P.set([x * fr.cos - z * fr.sin + O[0] + 2048, pos[v * 3 + 1] - fr.y + O[1] + 4096, x * fr.sin + z * fr.cos + O[2] + 2048], i * 3); N.set([a * fr.cos - b * fr.sin, nrm[v * 3 + 1], a * fr.sin + b * fr.cos], i * 3);
    E.set([F.CLEAR, em[v * 4] === F.CLEAR ? em[v * 4 + 1] : 128, 0, 255], i * 4); for (let k = 0; k < 3; k++) { box[k] = Math.min(box[k], pos[v * 3 + k]); box[k + 3] = Math.max(box[k + 3], pos[v * 3 + k]); }
  });
  const e = F.encode({ n, pos: P, nrm: N, uv: new Float32Array(n * 2), em: E }), order = new Int32Array(n).fill(-1); let used = 0; for (const v of idx) if (order[v] < 0) order[v] = used++;
  const o = { n, aPos: new Uint16Array(n * 4), aUv: new Uint16Array(n * 4), aNrm: new Int16Array(n * 2), aEm: new Uint8Array(n * 4), idx: Uint32Array.from(idx, (v) => order[v]), chunks: [[0, idx.length, 0, 0, ...box]] };
  for (let i = 0; i < n; i++) { const q = order[i]; for (let k = 0; k < 4; k++) { o.aPos[q * 4 + k] = e.aPos[i * 4 + k]; o.aEm[q * 4 + k] = e.aEm[i * 4 + k]; } o.aNrm[q * 2] = e.aNrm[i * 2]; o.aNrm[q * 2 + 1] = e.aNrm[i * 2 + 1]; } return o;
}
