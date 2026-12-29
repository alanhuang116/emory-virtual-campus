import type { Text } from '../../../ui/host.ts';

/**
 * The board and its rules. Everything counts from the middle of its face, in metres, as whoever throws sees it: x to his left, y up.
 */
export const BOARD = {
  /** Height of the middle over the ground, and from its face to the line. */ height: 1.73, line: 2.37, /** From the top, clockwise. */ numbers: [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5],
  /** Outer radius of the inner and the outer bull; inner and outer edge of the trebles, of the doubles; of the whole board; of the soft ring around it; half the breadth and half the height of the cork behind that. */ bull: 0.00635, outer: 0.0159, treble: [0.099, 0.107], double: [0.162, 0.17], edge: 0.2255, foam: 0.345, cork: [0.38, 0.44],
} as const;
/** Where a dart may stick: in a field that counts, outside the doubles, in the ring around the board or the cork behind it, or nowhere: it lies on the ground. */
export type Ring = 'inner' | 'outer' | 'single' | 'double' | 'treble' | 'rim' | 'foam' | 'floor';
export interface Hit { x: number; y: number; ring: Ring; /** 1 to 20, 25 for both bulls, 0 for none. */ number: number; points: number }

const SECTOR = Math.PI / 10, RINGS = [BOARD.bull, BOARD.outer, BOARD.treble[0], BOARD.treble[1], BOARD.double[0], BOARD.double[1]], /** Half the breadth of a wire, and two darts are never closer than this: the barrel of one keeps the other away. */ WIRE = 0.0008, APART = 0.0068;
/** One of so many darts that meet a wire bounces off. */ const BOUNCE = 0.2;

/** What a dart counts that sticks there. */
export function judge(x: number, y: number): Hit {
  const r = Math.hypot(x, y), b = BOARD, hit = (ring: Ring, number: number, times: number): Hit => ({ x, y, ring, number, points: number * times });
  if (r <= b.bull) return hit('inner', 25, 2); if (r <= b.outer) return hit('outer', 25, 1); if (Math.abs(x) > b.cork[0] || Math.abs(y) > b.cork[1]) return hit('floor', 0, 0); if (r > b.edge) return hit('foam', 0, 0); if (r > b.double[1]) return hit('rim', 0, 0);
  const n = b.numbers[((Math.round(Math.atan2(-x, y) / SECTOR) % 20) + 20) % 20]; return r > b.double[0] ? hit('double', n, 2) : r > b.treble[0] && r <= b.treble[1] ? hit('treble', n, 3) : hit('single', n, 1);
}
/** How far behind the face of the board it sticks: the ring lies a little deeper, the cork at the back of the cabinet; the frame and the doors stand before it. */
export function depth(h: Hit): number { const r = Math.hypot(h.x, h.y); return r <= BOARD.edge ? 0 : h.ring === 'floor' ? -0.03 : r < BOARD.foam ? 0.012 : 0.04; }
/** The nearest wire: how far it is, and the way from it to the point (left in `away`). */
function wire(x: number, y: number, away: [number, number]): number {
  const r = Math.hypot(x, y) || 1e-6, ux = x / r, uy = y / r; let best = 1; for (const q of RINGS) { const d = r - q; if (Math.abs(d) < best) { best = Math.abs(d); const s = d < 0 ? -1 : 1; away[0] = ux * s; away[1] = uy * s; } }
  if (r > BOARD.outer && r < BOARD.double[1]) { const a = Math.atan2(-x, y) / SECTOR - 0.5, d = (a - Math.round(a)) * SECTOR * r; if (Math.abs(d) < best) { best = Math.abs(d); const s = d < 0 ? -1 : 1; away[0] = -uy * s; away[1] = ux * s; } } return best;
}
const W: [number, number] = [0, 0];
/** Where a dart ends up that is thrown at this point: beside the wire it meets, beside the darts that are there already; or on the ground, when the wire throws it back. */
export function lands(x: number, y: number, stuck: readonly { x: number; y: number }[], chance: () => number): Hit {
  if (wire(x, y, W) < WIRE && chance() < BOUNCE) { const h = judge(x, y); h.ring = 'floor'; h.number = h.points = 0; return h; }
  for (let i = 0; i < 6; i++) {
    let moved = false; for (const s of stuck) { let dx = x - s.x, dy = y - s.y; const d = Math.hypot(dx, dy); if (d >= APART) continue; if (d < 1e-5) { dx = 0; dy = 1; } else { dx /= d; dy /= d; } x = s.x + dx * (APART + 1e-5); y = s.y + dy * (APART + 1e-5); moved = true; }
    const d = wire(x, y, W); if (d < WIRE) { x += W[0] * (WIRE + 1e-4 - d); y += W[1] * (WIRE + 1e-4 - d); moved = true; } if (!moved) break;
  } return judge(x, y);
}
/** What it is called. */
export function called(h: Hit): Text {
  const n = h.number; switch (h.ring) {
    case 'inner': return { en: 'Bullseye', zh: '内牛眼' }; case 'outer': return { en: 'Outer bull', zh: '外牛眼' }; case 'treble': return { en: `Treble ${n}`, zh: `三倍 ${n}` }; case 'double': return { en: `Double ${n}`, zh: `两倍 ${n}` }; case 'single': return { en: `Single ${n}`, zh: `单倍 ${n}` };
    case 'rim': return { en: 'Outside the wire', zh: '外圈' }; case 'foam': return { en: 'Into the surround', zh: '扎在挡板上' }; case 'floor': return { en: 'Bounced out', zh: '弹掉了' };
  }
}
