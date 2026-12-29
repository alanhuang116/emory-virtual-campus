import type { Grasp, Handling } from '../contracts.ts';
import { follow, glide, type Key } from '../hands.ts';

/**
 * Taking something out of the bag on his back and putting it away again, on his feet, the same in every game: the hand goes round behind him, closes, comes out beside the hip and stands before him. Whoever has no bag takes it from
 * where a coat has its pocket; the movement is the same.
 * Everything counts from the chest, for the right hand; the left one does it the other way round. Seconds.
 */
export const TAKE = { /** From now on it is in the hand. */ has: 0.62, /** It is before him. */ over: 1.3 } as const, PUT = { /** Until now it is in the hand. */ has: 0.72, over: 1.3 } as const;
const TAKES: readonly Key[] = [
  [0, 0, -0.33, -0.36, -0.04, -0.2, -0.95, -0.2, 0.6, 0, -0.8, 0.2, 0.2, 0.2],
  [0.27, 1, -0.39, -0.28, -0.12, 0.05, -0.75, -0.65, 1, 0, 0.05, 0.1, 0.1, 0.1],
  [0.48, 1, -0.225, -0.18, -0.31, 0.35, -0.55, -0.75, 0.93, 0.2, 0.3, 0.12, 0.12, 0.12],
  [0.62, 1, -0.215, -0.19, -0.32, 0.35, -0.55, -0.75, 0.93, 0.2, 0.3, 0.45, 0.5, 0.5],
  [0.92, 1, -0.37, -0.24, 0.04, 0, -0.35, 0.94, 1, 0.2, 0.05, 0.45, 0.5, 0.5],
  [1.3, 1, -0.17, -0.05, 0.36, 0.3, 0.15, 0.93, 0.35, 0.9, -0.1, 0.45, 0.5, 0.5],
];
const PUTS: readonly Key[] = [
  [0, 1, -0.17, -0.05, 0.36, 0.3, 0.15, 0.93, 0.35, 0.9, -0.1, 0.45, 0.5, 0.5],
  [0.36, 1, -0.37, -0.24, 0.04, 0, -0.35, 0.94, 1, 0.2, 0.05, 0.45, 0.5, 0.5],
  [0.64, 1, -0.215, -0.19, -0.32, 0.35, -0.55, -0.75, 0.93, 0.2, 0.3, 0.45, 0.5, 0.5],
  [0.8, 1, -0.225, -0.18, -0.31, 0.35, -0.55, -0.75, 0.93, 0.2, 0.3, 0.12, 0.12, 0.12],
  [1.02, 1, -0.39, -0.28, -0.12, 0.05, -0.75, -0.65, 1, 0, 0.05, 0.12, 0.12, 0.12],
  [1.3, 0, -0.33, -0.36, -0.04, -0.2, -0.95, -0.2, 0.6, 0, -0.8, 0.2, 0.2, 0.2],
];
/** Seconds, turned toward the hand, leaning over to it, the head after it. */
const BENDS = [[0, 0, 0, 0], [0.32, 0.12, 0.05, 0.12], [0.62, 0.2, 0.07, 0.24], [0.95, 0.06, 0.02, 0.1], [1.3, 0, 0, 0]] as const, BENDS_IN = [[0, 0, 0, 0], [0.4, 0.08, 0.02, 0.12], [0.68, 0.2, 0.07, 0.24], [1, 0.1, 0.03, 0.08], [1.3, 0, 0, 0]] as const;

/** The hand at `t` seconds on its way: out of the bag, or back in. `soon`: where it goes at the end or comes from in the beginning, so that nothing jumps there. */
function way(k: readonly Key[], t: number, out: Grasp, side: 'left' | 'right'): Grasp { follow(k, t, out); if (side === 'left') { out.at[0] *= -1; out.fingers[0] *= -1; out.palm[0] *= -1; } const e = (out.elbow ??= [0, 0, 0]); e[0] = side === 'left' ? 0.65 : -0.65; e[1] = -0.15; e[2] = -0.75; return out; }
export const takes = (t: number, out: Grasp, side: 'left' | 'right' = 'right'): Grasp => way(TAKES, t, out, side);
export const puts = (t: number, out: Grasp, side: 'left' | 'right' = 'right'): Grasp => way(PUTS, t, out, side);
/** What the back and the head do about it. */
export function bends(t: number, into: boolean, h: Handling, side: 'left' | 'right' = 'right'): void { const k = into ? BENDS_IN : BENDS, s = side === 'left' ? 1 : -1; h.twist = glide(k, t, 1) * s; h.side = glide(k, t, 2) * s; const q = (h.head ??= [0, 0, 0]); q[0] = glide(k, t, 3) * 0.7; q[1] = glide(k, t, 3) * s; q[2] = 0; }
