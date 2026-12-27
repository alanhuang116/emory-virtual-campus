import { EVERY, poleAt, ROPE, ropeAt, type Air, type Sheet } from './rig.ts';

/**
 * Flags on a halyard, as cloth in moving air. Nothing in here knows of a page or of three.js: it runs in a worker (flags.worker.ts) and, where there is none, in the page itself with a wider net.
 *
 * Threads hardly stretch. Every thread is therefore solved as a whole, as a chain (a tridiagonal system), lengthwise and crosswise in turn, not knot by knot: a few small steps a picture are enough for a flag that does not look like rubber.
 *
 * What makes a flag look like one is the air. It presses on the cloth as on a plate and rubs along it, and it has to get out of the way: the air that a wave of a metre and a half moves on both sides weighs three times as much as the nylon. This
 * weight is there only across the cloth, and gravity does not pull at it. And the stream has to follow every bend, so it pushes the bends outwards like water in a loose hose. Here that is a layer of air which slides along the cloth with the wind
 * and shares its movement with it wherever the cloth faces another way than a moment ago. That is why a flag flaps in the steadiest wind, why its waves run towards the fly at two thirds of the wind's speed, and why they grow on their way.
 */

const RHO = 1.2, GRAVITY = 9.81;
/** Nylon, kg/m²; the canvas band with its seam and the fourfold hem of the fly, kg/m; hook, knot and the rope next to it, kg. */
const CLOTH = 0.165, HEAD = 0.14, HEM = 0.016, HOOK = 0.09;
/** Air that goes along with the cloth when it moves across itself, kg/m²: 2ρ/k for waves of a metre or so. */
const AIR = 0.48;
/** Pressure of the wind on cloth that it meets at a flat angle, and straight on; rubbing on both sides together. */
const GRAZE = 0.75, FULL = 1.2, SKIN = 0.032;
/** N/m: against being drawn askew, against being pushed together (threads give way long before the net can show it), against being pulled. */
const SHEAR = 24, PUSH = 160, PULL = 2.5e4, /** Seconds in which the friction between the threads eats up a change of shape. */ LAZY = 0.015;
/** Stiffness against bending, N m, of cloth, hem and canvas, and how fast it calms down, s. */
const BEND = 4.5e-4, BEND_HEM = 2.5e-3, BEND_HEAD = 1e-2, CALM = 0.012;
/** The rope: newton per share of its length, and how much shorter it is than the way it has to go: pulled tight by hand. */
const LINE = 3.5e4, TIGHT = 0.0045, /** Between two eyelets the canvas is a little longer than the rope. */ SLACK = 0.984;
/** Two layers of cloth keep this far from each other, and are watched from this distance on, in meshes of the net. */
const APART = 0.72, NEAR = 1.4;
/** Eddies of the wind, from forty metres down to half a metre: waves that drift along with it. */
const EDDIES = 18;
/** Buckets for knots by place. */
const HASH = 4096;

interface Net extends Sheet { /** Its first knot, knots in a row, length of a mesh along the fly and up the hoist. */ first: number; row: number; a: number; b: number }

export class Cloth {
  readonly nets: Net[] = []; /** Knots of all flags. */ readonly n: number;
  /** Three numbers for each knot: where it is (metres from the foot of the pole), how fast it moves, where it was; across the cloth; the forces, the wind there; and how the layer of air at the cloth moves: along it like the wind, across it like the cloth. */
  readonly x: Float64Array; readonly v: Float64Array; private p: Float64Array; readonly nor: Float64Array; private f: Float64Array; private air: Float64Array; private lay: Float64Array;
  /** Mass and one over it, area, share of the air that cannot escape round an edge, share of the air in the weight across the cloth, and how much faster across the cloth the air is than the cloth. */
  private m: Float64Array; private im: Float64Array; private area: Float64Array; private rim: Float64Array; private be: Float64Array; private conv: Float64Array;
  private D = new Float64Array(3 * 128); private C = new Float64Array(128); private A = new Float64Array(128); private O = new Float64Array(128); private S0 = new Float64Array(128); private S1 = new Float64Array(128);
  private pairs = new Int32Array(2 * 24000); private pairN = 0; /** Knots with a thread that is pulled far too long: something holds them. And for how many sixtieths of a second nothing may hold them. */ private caught: Uint8Array; private loose: Uint8Array; private head = new Int32Array(HASH); private next: Int32Array; private cell: Int32Array; private sheetOf: Uint8Array; private col: Uint16Array; private rowOf: Uint16Array;
  /** Wheel, upper and lower eyelet of each flag, cleat; and the length of the rope between them. */
  private line: number[] = []; private long: number[] = [];
  time = 0; private k = new Float64Array(EDDIES * 3); private e = new Float64Array(EDDIES * 3); private ph = new Float64Array(EDDIES); private om = new Float64Array(EDDIES); private slow: number[]; private wet = 0;

  /** `steps`: small steps in a sixtieth of a second. */
  constructor(sheets: readonly Sheet[], private steps = 6, random: () => number = Math.random) {
    let n = 0; for (const s of sheets) { this.nets.push({ ...s, first: n, row: s.nu + 1, a: s.w / s.nu, b: s.h / s.nv }); n += (s.nu + 1) * (s.nv + 1); }
    this.n = n; const three = () => new Float64Array((n + 2) * 3), one = () => new Float64Array(n + 2); this.x = three(); this.v = three(); this.p = three(); this.nor = three(); this.f = three(); this.air = three(); this.lay = three(); this.m = one(); this.im = one(); this.area = one(); this.rim = one(); this.be = one(); this.conv = one();
    this.next = new Int32Array(n); this.caught = new Uint8Array(n); this.loose = new Uint8Array(n); this.cell = new Int32Array(n * 3); this.sheetOf = new Uint8Array(n); this.col = new Uint16Array(n); this.rowOf = new Uint16Array(n);
    this.nets.forEach((s, q) => { for (let r = 0; r <= s.nv; r++) for (let c = 0; c <= s.nu; c++) { const i = s.first + r * s.row + c; this.sheetOf[i] = q; this.col[i] = c; this.rowOf[i] = r; } });
    // von Kármán's spectrum, thinned out to a few waves; each is free of sources: it blows across its own direction
    let sum = 0; for (let i = 0; i < EDDIES; i++) {
      const l = 40 * (0.5 / 40) ** ((i + 0.6 * random()) / EDDIES), k = (2 * Math.PI) / l, y = (2 * random() - 1) * 0.55, t = 2 * Math.PI * random(), c = Math.sqrt(1 - y * y), dx = c * Math.cos(t), dz = c * Math.sin(t), g = (l / 40) ** (1 / 3) * (l > 20 ? 0.9 : 1);
      let ex = random() - 0.5, ey = (random() - 0.5) * 0.6, ez = random() - 0.5; const s = ex * dx + ey * y + ez * dz; ex -= s * dx; ey -= s * y; ez -= s * dz; const len = Math.hypot(ex, ey, ez) || 1;
      this.k.set([k * dx, k * y, k * dz], i * 3); this.e.set([(ex / len) * g, (ey / len) * g, (ez / len) * g], i * 3); this.ph[i] = 2 * Math.PI * random(); this.om[i] = (random() - 0.5) * 0.7 * k ** (2 / 3); sum += (g * g) / 2;
    }
    const norm = 1 / Math.sqrt(sum / 3); for (let i = 0; i < EDDIES * 3; i++) this.e[i] *= norm; // each of the three directions now has a spread of 1
    this.slow = [0, 1, 2, 3].map(() => random() * 100); this.weigh(0); this.rig();
  }

  /** Flags that have been flying for a while. */
  static blown(sheets: readonly Sheet[], steps: number, a: Air): Cloth { const c = new Cloth(sheets, steps); c.start(a); for (let t = 0; t < 3; t += EVERY) c.advance(EVERY, a); return c; }

  /** Rain hangs in the cloth and makes it heavier. */
  private weigh(wet: number): void {
    this.wet = wet; const s0 = CLOTH * (1 + 0.55 * wet), { m, im, be, area, rim } = this;
    for (const s of this.nets) for (let r = 0; r <= s.nv; r++) for (let c = 0; c <= s.nu; c++) {
      const i = s.first + r * s.row + c, ends = r === 0 || r === s.nv, ar = s.a * s.b * (c && c < s.nu ? 1 : 0.5) * (ends ? 0.5 : 1), long = s.b * (ends ? 0.5 : 1); let w = ar * s0; if (c === 0) w += HEAD * long; if (c === s.nu) w += HEM * long; if (ends) w += 0.004 * s.a;
      const out = Math.min((s.nu - c) * s.a, r * s.b, (s.nv - r) * s.b), e = Math.sqrt(Math.min(1, (out + 0.02) / 0.3)); let ma = AIR * e * ar; if (c === 0 && ends) { w += HOOK; ma = 0; } // near a free edge the air escapes round it
      m[i] = w; im[i] = 1 / w; area[i] = ar; rim[i] = 0.35 + 0.65 * e; be[i] = ma / (w + ma);
    }
  }
  /** Hangs the flags on the rope. */
  private rig(): void {
    const { n, x, line, long } = this, at = (i: number, y: number): void => { const r = ropeAt(y); x[i * 3] = r * Math.cos(ROPE.side); x[i * 3 + 1] = y; x[i * 3 + 2] = r * Math.sin(ROPE.side); };
    line.length = long.length = 0; at(n, ROPE.top); line.push(n); for (const s of this.nets) { const up = s.first + s.nv * s.row; at(up, s.top); at(s.first, s.top - s.h * SLACK); line.push(up, s.first); } at(n + 1, ROPE.foot); line.push(n + 1);
    for (let k = 1; k < line.length; k++) { const a = line[k - 1] * 3, b = line[k] * 3; long.push(Math.hypot(x[b] - x[a], x[b + 1] - x[a + 1], x[b + 2] - x[a + 2]) * (1 - TIGHT)); }
  }

  /** Spread out, as far down as this wind lets them hang, and a little wavy. */
  start(a: Air): void {
    const { x, v, p, n, air, lay } = this, W = Math.hypot(a.x, a.z), low = Math.atan2(5, W * W + 0.5), cu = Math.cos(low), su = Math.sin(low); this.rig(); this.time = 0; v.fill(0); this.weigh(a.wet);
    this.nets.forEach((s, q) => {
      const t = Math.atan2(a.z, a.x) + (q ? -0.3 : 0.3) * su, c = Math.cos(t), sn = Math.sin(t), hi = (s.first + s.nv * s.row) * 3, lo = s.first * 3, X = x[hi], Z = x[hi + 2], X1 = x[lo], Z1 = x[lo + 2];
      for (let r = 0; r <= s.nv; r++) for (let j = 0; j <= s.nu; j++) { if (j === 0 && (r === 0 || r === s.nv)) continue; const i = (s.first + r * s.row + j) * 3, k = r / s.nv, u = j * s.a * 0.985, w = 0.05 * Math.sin(u * 4.5 + r * 0.05) * (j / s.nu); x[i] = X1 + (X - X1) * k + u * cu * c - w * sn; x[i + 1] = s.top - s.h + r * s.b - u * su; x[i + 2] = Z1 + (Z - Z1) * k + u * cu * sn + w * c; }
    });
    p.set(x); for (let i = 0; i < n * 3; i += 3) { air[i] = lay[i] = a.x; air[i + 2] = lay[i + 2] = a.z; air[i + 1] = lay[i + 1] = 0; }
  }

  /** `dt` seconds further, at most a tenth. */
  advance(dt: number, a: Air): void {
    dt = Math.min(dt, 0.1); if (!(dt > 0)) return; if (Math.abs(a.wet - this.wet) > 0.02) this.weigh(a.wet);
    const n = Math.max(1, Math.round(dt * 60 * this.steps)), h = dt / n; this.blow(dt, a); for (let i = 0; i < n; i++) { if (i % this.steps === 0) this.meet(); this.step(h); }
    let sum = 0; for (let i = 0; i < this.n * 3; i += 7) sum += Math.abs(this.x[i]); if (!(sum < 20 * this.n)) this.start(a); // never seen, but nobody is to stand under a flag that has flown apart
  }

  /** The wind at every knot: the mean of this moment, gusts and lulls that take many seconds, and eddies that drift past. */
  private blow(dt: number, a: Air): void {
    const { k, e, ph, om, air, x, slow: s } = this, t = (this.time += dt), W = Math.hypot(a.x, a.z), low = 1 / (1 + (W / 3) ** 2);
    const g = Math.sin(t * 0.21 + s[0]) * 0.5 + Math.sin(t * 0.47 + s[1]) * 0.35 + Math.sin(t * 0.93 + s[2]) * 0.25, U = W * (1 + g * (0.16 + 0.12 * a.gust + 0.08 * low)), veer = (Math.sin(t * 0.13 + s[3]) * 0.6 + Math.sin(t * 0.37 + s[1]) * 0.4) * (0.1 + 0.25 * low), t0 = Math.atan2(a.z, a.x) + veer, ux = U * Math.cos(t0), uz = U * Math.sin(t0);
    const sigma = U * (0.13 + 0.09 * a.gust + 0.05 * low) + 0.05; for (let j = 0; j < EDDIES; j++) ph[j] = (ph[j] - (k[j * 3] * ux + k[j * 3 + 2] * uz) * dt + om[j] * U * 0.3 * dt) % (2 * Math.PI);
    const every = 4; for (const q of this.nets) { // worked out at every fourth knot, evenly mixed between them
      const { first, row, nu, nv } = q, cs = Math.ceil(nu / every), rs = Math.ceil(nv / every);
      for (let R = 0; R <= rs; R++) for (let K = 0; K <= cs; K++) { const i = (first + Math.min(nv, R * every) * row + Math.min(nu, K * every)) * 3; let vx = 0, vy = 0, vz = 0; for (let j = 0, l = 0; j < EDDIES; j++, l += 3) { const w = Math.cos(k[l] * x[i] + k[l + 1] * x[i + 1] + k[l + 2] * x[i + 2] + ph[j]); vx += e[l] * w; vy += e[l + 1] * w; vz += e[l + 2] * w; } air[i] = ux + sigma * vx; air[i + 1] = sigma * 0.7 * vy; air[i + 2] = uz + sigma * vz; }
      for (let R = 0; R <= rs; R++) for (let K = 0; K < cs; K++) this.mix(first + Math.min(nv, R * every) * row + K * every, 1, Math.min(every, nu - K * every));
      for (let R = 0; R < rs; R++) for (let c = 0; c <= nu; c++) this.mix(first + R * every * row + c, row, Math.min(every, nv - R * every));
    }
  }
  private mix(i: number, step: number, m: number): void { const { air } = this, a = i * 3, s = step * 3, b = a + m * s; for (let j = 1, o = a + s; j < m; j++, o += s) { const w = j / m; air[o] = air[a] + (air[b] - air[a]) * w; air[o + 1] = air[a + 1] + (air[b + 1] - air[a + 1]) * w; air[o + 2] = air[a + 2] + (air[b + 2] - air[a + 2]) * w; } }

  private step(h: number): void {
    const { x, v, p, nets, n } = this, pull = 1 / (h * h), h1 = 1 / h; this.face(); this.f.fill(0);
    for (const { first, row, nu, nv, a, b } of nets) {
      const u3 = 1 / (a * a * a), v3 = 1 / (b * b * b), most = (0.01 * CLOTH * a * b) / h, bend = (o: number, s: number, m: number, k: number, top: number): void => this.stiff(o * 3, s * 3, m, k, Math.min(k * CALM, top));
      for (let r = 0; r <= nv; r++) bend(first + r * row, 1, nu, BEND * b * u3, most); for (let c = 1; c < nu; c++) bend(first + c, row, nv, BEND * a * v3, most); bend(first, row, nv, BEND_HEAD * v3, (0.02 * HEAD * b) / h); bend(first + nu, row, nv, BEND_HEM * v3, most);
    }
    this.slide(h); this.drive(h);
    // The diagonals first, then the threads: whoever comes last is right, and threads do not stretch.
    for (const { first, row, nu, nv, a, b } of nets) {
      const ta = (pull * a) / (PULL * b), tb = (pull * b) / (PULL * a), sa = (pull * a) / (PUSH * b), sb = (pull * b) / (PUSH * a), l0 = Math.sqrt(a * a + b * b), soft = pull / SHEAR, lazy = LAZY / h;
      for (let r = 0; r < nv; r++) for (let c = 0, i = first + r * row; c < nu; c++, i++) { this.cross(i, i + row + 1, l0, soft, lazy); this.cross(i + 1, i + row, l0, soft, lazy); }
      for (let c = nu; c >= 0; c--) this.thread(first + c, row, nv, b, tb, c ? sb : tb); for (let r = 0; r <= nv; r++) this.thread(first + r * row, 1, nu, a, ta, sa);
    }
    this.haul(pull); this.tether(); this.touch(h); this.post();
    for (let i = 0; i < n * 3; i++) v[i] = (x[i] - p[i]) * h1; this.rubbed(); this.carry();
  }

  /** Which way the cloth faces. */
  private face(): void {
    const { x, nor } = this;
    for (const { first, row, nu, nv } of this.nets) for (let r = 0; r <= nv; r++) {
      const up = r < nv ? row * 3 : 0, down = r ? row * 3 : 0;
      for (let c = 0, o = (first + r * row) * 3; c <= nu; c++, o += 3) {
        const l = c ? o - 3 : o, q = c < nu ? o + 3 : o, d = o - down, u = o + up, ax = x[q] - x[l], ay = x[q + 1] - x[l + 1], az = x[q + 2] - x[l + 2], bx = x[u] - x[d], by = x[u + 1] - x[d + 1], bz = x[u + 2] - x[d + 2];
        const nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx, k = 1 / (Math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9); nor[o] = nx * k; nor[o + 1] = ny * k; nor[o + 2] = nz * k;
      }
    }
  }

  /** Stiffness k of one thread of n pieces against bending, with the inner friction c that keeps small creases from trembling. */
  private stiff(o: number, s: number, n: number, k: number, c: number): void {
    const { x, v, f } = this; let ax = 0, ay = 0, az = 0, bx = 0, by = 0, bz = 0; // how far it is bent at the last knot, and at this one
    for (let i = 0; i <= n; i++, o += s) {
      let qx = 0, qy = 0, qz = 0; if (i < n - 1) { const q = o + s, u = q + s; qx = k * (x[o] - 2 * x[q] + x[u]) + c * (v[o] - 2 * v[q] + v[u]); qy = k * (x[o + 1] - 2 * x[q + 1] + x[u + 1]) + c * (v[o + 1] - 2 * v[q + 1] + v[u + 1]); qz = k * (x[o + 2] - 2 * x[q + 2] + x[u + 2]) + c * (v[o + 2] - 2 * v[q + 2] + v[u + 2]); }
      f[o] += 2 * bx - ax - qx; f[o + 1] += 2 * by - ay - qy; f[o + 2] += 2 * bz - az - qz; ax = bx; ay = by; az = bz; bx = qx; by = qy; bz = qz;
    }
  }

  /** The layer of air has slid on by a little since the last step and now meets cloth that faces another way, or moves otherwise: how much faster across the cloth is it than the cloth? */
  private slide(h: number): void {
    const { x, v, nor, air, lay, conv } = this;
    for (const { first, row, nu, nv, a, b } of this.nets) {
      const ka = h / (2 * a * a), kb = h / (2 * b * b);
      for (let r = 0; r <= nv; r++) {
        const up = r < nv ? row * 3 : 0, down = r ? row * 3 : 0;
        for (let c = 0, i = first + r * row, o = i * 3; c <= nu; c++, i++, o += 3) {
          const l = c ? o - 3 : o, q = c < nu ? o + 3 : o, d = o - down, u = o + up, nx = nor[o], ny = nor[o + 1], nz = nor[o + 2], vx = v[o], vy = v[o + 1], vz = v[o + 2]; let wx = air[o] - vx, wy = air[o + 1] - vy, wz = air[o + 2] - vz; const w = wx * nx + wy * ny + wz * nz; wx -= w * nx; wy -= w * ny; wz -= w * nz;
          let ua = (wx * (x[q] - x[l]) + wy * (x[q + 1] - x[l + 1]) + wz * (x[q + 2] - x[l + 2])) * ka, ub = (wx * (x[u] - x[d]) + wy * (x[u + 1] - x[d + 1]) + wz * (x[u + 2] - x[d + 2])) * kb; ua = ua > 0.9 ? 0.9 : ua < -0.9 ? -0.9 : ua; ub = ub > 0.9 ? 0.9 : ub < -0.9 ? -0.9 : ub;
          const al = 0.5 * ua * (ua + 1), aq = 0.5 * ua * (ua - 1), bl = 0.5 * ub * (ub + 1), bq = 0.5 * ub * (ub - 1), mid = 1 - ua * ua - ub * ub;
          conv[i] = (mid * lay[o] + al * lay[l] + aq * lay[q] + bl * lay[d] + bq * lay[u] - vx) * nx + (mid * lay[o + 1] + al * lay[l + 1] + aq * lay[q + 1] + bl * lay[d + 1] + bq * lay[u + 1] - vy) * ny + (mid * lay[o + 2] + al * lay[l + 2] + aq * lay[q + 2] + bl * lay[d + 2] + bq * lay[u + 2] - vz) * nz;
        }
      }
      for (let r = 0; r <= nv; r++) { this.even(first + r * row, 1, nu); this.even(first + r * row, 1, nu); } for (let c = 0; c <= nu; c++) this.even(first + c, row, nv); // short waves move less air than long ones
    }
  }
  private even(i: number, s: number, n: number): void { const { conv } = this; let was = conv[i]; for (let c = 0; c <= n; c++, i += s) { const now = conv[i]; conv[i] = 0.25 * (was + (c < n ? conv[i + s] : now)) + 0.5 * now; was = now; } }

  /** All forces, and one step on. */
  private drive(h: number): void {
    const { x, v, p, nor, f, air, m, im, area, rim, be, conv, n } = this, h1 = 1 / h;
    for (let i = 0, o = 0; i < n; i++, o += 3) {
      const nx = nor[o], ny = nor[o + 1], nz = nor[o + 2]; let wx = air[o] - v[o], wy = air[o + 1] - v[o + 1], wz = air[o + 2] - v[o + 2]; const w = Math.sqrt(wx * wx + wy * wy + wz * wz) + 1e-6, wn = wx * nx + wy * ny + wz * nz, b = be[i]; wx -= wn * nx; wy -= wn * ny; wz -= wn * nz;
      const q = area[i] * 0.5 * RHO * w, push = q * wn * (GRAZE + ((FULL - GRAZE) * Math.abs(wn)) / w) * rim[i] + ((m[i] * b) / (1 - b)) * conv[i] * h1, rub = q * SKIN;
      let fx = f[o] + rub * wx + push * nx, fy = f[o + 1] + rub * wy + push * ny - m[i] * GRAVITY, fz = f[o + 2] + rub * wz + push * nz; const fn = (fx * nx + fy * ny + fz * nz) * b, k = h * im[i]; fx -= fn * nx; fy -= fn * ny; fz -= fn * nz;
      p[o] = x[o]; p[o + 1] = x[o + 1]; p[o + 2] = x[o + 2]; x[o] += h * (v[o] + k * fx); x[o + 1] += h * (v[o + 1] + k * fy); x[o + 2] += h * (v[o + 2] + k * fz);
    }
  }
  /** What the layer of air does after this step: along the cloth it moves like the wind, across it like the cloth. */
  private carry(): void { const { nor, air, v, lay, n } = this; for (let o = 0; o < n * 3; o += 3) { const nx = nor[o], ny = nor[o + 1], nz = nor[o + 2], w = (air[o] - v[o]) * nx + (air[o + 1] - v[o + 1]) * ny + (air[o + 2] - v[o + 2]) * nz; lay[o] = air[o] - w * nx; lay[o + 1] = air[o + 1] - w * ny; lay[o + 2] = air[o + 2] - w * nz; } }

  /** One thread of n pieces from knot `first` on, `step` apart, as a chain: `rest` long each, stiff when pulled, yielding when pushed (both as 1 / (stiffness h²)). */
  private thread(first: number, step: number, n: number, rest: number, stiff: number, yielding: number): void {
    const { x, nor, im, be, D, C, A, O, S0, S1, caught } = this, s3 = step * 3, far = rest * 0.14;
    for (let i = 0, a = 0, k = first * 3, j = first; i < n; i++, a += 3, k += s3, j += step) {
      const q = k + s3; let ex = x[q] - x[k], ey = x[q + 1] - x[k + 1], ez = x[q + 2] - x[k + 2]; const l = Math.sqrt(ex * ex + ey * ey + ez * ez) + 1e-12, c = l - rest, g = 1 / l; ex *= g; ey *= g; ez *= g; D[a] = ex; D[a + 1] = ey; D[a + 2] = ez;
      const s0 = nor[k] * ex + nor[k + 1] * ey + nor[k + 2] * ez, s1 = nor[q] * ex + nor[q + 1] * ey + nor[q + 2] * ez; S0[i] = s0; S1[i] = s1; C[i] = -c; A[i] = im[j] * (1 - be[j] * s0 * s0) + im[j + step] * (1 - be[j + step] * s1 * s1) + (c > 0 ? stiff : yielding); if (c > far) caught[j] = caught[j + step] = 1;
    }
    for (let i = 0, a = 0, j = first + step; i < n - 1; i++, a += 3, j += step) O[i] = -im[j] * (D[a] * D[a + 3] + D[a + 1] * D[a + 4] + D[a + 2] * D[a + 5] - be[j] * S1[i] * S0[i + 1]);
    for (let i = 1; i < n; i++) { const w = O[i - 1] / A[i - 1]; A[i] -= w * O[i - 1]; C[i] -= w * C[i - 1]; }
    C[n - 1] /= A[n - 1]; for (let i = n - 2; i >= 0; i--) C[i] = (C[i] - O[i] * C[i + 1]) / A[i]; C[n] = 0;
    for (let i = 0, a = 0, k = first * 3, j = first, px = 0, py = 0, pz = 0; i <= n; i++, a += 3, k += s3, j += step) {
      const l = C[i]; let qx = 0, qy = 0, qz = 0; if (i < n) { qx = D[a] * l; qy = D[a + 1] * l; qz = D[a + 2] * l; } const gx = px - qx, gy = py - qy, gz = pz - qz, nx = nor[k], ny = nor[k + 1], nz = nor[k + 2], w = im[j], s = be[j] * (gx * nx + gy * ny + gz * nz);
      x[k] += w * (gx - s * nx); x[k + 1] += w * (gy - s * ny); x[k + 2] += w * (gz - s * nz); px = qx; py = qy; pz = qz;
    }
  }
  /** A diagonal of one mesh: it gives way until the threads begin to jam. */
  private cross(i: number, j: number, rest: number, soft: number, lazy: number): void {
    const { x, p, im, be, nor } = this, a = i * 3, b = j * 3; let dx = x[b] - x[a], dy = x[b + 1] - x[a + 1], dz = x[b + 2] - x[a + 2]; const l = Math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12, g = 1 / l; dx *= g; dy *= g; dz *= g;
    const s0 = nor[a] * dx + nor[a + 1] * dy + nor[a + 2] * dz, s1 = nor[b] * dx + nor[b + 1] * dy + nor[b + 2] * dz, b0 = be[i] * s0, b1 = be[j] * s1, w0 = im[i], w1 = im[j], c = l - rest, s = c / rest, went = (x[b] - p[b] - x[a] + p[a]) * dx + (x[b + 1] - p[b + 1] - x[a + 1] + p[a + 1]) * dy + (x[b + 2] - p[b + 2] - x[a + 2] + p[a + 2]) * dz, k = -(c + lazy * went) / ((1 + lazy) * (w0 * (1 - b0 * s0) + w1 * (1 - b1 * s1)) + soft / (1 + 60 * s * s)), k0 = w0 * k, k1 = w1 * k;
    x[a] -= k0 * (dx - b0 * nor[a]); x[a + 1] -= k0 * (dy - b0 * nor[a + 1]); x[a + 2] -= k0 * (dz - b0 * nor[a + 2]); x[b] += k1 * (dx - b1 * nor[b]); x[b + 1] += k1 * (dy - b1 * nor[b + 1]); x[b + 2] += k1 * (dz - b1 * nor[b + 2]);
  }
  /** The halyard, taut from the wheel to the cleat: the flags draw it aside, and it draws back. */
  private haul(pull: number): void {
    const { x, im, line, long } = this, last = long.length - 1;
    for (let t = 0; t < 4; t++) for (let e = 0; e <= last; e++) {
      const k = t & 1 ? last - e : e, i = line[k], j = line[k + 1], a = i * 3, b = j * 3, w0 = im[i], w1 = im[j], dx = x[b] - x[a], dy = x[b + 1] - x[a + 1], dz = x[b + 2] - x[a + 2], l = Math.sqrt(dx * dx + dy * dy + dz * dz), c = l - long[k]; if (c <= 0) continue;
      const s = c / ((w0 + w1 + (4 * pull * long[k]) / LINE) * l); x[a] += w0 * s * dx; x[a + 1] += w0 * s * dy; x[a + 2] += w0 * s * dz; x[b] -= w1 * s * dx; x[b + 1] -= w1 * s * dy; x[b + 2] -= w1 * s * dz;
    }
  }
  /** The whole flag hangs on two eyelets. No knot gets farther away from them than the cloth is long, whatever pulls at it: else the corner stretches like rubber, for a chain only knows its own load. */
  private tether(): void {
    const { x } = this;
    for (const { first, row, nu, nv, a, b } of this.nets) for (let e = 0; e < 2; e++) {
      const up = e ? 0 : nv, g = (first + up * row) * 3, gx = x[g], gy = x[g + 1], gz = x[g + 2];
      for (let r = 0, o = first * 3; r <= nv; r++) for (let c = 0, w2 = ((r - up) * b) ** 2; c <= nu; c++, o += 3) { const dx = x[o] - gx, dy = x[o + 1] - gy, dz = x[o + 2] - gz, u = c * a, l2 = dx * dx + dy * dy + dz * dz, d2 = (u * u + w2) * 1.006; if (l2 <= d2 || (c === 0 && (r === 0 || r === nv))) continue; const k = Math.sqrt(d2 / l2); x[o] = gx + dx * k; x[o + 1] = gy + dy * k; x[o + 2] = gz + dz * k; }
    }
  }

  /** Knots that may touch within the next steps: of two layers, or of two flags. Each looks through half of the places round about, and through its own. Where one layer has got through another, a corner for one, and hangs there with its threads pulled long, nothing touches it until it has slipped out again. */
  private meet(): void {
    const { x, head, next, cell, pairs, sheetOf, col, rowOf, caught, loose, n } = this, size = this.nets[0].a * NEAR, r2 = size * size, k = 1 / size, most = pairs.length - 2; let m = 0; head.fill(-1); for (let i = 0; i < n; i++) if (caught[i]) { loose[i] = 12; caught[i] = 0; } else if (loose[i]) loose[i]--;
    for (let i = 0, o = 0; i < n; i++, o += 3) { const cx = Math.floor(x[o] * k), cy = Math.floor(x[o + 1] * k), cz = Math.floor(x[o + 2] * k), h = (Math.imul(cx, 73856093) ^ Math.imul(cy, 19349663) ^ Math.imul(cz, 83492791)) & (HASH - 1); cell[o] = cx; cell[o + 1] = cy; cell[o + 2] = cz; next[i] = head[h]; head[h] = i; }
    for (let i = 0, o = 0; i < n; i++, o += 3) {
      if (loose[i]) continue; const cx = cell[o], cy = cell[o + 1], cz = cell[o + 2], X = x[o], Y = x[o + 1], Z = x[o + 2], s = sheetOf[i], ci = col[i], ri = rowOf[i];
      for (let q = 13; q < 27; q++) {
        const qx = cx + ((q / 9) | 0) - 1, qy = cy + (((q / 3) | 0) % 3) - 1, qz = cz + (q % 3) - 1;
        for (let j = q === 13 ? next[i] : head[(Math.imul(qx, 73856093) ^ Math.imul(qy, 19349663) ^ Math.imul(qz, 83492791)) & (HASH - 1)]; j >= 0; j = next[j]) {
          const b = j * 3, dx = x[b] - X, dy = x[b + 1] - Y, dz = x[b + 2] - Z; if (dx * dx + dy * dy + dz * dz >= r2 || loose[j] || cell[b] !== qx || cell[b + 1] !== qy || cell[b + 2] !== qz) continue;
          if (sheetOf[j] === s) { const dc = col[j] - ci, dr = rowOf[j] - ri; if (dc * dc + dr * dr < 5) continue; } if (m < most) { pairs[m++] = i; pairs[m++] = j; }
        }
      }
    }
    this.pairN = m;
  }
  get touching(): number { return this.pairN / 2; }
  private touch(h: number): void {
    const { x, im, pairs, pairN } = this, d0 = this.nets[0].a * APART, d2 = d0 * d0, most = 0.6 * h;
    for (let k = 0; k < pairN; k += 2) {
      const i = pairs[k], j = pairs[k + 1], a = i * 3, b = j * 3, dx = x[b] - x[a], dy = x[b + 1] - x[a + 1], dz = x[b + 2] - x[a + 2], l2 = dx * dx + dy * dy + dz * dz; if (l2 >= d2 || l2 < 1e-12) continue;
      const l = Math.sqrt(l2), w0 = im[i], w1 = im[j], s = Math.min(0.6 * (d0 - l), most) / ((w0 + w1) * l); x[a] -= w0 * s * dx; x[a + 1] -= w0 * s * dy; x[a + 2] -= w0 * s * dz; x[b] += w1 * s * dx; x[b + 1] += w1 * s * dy; x[b + 2] += w1 * s * dz;
    }
  }
  /** Neither cloth nor hooks go through the pole. It is hardly wider than a mesh, so threads are kept off, not knots, and on the side from which they came: else it would get in between two of them. */
  private post(): void {
    const { x, loose } = this;
    for (const { first, row, nu, nv } of this.nets) for (let r = 0; r <= nv; r++) for (let c = 0, i = first + r * row, o = i * 3; c <= nu; c++, i++, o += 3) { if (x[o] * x[o] + x[o + 2] * x[o + 2] > 0.045 || x[o + 1] > 14.1 || loose[i]) continue; if (c < nu && !loose[i + 1]) this.part(i, i + 1); if (r < nv && !loose[i + row]) this.part(i, i + row); }
  }
  private part(i: number, j: number): void {
    const { x, p, im } = this, a = i * 3, b = j * 3, ax = x[a], az = x[a + 2], dx = x[b] - ax, dz = x[b + 2] - az, t = Math.max(0, Math.min(1, -(ax * dx + az * dz) / (dx * dx + dz * dz + 1e-9))), cx = ax + t * dx, cz = az + t * dz; let nx = p[a] + t * (p[b] - p[a]), nz = p[a + 2] + t * (p[b + 2] - p[a + 2]); const l = Math.sqrt(nx * nx + nz * nz) + 1e-9; nx /= l; nz /= l;
    const r = poleAt(x[a + 1]) + 0.012, s = cx * nx + cz * nz, u = cx * nz - cz * nx, need = r * r - u * u; if (need <= 0 || (s > 0 && s * s >= need)) return;
    const wa = im[i] * (1 - t), wb = im[j] * t, k = (Math.sqrt(need) - s) / (wa * (1 - t) + wb * t); x[a] += wa * k * nx; x[a + 2] += wa * k * nz; x[b] += wb * k * nx; x[b + 2] += wb * k * nz;
  }
  /** Layers that lie on each other do not slide freely. */
  private rubbed(): void {
    const { x, v, pairs, pairN } = this, d2 = (this.nets[0].a * APART * 1.02) ** 2;
    for (let k = 0; k < pairN; k += 2) { const a = pairs[k] * 3, b = pairs[k + 1] * 3, dx = x[b] - x[a], dy = x[b + 1] - x[a + 1], dz = x[b + 2] - x[a + 2]; if (dx * dx + dy * dy + dz * dz >= d2) continue; for (let d = 0; d < 3; d++) { const w = 0.08 * (v[b + d] - v[a + d]); v[a + d] += w; v[b + d] -= w; } }
  }

  // ---- what the picture gets ---------------------------------------------------------------------------------------------------------
  /** Texels of a snapshot along both sides: every net with one more knot around it, one net above the other. */
  get size(): [number, number] { return [Math.max(...this.nets.map((s) => s.nu)) + 3, this.nets.reduce((a, s) => a + s.nv + 3, 0)]; }
  /** Every knot as x, y, z and how much another layer covers it: above 0 on the side the cloth faces, below 0 on its back. The knots around a net carry on beyond the edge as straight as the last mesh, so that the curve through them ends at the edge. */
  write(out: Float32Array): void {
    const { x, nor, pairs, pairN, conv, n } = this, wide = this.size[0], reach = this.nets[0].a * NEAR; conv.fill(0); // conv is free between two steps
    for (let k = 0; k < pairN; k += 2) { const i = pairs[k], j = pairs[k + 1], a = i * 3, b = j * 3, dx = x[b] - x[a], dy = x[b + 1] - x[a + 1], dz = x[b + 2] - x[a + 2], l = Math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6, w = Math.max(0, 1 - l / reach) / l; conv[i] += w * (dx * nor[a] + dy * nor[a + 1] + dz * nor[a + 2]); conv[j] -= w * (dx * nor[b] + dy * nor[b + 1] + dz * nor[b + 2]); }
    for (let i = 0; i < n; i++) conv[i] = Math.max(-1, Math.min(1, conv[i] * 0.9));
    let at = 0; for (const { first, row, nu, nv } of this.nets) {
      const put = (c: number, r: number): number => ((at + r + 1) * wide + c + 1) * 4, on = (t: number, a: number, b: number): void => { for (let d = 0; d < 3; d++) out[t + d] = 2 * out[a + d] - out[b + d]; out[t + 3] = out[a + 3]; };
      for (let r = 0; r <= nv; r++) { let t = put(0, r); for (let c = 0, i = first + r * row, o = i * 3; c <= nu; c++, i++, o += 3, t += 4) { out[t] = x[o]; out[t + 1] = x[o + 1]; out[t + 2] = x[o + 2]; out[t + 3] = conv[i]; } on(put(-1, r), put(0, r), put(1, r)); on(put(nu + 1, r), put(nu, r), put(nu - 1, r)); }
      for (let c = -1; c <= nu + 1; c++) { on(put(c, -1), put(c, 0), put(c, 1)); on(put(c, nv + 1), put(c, nv), put(c, nv - 1)); } at += nv + 3;
    }
  }
}
