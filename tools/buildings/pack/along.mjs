// Flat roofs of the middle and the far level carry no texture coordinates (NO_UV in the kit's bake.py); the shader then lays rolls of roofing, boards and joints
// along the axes of the world, whichever way the house stands. Here they get the coordinates that the finest level has in the same place, so that nothing turns
// or jumps when a house comes nearer. Where these do not fit into the format, or nothing lies below, they get the direction only.
const SIDE = 4, UP = 0.985, TALL = 0.6;   // metres of a cell; from which slope on a face counts as flat; metres between the levels

/** The finest level's flat faces, by material and by place: where they lie and how their coordinates run (u = ux·x + uz·z + u0, the same for v). */
export function tops(pos, nrm, uv, em, tris) {
  const by = new Map();
  for (let i = 0; i < tris.length; i += 3) {
    const [a, b, c] = [tris[i], tris[i + 1], tris[i + 2]]; if (Math.min(nrm[a * 3 + 1], nrm[b * 3 + 1], nrm[c * 3 + 1]) < UP) continue;
    const x = pos[a * 3], z = pos[a * 3 + 2], bx = pos[b * 3] - x, bz = pos[b * 3 + 2] - z, cx = pos[c * 3] - x, cz = pos[c * 3 + 2] - z, two = bx * cz - bz * cx; if (Math.abs(two) < 0.05) continue;
    const grad = (k) => { const p = uv[b * 2 + k] - uv[a * 2 + k], q = uv[c * 2 + k] - uv[a * 2 + k]; return [(p * cz - q * bz) / two, (q * bx - p * cx) / two]; }, [ux, uz] = grad(0), [vx, vz] = grad(1), lu = Math.hypot(ux, uz), lv = Math.hypot(vx, vz);
    if (Math.abs(lu - 1) > 0.03 || Math.abs(lv - 1) > 0.03 || Math.abs(ux * vx + uz * vz) > 0.03) continue;   // not in metres: the mouth of a fan, a sign
    const f = { x, z, y: pos[a * 3 + 1], bx, bz, cx, cz, two, u: [ux / lu, uz / lu], v: [vx / lv, vz / lv] }; f.u0 = uv[a * 2] - f.u[0] * x - f.u[1] * z; f.v0 = uv[a * 2 + 1] - f.v[0] * x - f.v[1] * z;
    let m = by.get(em[a * 4]); if (!m) by.set(em[a * 4], (m = new Map())); const X = [x, x + bx, x + cx], Z = [z, z + bz, z + cz];
    for (let p = Math.floor(Math.min(...X) / SIDE); p <= Math.floor(Math.max(...X) / SIDE); p++) for (let q = Math.floor(Math.min(...Z) / SIDE); q <= Math.floor(Math.max(...Z) / SIDE); q++) { const k = p * 65536 + q, l = m.get(k); l ? l.push(f) : m.set(k, [f]); }
  }
  return by;
}

/** The face of the finest level at a place. */
function below(m, x, y, z) {
  let best = null; for (const f of m?.get(Math.floor(x / SIDE) * 65536 + Math.floor(z / SIDE)) ?? []) { const px = x - f.x, pz = z - f.z, s = (px * f.cz - pz * f.cx) / f.two, t = (f.bx * pz - f.bz * px) / f.two; if (s < -0.01 || t < -0.01 || s + t > 1.01 || Math.abs(f.y - y) > TALL) continue; if (!best || Math.abs(f.y - y) < Math.abs(best.y - y)) best = f; }
  return best;
}

/** Writes the coordinates into `uv`; vertices that get the direction only are handed to `turn(vertex, [x, y, z])`. `house` = the building's own direction of u. */
export function along(F, by, pos, nrm, uv, em, tris, house, turn) {
  const root = new Map(), find = (i) => { while (root.get(i) !== i) { root.set(i, root.get(root.get(i))); i = root.get(i); } return i; }, bare = (v) => uv[v * 2] === -F.U0 && uv[v * 2 + 1] === -F.V0 && nrm[v * 3 + 1] > UP, flat = [], done = { faces: 0, laid: 0, turned: 0 };
  for (let i = 0; i < tris.length; i += 3) { const [a, b, c] = [tris[i], tris[i + 1], tris[i + 2]]; if (F.PLAIN.has(em[a * 4]) || !bare(a) || !bare(b) || !bare(c)) continue; flat.push(i); for (const v of [a, b, c]) if (!root.has(v)) root.set(v, v); root.set(find(b), find(a)); root.set(find(c), find(a)); }
  const parts = new Map(); for (const i of flat) { const r = find(tris[i]), p = parts.get(r); p ? p.push(i) : parts.set(r, [i]); }
  for (const part of parts.values()) {
    const size = (i) => { const [a, b, c] = [tris[i] * 3, tris[i + 1] * 3, tris[i + 2] * 3]; return Math.abs((pos[b] - pos[a]) * (pos[c + 2] - pos[a + 2]) - (pos[b + 2] - pos[a + 2]) * (pos[c] - pos[a])); }, m = by.get(em[tris[part[0]] * 4]), V = new Set(part.flatMap((i) => [tris[i], tris[i + 1], tris[i + 2]])); let f = null; done.faces += part.length;
    for (const i of part.sort((p, q) => size(q) - size(p)).slice(0, 12)) {   // looked for in the middle of the largest faces and half way to their corners
      const P = [0, 1, 2].map((k) => tris[i + k] * 3), mid = [0, 1, 2].map((k) => (pos[P[0] + k] + pos[P[1] + k] + pos[P[2] + k]) / 3); f = below(m, ...mid); for (const p of P) f ??= below(m, (mid[0] + pos[p]) / 2, (mid[1] + pos[p + 1]) / 2, (mid[2] + pos[p + 2]) / 2); if (f) break;
    }
    const at = f && [...V].map((v) => [v, f.u[0] * pos[v * 3] + f.u[1] * pos[v * 3 + 2] + f.u0, f.v[0] * pos[v * 3] + f.v[1] * pos[v * 3 + 2] + f.v0]), fits = at?.every(([, u, v]) => Math.abs(u) < F.U0 - 1 && v > 0.01 - F.V0 && v < 127.9 - F.V0);
    if (fits) { for (const [k, u, v] of at) { uv[k * 2] = u; uv[k * 2 + 1] = v; } done.laid += part.length; } else { const t = f ? [f.u[0], 0, f.u[1]] : house; for (const v of V) turn(v, t); done.turned += part.length; }
  }
  return done;
}
