/**
 * Numbers. Math.hypot, Math.sin and Math.exp are calls out of compiled code and were half of what the animals cost; these are a few
 * multiplications each and good to 1e-6, which is a thousandth of a millimetre on an animal.
 */
export const wrap = (a: number): number => a - Math.PI * 2 * Math.round(a / (Math.PI * 2));
export const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x);
export const smooth = (x: number): number => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
export const len2 = (x: number, y: number): number => Math.sqrt(x * x + y * y);
export const len3 = (x: number, y: number, z: number): number => Math.sqrt(x * x + y * y + z * z);
export const sin = (x: number): number => { const k = Math.round(x * 0.3183098861837907), y = x - k * Math.PI, q = y * y, s = y * (1 + q * (-0.16666667 + q * (0.008333331 + q * (-0.00019840874 + q * (2.7525562e-6 - q * 2.3889859e-8))))); return k & 1 ? -s : s; };
export const cos = (x: number): number => sin(x + Math.PI / 2);
/** Cosine of x when its sine is known already. */
export const cosOf = (x: number, s: number): number => { const c = Math.sqrt(Math.max(0, 1 - s * s)); return Math.round(x * 0.3183098861837907) & 1 ? -c : c; };
/** Share of the way made in a step of the length x (time by rate) toward a goal, 1 − e^−x; never too far, whatever the frame rate. */
export const ease1 = (x: number): number => 1 - 1 / (1 + x * (1 + x * (0.48 + x * 0.235)));
/** Pauses for work that happens while the visitor walks: goes on at once until `ms` are used up, then with the next picture; `next` waits for it in any case. */
export type Pause = (next?: boolean) => Promise<void> | undefined;
export function slices(ms = 2.5): Pause { let t = performance.now(); return (next = false) => (!next && performance.now() - t < ms ? undefined : new Promise<void>((ok) => { requestAnimationFrame(() => setTimeout(() => { t = performance.now(); ok(); })); })); }
