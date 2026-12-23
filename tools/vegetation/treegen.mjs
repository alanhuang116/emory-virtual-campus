// Tree architecture generator. Plain ES module: used by build.mjs (node) and by the dev pages (browser).
//
// A tree is a set of wood segments and a set of boughs (leaf cards, one whole branch end each).
//   1. crown envelope + clumpy density field → where foliage can live
//   2. trunk and scaffold limbs by species habit (excurrent leader, spreading limbs, vase, multi-stem)
//   3. space colonisation (Runions et al. 2007) connects every foliage point to the scaffold, which gives real branching angles
//   4. pipe model for thickness, matched to the trunk diameter that the species has at this height
//   5. light: optical depth through the finished foliage in 48 directions → occlusion, bent normal and sun transmission per card
// Units are metres, y up, trunk base at the origin.

export function rng(seed) { let a = (seed * 2654435761) >>> 0; const f = () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; f.u = (a0, b0) => a0 + (b0 - a0) * f(); f.g = (s) => { let x = 0; for (let i = 0; i < 6; i++) x += f(); return (x - 3) * 1.414 * s; }; return f; }
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mix = (a, b, t) => a + (b - a) * t, sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const norm = (v) => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; }, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const add = (a, b, s = 1) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s];
const rot = (v, k, a) => { const c = Math.cos(a), s = Math.sin(a), d = dot(k, v) * (1 - c), x = cross(k, v); return [v[0] * c + x[0] * s + k[0] * d, v[1] * c + x[1] * s + k[1] * d, v[2] * c + x[2] * s + k[2] * d]; };

function noise3(seed) {
  const h = (x, y, z) => { let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 2147483647) + Math.imul(seed, 1274126177); n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967295; };
  return (x, y, z) => {
    const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); let u = x - i, v = y - j, w = z - k; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w);
    const L = (a, b, t) => a + (b - a) * t; return L(L(L(h(i, j, k), h(i + 1, j, k), u), L(h(i, j + 1, k), h(i + 1, j + 1, k), u), v), L(L(h(i, j, k + 1), h(i + 1, j, k + 1), u), L(h(i, j + 1, k + 1), h(i + 1, j + 1, k + 1), u), v), w);
  };
}
const curve = (pts) => (t) => { if (t <= pts[0][0]) return pts[0][1]; for (let i = 1; i < pts.length; i++) if (t <= pts[i][0]) { const [a, x] = pts[i - 1], [b, y] = pts[i], s = (t - a) / (b - a); return x + (y - x) * (s * s * (3 - 2 * s)); } return pts[pts.length - 1][1]; };

/** Crown profiles: relative radius over relative crown height (0 = crown base, 1 = top). */
export const PROFILE = {
  dome: [[0, 0.62], [0.18, 0.92], [0.38, 1], [0.62, 0.88], [0.82, 0.62], [1, 0.16]],
  round: [[0, 0.45], [0.25, 0.88], [0.48, 1], [0.7, 0.86], [0.88, 0.55], [1, 0.12]],
  oval: [[0, 0.42], [0.22, 0.82], [0.45, 1], [0.7, 0.82], [0.88, 0.5], [1, 0.1]],
  forest: [[0, 0.34], [0.25, 0.7], [0.55, 1], [0.78, 0.86], [0.92, 0.55], [1, 0.15]],
  cone: [[0, 0.8], [0.12, 1], [0.35, 0.86], [0.6, 0.6], [0.82, 0.32], [1, 0.05]],
  column: [[0, 0.7], [0.15, 1], [0.5, 0.9], [0.78, 0.6], [1, 0.06]],
  pine: [[0, 0.5], [0.2, 0.86], [0.5, 1], [0.75, 0.86], [0.92, 0.55], [1, 0.2]],
  tier: [[0, 0.45], [0.3, 0.82], [0.62, 1], [0.84, 0.86], [1, 0.4]],
  vase: [[0, 0.22], [0.3, 0.52], [0.62, 0.92], [0.8, 1], [0.93, 0.72], [1, 0.3]],
};

export function makeTree(sp, seed) {
  const R = rng(seed), H = sp.H, card = sp.card, base = sp.base * H, crownH = H - base, prof = curve(PROFILE[sp.profile]), nz = noise3(seed), nz2 = noise3(seed + 77);
  const lobes = Array.from({ length: 5 }, (_, i) => [R.u(0, 6.28), i + 1, R.u(0.5, 1) / (i + 1)]);
  const envR = (t, phi) => { let s = 0; for (const [p, k, a] of lobes) s += a * Math.sin(k * phi + p + t * 2.3 * k); return sp.R * prof(t) * (1 + sp.lobes * s); };

  // 1. foliage points, evenly spread (dart throwing), denser near the light, with clumps and holes
  const pts = [], target = sp.K; { // volume estimate for the spacing
    let vol = 0; for (let i = 0; i < 40; i++) { const r = sp.R * prof((i + 0.5) / 40); vol += Math.PI * r * r * crownH / 40; } let dmin = Math.cbrt(vol / target) * 1.02, tries = 0;
    const off = card * 0.5;
    while (pts.length < target && tries < 4e5) {
      if (++tries % 9000 === 0) dmin *= 0.94;
      const y = base + R() * crownH, t = (y - base) / crownH, phi = R() * 6.2832, e = envR(t, phi), rr = Math.sqrt(R()) * e, rel = rr / Math.max(e, 0.01);
      const inR = Math.max(e - off * sp.reach, e * 0.35), topCut = H - off * 0.75; if (rr > inR || y > topCut) continue;
      const depth = Math.max(rel, sstep(0.55, 1, t)); if (R() > mix(sp.inner, 1, sstep(sp.shell, 0.95, depth))) continue;
      const x = Math.cos(phi) * rr, z = Math.sin(phi) * rr, f = sp.clump; if (nz(x * f, y * f * sp.layer, z * f) * 0.7 + nz2(x * f * 2.1, y * f * 2.1 * sp.layer, z * f * 2.1) * 0.3 < sp.holes) continue;
      let ok = true; for (const q of pts) { const dx = q[0] - x, dy = (q[1] - y) * sp.layer, dz = q[2] - z; if (dx * dx + dy * dy + dz * dz < dmin * dmin) { ok = false; break; } } if (ok) pts.push([x, y, z]);
    }
  }

  // 2. scaffold
  const P = [], par = [], D = [], step = sp.step ?? clamp(H * 0.022, 0.22, 0.55); const node = (p, q, d) => { P.push(p); par.push(q); D.push(d); return P.length - 1; };
  const swayA = R.u(0, 6.28), swayB = R.u(0, 6.28), sway = sp.sway * H;
  const stems = sp.stems ?? 1, trunkIds = [];
  for (let s = 0; s < stems; s++) {
    const az = (s / stems) * 6.283 + R.u(-0.4, 0.4), leanOut = stems > 1 ? R.u(0.16, 0.34) : 0, top = base + crownH * (stems > 1 ? R.u(0.55, 0.8) : sp.leader), n = Math.max(4, Math.round((top + 0.5) / step)); let q = -1; const ids = [], off = stems > 1 ? 0.12 : 0;
    for (let i = 0; i <= n; i++) {
      const y = -0.5 + (top + 0.5) * (i / n), h = Math.max(y, 0) / H, k = Math.max(0, y) * leanOut * (1 - 0.35 * h), w = sway * h * (stems > 1 ? 0.5 : 1);
      const p = [Math.sin(swayA + h * 4.1) * w - Math.sin(swayA) * w + Math.cos(az) * (off + k) + nz(y * 0.4, s, 3) * w * 0.4, y, Math.cos(swayB + h * 3.3) * w - Math.cos(swayB) * w + Math.sin(az) * (off + k)]; q = node(p, q, [0, 1, 0]); ids.push(q);
    }
    trunkIds.push(ids);
  }
  // limbs: azimuth by golden angle, angle and length by habit
  const L = sp.limbs; let phi = R.u(0, 6.28);
  for (let i = 0; i < L.n; i++) {
    const ids = trunkIds[i % stems], f = L.from + (L.to - L.from) * ((i + R.u(0.15, 0.85)) / L.n), y0 = base * (L.low ?? 0.92) + (f * crownH), id = ids.reduce((b, c) => (Math.abs(P[c][1] - y0) < Math.abs(P[b][1] - y0) ? c : b), ids[0]); phi += L.whorl ? 6.283 / L.whorl + (i % L.whorl === 0 ? 0.7 : 0) + R.g(0.14) : 2.39996 + R.g(0.28);
    const t = clamp((P[id][1] - base) / crownH, 0, 1), el0 = mix(L.el[0], L.el[1], L.fan ? ((i + 0.5) / L.n) ** L.fan : t) + R.g(6), reach = envR(clamp(t + 0.12 * L.rise, 0, 1), phi) * R.u(0.6, 0.92) - card * 0.4; if (reach < step * 1.5) continue;
    let d = [Math.cos(phi) * Math.cos(el0 * 0.01745), Math.sin(el0 * 0.01745), Math.sin(phi) * Math.cos(el0 * 0.01745)], p = P[id], q = id; const n = Math.max(2, Math.round(reach / Math.max(0.35, Math.hypot(d[0], d[2])) / step)), side = R.g(1), bend = L.bend;
    for (let j = 0; j < Math.min(n, 60); j++) {
      const s = j / n; d = norm([d[0] + R.g(sp.gnarl) + Math.cos(phi + 1.57) * side * 0.02, d[1] + R.g(sp.gnarl * 0.8) + bend * (s < 0.4 ? L.sag ?? 0 : 1) * 0.055, d[2] + R.g(sp.gnarl) + Math.sin(phi + 1.57) * side * 0.02]); p = add(p, d, step);
      const tt = (p[1] - base) / crownH; if (tt > 0.96 || Math.hypot(p[0], p[2]) > envR(clamp(tt, 0, 1), Math.atan2(p[2], p[0])) - card * 0.45) break; q = node(p, q, d);
    }
  }

  // 3. colonisation: every foliage point pulls the nearest shoot toward itself until it is reached
  const live = pts.map((p) => ({ p, near: -1, d2: 1e9 })), tipOf = []; let scanned = 0; const kill = Math.max(step * 1.35, 0.42), K2 = kill * kill, seedCount = P.length;
  for (let it = 0; it < 400 && live.length; it++) {
    for (const a of live) for (let i = scanned; i < P.length; i++) { const q = P[i]; if (i < seedCount && q[1] < base * 0.82) continue; const dx = a.p[0] - q[0], dy = a.p[1] - q[1], dz = a.p[2] - q[2]; let d2 = dx * dx + dy * dy + dz * dz; const dd = dx * D[i][0] + dy * D[i][1] + dz * D[i][2]; if (dd < 0) d2 *= 1.9; if (dy < 0) d2 *= 1.25; if (d2 < a.d2) { a.d2 = d2; a.near = i; } }
    scanned = P.length; const pull = new Map(); let left = 0;
    for (const a of live) {
      const q = P[a.near], v = [a.p[0] - q[0], a.p[1] - q[1], a.p[2] - q[2]], l = Math.hypot(...v);
      if (l * l < K2) { tipOf.push({ p: a.p, id: node(a.p, a.near, norm(l > 0.02 ? v : D[a.near])) }); continue; }
      live[left++] = a; const e = pull.get(a.near) ?? [0, 0, 0, 0]; e[0] += v[0] / l; e[1] += v[1] / l; e[2] += v[2] / l; e[3]++; pull.set(a.near, e);
    }
    live.length = left; scanned = Math.min(scanned, P.length); const grown = P.length;
    for (const [i, e] of pull) { const d = norm([e[0] / e[3] + D[i][0] * sp.inertia + R.g(0.05), e[1] / e[3] + D[i][1] * sp.inertia + sp.lift + R.g(0.05), e[2] / e[3] + D[i][2] * sp.inertia + R.g(0.05)]); node(add(P[i], d, step), i, d); }
    if (P.length > 14000) break; void grown;
    // points added as tips this round must not attract: they are skipped because distance to them only shortens paths
  }

  // 4. keep what carries foliage, thickness by the pipe model
  const N = P.length, kids = Array.from({ length: N }, () => []); for (let i = 0; i < N; i++) if (par[i] >= 0) kids[par[i]].push(i); const cnt = new Int32Array(N); for (const t of tipOf) cnt[t.id] = 1; for (let i = N - 1; i > 0; i--) if (par[i] >= 0) cnt[par[i]] += cnt[i];
  // children always have larger indices than parents, so one backward sweep is enough
  const order = Array.from({ length: N }, (_, i) => i), rTip = sp.tip ?? 0.011, rTrunk = sp.dbh / 2, ex = Math.log(Math.max(tipOf.length / stems, 2)) / Math.log(rTrunk / rTip); const rad = new Float32Array(N); for (const i of order) rad[i] = rTip * Math.pow(Math.max(cnt[i], 0.5), 1 / ex);
  if (sp.stout) { const T = Math.max(tipOf.length / stems, 2), lT = Math.log(T), p1 = Math.log(rTrunk / rTip) / lT; for (const i of order) { const l = Math.log(T / Math.max(cnt[i], 0.5)); rad[i] = rTrunk * Math.exp(-l * mix(sp.stout, p1, clamp(l / lT, 0, 1))); } }
  // a limb keeps its line where a side shoot leaves it: smooth every node between its parent and the child that carries on
  const lead = new Int32Array(N).fill(-1); for (let i = 0; i < N; i++) { let bs = -1; for (const x of kids[i]) if (cnt[x]) { const s = cnt[x] * (0.55 + 0.45 * Math.max(0, dot(D[x], D[i]))); if (s > bs) { bs = s; lead[i] = x; } } }
  for (let pass = 0; pass < (sp.smooth ?? 4); pass++) for (let i = N - 1; i > 0; i--) { const q = par[i], k = lead[i]; if (q < 0 || !cnt[i] || k < 0) continue; const a = P[q], b = P[k], w = 0.45; P[i] = [mix(P[i][0], (a[0] + b[0]) / 2, w), mix(P[i][1], (a[1] + b[1]) / 2, w), mix(P[i][2], (a[2] + b[2]) / 2, w)]; }

  // Branches wander: a smooth random displacement of space, strong for thin wood, leaves everything connected
  const wx = noise3(seed + 201), wy = noise3(seed + 202), wz = noise3(seed + 203), big = Math.min(1, H / 18), warp = (p, a) => { const f = 0.62 / big, g = 1.7 / big, u = p[0], v = p[1], w = p[2], o = (n) => (n(u * f, v * f, w * f) - 0.5) * 1.0 + (n(u * g + 9, v * g, w * g) - 0.5) * 0.42; return [u + o(wx) * a, v + o(wy) * a * 0.8, w + o(wz) * a]; };
  for (let i = 0; i < N; i++) if (cnt[i]) P[i] = warp(P[i], sp.wander * big * (1 - sstep(0.05, 0.3, rad[i] / rTrunk * 0.4)) * sstep(0, base * 0.6 + 0.5, P[i][1])); for (const t of tipOf) t.p = P[t.id];

  // chains: follow the thicker, straighter child
  const chains = [], stack = trunkIds.map((ids) => [ids[0], -1, 0]);
  while (stack.length) {
    const [start, from, lvl] = stack.pop(); const c = from >= 0 ? [from] : []; let i = start;
    for (;;) { c.push(i); const k = kids[i].filter((x) => cnt[x]); if (!k.length) break; const pd = c.length > 1 ? norm(add(P[i], P[c[c.length - 2]], -1)) : D[i]; let best = k[0], bs = -1; for (const x of k) { const s = cnt[x] * (0.55 + 0.45 * dot(norm(add(P[x], P[i], -1)), pd)); if (s > bs) { bs = s; best = x; } } for (const x of k) if (x !== best) stack.push([x, i, lvl + 1]); i = best; }
    if (c.length > 1) chains.push({ ids: c, lvl, side: from >= 0 });
  }
  // decimate each chain to the bends that matter
  const segs = []; for (const ch of chains) {
    const c = ch.ids, r1 = rad[c[Math.min(1, c.length - 1)]], keep = [0]; let turn = 0, len = 0;
    for (let i = 1; i < c.length - 1; i++) { const a = norm(add(P[c[i]], P[c[i - 1]], -1)), b = norm(add(P[c[i + 1]], P[c[i]], -1)); turn += Math.acos(clamp(dot(a, b), -1, 1)); len += Math.hypot(...add(P[c[i]], P[c[i - 1]], -1)); const thin = sp.stout && r1 < 0.03, lim = thin ? 1.1 : r1 > 0.1 ? 0.2 : r1 > 0.035 ? 0.3 : 0.42; if (turn > lim || len > (thin ? 6 : 3.2 + r1 * 8) || (ch.lvl === 0 && P[c[i]][1] < 1.6 && len > 0.35) || (sp.stout && ch.lvl === 0 && rad[c[i + 1]] < rad[c[i]] * 0.95) || (sp.stout && ch.side && ch.lvl === 1 && i === 3 && r1 > 0.05) || (sp.stout && rad[c[i]] < 0.05 && kids[c[i]].filter((x) => cnt[x]).length > 1)) { keep.push(i); turn = 0; len = 0; } }
    keep.push(c.length - 1); const phase = R(), v0 = R.u(0, 3); let v = v0;
    const T = keep.map((k, j) => { const a = c[keep[Math.max(j - 1, 0)]], b = c[keep[Math.min(j + 1, keep.length - 1)]]; return norm(add(P[b], P[a], -1)); });
    for (let j = 0; j + 1 < keep.length; j++) {
      const a = c[keep[j]], b = c[keep[j + 1]], l = Math.hypot(...add(P[b], P[a], -1)); const collar = sp.stout && ch.lvl === 1 && r1 > 0.05 ? 1.55 : 1.12; let ra = j === 0 && ch.side ? Math.min(rad[c[1]] * collar, rad[a] * 0.9) : rad[a], rb = rad[b];
      segs.push({ a: P[a], b: P[b], ra, rb, ta: j === 0 && ch.side ? norm(add(P[b], P[a], -1)) : T[j], tb: T[j + 1], va: v, vb: v + l, lvl: ch.lvl, stem: ch.lvl === 0 || (!!sp.stout && ch.lvl === 1 && Math.min(P[a][1], P[b][1]) < base * 1.3), phase, big: r1, vert: Math.abs(T[0][1]) > 0.8 ? 1 : 0 }); v += l;
    }
  }

  // 5. boughs
  const O = sp.orient, cards = tipOf.map((t) => {
    const p = t.p, d0 = norm(add(p, P[par[t.id]], -1)), cy = base + crownH * 0.42, out = norm([p[0], (p[1] - cy) * 0.55, p[2]]), up = [0, 1, 0]; let d = norm([d0[0] * O.along + out[0] * O.out + R.g(O.jit), d0[1] * O.along + out[1] * O.out + O.up + R.g(O.jit), d0[2] * O.along + out[2] * O.out + R.g(O.jit)]);
    if (O.flat) d = norm([d[0], d[1] * (1 - O.flat), d[2]]); let n = add(up, out, O.face); n = add(n, d, -dot(n, d)); if (Math.hypot(...n) < 0.05) n = cross(d, [1, 0, 0]); n = rot(norm(n), d, R.g(O.roll * 0.01745) + (R() < 0.5 ? 0 : 0));
    const size = card * R.u(0.84, 1.16); return { p: add(p, d, -0.06 * size), d, n, size, v: R() < 0.5 ? 0 : 1, flip: R() < 0.5 ? 1 : 0, rnd: R() };
  });
  const tree = { sp, segs, cards, H, base, crownH }; fitExtents(tree); light(tree, R); return tree;
}

/** Scale so that the visible crown matches the nominal height and radius exactly; instances are then scaled to the lidar values. */
function fitExtents(T) {
  let top = 0; const rs = []; for (const c of T.cards) { const tip = add(c.p, c.d, c.size * 0.9), s = cross(c.d, c.n), w = c.size * 0.3; for (const q of [tip, add(add(c.p, c.d, c.size * 0.55), s, w), add(add(c.p, c.d, c.size * 0.55), s, -w)]) { top = Math.max(top, q[1]); rs.push(Math.hypot(q[0], q[2])); } }
  rs.sort((a, b) => a - b); const r = rs[Math.floor(rs.length * 0.94)] || 1, sy = T.sp.H / top, sx = T.sp.R / r; T.fit = [sx, sy];
  const S = (p) => { p[0] *= sx; p[1] *= sy; p[2] *= sx; }, done = new Set(); for (const s of T.segs) for (const p of [s.a, s.b]) if (!done.has(p)) { done.add(p); S(p); } for (const c of T.cards) { S(c.p); c.size *= Math.sqrt(sx * sy) * 0.5 + 0.5; }
}

const DIRS = Array.from({ length: 48 }, (_, i) => { const y = 1 - (2 * i + 1) / 48, r = Math.sqrt(1 - y * y), a = i * 2.39996; return [Math.cos(a) * r, y, Math.sin(a) * r]; });

/** Optical depth through the finished foliage: occlusion, bent normal, and tau(l) ≈ t0 − t1·dot(bent, l) for the sun. */
export function light(T) {
  const vs = T.sp.vox ?? clamp(T.sp.R / 24, 0.28, 0.42), m = T.sp.R + (T.sp.vox ? 0.5 : 1.5), nx = Math.ceil((2 * m) / vs), ny = Math.ceil((T.sp.H + 2) / vs), g = new Float32Array(nx * ny * nx), at = (x, y, z) => { const i = ((x + m) / vs) | 0, j = (y / vs) | 0, k = ((z + m) / vs) | 0; return i < 0 || j < 0 || k < 0 || i >= nx || j >= ny || k >= nx ? 0 : g[(j * nx + k) * nx + i]; };
  // a bough is about a fifth as thick as it is long: three layers of leaves, fine enough that its own top shades its own underside
  const cover = T.sp.cover ?? 0.6; for (const c of T.cards) { const s = cross(c.d, c.n), S = Math.min(10, Math.ceil(c.size / vs) + 1), dep = (c.size * c.size * cover) / (S * S * 3) / (vs * vs * vs); for (let l = -1; l < 2; l++) for (let i = 0; i < S; i++) for (let j = 0; j < S; j++) { const q = add(add(add(c.p, c.d, c.size * (i + 0.5) / S), s, c.size * ((j + 0.5) / S - 0.5) * 0.9), c.n, l * 0.09 * c.size), ix = ((q[0] + m) / vs) | 0, iy = (q[1] / vs) | 0, iz = ((q[2] + m) / vs) | 0; if (ix >= 0 && iy >= 0 && iz >= 0 && ix < nx && iy < ny && iz < nx) g[(iy * nx + iz) * nx + ix] += dep; } }
  const G = 0.5 * (T.sp.sigma ?? 1.05), trace = (p, d) => { let t = 0, s = vs * 0.6; for (; s < 26; s += vs) { const x = p[0] + d[0] * s, y = p[1] + d[1] * s, z = p[2] + d[2] * s; if (y > T.sp.H + 1 || y < 0 || Math.abs(x) > m || Math.abs(z) > m) break; t += at(x, y, z) * vs; } return t * G; };
  const probe = (p) => { let vis = 0, w = 0, low = 0, wl = 0, side = 0, ws = 0, b = [0, 0, 0], tm = 0; const ts = DIRS.map((d) => { const t = trace(p, d), v = Math.exp(-t), k = d[1] > -0.25 ? 1 : 0.35; if (d[1] > 0) { vis += v * (0.35 + 0.65 * d[1]); w += 0.35 + 0.65 * d[1]; const h = Math.sqrt(1 - d[1] * d[1]); side += v * h; ws += h; } else { low += v; wl++; } b = add(b, d, v * k); tm += t; return t; }); b = norm(add(b, [0, 1, 0], 0.4)); tm /= DIRS.length; let sxy = 0, sxx = 0; DIRS.forEach((d, i) => { const x = dot(b, d); sxy += x * (ts[i] - tm); sxx += x * x; }); return { ao: 0.9 * vis / w + 0.1 * low / wl, wood: side / ws, b, t0: tm, t1: Math.max(0, -sxy / sxx) }; };
  for (const c of T.cards) { const a = probe(add(c.p, c.d, c.size * 0.12)), b = probe(add(c.p, c.d, c.size * 0.8)); c.ao0 = a.ao; c.ao1 = b.ao; c.bent = norm(add(a.b, b.b, 1.4)); c.t0 = a.t0; c.t1 = b.t0; c.amp = (a.t1 + b.t1) / 2; }
  for (const s of T.segs) { s.aoa = probe(s.a[1] < 0 ? [s.a[0], 0.05, s.a[2]] : s.a).wood; s.aob = probe(s.b).wood; }
}
