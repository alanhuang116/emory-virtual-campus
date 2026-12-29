import * as THREE from 'three';
import type { EnvironmentState, WorldQuery } from '../core/types.ts';
import { underGlass } from '../render/glasshouse.ts';

/** So much rain makes somebody put up an umbrella, and with so little he takes it down again; where a roof is looked for, metres over the ground. */
const WET = 0.12, DRY = 0.05, FROM = 1.95, TO = 30, UP = new THREE.Vector3(0, 1, 0);

/**
 * When the visitor wants his umbrella: in the rain, on his own feet or on a seat outdoors, with a hand to spare and no roof overhead.  The leaves of a tree are no
 * roof.  Under a porch he closes it after a moment and keeps it in his hand; a while after the rain he puts it away.  Snow does not count.
 */
export class Shelter {
  /** 0 none, 1 closed in the hand, 2 over the head; and whether that can wait. */ want: 0 | 1 | 2 = 0; how: 'calm' | 'brisk' | 'quick' | 'now' = 'now';
  private rain = false; private fresh = true; private t = 0; private look = 0; private roof = false; private o = new THREE.Vector3();
  constructor(private world: WorldQuery) {}
  /** He is somebody else, or somewhere else at once: things are as if they had been so for a while. */
  reset(): void { this.fresh = true; }
  private over(x: number, y: number, z: number): boolean { return underGlass(x, y, z) || !!this.world.raycast(this.o.set(x, y + FROM, z), UP, TO - FROM); }
  /** `free`: no disc, nothing else that needs both hands; `rides`: on a bicycle, which has him in the saddle from one moment to the next, or on the shuttle; `waits`: what needs his hands lets him fold it first. */
  update(dt: number, e: EnvironmentState, p: THREE.Vector3, v: THREE.Vector3, free: boolean, rides: boolean, waits = false): void {
    this.rain = e.rain > (this.rain ? DRY : WET); if (rides) { this.want = 0; this.how = 'now'; this.t = this.look = 0; this.fresh = false; return; } if (!this.rain && !this.want) { this.how = this.fresh ? 'now' : 'calm'; this.fresh = false; this.t = this.look = 0; return; }
    // A roof over him counts when it is still there where he will be in a moment: he opens the umbrella before he steps out, and does not close it for a passage.
    if (this.rain && free && ((this.look -= dt) <= 0 || this.fresh)) { this.look = 0.2; this.roof = this.over(p.x, p.y, p.z) && this.over(p.x + v.x * 0.8, p.y, p.z + v.z * 0.8); }
    const s = Math.hypot(v.x, v.z), now = !free || !this.rain ? 0 : !this.roof ? 2 : this.want ? 1 : 0; if (now === this.want && !this.fresh) { this.t = 0; return; }
    this.t += dt; const wait = !free ? 0 : now === 2 ? (this.want ? 0.1 : 0.9) : now === 1 ? 1.2 + 0.7 * Math.min(3, s) : 2.4; if (!this.fresh && this.t < wait) return;
    this.want = now; this.how = this.fresh ? 'now' : free ? 'calm' : waits ? 'brisk' : 'quick'; this.t = 0; this.fresh = false;
  }
}
