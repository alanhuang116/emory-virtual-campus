import * as THREE from 'three';
import type { EnvironmentState } from '../core/types.ts';
import type { DoingsHost } from './doings.ts';
import type { Agent } from './npc.ts';
import { Mask } from './poses.ts';

/** Somebody with a paper cup. */
interface Held { a: Agent; stay: number; o: THREE.Object3D }
/** How the cup lies in the right hand, in the axes of `palm` (poses.ts: +X to the thumb, +Y along the fingers, +Z out of the palm): upright, thumb and fingers round its middle. */
const GRIP = new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, -1)).setPosition(-0.055, 0, 0.036), M = new THREE.Matrix4();
/** Metres from the visitor beyond which a cup cannot be seen, and within which nobody finds one in their hand all of a sudden; most of them at once. */
const FAR = 45, MOST = 16;
/** How many of those who walk alone have been to a café, by the hour. */
const share = (h: number): number => (h < 6.5 || h > 21 ? 0 : h < 11 ? 0.16 : h < 17 ? 0.09 : 0.03);
const holds = (n: string | undefined): boolean => n === 'drink' || n === 'sip';

/**
 * Coffee to go.  Some of those who walk alone have a cup in their right hand, in the morning more of them than later: the arm is that of somebody who held a drink while the movement was recorded, the legs walk on, and the cup follows the hand.
 * Nobody gets one while the visitor looks, but at the coffee carts (`Cafe` in pastimes.ts).
 */
export class Cups {
  private l: Held[] = []; private wait = 0;
  constructor(private h: DoingsHost) {}
  /** From now on they have one. */
  give(a: Agent): void { if (this.has(a)) return; const o = this.h.thing('cup'); if (!o) return; o.visible = false; this.h.scene.add(o); this.l.push({ a, stay: a.stay, o }); }
  has(a: Agent): boolean { return this.l.some((c) => c.a === a && c.stay === a.stay); }
  private drop(i: number): void { const { o } = this.l[i]; o.removeFromParent(); this.h.drop(o); this.l.splice(i, 1); }
  /** Who gets one, and whose is empty. `room`: so many people take part in something, as a measure of the size of the crowd. */
  update(dt: number, e: EnvironmentState, room: number, ready: boolean): void {
    const wet = e.rain > 0.08 || e.snowfall > 0.08; for (let i = this.l.length - 1; i >= 0; i--) { const { a, stay } = this.l[i]; if (!a.alive || a.stay !== stay || (wet && (a.unseen > 0.4 || a.dist > FAR || a.over === null)) || (a.mode === 'lawn' && a.unseen > 0.4)) this.drop(i); }
    if (!ready || wet || (this.wait -= dt) > 0) return; this.wait = 0.5; const most = Math.min(MOST, Math.ceil(room * 0.12)), k = share(e.hour);
    for (const a of this.h.sim.agents) {
      if (this.l.length >= most) return; if (!a.alive || a.mode !== 'walk' || a.group || a.runner || a.late || a.hurry || a.chair || a.part || a.tour || a.held || a.over || (a.dist < FAR && a.unseen < 0.4)) continue;
      const q = a.row * 0.618034 + a.stay * 0.754878; if (q - Math.floor(q) < k && !this.has(a)) this.give(a);   // once in a life: whoever has none now gets none later either
    }
  }
  /** Every frame, after everybody has moved and before they are drawn. */
  frame(wet: boolean): void {
    for (const { a, stay, o } of this.l) {
      if (!a.alive || a.stay !== stay) { o.visible = false; continue; } const c = this.h.anim.clip(a.gender, 'drink'), over = a.over === c;
      if (wet) { if (over) a.overOn = false; } else if (a.tour && a.speed === 0 && holds(a.b.name)) { if (over) a.overOn = false; } else if (over) a.overOn = true; else if (!a.over) this.h.sim.overlay(a, c, Mask.RightArm);   // they stand there and drink with their whole body; everybody else only holds it
      const up = (over ? a.ow : 0) + (holds(a.b.name) ? a.mix : 0) + (holds(a.a.name) ? 1 - a.mix : 0); o.visible = up > 0.55 && a.dist < FAR && a.unseen < 0.5 && a.shade > 0.5 && a.far > 0.7; if (o.visible) this.h.hand(a, M).multiply(GRIP).decompose(o.position, o.quaternion, o.scale);
    }
  }
  dispose(): void { while (this.l.length) this.drop(this.l.length - 1); }
}
