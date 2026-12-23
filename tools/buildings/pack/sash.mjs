// From some distance a window is one pane; its bars are drawn on it by the glass shaders. This measures on the nearest level how a window is divided:
// lights across and up, width and material of the bars that the coarser level leaves out.
const axis = (n) => { const h = Math.hypot(n[0], n[2]); return [n[2] / h, 0, -n[0] / h]; };
const area = (pos, a, b, c) => { const e = [0, 1, 2].map((k) => pos[b * 3 + k] - pos[a * 3 + k]), f = [0, 1, 2].map((k) => pos[c * 3 + k] - pos[a * 3 + k]); return [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]]; };

/** Upright panes of one level: normal, direction along the wall, extent along it and in height, distance of the plane, vertices. tris: only glass. */
export function panes(pos, tris) {
  const n = pos.length / 3, up = new Int32Array(n).fill(-1), find = (i) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }; for (const v of tris) if (up[v] < 0) up[v] = v;
  for (let t = 0; t < tris.length; t += 3) { const a = find(tris[t]); up[find(tris[t + 1])] = a; up[find(tris[t + 2])] = a; }
  const all = new Map(); for (let t = 0; t < tris.length; t += 3) { const r = find(tris[t]), g = area(pos, tris[t], tris[t + 1], tris[t + 2]); let p = all.get(r); if (!p) all.set(r, (p = { n: [0, 0, 0], v: new Set() })); for (let k = 0; k < 3; k++) { p.n[k] += g[k]; p.v.add(tris[t + k]); } }
  return [...all.values()].flatMap((p) => {
    const l = Math.hypot(...p.n); if (l < 1e-9 || Math.abs(p.n[1] / l) > 0.5) return []; const N = p.n.map((x) => x / l), A = axis(N), o = { N, A, v: p.v, u0: 1e9, u1: -1e9, v0: 1e9, v1: -1e9, d: 0 };
    for (const v of p.v) { const x = pos[v * 3], y = pos[v * 3 + 1], z = pos[v * 3 + 2], u = x * A[0] + z * A[2]; o.u0 = Math.min(o.u0, u); o.u1 = Math.max(o.u1, u); o.v0 = Math.min(o.v0, y); o.v1 = Math.max(o.v1, y); o.d += (x * N[0] + y * N[1] + z * N[2]) / p.v.size; } return [o];
  });
}
/** Upright opaque triangles, to be found by place: [x, y, z, normal x, z, area, material, a, b, c]. */
export function bars(pos, em, tris) {
  const grid = new Map(); for (let t = 0; t < tris.length; t += 3) {
    const [a, b, c] = [tris[t], tris[t + 1], tris[t + 2]], g = area(pos, a, b, c), l = Math.hypot(...g); if (l < 1e-7 || Math.abs(g[1] / l) > 0.3) continue; const m = [0, 1, 2].map((k) => (pos[a * 3 + k] + pos[b * 3 + k] + pos[c * 3 + k]) / 3), k = `${Math.floor(m[0] / 4)}|${Math.floor(m[2] / 4)}`;
    let q = grid.get(k); if (!q) grid.set(k, (q = [])); q.push([...m, g[0] / l, g[2] / l, l / 2, em[a * 4], a, b, c]);
  } return { grid, pos };
}
/** Opaque surfaces within the rectangle of a window, in front of it: [area of what runs along its edges, area of the rest, area by material]. */
function within({ grid, pos }, p) {
  const by = new Map(), at = (u, k) => Math.floor((p.A[k] * u + p.N[k] * p.d) / 4), I = [at(p.u0, 0), at(p.u1, 0)].sort((a, b) => a - b), J = [at(p.u0, 2), at(p.u1, 2)].sort((a, b) => a - b); let edge = 0, inner = 0;
  for (let i = I[0] - 1; i <= I[1] + 1; i++) for (let j = J[0] - 1; j <= J[1] + 1; j++) for (const [x, y, z, nx, nz, s, id, ...v] of grid.get(`${i}|${j}`) ?? []) {
    if (nx * p.N[0] + nz * p.N[2] < 0.94 || Math.abs(x * p.N[0] + y * p.N[1] + z * p.N[2] - p.d) > 0.2) continue;
    if (v.some((q) => { const u = pos[q * 3] * p.A[0] + pos[q * 3 + 2] * p.A[2], h = pos[q * 3 + 1]; return u < p.u0 - 0.05 || u > p.u1 + 0.05 || h < p.v0 - 0.05 || h > p.v1 + 0.05; })) continue;
    const u = x * p.A[0] + z * p.A[2]; by.set(id, (by.get(id) ?? 0) + s); if (Math.min(u - p.u0, p.u1 - u, y - p.v0, p.v1 - y) < 0.09) edge += s; else inner += s;
  } return [edge, inner, by];
}
const lines = (a) => { a.sort((x, y) => x - y); let n = 0, last = -1e9; for (const v of a) if (v - last > 0.12) { n++; last = v; } return n; };
/** Lights across and up, width of the bars and of the frame that are missing (m), their material; null: nothing is known. */
export function sash(p, near, barsNear, barsHere) {
  const own = near.filter((q) => { const u = (q.u0 + q.u1) / 2, v = (q.v0 + q.v1) / 2; return u > p.u0 - 0.05 && u < p.u1 + 0.05 && v > p.v0 - 0.05 && v < p.v1 + 0.05 && Math.abs(q.d - p.d) < 0.6 && p.N[0] * q.N[0] + p.N[2] * q.N[2] > 0.96; }); if (!own.length) return null;
  const nx = lines(own.map((q) => (q.u0 + q.u1) / 2)), ny = lines(own.map((q) => (q.v0 + q.v1) / 2)), W = p.u1 - p.u0, H = p.v1 - p.v0, [e0, i0, m] = within(barsNear, p), [e1, i1] = within(barsHere, p), length = (nx - 1) * H + (ny - 1) * W;
  return { nx, ny, w: length > 0 ? Math.max(0, i0 - i1) / length : 0, f: Math.max(0, e0 - e1) / (2 * (W + H)), mat: [...m].sort((a, b) => b[1] - a[1])[0]?.[0] ?? -1 };
}
const closest = (list, v) => { let b = 0; list.forEach((x, i) => { if (Math.abs(Math.log(x / v)) < Math.abs(Math.log(list[b] / v))) b = i; }); return b; };
/**
 * What the shader is told (SASH in src/world/buildings/format.ts): [material, number of lights across | 8 if the frame is missing too, number of lights up | 8 for the upper half of the widths].
 * colour(material) = linear albedo. null: nothing to draw.
 */
export function code(F, kind, s, colour) {
  if (!s || s.mat < 0 || (kind !== F.SASH.glass[0] && kind !== F.SASH.glass[1])) return null; const bars = s.nx * s.ny > 1 && s.w > 0.009, frame = s.f > 0.022; if (!bars && !frame) return null;
  const c = colour(s.mat), t = F.SASH.colours.map(([, rgb]) => rgb.reduce((a, v, i) => a + Math.log((v + 0.01) / (c[i] + 0.01)) ** 2, 0)), k = t.indexOf(Math.min(...t)), w = closest(F.SASH.widths, bars ? s.w : 0.024);
  return [F.SASH.first + (kind - F.SASH.glass[0]) * F.SASH.colours.length * 4 + k * 4 + (w & 3), closest(F.SASH.lights, bars ? s.nx : 1) | (frame ? 8 : 0), closest(F.SASH.lights, bars ? s.ny : 1) | (w > 3 ? 8 : 0)];
}
