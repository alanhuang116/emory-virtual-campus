import * as THREE from 'three';
import type { Handling } from '../contracts.ts';
import { grasp, held, type Hold } from '../hands.ts';
import { bends, puts, PUT, TAKE, takes } from './bag.ts';
import { Toy } from './kit.ts';

const HOLD: Hold = { at: [0, 0, 0], fingers: [0, 0, 1], palm: [0, 1, 0], curl: [0.45, 0.5, 0.5] }, M = new THREE.Matrix4(), TENTH = new THREE.Matrix4().makeScale(0.1, 0.1, 0.1); /* small things lie ten times as large in the library */
/** Only the way out of the bag and back so far. */
export default class Bubbles extends Toy {
  readonly name = 'bubbles'; private t = 0; private leg: 'out' | 'has' | 'in' = 'out'; private plan: Handling = { right: grasp(), left: null, w: 1 }; private thing: THREE.Object3D | null = null;
  begin(): boolean { this.t = 0; this.leg = 'out'; this.thing ??= this.d.props!.field.node('uav_body', 0x8899aa); this.thing.matrixAutoUpdate = false; this.d.player.use(this.plan); this.start({ id: 'bubbles', hints: [{ key: 'G', text: { en: 'put it away', zh: '收起来' } }], afoot: true }); return true; }
  protected override action(a: string): void { if (a === 'use' && this.leg === 'has') { this.leg = 'in'; this.t = 0; } }
  protected end(): void { this.d.player.use(null); this.thing?.removeFromParent(); }
  update(dt: number): void {
    if (!this.on) return; this.t += dt; const h = this.plan, r = h.right!; if (this.leg === 'in') { puts(this.t, r); bends(this.t, true, h); if (this.t > PUT.over) { this.quit(); return; } } else { takes(this.t, r); bends(this.t, false, h); if (this.leg === 'out' && this.t > TAKE.over) this.leg = 'has'; }
    const o = this.thing!, seen = this.leg === 'in' ? this.t < PUT.has : this.t > TAKE.has; if (seen !== !!o.parent) { if (seen) this.ctx.scene.add(o); else o.removeFromParent(); } if (!seen) return; const f = this.d.player.figure; if (f?.hand) { f.hand('right', M); held(M, HOLD, o.matrix).multiply(TENTH); o.matrixWorldNeedsUpdate = true; }
  }
}
