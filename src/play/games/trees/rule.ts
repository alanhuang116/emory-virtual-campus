import { DARK, FACE, GOLD, WHITE, type Glass } from '../../../ui/glass.ts';
import type { Shot } from './stage.ts';

/** What is to be seen on the glass at this moment. Heights are metres in the world, over the foot of the tree. */
export interface Marks {
  shot: Shot; /** The line that he moves, and what stands on its tag. */ line: number; tag: string; /** The longest that will stand on one: so they stay on the same side of the rod from the first moment to the last. */ most: string; /** It is at the top, or nearly. */ there: boolean;
  /** The line of the survey, once he has given his answer: where it is, how much of it one sees, and what stands on its tag. */ truth: number | null; shown: number; says: string;
  /** For whoever has not moved it yet: a second line that goes up and shows what is to be done; how high, and how much of it one sees. */ ghost: number; faint: number;
  /** The instrument at his eye; null: he has lowered it. */ eye: { x: number; y: number; z: number } | null; /** One mark of the rod is so many metres in the world, every `many`th of them has a number, and that is so many times `count`. */ one: number; many: number; count: number;
}
const BLUE = '0,47,108', clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x);

/**
 * A golden line across the top of the tree and a rod beside it, as one measures how tall a child is at the frame of a door: the rod grows with the line, and on the tag at its end stands how high that is.
 * Everything stands in the world, beside the trunk, and only the letters are as large as letters have to be.
 */
export class Rule {
  /** All of it, `a` of its strength. */
  draw(g: Glass, m: Marks, a: number): void {
    const { c, u } = g, { shot: s, one } = m, t = s.tree, rx = Math.cos(s.yaw), rz = Math.sin(s.yaw), side = s.side, out = Math.max(t.girth + 0.7, Math.min(t.r + 0.9, this.room(g, s))) * side; if (a <= 0.01) return;
    const at = (h: number, off: number): [number, number, number] | null => { const p = g.at(t.x + rx * off, t.y + h, t.z + rz * off); return p ? [p.x, p.y, p.depth] : null; }, foot = at(0, out), top = at(m.line, out); if (!foot || !top) return; c.lineCap = 'butt'; c.lineJoin = 'miter';
    // Which tree it is: a ring round its foot, and from there on the ground to the rod.
    const q = t.girth + 0.32; let n = 0; c.beginPath(); for (let i = 0; i <= 32; i++) { const w = (i / 32) * Math.PI * 2, p = g.at(t.x + Math.sin(w) * q, t.y + 0.05, t.z + Math.cos(w) * q); if (!p) break; if (n++) c.lineTo(p.x, p.y); else c.moveTo(p.x, p.y); } g.ink(WHITE, 0.85 * a, 1.8); const e = at(0, q * side); if (e) { c.beginPath(); c.moveTo(e[0], e[1]); c.lineTo(foot[0], foot[1]); g.ink(WHITE, 0.6 * a, 1.3); }
    // The rod: white and blue, one metre each, up to the line.
    const w = clamp((g.lens.f * 0.17) / foot[2], 5, 9), high = Math.max(m.line, 0.02), k = Math.floor(high / one + 1e-6); c.beginPath(); c.moveTo(foot[0], foot[1] + 1.5); c.lineTo(top[0], top[1]); c.lineWidth = w + 3; c.strokeStyle = `rgba(${DARK},${(0.62 * a).toFixed(3)})`; c.stroke();
    for (const odd of [0, 1]) { c.beginPath(); for (let i = odd; i <= k; i += 2) { const p = at(i * one, out), r = at(Math.min(high, (i + 1) * one), out); if (p && r) { c.moveTo(p[0], p[1]); c.lineTo(r[0], r[1]); } } c.lineWidth = w; c.strokeStyle = `rgba(${odd ? BLUE : WHITE},${a.toFixed(3)})`; c.stroke(); }
    // The tags go on the far side of the rod; where there is no room for them, on its near side, over the leaves.
    const size = u * 1.12, tall = u * 1.95, long = Math.max(g.wide(m.tag, size, 700), m.truth === null ? 0 : g.wide(m.says, size, 700)) + u * 1.1, tip = u * 0.55, high0 = at(s.high, out)!, far = Math.max(long, g.wide(m.most, size, 700) + u * 1.1) + tip + w + 3, taken = side > 0 ? [g.bar, g.right] : [g.left], edge = taken.reduce((e, q) => (q && high0[1] - tall * 1.7 < q.y ? Math[side > 0 ? 'min' : 'max'](e, q.x - 8 * side) : e), side > 0 ? g.w - g.pads.r - 6 : g.pads.l + 6), fits = (edge - high0[0]) * side > far && (edge - top[0]) * side > far, way = fits ? side : -side, off = (w / 2 + 3) * way;
    let y1 = top[1], y2 = 0; const his = m.truth === null ? null : at(m.truth, out); if (his) { y2 = his[1]; const d = y2 - y1, gap = tall + 5; if (Math.abs(d) < gap) { const push = ((gap - Math.abs(d)) / 2) * m.shown, up = d < 0 || (d === 0 && m.truth! >= m.line) ? 1 : -1; y1 += push * up; y2 -= push * up; } }
    { const x1 = top[0] + off, x2 = x1 + (tip + long) * way, over = (q: { x: number; y: number } | null, way: number): number => (q && (way < 0 ? Math.min(x1, x2) - q.x : q.x - Math.max(x1, x2)) < 4 ? q.y : 0), under = Math.max(g.pads.t, over(g.left, -1), over(g.bar, 1), over(g.right, 1)), low = Math.max(0, under + tall / 2 + 4 - (his ? Math.min(y1, y2) : y1)); y1 += low; y2 += low; } // not under the buttons of a telephone, and not under the numbers
    { const small = u * 0.82, clear = tall / 2 + small * 0.75, plate = g.plate; g.plate = true; for (let i = m.many; i * one <= high + 1e-6; i += m.many) { const p = at(i * one, out); if (!p || (way === side && (Math.abs(p[1] - y1) < clear || (his && Math.abs(p[1] - y2) < clear))) || taken.some((q) => q && p[1] - small < q.y && (p[0] + (w + small * 2.4) * side - q.x) * side > 0)) continue; g.say(String((i / m.many) * m.count), p[0] + (w / 2 + 3 + small * 0.4) * side, p[1] + small * 0.36, small, a, side > 0 ? 'left' : 'right', WHITE, 700); } g.plate = plate; }
    if (m.eye && a > 0.5) { const p = g.at(m.eye.x, m.eye.y, m.eye.z), x = p?.x ?? 0, y = p?.y ?? 0, r = at(m.line, 0); if (p && r) { c.beginPath(); c.setLineDash([3, 7]); c.moveTo(x, y); c.lineTo(r[0], r[1]); c.lineWidth = 1.8; c.strokeStyle = `rgba(${GOLD},${(0.6 * a).toFixed(3)})`; c.stroke(); c.setLineDash([]); } }
    const line = (h: number, color: string, b: number, thick: number, dash = false): void => { const p = at(h, -(t.r + 0.6) * side), r = at(h, out); if (!p || !r || b <= 0.01) return; c.beginPath(); c.moveTo(p[0], p[1]); c.lineTo(r[0], r[1]); if (!dash) { c.lineWidth = thick + 3; c.strokeStyle = `rgba(${DARK},${(0.45 * b).toFixed(3)})`; c.stroke(); } else c.setLineDash([12, 9]); c.lineWidth = thick; c.strokeStyle = `rgba(${color},${b.toFixed(3)})`; c.stroke(); c.setLineDash([]); };
    if (m.faint > 0.01) { line(m.ghost, GOLD, m.faint * a, 3, true); const p = at(m.ghost, 0); if (p) g.arrow(p[0], p[1] - 15, 0, 9, GOLD, m.faint * a); }
    if (his) line(m.truth!, WHITE, m.shown * a, 3); line(m.line, GOLD, a, m.there ? 4.5 : 3.5); if (his) this.tag(g, his[0] + off, his[1], y2, way, tip, long, tall, size, m.says, WHITE, m.shown * a); this.tag(g, top[0] + off, top[1], y1, way, tip, long, tall, size, m.tag, GOLD, a);
  }
  /** How far beside the trunk the rod may stand, metres: however wide the tree is, in the finished picture neither the rod nor its numbers are cut off at the edge. */
  private room(g: Glass, s: Shot): number {
    const { tree: t, side } = s, sy = Math.sin(s.yaw), cy = Math.cos(s.yaw), dx = t.x - s.x, dz = t.z - s.z, flat = dx * sy - dz * cy, aside = (dx * cy + dz * sy) * side, edge = g.w / 2 - (side > 0 ? g.pads.r : g.pads.l) - g.u * 1.8 - 10; let least = Infinity;
    for (const h of [0, s.high]) { const deep = flat * Math.cos(s.pitch) + (t.y + h - s.y) * Math.sin(s.pitch); if (deep > 0.5) least = Math.min(least, (edge * deep * s.k * 2) / g.h - aside); } return least;
  }
  /** A plate with one end pointed toward the rod; `y`: where its line is, `at`: where there is room for it. */
  private tag(g: Glass, x: number, y: number, at: number, way: number, tip: number, long: number, tall: number, size: number, says: string, color: string, a: number): void {
    if (a <= 0.01) return; const { c } = g, x1 = x + tip * way, x2 = x1 + long * way, h = tall / 2; c.beginPath(); c.moveTo(x, y); c.lineTo(x1, at - h); c.lineTo(x2, at - h); c.lineTo(x2, at + h); c.lineTo(x1, at + h); c.closePath(); c.lineWidth = 3; c.strokeStyle = `rgba(${DARK},${(0.6 * a).toFixed(3)})`; c.stroke(); c.fillStyle = `rgba(${color},${a.toFixed(3)})`; c.fill();
    c.font = `700 ${size.toFixed(1)}px ${FACE}`; c.textAlign = 'center'; c.fillStyle = `rgba(${DARK},${a.toFixed(3)})`; c.fillText(says, (x1 + x2) / 2, at + size * 0.355);
  }
}
