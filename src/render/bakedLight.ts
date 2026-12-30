import * as THREE from 'three';
import { slim } from '../core/slim.ts';
import type { AssetLoader } from '../core/types.ts';
import type { WorldInfo } from '../world/terrainData.ts';
import { G } from './globals.ts';
import { setLamps } from './lamps.ts';

interface Vis { file: string; size: [number, number, number]; /** Steps of the stored values: direction, mean. */ step: [number, number]; boxXZ: [number, number, number, number]; h0: number; hMax: number; /** The same on a grid of 8 m. */ half?: { file: string; size: [number, number, number] } }
interface Bounce { file: string; size: [number, number]; boxXZ: [number, number, number, number]; groundOffset: number; groundScale: number }

function rgba(data: Uint8Array, w: number, h: number): THREE.DataTexture {
  const t = new THREE.DataTexture(data, w, h); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return slim(t);
}

/** One channel after the other, every byte minus what its neighbours to the left and above predict (tools/geo/common.py `flat`). */
function planes(b: ArrayBuffer, w: number, h: number, channels: number): Uint8Array {
  const a = new Uint8Array(b), out = new Uint8Array(w * h * channels), row = w * channels; let i = 0;
  for (let c = 0; c < channels; c++) for (let y = 0, o = c; y < h; y++) for (let x = 0, run = 0; x < w; x++, o += channels) { run += a[i++]; out[o] = run + (y ? out[o - row] : 0); }
  return out;
}

/** Stored channel after channel, every layer as the difference to the one below, in steps of `step` (tools/geo/build_light.py): a third of the plain volume. */
function volume(b: ArrayBuffer, [w, h, d]: [number, number, number], step: [number, number]): Uint8Array {
  const a = new Uint8Array(b), n = w * h, out = new Uint8ClampedArray(n * d * 4); let i = 0;
  for (let c = 0; c < 4; c++) for (let k = 0; k < d; k++) for (let o = k * n * 4 + c, e = i + n; i < e; i++, o += 4) { if (k) a[i] += a[i - n]; out[o] = a[i] * step[c < 3 ? 0 : 1]; }
  return new Uint8Array(out.buffer);
}

interface Lamps { file: string; size: [number, number]; /** Grid of the direction and of the height, half as fine. */ way: [number, number]; boxXZ: [number, number, number, number]; /** So many lines are the ground; below them are the pages of the parking decks, see uEmDeckBox and uEmDeckAt in globals.ts: middle, half size, way to the page, height at 0, metres from 0 to 255. */ rows?: number; decks?: [number, number, number, number, number, number, number, number][] }

/** How light the ground is at night, once more, for the processor: the sum over every four metres. */
const lit: { a: Uint16Array | null; w: number; k: number; box: [number, number, number, number] } = { a: null, w: 1, k: 0, box: [0, 0, 1, 1] };
/** How much light of lamps and windows the ground gets there at night: about 1 below a lamp post, and 0.02 is just to be seen. Null as long as nobody knows. Whoever sets the visitor down somewhere after dark asks here whether he will see anything. */
export function lampLight(x: number, z: number): number | null { const { a, w, k, box: b } = lit; if (!a) return null; const u = Math.floor((x - b[0]) / 4), v = Math.floor((z - b[1]) / 4), i = v * w + u; if (u < 0 || u >= w || i < 0 || i >= a.length) return 0; const r = a[i] * k; return 2 * r * r; }

/** The light of all campus lamps on the ground (tools/geo/bake_lamps.py): how much, which way it comes and how high the lamps hang. Can arrive late; nothing waits for it, and it is unpacked in small steps, because he is walking already. `small`: on 2 m instead of 1 m, for phones. */
export async function loadLamps(assets: Pick<AssetLoader, 'json' | 'bytes'>, small = false): Promise<void> {
  const w = await assets.json<WorldInfo & { lamps?: Lamps }>('world/world.json'), l = w.lamps; if (!l) return; const rest = (): Promise<void> => new Promise((r) => { setTimeout(r); });
  const b = await assets.bytes(l.file), [n, m] = l.size, [u, v] = l.way, light = planes(b.slice(0, n * m), n, m, 1); await rest(); const way = planes(b.slice(n * m), u, v, 3); await rest();
  const W = small ? u : n, H = small ? v : m, out = new Uint8Array(W * H * 4), row = new Uint16Array(u * 3), half = small ? 1 : 2, w4 = W >> half, sum = new Uint16Array(w4 * (H >> half)); let since = performance.now();
  for (let y = 0; y < H; y++) {
    if (small) for (let x = 0, o = y * W * 4, a = y * 2 * n, p = y * u * 3; x < W; x++, o += 4, a += 2, p += 3) { out[o] = (light[a] + light[a + 1] + light[a + n] + light[a + n + 1] + 2) >> 2; out[o + 1] = way[p]; out[o + 2] = way[p + 1]; out[o + 3] = way[p + 2]; }
    else {
      const p = (y >> 1) * u * 3, q = Math.min(v - 1, Math.max(0, (y >> 1) + (y & 1 ? 1 : -1))) * u * 3, last = u * 3 - 3; for (let i = 0; i < row.length; i++) row[i] = 3 * way[p + i] + way[q + i];
      for (let x = 0, o = y * n * 4, a = y * n; x < n; x++, o += 4, a++) { const i = (x >> 1) * 3, e = x & 1 ? Math.min(i + 3, last) : Math.max(i - 3, 0); out[o] = light[a]; out[o + 1] = (3 * row[i] + row[e] + 8) >> 4; out[o + 2] = (3 * row[i + 1] + row[e + 1] + 8) >> 4; out[o + 3] = (3 * row[i + 2] + row[e + 2] + 8) >> 4; }
    }
    for (let x = 0, o = y * W * 4, q = (y >> half) * w4; x < W; x++, o += 4) sum[q + (x >> half)] += out[o]; if (!(y & 15) && performance.now() - since > 4) { await rest(); since = performance.now(); }
  }
  lit.a = sum; lit.w = w4; lit.k = 1 / (255 << (2 * half)); lit.box = l.boxXZ;
  if (!small) setLamps(await assets.json('props/lamps.json')); // those near by shine by themselves
  for (let i = 0; i < 8; i++) { const d = l.decks?.[i] ?? [0, 0, 0, 0, 0, 0, 0, 0]; for (let k = 0; k < 4; k++) G.uEmDeckBox.value[k * 2 + (i >> 2)].setComponent(i & 3, d[k]); G.uEmDeckAt.value[i].set(d[4], d[5], d[6], d[7]); } G.uEmLampEnd.value = l.rows ? (l.rows - 1) / m : 1;
  G.uEmLampTex.value = rgba(out, W, H); G.uEmLampBox.value.set(l.boxXZ[0], l.boxXZ[1], 1 / (l.boxXZ[2] - l.boxXZ[0]), 1 / (l.boxXZ[3] - l.boxXZ[1]));
}

/** Towards the rim of the campus (its outer fiftieth) the volume passes into open sky, so that shaders need not ask whether a point lies on it: beyond it the last texel counts. */
function fade(a: Uint8Array, [w, h, d]: [number, number, number]): Uint8Array {
  const open = [128, 255, 128, 128], edge = (i: number, n: number): number => Math.min(1, Math.min(i, n - 1 - i) / n / 0.02);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let k = Math.min(edge(x, w), edge(y, h)); if (k === 1) { x = w - 1 - x; continue; } k *= k * (3 - 2 * k); for (let z = 0, o = (y * w + x) * 4; z < d; z++, o += w * h * 4) for (let c = 0; c < 4; c++) a[o + c] = open[c] + (a[o + c] - open[c]) * k + 0.5; }
  return a;
}
/** The open sky once more, for the processor (src/world/snow.ts): how much of it a level place sees, a byte for every cell of the lowest layers, which reach about 12 m over the ground. */
export const overhead: { sky: Uint8Array | null; size: [number, number, number] } = { sky: null, size: [1, 1, 1] };
const LAYERS = 6;
function keep(a: Uint8Array, [w, h, d]: [number, number, number]): Uint8Array { const o = new Uint8Array(w * h * LAYERS); for (let i = 0, j = 0; i < o.length; i++, j += 4) { const v = a[j + 3] + a[j + 1] - 128; o[i] = v < 0 ? 0 : v > 255 ? 255 : v; } overhead.sky = o; overhead.size = [w, h, d]; return a; }
/** Share of the sky over a level place, as `emOpen` in globals.ts knows it before its ramp (c.x + c.z of emVisCoeffs). `above`: metres over the ground. */
export function skyOver(x: number, z: number, above: number): number {
  const a = overhead.sky, [w, h] = overhead.size, b = G.uEmBounceBox.value; if (!a) return 1;
  const u = Math.min(w - 1, Math.max(0, (x - b.x) * b.z * w - 0.5)), v = Math.min(h - 1, Math.max(0, (z - b.y) * b.w * h - 0.5)), l = Math.min(LAYERS - 1, Math.max(0, Math.log2(1 + Math.max(above, 0) / 6) * G.uEmVisGround.value.z * 11)), i = Math.min(w - 2, u | 0), j = Math.min(h - 2, v | 0), k = Math.min(LAYERS - 2, l | 0), f = u - i, g = v - j;
  const at = (o: number): number => { o += j * w + i; const p = a[o] + (a[o + 1] - a[o]) * f, q = a[o + w] + (a[o + w + 1] - a[o + w]) * f; return p + (q - p) * g; }, p = at(k * w * h); return (p + (at((k + 1) * w * h) - p) * (l - k)) / 255;
}
function cube(b: ArrayBuffer, size: [number, number, number], step: [number, number]): THREE.Data3DTexture {
  const t = new THREE.Data3DTexture(keep(fade(volume(b, size, step), size), size), ...size); t.format = THREE.RGBAFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return slim(t);
}
/** The campus stands with the volume in half the resolution; this fetches the whole, once somebody wants a finer picture. */
let finer: (() => Promise<void>) | null = null;
export async function refineBakedLight(): Promise<void> { const f = finer; finer = null; try { await f?.(); } catch (e) { finer = f; console.warn('light', e); } }

/** Sky visibility and light bounce for the core box. After this resolves every lit material uses them. `small`: half the resolution, a megabyte less to fetch and five less on the card, for phones. */
export async function loadBakedLight(assets: Pick<AssetLoader, 'json' | 'bytes'>, small = false): Promise<void> {
  const w = await assets.json<WorldInfo & { visibility: Vis; bounce: Bounce }>('world/world.json'), v = w.visibility, b = w.bounce, first = (small && v.half) || v;
  const [vis, bounce] = await Promise.all([assets.bytes(first.file), assets.bytes(b.file)]), t = cube(vis, first.size, v.step); if (first !== v) finer = async () => { const whole = cube(await assets.bytes(v.file), v.size, v.step); G.uEmVisTex.value = whole; t.dispose(); };
  const [x0, z0, x1, z1] = b.boxXZ;
  G.uEmBounceTex.value = rgba(planes(bounce, ...b.size, 4), ...b.size); G.uEmBounceBox.value.set(x0, z0, 1 / (x1 - x0), 1 / (z1 - z0));
  G.uEmVisTex.value = t; G.uEmVisGround.value.set(b.groundOffset, b.groundScale, 1 / Math.log2(1 + v.hMax / v.h0), 1);
}
