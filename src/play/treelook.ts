import { Vector3 } from 'three';
import type { GameContext } from '../core/types.ts';
import { stopping } from '../player/motor.ts';
import type { PlayerSystem } from '../player/player.ts';
import type { Text } from '../ui/host.ts';
import { height } from '../ui/i18n.ts';
import type { Handling, Spot3, Usable } from './contracts.ts';
import { Ease } from './games/trees/ease.ts';
import { Eyes } from './games/trees/eyes.ts';
import { GUESSED, heard, hears, lore, PROBABLY, sentence, spot, type Lore, type Saying } from './games/trees/lore.ts';
import { lay } from './games/trees/palm.ts';
import { Stand, type Tree } from './games/trees/stand.ts';
import { grasp } from './hands.ts';
import type { InteractSystem } from './interact.ts';
import type { PlaySystem } from './play.ts';
import type { Outcome } from './results.ts';

export interface TreeDeps { player: PlayerSystem; interact: InteractSystem; core(): Pick<PlaySystem, 'show' | 'results' | 'save' | 'games' | 'start'> | null; /** Photo mode has the lens. */ lent(): boolean; /** Reduced motion. */ calm(): boolean }

const T = (en: string, zh: string): Text => ({ en, zh }), clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), soft = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
export const LOOK = T('Look at this tree', '看看这棵树'), HIGH = T('Height, survey of 2018', '高，2018 年航测'), ABOUT = T('Height, estimated', '高，估计'), WIDE = T('Crown', '树冠宽');
export const HOW = T('How do you know?', '这是怎么知道的？'), MORE = T('Tell me more', '再说一点'), MEASURE = T('Play “How tall is this tree?”', '玩“量树”小游戏'), ON = T('Walk on', '继续走'), A_TREE = T('A tree', '一棵树'), NOTHING = T('', '');
export const YOUNG = T('It was not there yet when the aircraft came in 2018. Its height is judged from later photographs, so take it as a guess, and its kind as well.', '2018 年飞机来测的时候还没有它，高度是照着后来的照片估的，只能当个大概。树种也是推测的。');

/** So near its bark he has to stand, metres; and how far beyond its leaves when they hang so low that nobody gets to the trunk. */ const REACH = 2.2, SKIRT = 1.4, LOW = 1.9;
/** Radians: as far as a head and a back can look up, and the lens with them. */ const UP = 1.05, /** Out of his own eyes the bark would be too near: there he stands so many metres farther off, and brings the shoulder forward for it. */ FAR = 0.035, NOBODY: Usable = { x: 0, y: 0, z: 0, reach: 0, label: () => null, use: () => undefined }, FROM = new Vector3(), WAY = new Vector3(), TOP = new Vector3(0, 1, 0);
interface Bones { animator: { skeleton: { P: Float32Array }; limbs: { armLength: number; arm: { right: { a: number } } }; anim: { bones: readonly string[] } }; info?: { gender: 'm' | 'f' } }

/** Skin on bark, very low: noise with its sharp edge taken off, over so many seconds. */
const rub = (long: number, loud: number, swell: number) => (ac: BaseAudioContext, out: AudioNode, at: number): number => { const n = Math.round(ac.sampleRate * long), b = ac.createBuffer(1, n, ac.sampleRate), d = b.getChannelData(0), s = ac.createBufferSource(), f = ac.createBiquadFilter(); let k = 0.4; for (let i = 0; i < n; i++) { const u = i / n; if (i % 700 === 0) k = 0.35 + Math.random() * 0.65; d[i] = (Math.random() * 2 - 1) * loud * k * Math.min(1, u / swell) * Math.pow(1 - u, 1.6); } f.type = 'bandpass'; f.frequency.value = 1500; f.Q.value = 0.5; s.buffer = b; s.connect(f).connect(out); s.start(at); return long; };
const TOUCH = rub(0.16, 0.3, 0.05), STROKE = rub(1.2, 0.17, 0.3);

/**
 * Whoever stands still before a tree may look at it: he goes up to it, lays a hand on the bark, and his eyes go from its foot up to its top, and the lens with them. What is known about it stands below.
 * It is an offer and no more: the prompt gives way to everything else that can be used there, comes only to somebody who has stopped, and comes later and later to whoever leaves it alone.
 */
export class TreeLook {
  /** `comes`: up to the trunk; `looks`: from the hand on the bark until he has had enough; `leaves`: the hand comes back. */ phase: 'none' | 'comes' | 'looks' | 'leaves' = 'none';
  private who = -1; private still = 0; private wait = 0; private pause = 0; /** How often it has been offered and left alone. */ private shown = 0; private last = -1; private lastT = 0; private time = 0;
  private tree: Tree | null = null; private t = 0; private walk: { x: number; z: number; /** m/s; and the longest that it may take. */ v: number; t: number; done: boolean } | null = null; private ahead: Spot3 = { x: 0, y: 0, z: 0 }; /** The way from him to the trunk, radians. */ private course = 0; private touches = false; /** Its branches begin below his eyes: nobody walks into them, he looks at it from outside. */ private low = false; /** The card is on the screen; and it is still the small one, that leaves his hand and the crown in view. */ private carded = false; private small = false; private after: (() => void) | null = null; private felt = false;
  /** Where the hand lies: over the foot of the tree, and on which side. */ private high = 0; private east = 0; private south = 1; /** How far he may lean back before the hand comes off, radians; how far he turns the shoulder to the trunk; and metres from his middle ahead to where the hand lies. */ private room = 0; private turn = 0.13; private apart = 0.45; private spotUp = 0; private topUp = 0; private next = 0; /** The lens still goes where this leads it. */ private led = false;
  readonly hand = new Ease(); readonly look = new Ease(); readonly tilt = new Ease(); /** Out of his own eyes he sees his arm and the hand on the bark; the lens turns to it, radians to the right. */ private readonly own: Eyes; private swing = new Ease(); private aside = new Ease(); private stroke = new Ease(); private at = { x: 0, z: 0, r: 0 }; private up = { x: 0, z: 0, r: 0 }; private eye = 1.62; private far: Spot3 = { x: 0, y: 0, z: 0 };
  readonly plan: Handling = { left: null, right: null, lean: 0, twist: 0, side: 0, head: [0, 0, 0], face: [0, 0, 0], gaze: null, shift: [0, 0, 0] }; private palm = grasp('world'); private off: (() => void)[] = [];
  private readonly spot: Usable;

  private constructor(private ctx: GameContext, private d: TreeDeps, private stand: Stand, private lore: Lore) {
    // eslint-disable-next-line @typescript-eslint/no-this-alias
    const me = this; this.own = new Eyes(ctx, d.player); this.spot = { get x() { return me.who < 0 ? 1e6 : me.stand.place(me.who)[0]; }, get z() { return me.who < 0 ? 1e6 : me.stand.place(me.who)[1]; }, get y() { return ctx.player.position.y; }, reach: 8, weight: -3, beside: 0, label: () => (me.who < 0 ? null : LOOK), use: () => me.begin() };
    this.off.push(d.interact.add(this.spot, true), ctx.events.on('player:teleport', () => { this.still = 0; this.who = -1; this.cut(); }), ctx.events.on('ride:on', () => this.cut())); d.player.lenses.push(this.lens);
  }
  static async load(ctx: GameContext, d: TreeDeps): Promise<TreeLook> { const [s, l] = await Promise.all([Stand.common(ctx), lore()]); return new TreeLook(ctx, d, s, l); }

  update(dt: number): void { this.time += dt; if (this.phase === 'none') this.offers(dt); else this.goes(dt); if (this.feels || this.own.away) this.own.shows(dt, this.phase !== 'looks' || !this.hand.to); }
  /** His hand is on the bark, or on its way there or back. */ private get feels(): boolean { return this.touches && (this.phase === 'looks' || this.phase === 'leaves') && (this.hand.to > 0 || this.hand.x > 0.04); }
  /** Whoever looks out of his own eyes and wants no movement that he did not make stays where he is. */ private get stays(): boolean { return this.d.player.firstPerson && this.d.calm(); }

  // ---- the offer -------------------------------------------------------------------------------------------------------------------
  private offers(dt: number): void {
    const { player: p, interact } = this.d, u = this.ctx.player, { x, z } = u.position, { stand } = this, v = Math.hypot(u.velocity.x, u.velocity.z); if (this.pause > 0) this.pause -= dt;
    if (v > 0.15 || !u.grounded || u.mode !== 'walk' || p.seated || p.riding || p.holding || p.falling || p.aiming || p.lent.keys || !p.cameraEnabled || interact.only || interact.busy() || this.d.lent()) { this.still = 0; this.who = -1; return; }
    this.still += dt; if ((this.wait -= dt) > 0) return; this.wait = 0.2; if (this.pause > 0 || this.still < 0.7 + Math.min(2.3, 0.3 * Math.max(0, this.shown - 1))) return; if (this.last >= 0) { const [a, b] = stand.place(this.last); if (this.time - this.lastT > 25 || Math.hypot(a - x, b - z) > 4.5 + stand.crown(this.last) * (stand.clear(this.last) < LOW ? 1 : 0)) this.last = -1; }
    const yaw = p.yaw, ok = (i: number): boolean => stand.own(i) && i !== this.last; let i = stand.near(x, z, REACH, yaw, 0.6, ok); if (i < 0) i = stand.near(x, z, 7.6, yaw, 0.45, (n) => { if (!ok(n) || stand.clear(n) >= LOW) return false; const [a, b] = stand.place(n); return Math.hypot(a - x, b - z) < stand.crown(n) + SKIRT; });
    if (i >= 0 && i !== this.who && !this.sees(i)) i = -1; if (i >= 0 && i !== this.who) this.shown++; this.who = i;
  }
  /** Nothing stands between him and it, and it does not grow on a terrace over his head. */
  private sees(i: number): boolean {
    const { world, player } = this.ctx, o = player.position, [x, z] = this.stand.place(i), y = world.groundHeight(x, z), dx = x - o.x, dz = z - o.z; if (Math.abs(y - o.y) > 1.4) return false; const dy = y - o.y - 0.25, l = Math.hypot(dx, dy, dz), h = world.raycast(FROM.set(o.x, o.y + 1.45, o.z), WAY.set(dx / l, dy / l, dz / l), l - 0.25, true); return !h || h.surface === 'wood';
  }

  // ---- up to it --------------------------------------------------------------------------------------------------------------------
  private get bones(): Bones | null { const f = this.d.player.figure as unknown as Bones | null; return f?.animator?.skeleton ? f : null; }
  private begin(): void {
    if (this.who < 0 || this.phase !== 'none') return; const { player: p, interact } = this.d, u = this.ctx.player.position, t = (this.tree = this.stand.tree(this.who)); this.who = -1; this.shown = 0; this.phase = 'comes'; this.t = 0; this.touches = this.carded = this.small = this.felt = false; this.after = null; this.walk = null; this.led = true; this.next = 0; interact.only = NOBODY;
    this.plan.right = this.plan.gaze = null; p.busy = p.patient = true; /* an umbrella is put away as people do: with one overhead nobody looks up into a tree */ for (const e of [this.hand, this.look, this.tilt, this.aside, this.stroke, this.swing]) e.set(0);
    const b = this.bones, P = b?.animator.skeleton.P, arm = b?.animator.limbs.armLength ?? 0.49, eye = P ? P[Math.max(0, b!.animator.anim.bones.indexOf('REye')) * 3 + 1] : 1.62, high = u.y + (P ? P[b!.animator.limbs.arm.right.a * 3 + 1] - 0.08 : 1.34) - t.y, { at } = this; this.eye = eye > 1 ? eye : 1.62; this.low = this.stand.clear(t.i) < this.eye + 0.12;
    // Where he stands: at arm's length from the bark, a slender trunk before his right shoulder and a thick one before his breast.
    this.stand.stem(t, high, at); const cx = t.x + at.x, cz = t.z + at.z, l = Math.hypot(u.x - cx, u.z - cz) || 1, ux = (u.x - cx) / l, uz = (u.z - cz) / l, r = this.stand.bark(t, high, ux, uz, this.rough), th = this.round(r), gap = Math.max(arm * 0.8 + (p.firstPerson ? FAR : 0), 0.12 * r + 0.35), near = l - r, side = clamp(0.17 - (r + 0.02) * Math.sin(th), 0, 0.13); this.course = Math.atan2(-ux, uz);
    if (!this.stays && !this.low && near > gap + 0.1 && near < REACH + 0.4) { const x = cx + ux * (r + gap) + uz * side, z = cz + uz * (r + gap) - ux * side, w = this.ctx.world, q = FROM.set(x, w.floorHeight(x, z, u.y + 0.6), z), { y } = q; w.resolveCapsule(q, 0.33, 1.75); if (Math.hypot(q.x - x, q.z - z) < 0.06 && Math.abs(y - u.y) < 0.5) { const way = Math.hypot(x - u.x, z - u.z), v = clamp(1.7 * way, 0.7, 1.3); this.walk = { x, z, v, t: way / v + 1, done: false }; } }
    const a = this.ahead; a.x = u.x - ux * 14; a.y = u.y + this.eye; a.z = u.z - uz * 14; p.hold(true, () => this.leave()); p.attend(() => (this.led ? a : null)); p.use(this.plan); this.look.go(-0.12, 0.5);
  }
  /** On which side of the trunk the hand lies, radians to the right of the line between him and it. */ private round(r: number): number { return Math.min(0.87, Math.asin(Math.min(1, 0.17 / (r + 0.02)))); }
  private get rough(): boolean { const { tier } = this.ctx.quality; return tier !== 'mini' && tier !== 'low'; }

  private goes(dt: number): void {
    const { player: p } = this.d, u = this.ctx.player, t = this.tree!; if (p.riding || p.seated || p.falling) { this.cut(); return; } const lent = this.d.lent(), s = lent ? 0 : dt; /* for a photograph he keeps still */ this.t += s;
    if (this.phase === 'comes') {
      const w = this.walk, v = Math.hypot(u.velocity.x, u.velocity.z), d = w ? Math.hypot(w.x - u.position.x, w.z - u.position.z) : 0; if (w && !w.done) { if (d < stopping(v) + 0.012 || this.t > w.t) { w.done = true; p.dash(u.position.x, u.position.z, 0); } else if (s) p.dash(w.x, w.z, (d * 1.25) / w.v + dt); } // he stops as when a key is let go, so many centimetres before
      if ((w ? w.done && v < 0.3 : Math.abs(wrap(p.facingYaw - this.course)) < 0.2 || this.t > 0.9) && this.t > 0.25 && (p.handsFree || this.t > 3)) this.arrives();
    } else if (this.phase === 'looks') this.watches(s, t); else if (this.t > 0.6) { this.ends(); return; }
    for (const e of [this.hand, this.look, this.aside, this.stroke]) e.step(s); this.poses(t);
  }
  /** He stands before it: where the hand will lie, and how far up there is something to see. */
  private arrives(): void {
    const { player: p } = this.d, u = this.ctx.player.position, t = this.tree!, b = this.bones, P = b?.animator.skeleton.P, arm = b?.animator.limbs.armLength ?? 0.49, { at } = this; this.phase = 'looks'; this.t = 0; this.high = u.y + (P ? P[b!.animator.limbs.arm.right.a * 3 + 1] - 0.08 : 1.34) - t.y;
    this.stand.stem(t, this.high, at); const cx = t.x + at.x - u.x, cz = t.z + at.z - u.z, l = Math.hypot(cx, cz) || 1, fx = Math.sin(this.course), fz = -Math.cos(this.course), th = this.round(this.stand.bark(t, this.high, -fx, -fz, this.rough)), c = Math.cos(th), s = Math.sin(th); this.east = -fx * c - fz * s; this.south = -fz * c + fx * s;
    const r = this.stand.bark(t, this.high, this.east, this.south, this.rough), hx = cx + this.east * r, hz = cz + this.south * r, on = hx * fx + hz * fz, over = -hx * fz + hz * fx; this.touches = !!b && !this.low && !this.stays && p.handsFree && on > 0.18 && on < arm * 0.93 + 0.14 && Math.abs(over) < 0.42 && this.high > 0.5;
    { const a = b ? b.animator.limbs.arm.right.a * 3 : 0, reach = Math.sqrt(Math.max(0, (0.98 * arm) ** 2 - 0.165 ** 2)), first = p.firstPerson, need = on - 0.075 - (first ? FAR : 0) - (P ? P[a + 2] : 0); this.turn = first ? 0.3 : 0.13; this.apart = on; this.room = this.touches ? clamp((reach - need) / 0.45, 0, 0.15) : 0.15; } this.spotUp = this.touches ? -0.32 : -0.1; this.aside.set(0); this.topUp = clamp(Math.atan2(t.y + t.h * 0.96 - u.y - this.eye, Math.max(0.4, l - t.r * 0.3)), 0.1, UP);
  }
  private watches(dt: number, t: Tree): void {
    const now = this.t, was = now - dt, at = (s: number): boolean => was < s && now >= s, on = this.touches; if (!dt) return;
    if (was <= 0 && now > 0) { if (on) { this.hand.go(1, 0.82); this.minds(-0.25, 0.5); } this.look.go(this.spotUp, 0.45); this.aside.go(on ? 0.2 : 0, 0.45); }
    if (on && !this.felt && this.hand.x > 0.985) { this.felt = true; this.ctx.events.emit('play:sound', { make: TOUCH, gain: 0.55 }); this.d.player.keys.rumble(0.04, 0.1, 45); }
    { const { keys } = this.d.player; if (Math.hypot(keys.moveX, keys.moveY) < 0.3) { /* a new card holds him anew, and whoever is just setting out would have to push for a second */ if (now >= 1.05 && !this.carded) this.brief(); if (now >= 5.6 && this.small) this.card(); } }
    if (this.free) { if (this.hand.to) { this.hand.go(0, 0.45); this.look.go(0, 0.6); this.aside.go(0, 0.6); } } else {
      if (at(1)) { this.look.go(-0.75, 0.5); this.aside.go(0, 0.5); this.lead(-0.1, 0.55); this.swing.go(0, 0.55); } if (at(1.6)) { this.look.go(this.topUp, 2.3); this.lead(this.reach(t), 2.5); }
      if (at(5.4)) { this.look.go(this.spotUp, 1.5); this.aside.go(on ? 0.2 : 0, 1.5); this.lead(0, 1.9); if (on) this.minds(0.2, 1.9); } if (on && at(7.1)) { this.stroke.go(1, 1.25); this.ctx.events.emit('play:sound', { make: STROKE, gain: 0.5 }); } if (at(8.6)) { this.look.go(-0.03, 0.8); this.aside.go(0, 0.8); this.lead(0, 0.9); this.swing.go(0, 0.9); this.next = now + 4; }
      if (this.next && now > this.next) { const high = this.look.to > 0.1; this.look.go(high ? -0.04 : Math.min(this.topUp, 0.35 + 0.35 * Math.random()), high ? 0.9 : 1.2); this.next = now + (high ? 5 + 4 * Math.random() : 3.2); }
    }
    const core = this.d.core(); if (this.carded && !core?.results.open) this.leave(); else if (!core && now > 8.6) this.leave();
  }
  /** The visitor looks about by himself, out of his own eyes. His body turns with them, and nobody turns round with a hand on a tree: it comes off. */ private get free(): boolean { return this.d.player.firstPerson && !this.led; }
  /** How far the lens has to be tilted so that the crown stands well in the picture. */
  private reach(t: Tree): number { const c = this.ctx.camera, l = Math.max(1, Math.hypot(t.x - c.position.x, t.z - c.position.z) - t.r * 0.25); return clamp(Math.atan2(t.y + t.h - c.position.y, l) - (c.fov * Math.PI) / 360 * 0.55 - this.d.player.rig.pitch, 0.2, UP); }
  /** Out of his own eyes he looks at his hand: a little to the right, and so far down that it lies at this height of the picture (−1 … 1; while the card is there, above it). */
  private minds(y: number, s: number): void { const { player: p } = this.d, u = this.ctx.player.position, c = this.ctx.camera; if (!p.firstPerson || !this.led) return; this.lead(clamp(-Math.atan2(u.y + this.eye - this.tree!.y - this.high, this.apart - 0.12) - Math.atan(y * Math.tan((c.fov * Math.PI) / 360)) - p.rig.pitch, -0.8, 0), s); this.swing.go(0.2, s); }
  private lead(to: number, s: number): void { if (this.led && !this.d.calm()) this.tilt.go(to, s); }

  // ---- his body and the lens -------------------------------------------------------------------------------------------------------
  private poses(t: Tree): void {
    const { plan: h, palm: g } = this, o = this.d.player.figure?.object3D.position ?? this.ctx.player.position, k = this.hand.x, up = this.look.x, /* when he leaves, his head and his back come round as smoothly as the hand */ q = this.phase === 'leaves' ? 1 - soft(0, 0.5, this.t) : 1, back = this.room * soft(0.35, 1.05, up) * q, way = this.course + this.aside.x, c = Math.cos(up), f = this.far;
    if (k > 0.001) {
      const y = this.high - 0.055 * this.stroke.x, { at, up: a } = this; this.stand.stem(t, y - 0.25, at); this.stand.stem(t, y + 0.25, a); const lx = (a.x - at.x) * 2, lz = (a.z - at.z) * 2; this.stand.stem(t, y, at); const r = this.stand.bark(t, y, this.east, this.south, this.rough);
      lay(g, this.bones?.info?.gender ?? 'm', t.x + at.x, t.y + y, t.z + at.z, r, this.east, this.south, lx, lz, 0.07 * (1 - soft(0.6, 1, k)), soft(0.55, 0.97, k)); g.w = k; const fx = Math.sin(this.course), fz = -Math.cos(this.course), e = (g.elbow ??= [0, 0, 0]); e[0] = -fz * 0.45 - fx * 0.2; e[1] = -0.9; e[2] = fx * 0.45 - fz * 0.2; h.right = g;
    } else h.right = null;
    f.x = o.x + Math.sin(way) * c * 30; f.y = o.y + this.eye + Math.sin(up) * 30; f.z = o.z - Math.cos(way) * c * 30; h.gaze = this.phase === 'leaves' || this.free ? null : f; const down = clamp(-up, -0.6, 0.65);
    h.lean = 0.05 * k - back; h.twist = this.turn * k; h.shift![2] = 0.02 * k + 0.03 * back; h.head![0] = (-up - 0.95 * down + back) * q; h.head![1] = -this.turn * k; h.head![2] = -0.03 * soft(0.3, 0.9, up); h.face![0] = 0.22 * soft(0.4, 0.9, up); h.face![1] = 0.4 * soft(0.4, 0.9, up); h.face![2] = 0.06 * soft(0.6, 1, up);
  }
  /** Right after the rig: his view goes up along the trunk and comes back. The visitor's own hand on the view ends that at once. */
  private readonly lens = (dt: number): void => {
    const { tilt, swing, own } = this; if (this.phase === 'none' && !tilt.x && !swing.x && !own.away) return; const { player: p } = this.d, { rig } = p, cam = this.ctx.camera; if (this.d.lent() || !p.cameraEnabled) { own.off(); return; } own.lens(dt, this.feels, 0, true); const mine = this.led && !!rig.attending, a = tilt.step(dt), b = swing.step(dt); if (Math.abs(a) + Math.abs(b) > 1e-4) { cam.rotateOnWorldAxis(TOP, -b); cam.rotateX(a); cam.updateMatrixWorld(); }
    if (this.led && !mine) { this.led = false; if (rig.first) { rig.pitch = clamp(rig.pitch + a, -1.38, 1.3); rig.yaw = wrap(rig.yaw + b); tilt.set(0); swing.set(0); } else { tilt.go(0, 0.35); swing.go(0, 0.35); } }
  };

  // ---- what is known about it ------------------------------------------------------------------------------------------------------
  private len(m: number): string { return `${(/ft|英尺/.test(height(10)) ? m * 3.28084 : m).toFixed(1)} ${/ft|英尺/.test(height(10)) ? 'ft' : 'm'}`; }
  /** The name and the numbers, which every card of this tree has. */
  private head(t: Tree): Pick<Outcome, 'name' | 'role' | 'figures'> { const { lore: l } = this, kind = l.kinds[t.kind]; return { name: kind ? PROBABLY(kind.name) : A_TREE, ...(kind ? { role: T(kind.latin, kind.latin) } : {}), figures: [{ label: l.young.has(spot(t.x, t.z)) ? ABOUT : HIGH, value: this.len(t.h) }, { label: WIDE, value: this.len(t.r * 2) }] }; }
  /** Where it stands among the others. They have been counted from the air, so nobody says that there are no more. */
  private rank(t: Tree): Text {
    const { stand: { count: n }, stand } = this, en = `the ${n.toLocaleString('en-US')} trees counted on campus`, zh = `校园里数到 ${n} 棵树`, below = Math.floor(stand.below(t.h) * 100), above = 1 - stand.below(t.h + 0.01), at = Math.round(above * n) + 1;
    return at === 1 ? T(`The tallest of ${en}.`, `${zh}，数它最高。`) : at <= 100 ? T(`Number ${at} by height among ${en}.`, `${zh}，它的高矮排第 ${at}。`) : below >= 50 ? T(`Of ${en}, ${below}% are shorter.`, `${zh}，${below}% 比它矮。`) : T(`Of ${en}, ${Math.floor(above * 100)}% are taller.`, `${zh}，${Math.floor(above * 100)}% 比它高。`);
  }
  /** While he looks up only its name and its numbers, so that the hand on the bark and the crown stay in view; on a telephone held sideways not even the sentence. */
  private brief(): void { const core = this.d.core(); if (!core) return; this.carded = this.small = true; core.show({ ...this.head(this.tree!), line: innerHeight < 480 ? NOTHING : this.rank(this.tree!), choices: [{ text: MORE, go: () => this.card() }, { text: ON, go: () => this.leave() }] }); }
  /** `how`: whence it is known; otherwise something about this kind, and the first time also about its place on this campus. */
  private card(how = false, again = false): void {
    const core = this.d.core(), t = this.tree!; if (!core) return; const { lore: l } = this, kind = l.kinds[t.kind], young = l.young.has(spot(t.x, t.z)), { save } = core, whence = young ? 'tree.young' : 'tree.guessed', asked = heard(whence, save); this.carded = true; this.small = false;
    const say = (list: readonly Saying[] | undefined, id: string): Saying | null => (list?.length ? sentence(list, id, save) : null); let line: Text; if (how) { line = young ? YOUNG : GUESSED; hears(whence, save); } else { const fact = say(kind?.facts, t.kind), here = again ? null : say(kind?.campus.length ? kind.campus : l.campus, kind?.campus.length ? `${t.kind}.here` : 'here'); line = fact && here ? T(`${fact.en} ${here.en}`, fact.zh + here.zh) : fact ?? here ?? GUESSED; }
    const measure = !young && t.h >= 6 && core.games().some((g) => g.id === 'trees'), tight = innerWidth < 560 || innerHeight < 480; /* there the question whence it is known comes with the second sentence */
    core.show({ ...this.head(t), line, choices: [...(how || asked || (tight && !again) ? [] : [{ text: HOW, go: () => this.card(true) }]), ...(kind && kind.facts.length > 1 ? [{ text: MORE, go: () => this.card(false, true) }] : []), ...(measure ? [{ text: MEASURE, go: () => this.leave(() => core.start('trees')) }] : []), { text: ON, go: () => this.leave() }] });
  }

  // ---- and off again ---------------------------------------------------------------------------------------------------------------
  /** The hand comes off the bark while he turns to go; then the next thing. */
  private leave(after?: () => void): void {
    if (this.phase === 'none') return; this.after = after ?? this.after; if (this.phase === 'leaves') return; const { player: p } = this.d, u = this.ctx.player.position; if (!this.carded) p.hold(false); else this.d.core()?.results.drop(); if (this.phase === 'comes' && this.walk) p.dash(u.x, u.z, 0); this.phase = 'leaves'; this.t = 0; this.led = false; p.attend(null); this.hand.go(0, 0.5); this.look.go(0, 0.5); this.aside.go(0, 0.5); this.tilt.go(0, 0.6); this.swing.go(0, 0.6);
  }
  /** Something else is to begin, or he has had enough: he leaves the tree as always, and what he had chosen to do next does not come any more. */
  stop(): boolean { const on = this.phase === 'comes' || this.phase === 'looks'; this.leave(); this.after = null; return on; }
  private ends(): void { const f = this.after, { player: p, interact } = this.d; this.phase = 'none'; this.after = null; this.last = this.tree?.i ?? -1; this.lastT = this.time; this.pause = 2.5; this.still = 0; this.tree = null; this.lets(); p.busy = p.patient = false; if (interact.only === NOBODY) interact.only = null; f?.(); }
  /** The hands are his own again, unless somebody else has given them something to do meanwhile. */ private lets(): void { const { player: p } = this.d; if ((p as unknown as { plan: Handling | null }).plan === this.plan) p.use(null); }
  /** He is somewhere else, or on something: everything as it was, at once. */
  cut(): void { if (this.phase === 'none') return; const { player: p } = this.d; if (this.carded) this.d.core()?.results.drop(); else if (this.phase !== 'leaves') p.hold(false); this.led = false; this.after = null; this.plan.right = this.plan.gaze = null; for (const e of [this.hand, this.look, this.tilt, this.aside, this.stroke, this.swing]) e.set(0); this.own.off(); this.ends(); }
  dispose(): void { this.cut(); for (const f of this.off) f(); const l = this.d.player.lenses, i = l.indexOf(this.lens); if (i >= 0) l.splice(i, 1); }
}
