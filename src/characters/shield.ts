import { rotate, type Limbs } from './limbs.ts';
import type { Pose } from './pose.ts';
import type { Exact } from './poses.ts';

const HAND = new Float32Array(3), FINGERS = new Float32Array(3), DOWN = new Float32Array(3), ELBOW = new Float32Array([-1, 0.75, 0.4]);

/**
 * Nothing better to hold over the head than a hand: some of those who run through the rain do that.  The flat right hand lies across the front of the head, a finger's breadth over the hair, the elbow
 * out to the side and forwards; it goes along with the head whatever the run does to that, while the other arm swings.
 */
export class Shield implements Exact {
  readonly nod = [0, 0, 0]; readonly keen = 0; private k = 0;
  /** So far up, 0 … 1. */
  up(k: number): this { this.k = k * k * (3 - 2 * k); return this; }
  body(): void {}
  arms(p: Pose, l: Limbs): void {
    const { P, D } = l.sk, k = this.k, o = l.anim.bone('Head'), a = o * 3; if (k < 0.01) return;
    HAND[0] = -0.035; HAND[1] = 0.225; HAND[2] = 0.125; rotate(D, o * 4, HAND, HAND); for (let i = 0; i < 3; i++) HAND[i] += P[a + i]; const b = 4 * k * (1 - k); HAND[0] -= 0.2 * b; HAND[2] += 0.16 * b;   // on its way up it goes round the face
    FINGERS[0] = 0.93; FINGERS[1] = 0.16; FINGERS[2] = 0.24; rotate(D, o * 4, FINGERS, FINGERS); DOWN[0] = 0; DOWN[1] = -1; DOWN[2] = -0.25; rotate(D, o * 4, DOWN, DOWN);
    l.place(p, 'right', HAND, FINGERS, DOWN, k, ELBOW, 0.85 * k); l.grip(p, 'right', 0.15, 0.12, 0.12, k); l.sk.solve(p, l.arm.right.c, l.arm.right.last);
  }
}
