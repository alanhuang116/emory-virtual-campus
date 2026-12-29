import * as THREE from 'three';
import type { Lane, Student } from './folk.ts';
import type { Chalk, Stand } from './gear.ts';
import { chalkAt, Thrower } from './thrower.ts';

/** Where the one who watches stands: beside the lane, well out of the way of the darts; and before the slate. x, z, and turned so far to the left of the board. */
export const WATCH = { x: 1.3, z: -0.86, turn: -2.45 } as const; const WRITE = { x: 0.87, z: -0.47, turn: -0.62 } as const;

/** The third student keeps the score: as soon as a total has to go on the slate he comes to it, takes a piece of chalk from the shelf of the door, writes, puts it back and steps aside again. */
export class Scribe {
  readonly body: Thrower; private does: 'waits' | 'comes' | 'takes' | 'writes' | 'lays' | 'backs' = 'waits'; private t = 0; private pen = new THREE.Vector3(); private face = new THREE.Vector3(); private lies = new THREE.Matrix4(); private wait = 0; /** Where those stand who throw. */ private players: THREE.Vector3;
  constructor(readonly doll: Student, private stand: Stand, private lane: Lane, private scene: THREE.Object3D, private chalk: Chalk, private scratch: (at: THREE.Vector3) => void) {
    doll.a.umbrella = false; doll.read(); this.players = new THREE.Vector3(0, 1.5, -2.4).applyMatrix4(lane.out); doll.stare(this.players); const b = (this.body = new Thrower(doll)), d = stand.doors[0]; b.laneOf = (m, out) => out.multiplyMatrices(lane.into, m); b.worldOf = (m, out) => out.multiplyMatrices(lane.out, m); this.face.set(0, 0, 1).transformDirection(d); chalkAt(new THREE.Vector3(0.11, 1.508, -0.02).applyMatrix4(d), this.face, 0.03, this.lies);
  }
  /** There is nothing to write. */ get idle(): boolean { return this.does === 'waits' && !this.stand.slates[0].busy; }
  /** Nobody has to wait for him before the next dart. */ get aside(): boolean { return this.does === 'waits' || (this.does === 'backs' && this.doll.far < 0.35); }
  private is(d: Scribe['does']): void { this.does = d; this.t = 0; }
  /** `room`: there is nothing before the slate on which he would step. */
  step(dt: number, room: boolean): void {
    const { doll, body, stand, pen } = this, slate = stand.slates[0]; doll.step(dt); if (this.does === 'waits' && !slate.busy) return; body.read(dt); this.t += dt; switch (this.does) {
      case 'waits': if (room && (this.wait += dt) > 0.3) { this.wait = 0; this.is('comes'); doll.use(body.plan); doll.walk([WRITE.x, WRITE.z], WRITE.turn, 1.15); } break;
      case 'comes': if (doll.there) { this.is('takes'); this.chalk.at.multiplyMatrices(this.lane.out, this.lies); body.pick(this.chalk, this.lies, () => { this.chalk.moved(); this.chalk.shown(this.scene, true); pen.copy(slate.start).applyMatrix4(stand.doors[0]); body.jot(pen, this.face); this.is('writes'); }); } break;
      case 'writes': if (body.reaching > 0.02) break; if (slate.busy) { if (slate.step(dt)) this.scratch(pen); pen.copy(slate.pen).applyMatrix4(stand.doors[0]); } else if (this.t > 0.2) { this.is('lays'); body.lay(this.lies, () => { this.chalk.shown(this.scene, false); this.is('backs'); doll.walk([WATCH.x, WATCH.z], WATCH.turn, 1.15); }); } break;
      case 'backs': if (doll.there) { this.is('waits'); doll.use(null); doll.stare(this.players); } break;
    } body.step(dt);
  }
  /** The game is over, or he has to go: what is still to be written is there at once. */
  off(): void { this.stand.slates[0].flush(); this.chalk.dispose(); this.body.drop(); }
}
