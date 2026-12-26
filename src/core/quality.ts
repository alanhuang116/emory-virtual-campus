import type { Speed } from './bench.ts';
import type { QualitySettings, QualityTier } from './types.ts';

/**
 * `minScale` and `targetFps` belong together: as small as that may the picture become, and so many pictures a second are enough then. The more a quality adds to what the lighter one shows, the more it may take: the step to `medium`, with its lawn and its
 * soft shade, is the greatest of all; `ultra` has to run nearly as smoothly as it can. The campus asks `quality()` below, never this table.
 */
export const QUALITY: Record<QualityTier, QualitySettings> = {
  mini: {
    tier: 'mini', minScale: 0.55, maxScale: 1, maxDpr: 2, pixels: 0.8e6, targetFps: 30, msaa: 0,
    shadows: { cascades: 1, mapSize: 1024, taps: 1 }, ao: 'off', bloom: false, clouds: 'flat', groundTexels: 512, anisotropy: 1,
    grass: { radius: 0, density: 0 }, trees: { lod0: 8, lod1: 26 }, crowd: { near: 3, total: 24 }, particles: 0.2, textureScale: 0.5,
  },
  low: {
    tier: 'low', minScale: 0.5, maxScale: 1, maxDpr: 2, pixels: 1.1e6, targetFps: 30, msaa: 0,
    shadows: { cascades: 2, mapSize: 1024, taps: 1 }, ao: 'off', bloom: false, clouds: 'flat', groundTexels: 512, anisotropy: 2,
    grass: { radius: 0, density: 0 }, trees: { lod0: 14, lod1: 45 }, crowd: { near: 6, total: 56 }, particles: 0.35, textureScale: 0.5,
  },
  medium: {
    tier: 'medium', minScale: 0.45, maxScale: 1, maxDpr: 2, pixels: 2.4e6 /* the whole screen of an ordinary laptop */, targetFps: 28, msaa: 0,
    shadows: { cascades: 2, mapSize: 1024, taps: 5 }, ao: 'half', bloom: true, clouds: 'flat', groundTexels: 1024, anisotropy: 4,
    grass: { radius: 22, density: 0.5 }, trees: { lod0: 26, lod1: 75 }, crowd: { near: 12, total: 190 }, particles: 0.65, textureScale: 1,
  },
  high: {
    tier: 'high', minScale: 0.5, maxScale: 1, maxDpr: 2, pixels: 3.8e6, targetFps: 36, msaa: 4,
    shadows: { cascades: 3, mapSize: 2048, taps: 5 }, ao: 'half', bloom: true, clouds: 'volumetric', groundTexels: 1024, anisotropy: 8,
    grass: { radius: 38, density: 1 }, trees: { lod0: 45, lod1: 130 }, crowd: { near: 24, total: 330 }, particles: 1, textureScale: 1,
  },
  ultra: {
    tier: 'ultra', minScale: 0.55, maxScale: 1, maxDpr: 2, pixels: 8.4e6, targetFps: 44, msaa: 4,
    shadows: { cascades: 3, mapSize: 4096, taps: 9 }, ao: 'full', bloom: true, clouds: 'volumetric', groundTexels: 2048, anisotropy: 16,
    grass: { radius: 60, density: 1.6 }, trees: { lod0: 80, lod1: 220 }, crowd: { near: 40, total: 440 }, particles: 1.5, textureScale: 1,
  },
};

/**
 * The richer qualities for whatever has no graphics card of its own, as most laptops and every telephone: the same lawn, trees, people and light, without what costs such a device much and nobody misses. The picture is put together from several
 * frames, which smooths the edges already, so four samples for a pixel win little; shadow maps of `medium` are fine enough; the shade between things is made in every second frame; and `ultra` has the clouds of `high`, a smaller map under its lawn and
 * fewer leaves one by one. That saves two fifths of a frame, and most of what they need more memory for (a telephone closes a page that wants too much). In return a very sharp screen may have more pixels, and the picture may become smaller and come a
 * little less often before a poorer quality takes over. The lawn keeps its blades: with half of them it looks flat, also in a small picture, and hardly anything is won.
 */
const LIGHT: Partial<Record<QualityTier, Partial<QualitySettings>>> = {
  high: { minScale: 0.45, targetFps: 28, msaa: 0, maxDpr: 2.5, pixels: 3e6, shadows: { cascades: 3, mapSize: 1024, taps: 5 }, grass: { radius: 32, density: 0.85 } },
  ultra: { minScale: 0.5, targetFps: 36, msaa: 0, maxDpr: 3, pixels: 4.5e6, shadows: { cascades: 3, mapSize: 1536, taps: 5 }, ao: 'half', grass: { radius: 48, density: 1.2 }, trees: { lod0: 70, lod1: 190 } },
};
/** `high` for a device that is only just quick enough for it: less of what grows, and one by one only near by. It saves an eighth of what does not depend on the size of the picture. */
const SPARING: Partial<QualitySettings> = { grass: { radius: 28, density: 0.65 }, trees: { lod0: 36, lod1: 105 } }, sparing = (t: QualityTier): boolean => t === 'high' && light() && (device.speed?.gpu ?? 0) > 80;
/** What src/main.ts has measured before the campus was loaded. `light`: for tools, whether the qualities come in their light make. */
export const device: { speed: Speed | null; light?: boolean } = { speed: null };
/** Telephones and tablets: nothing but fingers to point with. */
export const touch = (): boolean => typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches && !matchMedia('(any-pointer: fine)').matches;
/** Their systems close a page that wants too much memory. A tablet does so with a keyboard and a trackpad beside it as well, where one points with more than fingers. */
export const closes = (): boolean => touch() || (navigator.maxTouchPoints > 1 && /mac|iphone|ipad|android/i.test(`${navigator.platform} ${navigator.userAgent}`));
const light = (): boolean => device.light ?? (touch() || (!!device.speed && !(device.speed.gpu <= 12)));
/** Pixels that a strong graphics card draws for a point of an ordinary screen, where there is nothing above `ultra` to give it: paving, window bars and leaves stay clear while one runs. A GeForce RTX 3060 is some four to seven times slower than the machine of the table. */
const finer = (gpu: number): number => (light() ? 1 : gpu <= 4 ? 2 : gpu <= 8 ? 1.5 : 1);
/** People are what keeps the processor busiest: a slow one has fewer of them to look after, and the picture stays as fine as it is. 1: as many as the table says. */
const crowded = (cpu: number): number => (cpu > 2.4 ? Math.max(0.45, 2.4 / cpu) : 1);
/** What a quality is on this device. Every pixel shown costs something, however few are drawn: a slow device shows fewer of them. */
export function quality(t: QualityTier): QualitySettings {
  const l = light(), q: QualitySettings = { ...QUALITY[t], ...(l ? LIGHT[t] : null), ...(sparing(t) ? SPARING : null), light: l }, slower = device.speed?.gpu ?? NaN; if (slower > 50) q.pixels = Math.max(Math.min(q.pixels, 1.1e6), (q.pixels * 50) / slower);
  q.crowd = { ...q.crowd, total: Math.round(q.crowd.total * crowded(device.speed?.cpu ?? NaN)) }; q.minDpr = t === 'ultra' ? finer(slower) : 0; return q;
}
export const isTier = (t: string): t is QualityTier => t in QUALITY;

const ORDER = ['mini', 'low', 'medium', 'high', 'ultra'] as const, FULL = 1000 / 60;
/** What a busy frame takes on the machine of bench.ts, in ms: the graphics unit whatever the size of the picture, for every million pixels drawn, for every million shown; the script while running about. From tools/tiers.mjs, the script from tools/laptop.mjs; measure again when the campus grows or gets lighter. */
type Cost = [fixed: number, drawn: number, shown: number, script: number];
const COST: Record<QualityTier, Cost> = { mini: [0.076, 0.072, 0.017, 2], low: [0.115, 0.057, 0.044, 2.7], medium: [0.255, 0.084, 0.054, 3.6], high: [0.47, 0.155, 0.08, 4.3], ultra: [0.82, 0.22, 0.07, 4.6] }, /** and in the light make */ LESS: Partial<Record<QualityTier, Cost>> = { high: [0.355, 0.1, 0.064, 4.3], ultra: [0.53, 0.112, 0.062, 4.6] };
/** A card with a tenth of the speed in filling pixels has more than a tenth of it in everything else. */
const FIXED = 0.6;
/** At this share of the full size the picture is still crisp. Down to here sixty pictures a second are worth more than fine edges; below it both give way. */
export const CRISP = 0.75;
/** So long may the script of a frame take, in ms: with what the browser does besides, some forty pictures a second are left. */
export const SCRIPT = 18;
/** How long a frame may take while the picture is drawn at `scale`, in ms. */
export function budget(q: QualitySettings, scale: number): number { return q.minScale < CRISP ? FULL + (1000 / q.targetFps - FULL) * Math.min(1, Math.max(0, (CRISP - scale) / (CRISP - q.minScale))) : FULL; }
/** Pixels of the picture for every point of a screen of w × h points: a 4K panel must not quadruple the work. */
export function ratio(q: QualitySettings, w: number, h: number): number { return Math.min(Math.max(devicePixelRatio || 1, q.minDpr ?? 0), q.maxDpr, Math.sqrt(q.pixels / (w * h))); }

/** How many times slower than the machine of the table a device is: in what does not depend on the size of the picture, in what does, in script. */
export interface Pace { fixed: number; drawn: number; script: number }
/** What a frame of quality `t` takes a device, in ms. */
export function cost(t: QualityTier, p: Pace, scale: number, w: number, h: number): { gpu: number; script: number } {
  const [a, b, c, d] = (light() && LESS[t]) || COST[t], r = ratio(quality(t), w, h), m = (w * h * r * r) / 1e6; return { gpu: p.fixed * (a * (sparing(t) ? 0.87 : 1) + c * m) + p.drawn * b * m * scale * scale, script: p.script * d };
}
/** The pace of a device, from what a frame of quality `t` takes it: `fixed` ms, and `drawn` ms more at the full size of the picture. */
export function pace(t: QualityTier, fixed: number, drawn: number, script: number, w: number, h: number): Pace {
  const one = { fixed: 1, drawn: 1, script: 1 }, a = cost(t, one, 0, w, h), b = cost(t, one, 1, w, h).gpu - a.gpu, all = (fixed + drawn) / (a.gpu + b); return { fixed: fixed / a.gpu, drawn: b > 0.004 ? drawn / b : all, script: script / a.script };
}
/**
 * How soft the picture of a richer quality may be, against what the next lighter one would show, and still look more like the real place (both in pixels drawn for a point of the screen, along a side). Judged by eye, on a laptop and on a
 * telephone: people, lawn, windows and soft shadows tell more than fine edges do.
 */
const GIVE: Record<QualityTier, number> = { mini: 0, low: 0.55, medium: 0.45, high: 0.5, ultra: 0.5 };
/** The largest share of its full size at which a frame of quality `t` keeps within `share` of the time it may take; 0 if it does at none. */
function reach(t: QualityTier, p: Pace, w: number, h: number, share: number): number { const q = quality(t), none = cost(t, p, 0, w, h).gpu, more = cost(t, p, 1, w, h).gpu - none; for (let s = q.maxScale; s >= q.minScale - 1e-6; s -= 0.02) if (none + more * s * s <= budget(q, s) * share) return s; return 0; }
/** What everybody sees at least who chooses nothing, unless his device really cannot carry it. */
export const LEAST: QualityTier = 'high';
/** The longest that a frame may take at the smallest size of the picture, card and script in ms, before one of these is given up: some 28 pictures a second at `high`; `medium` is for the few that are too slow for that, and goes on a little further. */
const BEAR: Partial<Record<QualityTier, [card: number, script: number]>> = { high: [35, 22], medium: [42, 26] };
/** A device of this pace can carry `t`, although it may not be as smooth as `budget` wants it. */
export function bears(t: QualityTier, p: Pace, w: number, h: number): boolean { const most = BEAR[t], c = cost(t, p, quality(t).minScale, w, h); return !!most && c.gpu <= most[0] && c.script <= most[1]; }
/** The quality that looks most like the real place while the picture still moves well (`budget`), and at least LEAST where that can be carried; the lightest if none does. `share`: so much of the time it may use. */
export function best(p: Pace, w: number, h: number, share = 0.86): QualityTier {
  const sharp = (t: QualityTier): number => ratio(quality(t), w, h) * Math.max(quality(t).minScale, reach(t, p, w, h, share)); let to: QualityTier = 'mini';
  for (const t of ORDER.slice(1, ORDER.indexOf(highest()) + 1)) { if (!reach(t, p, w, h, share) || cost(t, p, 0, w, h).script > SCRIPT * Math.min(1, share * 1.1)) break; if (sharp(t) >= sharp(to) * GIVE[t]) to = t; }
  for (const t of [LEAST, 'medium'] as const) if (lower(to, t) && !lower(highest(), t) && bears(t, p, w, h)) return t; return to;
}
export const lower = (a: QualityTier, b: QualityTier): boolean => ORDER.indexOf(a) < ORDER.indexOf(b);
/**
 * The highest quality that is right for a device whatever its speed: one of little memory gets the page closed. What a browser calls 2 GB is anything up to 3, and 4 is anything from 3 to 6; Safari and Firefox say nothing about it, and there the speed tells which
 * telephones have the memory for the finest: those of the last years. Whoever has told his browser to save data does not get 10 MB more without being asked. Where a telephone closes the page all the same, it begins one quality lighter (OPEN in engine.ts).
 */
export function highest(): QualityTier {
  const { deviceMemory: memory = 8, connection } = navigator as { deviceMemory?: number; connection?: { saveData?: boolean } }, slower = device.speed?.gpu ?? NaN; return memory <= 2 ? 'low' : connection?.saveData ? 'medium' : memory <= 4 || (touch() && !(slower <= 48)) ? 'high' : 'ultra';
}
/** Not even the lightest quality comes near its rate on a device of this pace: the campus in pictures is the better choice there. `times`: by so much more than it takes to say so. */
export function hopeless(p: Pace, w: number, h: number, times = 1): boolean { const q = quality('mini'), c = cost('mini', p, q.minScale, w, h), ms = (1000 / q.targetFps) * times; return c.gpu > ms * 1.4 || c.script > ms * 1.2; }
/** The first pictures of the campus, in quality `t` at its full size, took `ms` each: does this device crawl? They are slower than all later ones, so only where even the lightest quality would take five times what it may. */
export function crawls(t: QualityTier, ms: number, w: number, h: number): boolean { const one = { fixed: 1, drawn: 1, script: 1 }, q = quality('mini'); return (ms * cost('mini', one, q.minScale, w, h).gpu) / cost(t, one, quality(t).maxScale, w, h).gpu > (5 * 1400) / q.targetFps; }
/** For more than LEAST a device has to have so much speed to spare: the test is no better than that, and to make the programs of a second quality because the first was too rich costs a first visitor some seconds. In a browser that makes its programs one after the other (Firefox on Windows) that is half a minute, so there more is asked. */
const SPARE = 1.1, PATIENT = 1.4;
/** What the speed test before the start lets expect. */
const paceOf = (s: Speed, k = 1): Pace => ({ fixed: s.gpu * FIXED * k, drawn: s.gpu * k, script: s.cpu * 0.75 * k });
/**
 * The size of the picture with which a quality begins that has not been drawn here yet: as large as it should be able to hold, or the smallest. Otherwise the governor would have to find that out under the eyes of the visitor, some five seconds with ten pictures each on
 * a telephone. `p`: the pace that has been measured on the campus; without it the speed test tells. `now`: what a frame has just taken. A device that has become slower since, hot or busy, begins smaller.
 */
export function begins(t: QualityTier, w: number, h: number, p: Pace | null, now: { tier: QualityTier; scale: number; gpu: number }): number {
  const q = quality(t), a = p ?? (device.speed ? paceOf(device.speed) : null); if (!a) return q.maxScale; const k = now.gpu ? Math.min(4, Math.max(1, now.gpu / cost(now.tier, a, now.scale, w, h).gpu)) : 1;
  return Math.max(q.minScale, reach(t, { fixed: a.fixed * k, drawn: a.drawn * k, script: a.script }, w, h, 0.86));
}
/** The best quality for a device of this speed, and whether even the lightest is hopeless on it. The page is still loading while the speed is measured, so a device is often faster than it seems. */
export function fitTier(s: Speed, w = innerWidth, h = innerHeight): { tier: QualityTier; weak: boolean } {
  const t = best(paceOf(s), w, h); return { tier: lower(LEAST, t) ? best(paceOf(s, s.single ? PATIENT : SPARE), w, h) : t, weak: hopeless(paceOf(s), w, h) };
}

/** First guess: from the measured speed, else from the name of the graphics card; the engine then corrects it from measured frame time. */
export function guessTier(gpu: string, cores = navigator.hardwareConcurrency || 4): QualityTier {
  const s = device.speed; if (s && s.gpu > 0 && s.cpu > 0) return fitTier(s).tier;
  const g = gpu.toLowerCase(), t: QualityTier = /swiftshader|llvmpipe|basic render|softpipe/.test(g) ? 'mini'
    : /rtx|rx (5[5-9]|6|7|90)\d{2,3}|gtx 1[06][6-8]0|arc\(?t?m?\)? a[57]|m[1-9] (pro|max|ultra)|apple m[3-9]/.test(g) ? 'ultra'
    : /\bhd graphics|powervr|mali-[t4]|adreno\D*[2-5]\d\d\b/.test(g) || cores < 4 ? 'medium' : LEAST;
  return lower(highest(), t) ? highest() : t;
}
