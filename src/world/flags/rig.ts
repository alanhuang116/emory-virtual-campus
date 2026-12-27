/** What flies on the two poles and how it hangs there, in metres from the foot of the pole: for the cloth (cloth.ts), which lives in a worker, and for the picture (../flags.ts). */

/** One flag: its size, the height of its upper edge, and meshes of its net along the fly and up the hoist. */
export interface Sheet { w: number; h: number; top: number; nu: number; nv: number }
/** The wind at the flags in m/s (x east, z south), how uneven it is (0 … 1), and how wet the cloth is. */
export interface Air { x: number; z: number; gust: number; wet: number }

/** The Stars and Stripes, ten by six feet, and under it the flag of the university, eight by five. Photographs of the pole on the Quadrangle show both, and a hoist that is an eighth of the pole. */
export const FLY = [{ w: 3.05, h: 1.83, top: 13.7 }, { w: 2.44, h: 1.52, top: 11.25 }] as const;
/** Width of the canvas band along the hoist. */
export const BAND = 0.045;
/** Meshes of both nets, and small steps in a sixtieth of a second. */
export const NETS = { full: { net: [[40, 24], [32, 20]], steps: 6 }, small: { net: [[28, 17], [22, 14]], steps: 5 } } as const;
export type NetSize = keyof typeof NETS;
export const sheets = (size: NetSize): Sheet[] => FLY.map((f, i) => ({ ...f, nu: NETS[size].net[i][0], nv: NETS[size].net[i][1] }));
/** Seconds from one snapshot of the cloth to the next. The picture draws a curve through four of them. */
export const EVERY = 1 / 30;

/** Radius of the pole at height y (tools/props/furniture.py, flagpole). */
export const poleAt = (y: number): number => 0.085 - (0.045 * Math.max(0, y - 3)) / 11;
/** The halyard: from the wheel at the top of the pole to the cleat, both on the same side of it (radians from east to south): heights, and how far from the middle of the pole. */
export const ROPE = { side: 0.95, top: 13.9, topOut: 0.088, foot: 1.32, footOut: 0.128 };
/** Where the rope is at height y as long as nothing pulls at it. */
export const ropeAt = (y: number): number => ROPE.topOut + ((ROPE.footOut - ROPE.topOut) * (ROPE.top - y)) / (ROPE.top - ROPE.foot);

/** What the page asks for: the next snapshot in this wind, written into `back`, a buffer that is no longer needed. With `net` everything begins anew. `run` comes back with the answer. */
export interface Ask { run: number; air: Air; net?: NetSize; back?: Float32Array }
export interface Answer { run: number; at: Float32Array }
