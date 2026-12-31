import * as THREE from 'three';
import { desk, type Desk } from './desk.ts';
import { BUILDS } from './figure.ts';
import { ease } from './flow.ts';
import type { Lane, Student } from './folk.ts';
import type { Chalk, Stand } from './gear.ts';
import { Thrower } from './thrower.ts';

/** Where the one who watches stands: beside the lane, well out of the way of the darts, and so that the way to the slate leads almost straight to it. x, z, and turned so far to the left of the board. */
export const WATCH = { x: 1.2, z: -1.1, turn: -2.45 } as const;
/** He walks in a bend, and people of the crowd stop before they are quite there: so far beside the place where he is to stand he is sent, metres in the lane; and how fast he walks, m/s. */ const BEND = [0.073, 0.036] as const, PACE = 1.15;
/** So far from there the arm begins to rise; and so far the hand comes off the slate before it sinks. */ const RISES = 0.62, BACK = 0.07;

/**
 * The third student keeps the score, a piece of chalk in the right hand from beginning to end. As soon as a total has to go on the slate he comes to it, the arm rising with his last step, writes, takes the hand back and looks
 * whether one can read it, lets the arm sink, and only then turns and steps aside again.
 */
export class Scribe {
  readonly body: Thrower; private does: 'waits' | 'comes' | 'writes' | 'looks' | 'backs' = 'waits'; private t = 0; private pen = new THREE.Vector3(); private from = new THREE.Vector3(); private wait = 0; private place: Desk | null = null; /** What his arm does: nothing, it has come up, it is at the slate. */ private arm: 0 | 1 | 2 = 0; /** Where those stand who throw. */ private players: THREE.Vector3;
  constructor(readonly doll: Student, private stand: Stand, private lane: Lane, scene: THREE.Object3D, private chalk: Chalk, private scratch: (at: THREE.Vector3, seconds: number) => void) {
    doll.a.umbrella = false; doll.read(); this.players = new THREE.Vector3(0, 1.5, -2.4).applyMatrix4(lane.out); doll.stare(this.players); const b = (this.body = new Thrower(doll)); b.laneOf = (m, out) => out.multiplyMatrices(lane.into, m); b.worldOf = (m, out) => out.multiplyMatrices(lane.out, m); b.chalk(chalk); (doll.actor as { trifle?: Thrower['pinches'] }).trifle = b.pinches; chalk.shown(scene, true);
  }
  /** There is nothing to write. */ get idle(): boolean { return this.does === 'waits' && !this.stand.slates[0].busy; }
  /** Nobody has to wait for him before the next dart. */ get aside(): boolean { return this.does === 'waits' || (this.does === 'backs' && this.doll.far < 0.35); }
  private is(d: Scribe['does']): void { this.does = d; this.t = 0; }
  /** A place of the slate in the lane. */ private on(p: THREE.Vector3, out: THREE.Vector3): THREE.Vector3 { return out.copy(p).applyMatrix4(this.stand.doors[0]); }
  /** `room`: there is nothing before the slate on which he would step. */
  step(dt: number, room: boolean): void {
    const { doll, body, stand, pen } = this, slate = stand.slates[0]; doll.step(dt); body.read(dt); if (this.does === 'waits' && !slate.busy) return; this.t += dt; switch (this.does) {
      case 'waits': if (room && (this.wait += dt) > 0.3) {
        this.wait = 0; this.is('comes'); this.arm = 0; const d = (this.place = desk(BUILDS[doll.build], body.writes, doll.size, stand.doors[0], slate.middle)); doll.use(body.plan); doll.walk([d.x + BEND[0], d.z + BEND[1]], d.turn, PACE); body.eyes(d.at);
      } break;
      case 'comes': if (!this.arm && (doll.far < RISES || doll.there)) { this.arm = 1; body.lifts(this.place!); } if (this.arm === 1 && ((doll.far < 0.3 && doll.speed < 0.55) || doll.there)) { this.arm = 2; this.on(slate.start, pen); body.jot(pen); body.eyes(pen); } if (doll.there) { body.settles(); this.is('writes'); } break;
      case 'writes': if (body.reaching > 0.12) break; if (slate.busy) { const s = slate.step(dt); this.on(slate.pen, pen); if (s) this.scratch(pen, s); } else { this.from.copy(pen); this.is('looks'); } break;
      case 'looks': { /* first the hand comes off the slate, then it sinks and he sees what he has written; he does not turn before the arm is on its way down to his side */
        const k = ease(0, 0.3, this.t), w = this.place!.way; pen.set(this.from.x - Math.sin(w) * BACK * k, this.from.y, this.from.z - Math.cos(w) * BACK * k); if (this.t > 0.1) body.eyes(this.place!.at); if (this.t > 0.14 && this.arm) { this.arm = 0; body.lowers(); } if (this.t > 0.82) { body.eyes(null); this.is('backs'); doll.walk([WATCH.x, WATCH.z], WATCH.turn, PACE); } break;
      }
      case 'backs': if (doll.there) { this.is('waits'); doll.use(null); doll.stare(this.players); } break;
    } body.step(dt);
  }
  /** The game is over, or he has to go: what is still to be written is there at once. */
  off(): void { this.stand.slates[0].flush(); this.chalk.dispose(); this.body.drop(); }
}
