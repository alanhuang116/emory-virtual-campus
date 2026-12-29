import type { EnvironmentState, SurfaceType } from '../core/types.ts';
import type { Lie } from '../world/snow.ts';
import type { Ear } from './birds.ts';
import { Pool, put } from './chains.ts';
import { BRICKS_AT, type Forge, IDLE, type Loop, TICKS } from './forge.ts';
import { clamp, ease } from './scene.ts';
import { crunch } from './steps.ts';

/** One endless loop with its own tone and strength. */
export class Turn {
  private s: AudioBufferSourceNode | null = null; private f: BiquadFilterNode; private g: GainNode; private v = 0;
  constructor(private ac: BaseAudioContext, b: AudioBuffer, out: AudioNode, at: number, hz = 8000, type: BiquadFilterType = 'lowpass') { this.f = ac.createBiquadFilter(); this.g = ac.createGain(); this.f.type = type; this.f.Q.value = 0.3; this.f.connect(this.g).connect(out); this.again(b, at, hz); }
  /** From silence, `at` a part of the loop, with this tone. */
  again(b: AudioBuffer, at: number, hz: number): void { const { ac } = this, t = ac.currentTime, s = (this.s = ac.createBufferSource()); this.v = 0; put(this.g.gain, 0, t); put(this.f.frequency, hz, t); s.buffer = b; s.loop = true; s.connect(this.f); s.start(0, at * b.duration); }
  set(gain: number, o: { rate?: number; hz?: number; tc?: number } = {}): void {
    const t = this.ac.currentTime, tc = o.tc ?? 0.07; if (gain !== this.v) { this.v = gain; this.g.gain.setTargetAtTime(gain, t, tc); } if (o.rate) this.s?.playbackRate.setTargetAtTime(o.rate, t, tc); if (o.hz) this.f.frequency.setTargetAtTime(o.hz, t, tc);
  }
  /** Silent, and ready for another one. */
  rest(): void { this.s?.stop(); this.s?.disconnect(); this.s = null; }
  stop(): void { this.rest(); this.f.disconnect(); this.g.disconnect(); }
}

/** How a tyre sounds on each ground: the rubber, the grit under it, soft things that give way, and what comes back at regular distances: `step` metres apart. */
const GROUND: Record<SurfaceType, { hum: number; grit?: number; soft?: number; tone?: number; bricks?: number; step?: number }> = {
  asphalt: { hum: 1, grit: 0.7 }, concrete: { hum: 0.85, grit: 0.28, step: 2.1 }, brick: { hum: 0.75, grit: 0.3, bricks: 0.8 }, stone: { hum: 0.75, grit: 0.25, step: 1.1 }, wood: { hum: 0.9, tone: 0.6, bricks: 1 }, metal: { hum: 0.8, grit: 0.3, step: 1.2 }, track: { hum: 0.7, soft: 0.1, tone: 0.7 },
  grass: { hum: 0.4, soft: 1, tone: 0.45 }, turf: { hum: 0.45, soft: 0.7, tone: 0.5 }, mulch: { hum: 0.35, grit: 0.5, soft: 1.1, tone: 0.5 }, dirt: { hum: 0.6, grit: 1, soft: 0.25, tone: 0.8 }, gravel: { hum: 0.45, grit: 2.1, soft: 0.3 }, water: { hum: 0.5, soft: 1.5 },
};
/** Metres between the wheels. */
const BASE = 1.05;

/** The bicycle the visitor rides: tyres, joints of the pavement under one wheel and then the other, and the freewheel as soon as he stops pedalling. */
export class Bicycle {
  private on: { out: GainNode; hum: Turn; grit: Turn; soft: Turn; bricks: Turn; ticks: Turn[]; knocks: Pool<GainNode> } | null = null; private left = 1; private idle = 0; private v0 = 0; private push = 0;
  constructor(private ac: BaseAudioContext, private out: AudioNode, private forge: Forge, private random: () => number) {}

  /** `pedalling` null: nobody told, so it is judged by the speed: without the feet it falls. `lie`: the snow under the tyres. */
  update(dt: number, riding: boolean, v: number, pedalling: boolean | null, ground: SurfaceType, env: EnvironmentState, lie: Lie): void {
    if (!riding && !this.on) return; if (!riding) { this.quiet(dt); return; } const n = this.on ?? this.start(), q = GROUND[ground] ?? GROUND.concrete, s = clamp(v / 9, 0, 1), roll = ease(v, 0.1, 1.2) * (0.2 + 0.62 * s ** 1.1), hard = !q.soft, wet = hard ? Math.max(ease(env.wetness, 0.3, 0.9), 0.5 * lie.damp) : 0, snow = ground === 'water' ? 0 : crunch(lie), dry = 1 - snow; this.idle = 0;
    this.push = clamp(this.push + ((v - this.v0) / Math.max(dt, 0.01) > -0.12 && v > 0.3 ? dt : -dt) * 4); this.v0 = v; const feet = pedalling ?? this.push > 0.5;
    n.hum.set(0.62 * roll * q.hum * (1 - 0.6 * snow), { hz: (600 + 330 * v) * (q.tone ?? 1) }); n.grit.set(0.3 * roll * (q.grit ?? 0) * dry * (1 - 0.6 * wet), { rate: 0.75 + 0.5 * s }); n.soft.set(roll * (0.62 * (q.soft ?? 0) * dry + 0.55 * wet + 0.85 * snow), { rate: 0.7 + 0.65 * s, hz: 2400 + 480 * v });
    n.bricks.set(0.55 * roll * (q.bricks ?? 0) * dry, { rate: clamp(v / BRICKS_AT, 0.2, 2.4), hz: 1500 + 350 * v });
    if (q.step && dry > 0.5 && v > 0.6) { this.left -= v * dt; while (this.left < v * 0.1) { const t = Math.max(0, this.left / v), g = 0.11 + 0.26 * s; this.knock(t, g); this.knock(t + BASE / v, g * 0.8); this.left += q.step * (0.9 + 0.2 * this.random()); } }
    let best = 0; TICKS.forEach((t, i) => { if (Math.abs(Math.log(v / t)) < Math.abs(Math.log(v / TICKS[best]))) best = i; }); const tick = feet || v < 0.5 ? 0 : 0.12 * ease(v, 0.5, 1.6) * (1 - 0.3 * s); n.ticks.forEach((t, i) => t.set(i === best ? tick : 0, { rate: clamp(v / TICKS[i], 0.3, 1.6), tc: 0.035 }));
  }
  private start() {
    const { ac, forge: f, random: r } = this, out = ac.createGain(); out.connect(this.out); const t = (n: Loop, hz: number, type?: BiquadFilterType) => new Turn(ac, f.get(n), out, r(), hz, type); this.left = 1; this.v0 = 0; this.push = 1;
    return (this.on = { out, hum: t('hum', 900), grit: t('grit', 1300, 'highpass'), soft: t('grass', 3000), bricks: t('bricks', 2500), ticks: [t('tick-1', 1500, 'highpass'), t('tick-2', 1500, 'highpass'), t('tick-3', 1500, 'highpass')], knocks: new Pool(ac, () => { const g = ac.createGain(); g.connect(out); return g; }, 2) });
  }
  private quiet(dt: number): void { const n = this.on!; for (const t of [n.hum, n.grit, n.soft, n.bricks, ...n.ticks]) t.set(0); if ((this.idle += dt) < 1.5) return; for (const t of [n.hum, n.grit, n.soft, n.bricks, ...n.ticks]) t.stop(); n.out.disconnect(); this.on = null; }
  private knock(at: number, gain: number): void { const { ac } = this, s = ac.createBufferSource(), b = this.forge.get('knock'), rate = 0.9 + 0.25 * this.random(), when = ac.currentTime + at, g = this.on!.knocks.take(when + b.duration / rate + 0.01); s.buffer = b; s.playbackRate.value = rate; g.gain.value = gain * (0.8 + 0.4 * this.random()); s.connect(g); s.start(when); }
}

/** What the street tells of a vehicle; `Traffic.list` of the props fits. */
export interface Vehicle { x: number; z: number; v: number; on: boolean; k: { name: string } }
interface Voice { hum: Turn; motor: Turn | null; pan: StereoPannerNode; d: number; fresh: boolean }
/** Metres within which a car is heard for itself. Further away it belongs to the hum of the town. */
const HEARD = 75;

/** The three nearest cars, each with its own tyres, and the engine of a shuttle. */
export class Street {
  private voices = new Map<Vehicle, Voice>(); /** Of cars that have passed, for those that come next. */ private spare: Voice[] = [];
  constructor(private ac: BaseAudioContext, private out: AudioNode, private forge: Forge, private random: () => number) {}
  update(dt: number, l: readonly Vehicle[], e: Ear, env: EnvironmentState): void {
    const near: { c: Vehicle; d: number; g: number }[] = []; for (const c of l) { if (!c.on) continue; const d = Math.hypot(c.x - e.x, c.z - e.z, e.y > 12 ? e.y : 0); if (d < HEARD) near.push({ c, d, g: this.loud(c, d) }); } near.sort((a, b) => b.g - a.g); near.length = Math.min(near.length, 3);
    for (const [c, v] of this.voices) if (!near.some((n) => n.c === c && n.g > 0.004)) this.rest(c, v);
    for (const { c, d, g } of near) {
      if (g < 0.006 && !this.voices.has(c)) continue; const v = this.voices.get(c) ?? this.make(c, d), side = clamp((((c.x - e.x) * e.rx + (c.z - e.z) * e.rz) / (d + 3)) * 0.9, -0.9, 0.9), doppler = v.fresh ? 1 : clamp(1 - (d - v.d) / Math.max(dt, 0.02) / 343, 0.9, 1.1), t = this.ac.currentTime, far = Math.exp(-d / 55); v.d = d;
      v.hum.set(g * (1 + 0.5 * env.wetness), { hz: (700 + 2600 * far) * (1 + 0.7 * env.wetness), rate: (0.8 + 0.035 * c.v) * doppler, tc: 0.1 }); v.pan.pan.setTargetAtTime(side, t, v.fresh ? 0.001 : 0.1);
      if (v.motor) { const [rpm, load] = gears(c.v); v.motor.set((0.3 + 0.3 * load) * (9 / (9 + d)) * edge(d), { hz: 260 + 900 * far, rate: (rpm / IDLE) * doppler, tc: 0.18 }); } v.fresh = false;
    }
  }
  clear(): void { for (const [c, v] of this.voices) this.rest(c, v); }
  private rest(c: Vehicle, v: Voice): void { v.hum.rest(); v.motor?.rest(); this.voices.delete(c); this.spare.push(v); }
  /** The road under tyres: from walking pace on, twice the speed is about ten decibels. */
  private loud(c: Vehicle, d: number): number { return 1.5 * clamp(c.v / 11, 0, 1.5) ** 1.7 * (7 / (5 + d)) ** 1.1 * edge(d) + (c.k.name === 'bus' ? 0.05 * edge(d) : 0); }
  private make(c: Vehicle, d: number): Voice {
    const { ac, forge, random: r } = this, bus = c.k.name === 'bus', i = this.spare.findIndex((v) => !!v.motor === bus), old = i < 0 ? null : this.spare.splice(i, 1)[0]; if (old) { old.hum.again(forge.get('hum'), r(), 1500); old.motor?.again(forge.get('diesel'), r(), 500); old.d = d; old.fresh = true; this.voices.set(c, old); return old; }
    const pan = ac.createStereoPanner(); pan.connect(this.out); const v = { hum: new Turn(ac, forge.get('hum'), pan, r(), 1500), motor: bus ? new Turn(ac, forge.get('diesel'), pan, r(), 500) : null, pan, d, fresh: true }; this.voices.set(c, v); return v;
  }
}
const edge = (d: number): number => 1 - ease(d, HEARD * 0.65, HEARD);
/** Turns a minute and load of an automatic gearbox, by metres a second. */
function gears(v: number): [number, number] { const G = [0, 3.2, 6.2, 9.8, 14, 30]; if (v < 0.4) return [IDLE, 0]; let i = 1; while (v > G[i]) i++; const a = G[i - 1], b = G[i]; return [IDLE + 130 + (i === 1 ? 700 : 560) * ((v - a) / (b - a)) + (i > 1 ? 120 : 0), 1]; }

/** Inside the shuttle: the engine through the floor and the road below. */
export class Cabin {
  private on: { engine: Turn; road: Turn } | null = null; private idle = 0; running = false;
  constructor(private ac: BaseAudioContext, private out: AudioNode, private forge: Forge) {}
  update(dt: number, v: number): void {
    if (!this.running && !this.on) return; if (this.running) { const n = (this.on ??= { engine: new Turn(this.ac, this.forge.get('diesel'), this.out, 0, 380), road: new Turn(this.ac, this.forge.get('hum'), this.out, 0.3, 420) }), [rpm, load] = gears(v); this.idle = 0; n.engine.set(0.32 + 0.2 * load, { rate: rpm / IDLE, hz: 300 + 120 * load, tc: 0.25 }); n.road.set(0.5 * clamp(v / 12) ** 1.4, { hz: 300 + 22 * v, tc: 0.25 }); return; }
    const n = this.on!; n.engine.set(0, { tc: 0.4 }); n.road.set(0, { tc: 0.4 }); if ((this.idle += dt) > 3) { n.engine.stop(); n.road.stop(); this.on = null; }
  }
}
