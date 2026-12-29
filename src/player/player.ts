import * as THREE from 'three';
import type { GameContext, GameSystem, PlayerState } from '../core/types.ts';
import type { Sole } from '../characters/feet.ts';
import type { AvatarMoves, Handling, Move, MoveOptions, PlayerControl, Spot3 } from '../play/contracts.ts';
import { G } from '../render/globals.ts';
import type { Above } from '../ui/host.ts';
import { forest } from '../world/vegetation/woods.ts';
import { CameraRig, SHOTS, upright, type Shot, type Subject } from './camera.ts';
import { Crowns } from './crowns.ts';
import { Descent } from './descent.ts';
import type { Action, Input } from './input.ts';
import { STEP } from '../world/query.ts';
import { clamp, damp, Glide, GRAVITY, HEIGHT, inside, LEGS, Motor, RADIUS, smooth, SPEED, TICK, wrap, type Wish } from './motor.ts';
import { Pilot } from './pilot.ts';
import { Shelter } from './shelter.ts';
import { Steer } from './steer.ts';
export { SPEED } from './motor.ts';

const DEG = Math.PI / 180;
export interface AvatarState {
  speed: number; grounded: boolean; verticalSpeed: number; mode: PlayerState['mode']; /** Radians per second to the right. */ turnRate: number;
  /** Rise per metre in the direction of travel, smoothed. */ grade?: number; /** The share of the speed he would have on the flat that the hill or the stairs leave him. */ ease?: number;
  /** Metres per second he is asked for on this ground; 0 while he comes to a stand. */ wish?: number; /** Metres he still goes until he stands, if he stops from now on. */ stop?: number; /** Metres he will go in the next t seconds, as far as he knows. */ later?: (t: number) => number; /** m/s² along his way and to the right of it, smoothed: what the trunk leans against. */ along?: number; across?: number;
  /** A jump: seconds until he leaves the ground, 0 when he does not mean to, and how long that takes in all; in the air the seconds until he stands again, and how far something on his way reaches higher than his stretched feet. */ load?: number; loads?: number; left?: number; under?: number;
  /** While pulling himself up: how far (0…1), the edge over his feet and ahead of his middle in metres. */ climb?: { t: number; ledge: number; ahead: number } | null;
}
/** What the controller needs from an avatar (implemented by src/characters/avatars.ts). Its object has its place before `update` is called; where it jumps, the avatar hides the jump. */
export interface AvatarLike extends Partial<AvatarMoves> {
  object3D: THREE.Object3D;
  update(dt: number, s: AvatarState): void;
  onFoot?(cb: (left: boolean) => void): void;
  /** Where each sole comes down, and when it leaves the ground: what lies there takes its print (src/world/prints.ts). */ onSole?(cb: ((s: Sole, on: boolean) => void) | null): void;
  /** Where he looks, radians from straight ahead; left and down positive. */ look?(yaw: number, pitch: number): void;
  /** Metres the pelvis travels while sitting down and getting up. */ readonly sitTravel?: { down: number; up: number };
  /** He looks out of its eyes: only its shadow is drawn. A figure that knows this also dissolves by itself when the lens comes too close; any other is switched off. */ eyes?: boolean; /** He sits in a vehicle, where no snow falls on him. */ roofed?: boolean;
  /** An umbrella: 0 none, 1 closed in the hand, 2 over the head; how far it is open there, 0 … 1; and the one over the visitor's own eyes (the top of its shaft, +Y along it), or none. */ shelter?(c: 0 | 1 | 2, how: 'calm' | 'brisk' | 'quick' | 'now'): void; readonly covered?: number; /** 0 … 1: how much of the way from the pocket to the hand it is. */ readonly umbrella?: number; overhead?(m: THREE.Matrix4 | null): void;
}

/** A box around what travels with the visitor: where it is, its middle and half its size in its own frame, metres; `dry`: no rain falls inside. */
export interface Hull { at: THREE.Matrix4; mid: readonly [number, number, number]; half: readonly [number, number, number]; dry: boolean }

/** Something that carries the player instead of his feet: a bicycle, a seat in the shuttle. */
export interface Mount {
  /** The camera's manner; read every frame. */ readonly shot: Shot;
  /** Goes on by dt under the visitor's hands: writes position, velocity, heading and grounded of ctx.player, and the subject for the camera. */
  drive(dt: number, input: Input, s: Subject): void;
  /** Puts the avatar where he belongs and poses him; false: he is not to be seen. */ seat(a: AvatarLike): boolean;
  /** Keys that are pressed, not held: the bell, a hop. */ action?(a: Action): void;
  /** The V key and the wheel, when it has views of its own; true: done. */ view?(): boolean;
  /** Metres per second as the avatar should show it, when that is not the speed over the ground: walking a bicycle backwards. */ pace?(): number;
  /** What his body does there, when it is not riding: sitting on a seat, walking along an aisle. */ mode?(): PlayerState['mode'];
  /** What travels with him. */ readonly hull?: Hull | null; /** There is a roof over it. */ readonly roof?: boolean;
  /** The visitor goes elsewhere at once, through the map or a task. */ leave(): void;
}

type Seat = { x: number; y: number; z: number; heading: number };
/** 0 walks up to it, 1 turns round, 2 sits. */
interface Sitting extends Seat { lawn: boolean; phase: 0 | 1 | 2; t: number; still: number; fx: number; fz: number }
/** Seconds he runs before it becomes a sprint, and how long that takes. */
const SETTLES = 2, GROWS = 1.5;
const LED: Shot = { ...SHOTS.walk, follow: 1.3, down: -0.05 };
/** A hand: where it is, the way its fingers point, and where the palm looks. */
function grip(x: number, y: number, z: number, fingers: [number, number, number], palm: [number, number, number]): THREE.Matrix4 { const Y = new THREE.Vector3(...fingers).normalize(), Z = new THREE.Vector3(...palm); Z.addScaledVector(Y, -Z.dot(Y)).normalize(); return new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(Y, Z), Y, Z).setPosition(x, y, z); }
/** Moves a hand part of the way to another one. */
function blend(m: THREE.Matrix4, to: THREE.Matrix4, k: number): void { m.decompose(BP, BQ, BS); to.decompose(BP2, BQ2, BS); m.compose(BP.lerp(BP2, k), BQ.slerp(BQ2, k), BS); }
const DOWN = new THREE.Vector3(0, -1, 0), BP = new THREE.Vector3(), BP2 = new THREE.Vector3(), BS = new THREE.Vector3(), BQ = new THREE.Quaternion(), BQ2 = new THREE.Quaternion();
/** In the corner of the visitor's own eye, in front of the camera: fingers forward and in, thumb up. */
const SEEN = { right: grip(0.35, -0.3, -0.63, [-0.5, 0.12, -0.86], [-0.86, 0.02, 0.5]), left: grip(-0.35, -0.3, -0.63, [0.5, 0.12, -0.86], [0.86, 0.02, 0.5]) };
/** Hanging beside a figure that has no hands of its own. */
/** The same hand drawn back to throw: across the body, to the left. */
const BACK = grip(-0.23, -0.27, -0.74, [-0.95, 0.05, 0.15], [0.1, -0.3, 0.95]);
/** The smoothing of edges compares every picture with the one before and takes the world for standing still. What moves along with the lens has to be named: this matrix brings it into a box of ±1. */
const CARRIED = G as unknown as { uEmCarried?: THREE.IUniform<THREE.Matrix4>; uEmDry?: THREE.IUniform<number> }, NOTHING = new THREE.Matrix4().set(0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 1), BODY: Hull = { at: new THREE.Matrix4(), mid: [0, 1.04, 0], half: [0.62, 1, 0.62], dry: false }, /** The same with an umbrella over it, seen from outside and out of his own eyes. */ UNDER: Hull = { at: new THREE.Matrix4(), mid: [0.04, 1.13, 0.14], half: [0.68, 1.09, 0.86], dry: true }, BRIM: Hull = { at: new THREE.Matrix4(), mid: [0, 0, 0], half: [0.62, 1.2, 0.62], dry: true }, INTO = new THREE.Matrix4();
const HANGING = { right: grip(-0.3, 0.8, 0.06, [0, -1, 0], [1, 0, 0]), left: grip(0.3, 0.8, 0.06, [0, -1, 0], [-1, 0, 0]) };

/**
 * The visitor's own body: walks, runs, jumps, climbs, sits, and lends itself to bicycles and seats. The body moves in fixed ticks (motor.ts), the camera hangs on
 * its boom (camera.ts); this file joins them to the keys, the avatar and what the rest of the game asks for.
 */
export class PlayerSystem implements GameSystem, PlayerControl {
  readonly name = 'player'; motor!: Motor; rig!: CameraRig; private ctx!: GameContext; private avatar: AvatarLike | null = null; private mount: Mount | null = null;
  /** When set, the player walks along these points (guided tour); any movement key takes over. */
  autopilot: THREE.Vector3[] | null = null; private pilot!: Pilot; private steer = new Steer();
  /** The menu and photo mode take the camera away from the player. */
  cameraEnabled = true;
  /** Something he works from where he is, a drone, has borrowed the keys, and perhaps the view: the mouse and the right thumb. It reads them after this system and sets `keys.lookX`, `lookY` and `zoom` back to nothing. */ readonly lent = { keys: false, view: false };
  /** Whoever leads the lens for a while writes it here, in every frame and right after the rig: what is drawn and what makes room for it afterwards sees one and the same. */ readonly lenses: ((dt: number) => void)[] = [];
  /** Metres per second he goes at most: somebody who steals up to something does not run. */ limit = Infinity;
  /** What his hands are doing with a thing. */ private plan: Handling | null = null;
  private acc = 0; private wish: Wish = { x: 0, z: -1, speed: 0, face: null, high: false }; private dir = 0; private want = 0; private to: number | null = null; private drawn = new THREE.Vector3(); private bodyY = 0; private body = new Glide(); private yaw0 = 0; private turned = 0; private state: AvatarState = { speed: 0, grounded: true, verticalSpeed: 0, mode: 'walk', turnRate: 0, grade: 0, wish: 0, stop: 0, later: (t) => this.motor.later(t), along: 0, across: 0, load: 0, loads: 0, left: 0, under: 0, climb: null }; /** On his own feet: between the walk's shot and the sprint's, by his speed. */ private onFoot: Shot = { ...SHOTS.walk }; /** Seconds he has been running. */ private ran = 0; private climbing = { t: 0, ledge: 0, ahead: 0 };
  private subj: Subject = { x: 0, y: 0, z: 0, vx: 0, vz: 0, vy: 0, rise: 0, course: 0, speed: 0, grounded: true, roll: 0 }; /** From where the camera still has to come after the body was put somewhere else. */ private off = new THREE.Vector3();
  private seat: Sitting | null = null; private held = false; private onLeave: (() => void) | null = null; private pushT = 0; private armed = false; private facing: Spot3 | null = null; private faced = 0; private gestures: { t: number; at: number; hold?: () => boolean; moment?: () => void; done: () => void; told: boolean }[] = [];
  private aims = false; private beside = 0; private drawnBack = 0; private dashing: { x: number; z: number; t: number } | null = null;
  private thing: THREE.Object3D | null = null; private side: 'left' | 'right' = 'right'; private m = new THREE.Matrix4(); private v = new THREE.Vector3(); private telling = false; private edged = -1e9; private fresh = false; private left = false; private stepped = 0; private gx = 0; private gp = 0; private sway = 0; /** Seconds in his own eyes, and whether two fingers have asked for a closer look. */ private eyes = 0; private peers = false;
  /** He is on his way down from high above. */ private descent: Descent | null = null;
  private cover!: Shelter; /** Something goes on that takes both hands, a game with a disc: no umbrella. */ busy = false; /** It is folded and put away: that takes a moment after `busy` has been set, and before it is over nothing else belongs into his hands. */ get handsFree(): boolean { return (this.figure?.umbrella ?? 0) < 0.04; } /** Whoever has set `busy` waits for that, so he may fold it as people do. */ patient = false; /** The umbrella over his own eyes: how far it is tipped back, how high the eyes are to it; null: none to be seen. */ private brim: { back: number; y: number; t: number } | null = null;

  constructor(private input: Input) { input.onAction((a) => this.act(a)); }
  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const m = this.motor = new Motor(ctx.world); this.pilot = new Pilot(m); this.cover = new Shelter(ctx.world); const r = this.rig = new CameraRig(ctx.camera, ctx.world), { events, player: p } = ctx, q = matchMedia('(prefers-reduced-motion: reduce)'); r.calm = q.matches; q.addEventListener('change', () => { r.calm = q.matches; }); void forest(ctx.assets).then((t) => { r.crowns = new Crowns(t, ctx.world); }, () => undefined); // without the list of trees the lens is among leaves now and then, that is all
    m.onJump = () => events.emit('player:jump', { position: p.position }); m.onLand = (impact) => { events.emit('player:land', { surface: m.surface(), impact, position: p.position }); r.land(impact); if (impact > 7) this.input.rumble(clamp((impact - 6) / 8, 0, 0.8), 0.3, 130); }; m.onClimb = (height) => events.emit('player:climb', { height, position: p.position }); m.onEdge = () => this.edge();
    events.on('player:teleport', (e) => { if (!this.telling) this.put(e.x, e.z, e.heading); });
  }
  /** Radians: 0 looks north, positive turns right. */
  get yaw(): number { return this.rig.yaw; } set yaw(v: number) { this.rig.yaw = wrap(v); }
  get pitch(): number { return this.rig.pitch; } set pitch(v: number) { this.rig.pitch = v; }
  get baseFov(): number { return this.rig.fov; } set baseFov(v: number) { this.rig.fov = v; }
  get bobbing(): boolean { return this.rig.bobbing; } set bobbing(v: boolean) { this.rig.bobbing = v; }
  /** Reduced motion. Follows the system until somebody sets it. */
  get calm(): boolean { return this.rig.calm; } set calm(v: boolean) { this.rig.calm = v; }
  /** The end of the modelled campus: x and z from, x and z to. */
  get bounds(): [number, number, number, number] { return this.motor.bounds; } set bounds(b: [number, number, number, number]) { this.motor.bounds = b; }
  get firstPerson(): boolean { return this.rig.first; }
  get seated(): boolean { return !!this.seat; }
  /** Seconds since he sat down; −1: he does not sit, or not yet. */
  get rested(): number { return this.seat?.phase === 2 ? this.seat.t : -1; }
  get riding(): boolean { return !!this.mount; }
  /** Moves a point out of the people around it; the crowd. */
  set people(f: ((p: THREE.Vector3, radius: number) => boolean) | null) { this.motor.people = f; }
  /** Direction the body faces, radians. */
  get facingYaw(): number { return this.motor.yaw; }
  toggleView(): void { if (!this.mount?.view?.()) this.rig.toggle(); }

  setAvatar(a: AvatarLike): void { if (this.avatar) this.ctx.scene.remove(this.avatar.object3D); this.avatar = a; this.ctx.scene.add(a.object3D); this.cover.reset(); this.brim = null; a.use?.(this.plan); a.onFoot?.((left) => this.step(left)); if (!this.mount) this.place(a); }
  get figure(): AvatarLike | null { return this.avatar; }
  private act(a: Action): void {
    this.descent?.hurry(); if (this.lent.keys) return; if (a === 'view') { this.toggleView(); return; } if (this.mount) { this.mount.action?.(a); return; }
    if (a === 'jump') { if (this.seat) this.stand(); else if (!this.held) this.motor.jump(); }
  }

  // ---- what the rest of the game asks for --------------------------------------------------------------------------------
  attend(at: (() => Spot3 | null) | null): void { if (at) this.input.settle(); this.rig.attend(at); }
  hold(on: boolean, onLeave?: () => void): void { if (on) this.input.touchLock(false); this.held = on; this.onLeave = on ? onLeave ?? null : null; this.pushT = 0; this.armed = false; if (on) this.autopilot = null; }
  get holding(): boolean { return this.held; }
  gesture(m: Move, at?: Spot3, o?: MoveOptions): Promise<void> {
    const f = at && !this.mount && !this.seat ? at : null, over = () => { if (f && this.facing === f) this.faced = 0.15; }, a = this.avatar; if (f) { this.facing = f; this.faced = 9; }
    if (a?.move) return a.move(m, at, o).then(over, over); // a plain figure cannot wave, but whoever waits for the moment gets it
    return new Promise((done) => this.gestures.push({ t: 0, at: o?.in ?? (m === 'throw' ? 0.75 : 0.5), hold: m === 'throw' ? o?.hold : undefined, moment: o?.moment, told: false, done: () => { over(); done(); } }));
  }
  carry(o: THREE.Object3D | null, side: 'left' | 'right' = 'right'): void { if (this.thing && this.thing !== o) { this.thing.removeFromParent(); this.thing.matrixAutoUpdate = true; } this.thing = o; this.side = side; if (o) { o.matrixAutoUpdate = false; this.ctx.scene.add(o); this.hang(0); } }
  get carried(): THREE.Object3D | null { return this.thing; }
  use(h: Handling | null): void { this.plan = h; this.avatar?.use?.(h); }
  /** Stands and aims a throw: the feet stay, the body turns with the view, the lens comes over the shoulder. The movement keys are free for something else then. `beside`: he stands so many radians to the right of the view, for what should be seen from the side. */
  aim(on: boolean, beside = 0): void { if (on && !this.aims) { this.input.touchLock(false); this.autopilot = null; this.facing = null; } this.aims = on; this.beside = beside; }
  get aiming(): boolean { return this.aims; }
  /** What is held down rather than pressed. */
  get keys(): Input { return this.input; }
  /** A few quick steps, to be at a place in so many seconds. The keys wait until then. `eyes`: he stays turned to this meanwhile, also when he goes backwards. */
  dash(x: number, z: number, seconds: number, eyes: Spot3 | null = null): void { if (!this.mount && !this.seat) { this.dashing = { x, z, t: seconds }; if (eyes) { this.facing = eyes; this.faced = seconds + 0.2; } } }
  sit(s: Seat | 'lawn', heading?: number): void {
    if (this.mount) return; const p = this.motor.pos; this.input.touchLock(false); this.autopilot = null; this.motor.climb = null; this.motor.load = 0;
    if (s === 'lawn') { const turn = heading !== undefined && Math.abs(wrap(heading * DEG - this.motor.yaw)) > 0.14; this.seat = { x: p.x, y: p.y, z: p.z, heading: turn ? heading! : this.motor.yaw / DEG, lawn: true, phase: turn ? 1 : 2, t: 0, still: 0, fx: p.x, fz: p.z }; if (!turn) this.motor.vel.set(0, 0, 0); return; }
    const h = s.heading * DEG, d = this.avatar?.sitTravel?.down ?? 0.36; this.seat = { x: s.x, y: s.y, z: s.z, heading: s.heading, lawn: false, phase: 0, t: 0, still: 0, fx: s.x + Math.sin(h) * d, fz: s.z - Math.cos(h) * d };
  }
  stand(): void {
    const s = this.seat; if (!s) return; this.seat = null; if (s.phase < 2 || s.lawn) return; const h = s.heading * DEG, d = this.avatar?.sitTravel?.up ?? 0.36, w = this.ctx.world, q = this.v.set(s.x + Math.sin(h) * d, s.y, s.z - Math.cos(h) * d);
    w.resolveCapsule(q, RADIUS, HEIGHT); q.y = w.floorHeight(q.x, q.z, s.y + 0.6); this.jumpTo(q.x, q.y, q.z, h);
  }
  /** Place the player near a point: on walkable ground, outside walls. Heading in degrees; `y`: on the floor at about this height, where there are several. */
  teleport(x: number, z: number, heading?: number, y?: number): void { this.put(x, z, heading, y); const p = this.motor.pos; this.telling = true; try { this.ctx.events.emit('player:teleport', { x: p.x, z: p.z, heading }); } finally { this.telling = false; } }
  private put(x: number, z: number, heading?: number, from?: number): void {
    const w = this.ctx.world, pos = this.v; this.input.touchLock(false); this.cover.reset(); this.drop(); this.seat = null; this.autopilot = null; this.facing = null; this.dashing = null; this.aims = false; this.arrive(); let ok = false; const e = this.motor.bounds; if (!inside(x, z, e)) { x = clamp(x, e[0] + 1, e[2] - 1); z = clamp(z, e[1] + 1, e[3] - 1); } // the map shows more than one can walk on: then to its edge
    search: for (let r = 0; r < 30; r += 1.2) for (let i = 0, n = Math.max(1, Math.round(r * 3)); i < n; i++) {
      const a = (i / n) * Math.PI * 2; pos.set(x + Math.sin(a) * r, 0, z + Math.cos(a) * r); const g = w.groundHeight(pos.x, pos.z), y = w.floorHeight(pos.x, pos.z, from === undefined ? g + 3 : from + 0.6); pos.y = from !== undefined && g > from + 0.6 ? y : Math.max(y, g);
      if (w.surfaceAt(pos.x, pos.z) === 'water' && pos.y - g < 0.3) continue; const bx = pos.x, bz = pos.z; w.resolveCapsule(pos, RADIUS + 0.05, HEIGHT); if (Math.hypot(pos.x - bx, pos.z - bz) < 0.02 && !w.raycast(BP.set(bx, pos.y + 1, bz), DOWN, 0.94)) { ok = true; break search; } // nor with his feet in a low wall or a bench
    }
    if (!ok) pos.set(x, w.groundHeight(x, z), z); if (heading !== undefined) { this.rig.yaw = wrap(heading * DEG); this.rig.pitch = -0.06; }
    this.motor.place(pos.x, pos.y, pos.z, heading === undefined ? this.motor.yaw : wrap(heading * DEG)); this.settle(); this.off.set(0, 0, 0); this.fill(0); this.rig.snap(this.subj, SHOTS.walk); this.write(); if (this.avatar) this.place(this.avatar);
  }
  /** After `teleport`: he comes down there from high above. Until `down` is called on what this returns, the lens shows what `look` says. */
  descend(look: () => Above, roof?: (x: number, z: number) => number): Descent {
    const m = this.motor, d = (this.descent = new Descent(this.ctx.world, this.rig, m.pos, look, roof)); d.goal.copy(m.pos).y += 1.6; this.ctx.player.soon = d.goal; if (d.hangs) { m.hover(d.ground + d.high, d.falls); this.stands(); } return d;
  }
  /** He is on his way down: how fast the lens goes and how dark it is there, 0 … 1 each. */
  get falling(): { readonly rush: number; readonly dark: number } | null { return this.descent; }
  /** The lens is behind him at once. */
  arrive(): void { const d = this.descent, m = this.motor; this.descent = this.ctx.player.soon = null; if (!d) return; d.over = true; if (d.hangs) { m.place(m.pos.x, d.ground, m.pos.z); this.stands(); } }
  /** He is where the motor has put him, from one picture to the next. */
  private stands(): void { this.settle(); this.fill(0); this.write(); if (this.avatar) this.place(this.avatar); }
  /** Get on something. `leave` of what was there before is called. */
  ride(m: Mount): void { this.input.touchLock(false); this.drop(); this.seat = null; this.autopilot = null; this.held = false; this.dashing = null; this.aims = false; this.mount = m; this.motor.climb = null; this.facing = null; this.fresh = true; }
  private drop(): void { this.motor.load = 0; const k = this.mount; if (!k) return; this.mount = null; k.leave(); this.avatar?.ride?.(null); }
  /** Back on his own feet at this place; the camera follows softly. Heading in radians. */
  dismount(x: number, y: number, z: number, yaw: number, vx = 0, vz = 0): void { this.input.touchLock(false); this.mount = null; this.jumpTo(x, y, z, yaw); this.motor.vel.set(vx, 0, vz); this.avatar?.ride?.(null); }
  /** The body is at once somewhere near, the camera takes its time. */
  private jumpTo(x: number, y: number, z: number, yaw: number): void { const d = this.drawn; this.off.x += d.x - x; this.off.y += this.bodyY - y; this.off.z += d.z - z; this.motor.place(x, y, z, yaw); this.settle(); this.write(); }
  private settle(): void { const m = this.motor; this.steer.forget(); this.acc = this.ran = 0; this.drawn.copy(m.pos); this.bodyY = m.pos.y; this.body.reset(m.pos.y); this.yaw0 = m.yaw; this.turned = 0; }

  // ---- every frame -------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    if (dt <= 0) return; const { input: inp, rig, avatar: a } = this, p = this.ctx.player;
    inp.calm = rig.calm; inp.poll(dt); if (!rig.first) { this.eyes = 0; this.peers = false; } else this.eyes += dt; const own = !this.lent.view; rig.near = own && (inp.near || this.peers); if (own) { rig.turn(inp.lookX, inp.lookY); inp.lookX = inp.lookY = 0; }
    if (inp.zoom && own) { // two fingers that go on moving apart when he already looks out of his own eyes: closer, as the right mouse button does it
      const f = rig.first, n = inp.zoom; inp.zoom = 0; if (f && inp.device === 'touch' && (n < 0 ? this.eyes > 0.5 : this.peers)) this.peers = n < 0; else { rig.wheel(n); if (this.mount?.view && f !== rig.first) { rig.reach = f ? 0 : 1; this.mount.view(); } } }
    this.waiting(dt); let shot: Shot, seen = true;
    if (this.mount) {
      p.mode = 'ride'; this.mount.drive(dt, inp, this.subj); const k = this.mount as Mount | null; // he may have got off just now
      if (this.fresh) { this.fresh = false; const d = this.drawn, q = p.position; this.off.x += d.x - q.x; this.off.y += this.bodyY - q.y; this.off.z += d.z - q.z; } // he is on it at once, the camera follows
      if (k) { shot = k.shot; this.drawn.copy(p.position); this.bodyY = p.position.y; this.body.reset(this.bodyY); this.yaw0 = p.heading * DEG; const t = this.state; t.mode = k.mode?.() ?? 'ride'; t.speed = k.pace ? k.pace() : Math.hypot(p.velocity.x, p.velocity.z); t.grounded = p.grounded; t.verticalSpeed = t.turnRate = 0; t.climb = null; if (a) seen = k.seat(a); } else { shot = SHOTS.walk; this.fill(dt); this.write(); if (a) this.place(a); }
    }
    else {
      const q = p.position; if (Math.abs(q.x - this.drawn.x) + Math.abs(q.y - this.drawn.y) + Math.abs(q.z - this.drawn.z) > 1e-4) { this.motor.place(q.x, q.y, q.z); this.settle(); } // somebody else has moved him
      shot = this.seat && this.seat.phase === 2 ? this.resting(dt) : this.walking(dt); this.fill(dt); this.write(); if (a) this.place(a);
    }
    this.off.multiplyScalar(Math.exp(-5 * dt)); if (a?.shelter) { const c = this.cover; c.update(dt, this.ctx.env, p.position, p.velocity, !this.aims && !this.thing && !this.busy, !!this.mount, this.patient); a.shelter(c.want, c.how); p.covered = a.covered ?? 0; } if (a && seen) { a.roofed = !!this.mount?.roof; this.gaze(a, dt); a.update(dt, this.state); if (!a.onFoot) this.steps(dt); }
    if (this.cameraEnabled) { const s = this.subj, o = this.off; s.x += o.x; s.y += o.y; s.z += o.z; rig.update(dt, s, shot); s.x -= o.x; s.y -= o.y; s.z -= o.z; const d = this.descent; if (d && !d.update(dt, this.ctx.camera)) this.arrive(); } for (const f of this.lenses) f(dt); if (a) { const close = this.cameraEnabled && rig.hidden && !(this.descent && this.descent.dist > 1.1), melts = a.eyes !== undefined; if (melts) a.eyes = close && rig.first; a.object3D.visible = seen && (melts || !close) && !(this.descent && this.cameraEnabled && rig.first && !close); } if (this.thing) this.hang(dt); this.shade(dt); this.wrap();
  }
  /** Out of his own eyes one sees the rim of his umbrella at the upper edge of the picture and no more, however wide the view is. It hangs behind the bobbing of the head a little, and when he looks up he tips it back. */
  private shade(dt: number): void {
    const a = this.avatar, r = this.rig, c = this.ctx.camera, k = a?.covered ?? 0; if (!a?.overhead) return; if (k < 0.02 || !this.cameraEnabled || !r.first || !r.hidden || this.mount || this.descent) { if (this.brim) { this.brim = null; a.overhead(null); } return; }
    const e = c.position, to = clamp(r.pitch, -0.12, 1.3), b = this.brim ??= { back: to, y: e.y, t: 0 }; b.t += dt; b.back = damp(b.back, to, 6, dt); b.y = clamp(damp(b.y, e.y, 7, dt), e.y - 0.05, e.y + 0.05); const rim = 0.48 * 0.9 * Math.tan((upright(r.fov, c.aspect) * DEG) / 2) + 0.2 + 0.4 * (1 - k), t = b.back + 0.012 * Math.sin(b.t * 1.3), s = Math.sin(r.yaw), z = -Math.cos(r.yaw), side = 0.015 * Math.sin(b.t * 1.7), up = BP.set(-s * Math.sin(t) - z * side, Math.cos(t), -z * Math.sin(t) + s * side).normalize(), ahead = BP2.set(s * Math.cos(t), Math.sin(t), z * Math.cos(t));
    BS.crossVectors(up, ahead).normalize(); ahead.crossVectors(BS, up); this.m.makeBasis(BS, up, ahead).setPosition(e.x + up.x * rim - ahead.x * 0.05, b.y + up.y * rim - ahead.y * 0.05, e.z + up.z * rim - ahead.z * 0.05); a.overhead(this.m);
  }
  /** For the smoothing of edges and for the rain: the bicycle, the cabin or his own body, whatever goes along with the lens. */
  private wrap(): void {
    const u = CARRIED.uEmCarried, o = this.avatar?.object3D; if (!u) return; let h = this.mount?.hull ?? null; if (!h && !this.mount && o?.visible && !this.avatar!.eyes) { h = (this.avatar!.covered ?? 0) > 0.4 ? UNDER : BODY; h.at.compose(o.position, o.quaternion, o.scale); } else if (!h && this.brim) { const e = this.ctx.camera.position; h = BRIM; h.at.makeRotationY(Math.PI - this.rig.yaw).setPosition(e.x, Math.max(e.y - 0.55, this.bodyY + 1.24), e.z); } if (CARRIED.uEmDry) CARRIED.uEmDry.value = h?.dry ? 1 : 0; if (!h) { u.value.copy(NOTHING); return; }
    const [x, y, z] = h.mid, [a, b, c] = h.half; u.value.makeScale(1 / a, 1 / b, 1 / c).multiply(INTO.makeTranslation(-x, -y, -z)).multiply(INTO.copy(h.at).invert());
  }

  /** The visitor's wish, or the guided walk's, handed to the body in ticks of the same length whatever the frame rate. */
  private walking(dt: number): Shot {
    const { input: inp, motor: m, rig, wish: w } = this, mag = Math.hypot(inp.moveX, inp.moveY), sky = this.descent; if (sky) { if (mag > 0.3) sky.hurry(); if (sky.hangs) { m.hover(sky.ground + sky.high, sky.falls); this.drawn.copy(m.pos); this.acc = this.turned = 0; return SHOTS.walk; } } let fast = false, go = mag > 0.06 ? mag : 0; this.dir = rig.yaw; this.want = 0; this.to = null; let high = inp.jumpHeld;
    if (this.held) { this.push(mag, dt); go = 0; } if ((this.aims && !this.seat) || this.lent.keys) go = 0; const q = this.dashing; if (q) go = 0; if (go && this.seat) this.seat = null; if (go) this.autopilot = null;
    if (q) this.hurry(q, dt); else if (go) {
      const turn = Math.atan2(inp.moveX, inp.moveY), run = rig.first && Math.abs(turn) > 1.1 ? 0 : inp.run; this.dir += turn; let speed = (inp.walk ? SPEED.stroll : SPEED.walk) * Math.max(0.25, inp.pace); if (run > 0) speed += (SPEED.run - speed) * run; fast = run > 0.9;
      if (rig.first) speed *= 1 - 0.32 * smooth(1.2, 2.6, Math.abs(turn)); this.want = Math.min(speed, this.limit); if (this.limit < SPEED.run) fast = false; // nobody runs backwards as fast
    } else if (this.seat) this.approach(this.seat, dt); else if (this.autopilot) { const k = this.pilot; if (k.follow(this.autopilot, dt, inp.sprint)) { this.dir = k.dir; this.want = k.want; high = k.high; } else this.autopilot = null; }
    if (!this.want && this.to === null) { const t = this.facing ?? (this.held ? rig.attending?.() : null); if (t) this.to = Math.atan2(t.x - m.pos.x, -(t.z - m.pos.z)); }
    if (this.aims && !this.facing) this.to = rig.yaw + this.beside; if (rig.first && this.cameraEnabled && this.to === null && !this.autopilot) this.to = rig.yaw;
    const S = this.steer, own = rig.first && this.cameraEnabled, free = go > 0 && !own && this.to === null; if (!go && !this.want) S.rest(dt); else if (!free) S.follow(this.dir);
    w.x = Math.sin(this.dir); w.z = -Math.cos(this.dir); w.speed = this.want; w.face = this.to; w.high = high; w.quick = own; w.view = rig.yaw; w.sure = 1;
    this.acc += dt; while (this.acc >= TICK - 1e-9) { // a run that is kept up becomes a sprint; a corner or a hop does not take that from him, a pause does
      this.acc -= TICK; this.ran = fast && m.speed > 1.5 ? Math.min(SETTLES + GROWS, this.ran + TICK) : Math.max(0, this.ran - 3 * TICK); if (free) { S.take(this.dir, TICK); w.x = Math.sin(S.dir); w.z = -Math.cos(S.dir); w.sure = S.sure; } w.speed = this.want * w.sure * (fast ? 1 + (SPEED.sprint / SPEED.run - 1) * smooth(SETTLES, SETTLES + GROWS, this.ran) : 1); m.step(w);
    } this.acc = Math.max(0, this.acc); // the last tick may already be a little ahead of the picture
    const k = clamp(this.acc / TICK, 0, 1); this.drawn.lerpVectors(m.was, m.pos, k); const y = wrap(m.yawWas + wrap(m.yaw - m.yawWas) * k); this.turned = wrap(y - this.yaw0) / dt; this.yaw0 = y;
    if (this.aims) return SHOTS.aim; if (this.held) return SHOTS.talk; if (this.autopilot) return LED;
    const f = this.onFoot, a = SHOTS.walk, b = SHOTS.sprint, r = 0.6 * smooth(2.3, 4.2, m.speed) + 0.4 * smooth(4.4, 6.1, m.speed), pad = inp.device !== 'mouse'; f.dist = a.dist + (b.dist - a.dist) * r; f.up = a.up + (b.up - a.up) * r; f.eye = a.eye + (b.eye - a.eye) * r; f.side = a.side + (b.side - a.side) * r; f.fov = b.fov * r; f.follow = pad ? 1.1 + 0.6 * r : 0; return f;
  }
  /** Runs to where he wants to be, his eyes on what is coming. */
  private hurry(q: { x: number; z: number; t: number }, dt: number): void {
    const p = this.motor.pos, dx = q.x - p.x, dz = q.z - p.z, d = Math.hypot(dx, dz); q.t -= dt; if (d < 0.05 || q.t < -0.1) { this.dashing = null; return; }
    this.dir = Math.atan2(dx, -dz); this.want = Math.min(4.4, (d * 1.25) / Math.max(0.1, q.t)); const f = this.facing; if (f) this.to = Math.atan2(f.x - p.x, -(f.z - p.z));
  }
  /** In front of the seat, then the turn; from there the avatar sits down by himself. */
  private approach(s: Sitting, dt: number): void {
    const p = this.motor.pos, h = s.heading * DEG, sx = Math.sin(h), sz = -Math.cos(h); let dx = s.fx - p.x, dz = s.fz - p.z; const d = Math.hypot(dx, dz); s.t += dt; if (Math.abs(p.y - s.y) > 1.2 || d > 6) { this.seat = null; return; }
    if (s.phase === 0) {
      s.still = s.t > 0.3 && this.motor.speed < 0.15 ? s.still + dt : 0;
      if (d < 0.1 || (s.still > 0.15 && d < 0.6) || s.still > 0.6 || s.t > 5) { s.phase = 1; s.t = 0; }
      else {
        const front = (p.x - s.x) * sx + (p.z - s.z) * sz, across = (p.x - s.x) * -sz + (p.z - s.z) * sx; if (front < 0.15) { const k = across < 0 ? -1.3 : 1.3; dx = s.x - sz * k + sx * 0.4 - p.x; dz = s.z + sx * k + sz * 0.4 - p.z; } // he comes from behind: round the end of the bench
        this.dir = Math.atan2(dx, -dz); this.want = clamp(d * 3, 0.45, 1.5); this.to = d < 0.45 ? h : null; return;
      }
    }
    this.to = h; if (Math.abs(wrap(h - this.motor.yaw)) > 0.14 && s.t < 1.1) return;
    s.phase = 2; s.t = 0; if (s.lawn) { s.heading = this.motor.yaw / DEG; s.x = p.x; s.y = p.y; s.z = p.z; this.motor.vel.set(0, 0, 0); return; } this.jumpTo(s.x, s.y, s.z, wrap(h)); if (!this.cameraEnabled || Math.abs(wrap(h - this.rig.yaw)) < 0.5) return;
    const at = { x: s.x + sx * 30, y: s.y + 2.4, z: s.z + sz * 30 }; this.rig.attend(() => (this.seat === s && s.t < 1.8 ? at : null)); // look where the seat looks
  }
  private resting(dt: number): Shot {
    const s = this.seat!, inp = this.input; s.t += dt; this.turned = 0; this.motor.vel.set(0, 0, 0); const mag = Math.hypot(inp.moveX, inp.moveY); if (this.held) this.push(mag, dt); else if (mag > 0.3 && s.t > 0.4 && !this.lent.keys) this.stand(); return s.lawn ? SHOTS.lawn : SHOTS.sit;
  }
  /** In a conversation: leaning on a key for a moment means he wants to go. A key still down from walking up does not count. */
  private push(mag: number, dt: number): void { if (mag < 0.3) { this.armed = true; this.pushT = 0; return; } this.pushT += dt; if (this.pushT > (this.armed ? 0.28 : 1.3) && this.onLeave) { const f = this.onLeave; this.onLeave = null; f(); } }

  /** What carries the feet at a place, the top of a low wall as well, looked for from a height downwards. */
  private under(x: number, z: number, from: number): number { const w = this.ctx.world, y = w.floorHeight(x, z, from), h = w.raycast(BP.set(x, from, z), DOWN, Math.min(4, Math.max(0.1, from - y))); return h && h.point.y > y ? h.point.y : y; }
  /** In the air the legs of the figure go by what comes: seconds until he stands again, by the floor where he will come down; and what he passes over that reaches higher than his stretched feet, a low wall, a chain, the next stair. */
  private ahead(): void {
    const m = this.motor, v = m.vel, p = this.drawn, st = this.state, w = this.ctx.world, up = LEGS + 0.08; st.left = st.under = 0; if (m.grounded || m.climb) return;
    let x = p.x, z = p.z, t = 0; for (let i = 0; i < 2; i++) { t = (v.y + Math.sqrt(Math.max(0, v.y * v.y + 2 * GRAVITY * (p.y - this.under(x, z, p.y + up))))) / GRAVITY; const q = Math.min(t, 0.6); x = p.x + v.x * q; z = p.z + v.z * q; } st.left = t;
    st.under = Math.max(0, this.under(p.x + v.x * 0.07, p.z + v.z * 0.07, p.y + up) - p.y); const s = m.speed; if (s < 0.4) return; const l = 0.3 + 0.16 * s, d = this.v.set(v.x / s, 0, v.z / s); if (w.raycast(BP.set(p.x, p.y + LEGS + STEP, p.z), d, l)) return; // a wall he will not get over
    for (const y of [LEGS - 0.02, 0.17, 0.05]) { const h = w.raycast(BP.set(p.x, p.y + y, p.z), d, l); if (h && h.surface !== 'wood') { st.under = Math.max(st.under, y + 0.04); return; } }
  }
  /** The picture of this frame: where he is drawn, and what the camera follows. */
  private fill(dt: number): void {
    const m = this.motor, s = this.subj, v = m.vel, d = this.drawn, speed = m.speed, rise = m.grounded ? m.grade * speed : 0, sit = this.seat?.phase === 2, st = this.state;
    // On stairs the drawn body glides along the slope the steps make; in the air it is exactly where it is.
    if (dt > 0) { if (m.grounded && !sit) this.bodyY = this.body.move(d.y, rise, 15, dt); else { const e = this.body.e; this.body.reset(d.y); this.body.e = e; this.bodyY = this.body.move(d.y, 0, 18, dt); } }
    s.x = d.x; s.y = this.bodyY; s.z = d.z; s.vx = v.x; s.vz = v.z; s.vy = m.climb ? (m.climb.edge - m.climb.from.y) / m.climb.time : v.y; s.rise = rise; s.course = speed > 0.3 ? Math.atan2(v.x, -v.z) : m.yaw; s.speed = speed; s.grounded = m.grounded; s.roll = 0; const sky = this.descent; if (sky?.hangs) { const e = Math.exp(-sky.high / 0.9); s.y = sky.ground + 0.9 * (1 - e); s.vy = v.y * e; } // the lens waits for him over the place where he will stand
    st.speed = sit ? 0 : speed; st.grounded = !m.climb && (m.grounded || (m.airTime < 0.07 && v.y < 1)); /* off a small step nothing shows, but whoever jumps leaves the ground at once */ st.verticalSpeed = v.y; st.load = m.load; st.loads = m.loads; this.ahead(); st.turnRate = this.turned; st.grade = m.grade; st.ease = m.effort; st.wish = sit ? 0 : m.wish; st.stop = m.stop; st.along = m.gain; st.across = m.aside; st.mode = sit ? (this.seat!.lawn ? 'lawn' : 'sit') : !m.grounded ? 'air' : speed > 5 ? 'sprint' : speed > 2.5 ? 'run' : 'walk';
    if (m.climb) { const c = this.climbing; c.t = m.climb.t; c.ledge = m.ledge; c.ahead = m.ahead; st.climb = c; } else st.climb = null;
  }
  private write(): void { const p = this.ctx.player, m = this.motor; p.position.copy(this.drawn); p.velocity.copy(m.vel); p.heading = ((this.yaw0 / DEG) % 360 + 360) % 360; p.grounded = m.grounded; p.mode = this.state.mode; }
  private place(a: AvatarLike): void { const o = a.object3D; o.position.set(this.drawn.x, this.bodyY, this.drawn.z); o.rotation.set(0, Math.PI - this.yaw0, 0); o.updateMatrixWorld(); }
  /** Eyes and head go where the visitor looks, or to whom he talks; when nobody has turned the view for a while they wander by themselves. */
  private gaze(a: AvatarLike, dt: number): void {
    if (!a.look) return; const at = this.rig.attending?.() ?? null, p = this.subj, cam = this.ctx.camera.position; let yaw = 0, pitch = 0;
    if (!this.cameraEnabled) { const dx = cam.x - p.x, dz = cam.z - p.z, l = Math.hypot(dx, dz), r = wrap(this.yaw0 - Math.atan2(dx, -dz)); if (l < 6 && l > 0.6 && Math.abs(r) < 1.3) { yaw = r; pitch = -Math.atan2(cam.y - p.y - 1.62, l); } } // photo mode: into the lens
    else if (at) { const dx = at.x - p.x, dz = at.z - p.z; yaw = wrap(this.yaw0 - Math.atan2(dx, -dz)); pitch = -Math.atan2(at.y - p.y - (this.seat?.phase === 2 ? (this.seat.lawn ? SHOTS.lawn : SHOTS.sit).eye : 1.62), Math.max(0.5, Math.hypot(dx, dz))); }
    else if (this.rig.idle < 5 && !this.mount) { const r = wrap(this.yaw0 - this.rig.yaw), k = (1 - smooth(1.7, 2.2, Math.abs(r))) * (0.9 - 0.35 * smooth(2.3, 3.6, p.speed)); yaw = r * k; pitch = (-this.rig.pitch - 0.08) * 0.7 * k; }
    this.gx = damp(this.gx, clamp(yaw, -1.3, 1.3), 7, dt); this.gp = damp(this.gp, clamp(pitch, -0.7, 0.7), 7, dt); a.look(this.gx, this.gp);
  }
  /** What he carries: in the avatar's hand, or in the corner of the visitor's own eye. */
  private hang(dt: number): void {
    const o = this.thing!, a = this.avatar, m = this.m, y = this.yaw0; this.sway += dt * (1.2 + 1.1 * this.motor.speed); this.drawnBack = damp(this.drawnBack, this.aims ? 1 : 0, this.aims ? 9 : 16, dt);
    if (this.cameraEnabled && this.rig.first && !this.mount) { m.copy(SEEN[this.side]); if (this.drawnBack > 0.003 && this.side === 'right') blend(m, BACK, this.drawnBack); m.elements[13] += Math.sin(this.sway) * 0.005; m.elements[12] += Math.sin(this.sway * 0.5) * 0.004; m.premultiply(this.ctx.camera.matrixWorld); }
    else if (a?.hand) a.hand(this.side, m); else { m.makeRotationY(Math.PI - y).setPosition(this.drawn.x, this.bodyY, this.drawn.z); m.multiply(HANGING[this.side]); }
    o.matrix.copy(m); o.updateMatrixWorld(true);
  }

  private waiting(dt: number): void {
    if (this.facing && this.faced < 9 && (this.faced -= dt) <= 0) this.facing = null;
    for (let i = this.gestures.length - 1; i >= 0; i--) { const g = this.gestures[i]; g.t += dt; if (g.hold && g.t > g.at - 0.31) { if (g.hold()) g.t = g.at - 0.31; else g.hold = undefined; } if (!g.told && g.t >= g.at) { g.told = true; g.moment?.(); } if (g.t > g.at + 0.5) { this.gestures.splice(i, 1); g.done(); } }
  }
  private step(left: boolean): void {
    const m = this.motor; if (!m.grounded || this.seat?.phase === 2 || this.mount) return; this.rig.footfall(left); this.ctx.events.emit('player:step', { surface: m.surface(), speed: m.speed, left, position: this.ctx.player.position });
  }
  /** Footfalls of a figure that does not report its own. */
  private steps(dt: number): void { const s = this.motor.speed; if (!this.motor.grounded || this.mount || s < 0.3) return; this.stepped += (s * dt) / (0.43 + 0.25 * s); if (this.stepped >= 1) { this.stepped -= 1; this.left = !this.left; this.step(this.left); } }
  /** Here the modelled campus ends; said once in a while. */
  edge(): void { const { time, events, player: p } = this.ctx; if (time.now - this.edged < 20) return; this.edged = time.now; events.emit('player:edge', { x: p.position.x, z: p.position.z }); }
}
