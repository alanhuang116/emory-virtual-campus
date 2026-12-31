import type { Input } from '../../../player/input.ts';

const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), soft = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** The picture itself, not a button or a page that lies over it. */ const picture = (e: Event): boolean => { const t = e.target as Element | null; return !!t && (t.tagName === 'CANVAS' || !!t.closest?.('.tfield')); };

/**
 * One thing goes up and down and one key says that it is there: with whatever he plays, there is nothing else to find out. The mouse pushes the line, or it follows the pointer where nothing holds that; a finger takes it along or taps where it shall be; W and S, the arrows, the wheel and both sticks move it as well.
 * Nothing is listened to while a page lies over the picture.
 */
export class Hand {
  /** He has moved it since `clear`. */ moved = false; /** Pixels up that have not been read yet; and where he points, pixels from above. */ private up = 0; private at: number | null = null; private yes = false; /** How long the keys have been down; how fast the mouse goes, pixels a second; and for how long a press that has already counted is not counted once more. */ private long = 0; private fast = 0; private quiet = 0; private was = true; private finger: { id: number; x: number; y: number; y0: number; t: number; far: number } | null = null; private off: (() => void)[] = [];
  constructor(private keys: Input) {}
  listen(on: boolean): void {
    for (const f of this.off) f(); this.off = []; this.finger = null; if (!on) return; const add = (n: string, f: (e: PointerEvent) => void): void => { addEventListener(n, f as EventListener, true); this.off.push(() => removeEventListener(n, f as EventListener, true)); }, k = this.keys;
    add('pointerdown', (e) => { if (!k.enabled || !picture(e)) return; if (e.pointerType === 'mouse') { if (!e.button && !k.locked) { this.at = e.clientY; this.yes = true; this.quiet = 0.7; } } else if (!this.finger) this.finger = { id: e.pointerId, x: e.clientX, y: e.clientY, y0: e.clientY, t: e.timeStamp, far: 0 }; });
    add('pointermove', (e) => { if (!k.enabled) return; const f = this.finger; if (e.pointerType === 'mouse') { if (!k.locked && picture(e)) { k.device = 'mouse'; this.at = e.clientY; } } else if (f?.id === e.pointerId) { this.up += f.y - e.clientY; f.y = e.clientY; f.far = Math.max(f.far, Math.hypot(e.clientX - f.x, e.clientY - f.y0)); } });
    add('pointerup', (e) => { const f = this.finger; if (f?.id !== e.pointerId) return; this.finger = null; if (k.enabled && f.far < 9 && e.timeStamp - f.t < 350) this.at = e.clientY; }); add('pointercancel', (e) => { if (this.finger?.id === e.pointerId) this.finger = null; });
  }
  /** Whatever he did before does not count, and a key that is still down has to be let go first. */ clear(): void { this.up = this.long = this.fast = 0; this.at = null; this.yes = this.moved = false; this.was = true; }
  /** The space bar, A, or the large button on the glass. */ says(): void { if (this.keys.enabled) this.yes = true; }
  /** What he did since the last picture: pixels up, metres up (`tall`: how high the tree is about), a place where he points, and whether he says that this is it. */
  read(dt: number, tall: number): { up: number; by: number; at: number | null; yes: boolean } {
    const k = this.keys, pad = k.device === 'pad', x = k.lookY * (k.invertY ? -1 : 1), wheel = k.zoom; k.lookX = k.lookY = k.zoom = 0; const main = k.mainHeld; if (this.quiet > 0) this.quiet -= dt; else if (main && !this.was) this.yes = true; this.was = main; if (!k.enabled) { this.clear(); return { up: 0, by: 0, at: null, yes: false }; }
    let { up } = this, by = 0; if (k.device === 'mouse' && k.locked && x) { const n = -x / 0.0021; this.fast += (Math.abs(n) / Math.max(dt, 1e-3) - this.fast) * (1 - Math.exp(-dt / 0.05)); up += n * (0.55 + 0.6 * soft(250, 1500, this.fast)); /* a slow hand points, a quick one goes all the way */ this.at = null; }
    const s = clamp(k.moveY - (pad ? x / Math.max(1e-3, dt * 1.9 * k.sensitivity) : 0), -1, 1); if (Math.abs(s) > 0.06) { this.long += dt; by = Math.sign(s) * Math.pow(Math.abs(s), 1.4) * tall * (0.09 + 0.36 * Math.min(1, this.long / 1.2)) * dt; } else this.long = 0; if (wheel && !pad && k.device !== 'touch') by -= wheel * 0.25;
    const { at, yes } = this; this.up = 0; this.at = null; this.yes = false; if (up || by || at !== null) this.moved = true; return { up, by, at, yes };
  }
}
