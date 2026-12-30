import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import type { AudioBus, UiSound } from '../ui/host.ts';
import { Lie, snowUnder } from '../world/snow.ts';
import { Bank, MUTE, type Pack } from './bank.ts';
import { Bed } from './bed.ts';
import { Birds, type Ear } from './birds.ts';
import { shoot } from './chains.ts';
import { Forge } from './forge.ts';
import { Music } from './music.ts';
import { Place } from './place.ts';
import { clamp, foliage, mix, span, type Mix } from './scene.ts';
import { type Flier, Rotors, says } from './rotor.ts';
import { type Say, Spots } from './spots.ts';
import { Steps } from './steps.ts';
import { Bicycle, Cabin, Street, type Vehicle } from './wheels.ts';

/** Volume settings that leave everything as it was mastered. */
const NEUTRAL: Record<AudioBus, number> = { master: 0.8, nature: 0.8, people: 0.7, steps: 0.7, ui: 0.6, music: 0.5 };
/** Loudness of the interface sounds, over the level they were mastered at. */
const UI: Record<UiSound, number> = { tick: 0.8, open: 0.9, close: 0.85, page: 0.9, select: 0.9, arrive: 1, shutter: 0.9, start: 1, dive: 0.62 };

/**
 * Chrome starts its sound service with the first context, and the page stands still for up to a fifth of a second meanwhile. Asked which devices there are it starts the service beside the page
 * (the visitor is asked nothing, and the answer names no device). Other browsers need nothing of the kind.
 */
const service = (): Promise<unknown> | null => { const m = /Chrome\//.test(navigator.userAgent) ? navigator.mediaDevices : undefined; return m?.enumerateDevices ? Promise.race([m.enumerateDevices().catch(() => null), new Promise((f) => setTimeout(f, 2500))]) : null; };

/** The nodes that exist once sound may play. */
interface Desk { ac: BaseAudioContext; master: GainNode; bus: Record<Exclude<AudioBus, 'master'>, GainNode>; veil: BiquadFilterNode; duck: GainNode; beds: Record<'leaves' | 'air' | 'rainLeaves' | 'rainHard' | 'brolly' | 'crickets' | 'chorus' | 'cicadas' | 'traffic' | 'murmur' | 'brook' | 'rush', Bed>; steps: Steps; birds: Birds; spots: Spots; bike: Bicycle; street: Street; cabin: Cabin; rotors: Rotors; /** One gain for every sound of the interface. */ taps: Map<UiSound, GainNode> }

/**
 * Everything one hears. Layers follow `ctx.env` and the place where the camera is; nothing sounds before the visitor has touched something, nothing sounds
 * while the page is hidden. Recordings are public domain or CC0 (docs/credits/audio.md), the rest is synthesised by tools/audio.
 */
export class AudioSystem implements GameSystem {
  readonly name = 'audio';
  // What the game may plug in. Each is optional: without it the layer is judged from `ctx`, or left out.
  /** How many people are really near, 0–1; else the murmur follows the hour and the place. */
  crowd: (() => number) | null = null;
  /** The bicycle under the visitor; else pedalling is judged by the speed. */
  bike: { readonly speed: number; readonly pedalling: boolean } | null = null;
  /** Cars and shuttles on the streets, each to be heard for itself as it passes. */
  cars: (() => readonly Vehicle[]) | null = null;
  /** He comes down from high above: how fast, 0–1. */ rush: (() => number) | null = null;
  /** The visitor's drone, as long as its blades turn. */ drone: (() => Flier | null) | null = null; /** He has it in his hands: what it sounds like is fetched before the blades turn. */ out: (() => boolean) | null = null;
  random: () => number = Math.random;
  /** Pieces of light music with pauses between them; `music.now` tells title and author. */ music: Music | null = null;
  /** What is being heard now, for tests. */
  now: Mix | null = null;
  private ctx!: GameContext; private bank!: Bank; readonly place = new Place(); private forge = new Forge(() => this.random()); private desk: Desk | null = null; private volume = { ...NEUTRAL }; private t = 0; private slow = 0; private inside = false; private up = 0; private ear: Ear = { x: 0, y: 0, z: 0, fx: 0, fy: 0, fz: -1, rx: 1, ry: 0, rz: 0 }; private lastTick = 0; private rolls = 0; /** The sound service is on its way; somebody has already touched the page. */ private coming = false; private wanted = false; private off: (() => void)[] = [];

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; this.bank = new Bank((p) => ctx.assets.url(p), () => ctx.quality.tier === 'mini' || ctx.quality.tier === 'low'); this.music = new Music(ctx, () => this.random()); const on = ctx.events;
    this.off.push(on.on('player:step', (e) => this.desk?.steps.step(e.surface, e.speed, e.left, this.under(e.position, 0.26, 0.12, 0.03, e.left ? -0.09 : 0.09))), on.on('player:jump', () => this.desk?.steps.jump()), on.on('player:land', (e) => this.desk?.steps.land(e.surface, e.impact, this.under(e.position, 0.07, 0.12, 0.12, 0))),
      ...this.things(on), on.on('env:thunder', (e) => this.thunder(e.distance)), on.on('player:teleport', () => { this.slow = 0; this.desk?.birds.clear(); this.desk?.street.clear(); }), on.on('ui:mode', (e) => this.veil(e.mode === 'map' || e.mode === 'panel')));
    // One gesture anywhere on the page is what browsers ask for; it stays registered because phones may interrupt sound at any time.
    const wake = () => this.wake(); for (const k of ['pointerdown', 'keydown', 'touchend'] as const) addEventListener(k, wake, { capture: true, passive: true }); document.addEventListener('visibilitychange', () => this.hidden()); this.off.push(() => { for (const k of ['pointerdown', 'keydown', 'touchend'] as const) removeEventListener(k, wake, { capture: true }); });
    void this.place.load(ctx.assets, ctx.world).catch((e) => console.warn('sound: trees', e)); void this.bank.load('taps').then(() => this.bank.load('steps')).then(() => Promise.all([this.bank.load('wind'), this.bank.load('birds'), this.bank.load('town')])).then(() => this.bank.load('things')); const s = service(); if (s) { this.coming = true; void s.then(() => { this.coming = false; if (this.wanted) this.wake(); }); } if ((navigator as { userActivation?: { hasBeenActive: boolean } }).userActivation?.hasBeenActive) this.wake();
  }

  /** The snow that lies before the visitor's feet: `ahead` of the body and `side` metres to the right, over a length and a breadth of so many metres either way. */
  private under(p: { x: number; y: number; z: number }, ahead: number, long: number, wide: number, side: number): Lie { const { world, player } = this.ctx, h = (player.heading * Math.PI) / 180, x = Math.sin(h), z = -Math.cos(h); return snowUnder(world, p.x + x * ahead - z * side, p.y, p.z + z * ahead + x * side, x * long, z * long, wide, this.lie); }
  private lie = new Lie();

  /** Single things that happen: on the bicycle, with the disc, among the animals, at the shuttle. */
  private things(on: GameContext['events']): (() => void)[] {
    const at = (kind: string, p: { x: number; y: number; z: number } | null, gain: number, o?: Say, bus: 'nature' | 'people' | 'steps' = 'steps') => { const d = this.desk; if (d) void this.bank.load('things').then(() => d.spots.play(kind, p, gain, d.bus[bus], o)); };
    return [on.on('ride:on', () => at('stand-up', null, 0.7)), on.on('ride:off', () => at('stand-down', null, 0.8)), on.on('ride:bell', () => at('bell', null, 0.85)), on.on('ride:brake', (e) => { at('brake', null, 0.35 + 0.65 * e.strength); if (e.strength > 0.8 && this.random() < 0.35 + 0.5 * this.ctx.env.wetness) at('squeal', null, 0.6 * e.strength); }), on.on('ride:bump', (e) => at('jolt', null, 0.3 + 0.8 * e.strength)),
      on.on('disc:throw', (e) => at('throw', e.position, 0.5 + 0.6 * e.power, { near: 3 })), on.on('disc:catch', (e) => at('catch', e.by === 'player' ? null : e.position, 0.85, { near: 4 })), on.on('disc:land', (e) => at('drop', e.position, 0.8, { near: 4 })), on.on('ball:hit', (e) => { const p = { ...e.position }, v = 0.35 + 0.6 * e.power; if (e.how === 'catch') at('catch', p, 0.7 * v, { near: 4, rate: 0.82 }); else { at('drop', p, e.how === 'kick' ? v : 0.6 * v, { near: 5, rate: 1.25 }); if (e.how === 'kick') at('catch', p, 0.55 * v, { near: 5, rate: 0.6 }); } }), on.on('life:call', (e) => this.desk?.spots.life(e.kind, e.what, e.position, this.desk.bus.nature)),
      on.on('play:sound', (e) => { const p = e.position ?? null, g = e.gain ?? 1; if (e.sample) at(e.sample, p && { ...p }, g, { near: e.near ?? 3, rate: e.rate ?? 1 }); if (e.make && this.desk) this.desk.spots.make(e.make, p, g, e.near ?? 3, this.desk.bus.steps); }),
      on.on('drone:moment', (e) => { const d = this.desk; if (!d) return; if (e.what === 'touch') at('catch', e.position, 0.5, { near: 3, rate: 1.4 }); else if (e.what === 'still') at('drop', e.position, 0.22, { near: 3, rate: 1.9 }); else says(d.ac, e.what, e.what === 'spin' ? d.bus.steps : d.bus.ui); }),
      on.on('shuttle:doors', (e) => at(e.open ? 'doors-open' : 'doors-close', e.position, 0.75, { near: 6 }, 'people')), on.on('shuttle:drive', (e) => { if (this.desk) this.desk.cabin.running = e.on; }), on.on('player:climb', (e) => { at('cloth', null, 0.9); at('stone', null, 0.3, { in: 0.12 }); at('land', null, 0.25 + 0.2 * Math.min(1, e.height), { in: 0.42 }); })];
  }

  private wake(): void {
    if (MUTE || document.hidden) return; if (this.coming) { this.wanted = true; return; } if (!this.desk) { try { this.attach(new AudioContext({ latencyHint: 'interactive' })); this.forge.prepare(); } catch (e) { console.warn('no sound', e); return; } }
    const ac = this.desk!.ac as AudioContext; if (ac.state !== 'running') void ac.resume().then(() => this.rise()).catch(() => {}); this.music?.wake();
  }
  private hidden(): void {
    const d = this.desk; if (!d) return; const ac = d.ac as AudioContext, t = ac.currentTime;
    if (document.hidden) { d.master.gain.cancelScheduledValues(t); d.master.gain.setTargetAtTime(0, t, 0.05); setTimeout(() => { if (document.hidden) void ac.suspend(); }, 250); } else void ac.resume().then(() => this.rise()).catch(() => {});
  }
  /** Sound is there (again). After a telephone call an iPhone may refuse the first attempt to go on, and allow the one of the next touch, or begin by itself. */
  private rise(): void { const d = this.desk; if (d && !document.hidden) d.master.gain.setTargetAtTime(this.gain('master'), d.ac.currentTime, 0.35); }

  /** Build the mixing desk. Public, because the tests render it with an offline context. */
  attach(ac: BaseAudioContext): void {
    const master = ac.createGain(), limit = ac.createDynamicsCompressor(), trim = ac.createGain(), node = () => ac.createGain(); limit.threshold.value = -9; limit.knee.value = 6; limit.ratio.value = 14; limit.attack.value = 0.004; limit.release.value = 0.22;
    trim.gain.value = 0.64; // the browser's compressor lifts everything by a fixed amount; this takes it back
    master.connect(limit).connect(trim).connect(ac.destination); master.gain.value = 0; master.gain.setTargetAtTime(this.gain('master'), ac.currentTime, 0.6);
    const veil = ac.createBiquadFilter(), duck = node(); veil.type = 'lowpass'; veil.Q.value = 0.2; veil.frequency.value = 19000; veil.connect(duck).connect(master); const bus = { nature: node(), people: node(), steps: node(), ui: node(), music: node() }; bus.nature.connect(veil); bus.people.connect(veil); bus.steps.connect(master); bus.ui.connect(master); bus.music.connect(master); if (ac instanceof AudioContext) { this.music?.attach(ac, bus.music); ac.addEventListener('statechange', () => { if (ac.state === 'running') this.rise(); }); } for (const k of ['nature', 'people', 'steps', 'ui', 'music'] as const) bus[k].gain.value = this.gain(k);
    const n = bus.nature, bed = (o: AudioNode, boost: number, width: number, rate = 1) => new Bed(ac, o, boost, width, rate);
    const beds = { leaves: bed(n, 1.05, 0.85), air: bed(n, 0.72, 0.6), rainLeaves: bed(n, 0.82, 0.9), rainHard: bed(n, 0.6, 0.9), brolly: bed(n, 0.62, 0.45, 0.68), crickets: bed(n, 0.6, 0.9), chorus: bed(n, 0.56, 0.95), cicadas: bed(n, 0.7, 0.8), traffic: bed(bus.people, 1, 0.7), murmur: bed(bus.people, 1, 0.8), brook: bed(n, 1, 0.45), rush: bed(bus.steps, 1, 0.75, 1.25) };
    const rnd = () => this.random(); this.desk = { ac, master, bus, veil, duck, beds, steps: new Steps(ac, bus.steps, this.bank, this.ctx.env, rnd), birds: new Birds(ac, bus.nature, this.bank, this.place, rnd), spots: new Spots(ac, this.bank, this.ear, rnd), bike: new Bicycle(ac, bus.steps, this.forge, rnd), street: new Street(ac, bus.people, this.forge, rnd), cabin: new Cabin(ac, bus.people, this.forge), rotors: new Rotors(ac, bus.steps, this.bank, this.forge, rnd), taps: new Map() }; this.desk.birds.hrtf = this.ctx.quality.tier !== 'low'; this.t = this.slow = 0;
  }
  private gain(b: AudioBus): number { return (this.volume[b] / NEUTRAL[b]) ** 2; }
  setVolume(b: AudioBus, v: number): void { this.volume[b] = clamp(v); const d = this.desk; if (d) (b === 'master' ? d.master : d.bus[b])?.gain.setTargetAtTime(this.gain(b), d.ac.currentTime, 0.04); this.music?.volume(this.volume.music, this.volume.master); }
  /** Main tells whether a conversation is open: the music steps back. */
  talking(on: boolean): void { this.music?.talking(on); }
  /** The piece of music one hears just now, for a line with title and author. */
  piece(): { title: string; author: string; source: string } | null { return this.music?.now ?? null; }
  setQuality(q: QualitySettings): void { if (this.desk) this.desk.birds.hrtf = q.tier !== 'low' && q.tier !== 'mini'; }
  /** While a page or the map covers the view, the campus goes on behind it, quieter and further away. */
  private veil(on: boolean): void { if (this.inside === on) return; this.inside = on; const d = this.desk; if (!d) return; const t = d.ac.currentTime; d.veil.frequency.setTargetAtTime(on ? 1700 : 19000, t, on ? 0.12 : 0.3); d.duck.gain.setTargetAtTime(on ? 0.5 : 1, t, 0.15); }

  play(s: UiSound): void {
    const now = performance.now(); if (s === 'tick' && now - this.lastTick < 45) return; this.lastTick = now; this.wake(); const d = this.desk; if (!d) return; const l = s === 'page' ? ['page', 'page-2'] : s === 'dive' ? ['start'] /* he sets off, and what is heard when he arrives answers it */ : [s], shot = this.bank.shot(l[Math.floor(this.random() * l.length)]) ?? this.bank.shot(s); if (!shot) return;
    let g = d.taps.get(s); if (!g) { d.taps.set(s, (g = d.ac.createGain())); g.gain.value = UI[s] ?? 1; g.connect(d.bus.ui); } shoot(d.ac, shot, s === 'arrive' || s === 'start' ? 1 : 0.97 + 0.06 * this.random(), g);
  }

  update(dt: number): void {
    const d = this.desk; if (!d || (d.ac instanceof AudioContext && d.ac.state !== 'running')) return; const fast = this.rush?.() ?? 0; if (fast > 0 || d.beds.rush.on) d.beds.rush.set(this.bank.loop('air'), fast, { hz: 420 + 5600 * fast * fast, seconds: fast > 0.5 ? 0.3 : 0.55, dt, random: this.random }); // the air past his ears, by the frame: it is over in two seconds
    this.t -= dt; if (this.t > 0) return; const step = 0.1 - Math.min(0, this.t); this.t = 0.1; const { camera, env, world, player } = this.ctx, m = camera.matrixWorld.elements, e = this.ear;
    e.x = m[12]; e.y = m[13]; e.z = m[14]; e.rx = m[0]; e.ry = m[1]; e.rz = m[2]; e.fx = -m[8]; e.fy = -m[9]; e.fz = -m[10]; this.slow -= step;
    if (this.slow <= 0) { this.slow = 0.5; this.place.update(e.x, e.z); this.up = Math.max(0, e.y - (world?.groundHeight(e.x, e.z) ?? e.y - 1.7)); d.steps.litter = 0.7 * span(env.dayOfYear, 285, 308, 338, 360) * this.place.leaf; this.fetch(); }
    const q = this.now = mix(env, this.place, this.up, Math.hypot(player.velocity.x, player.velocity.z), this.crowd ? clamp(this.crowd()) : null), b = d.beds, k = this.bank, r = this.random, side = (x: number, z: number) => { const dx = x - e.x, dz = z - e.z, l = Math.hypot(dx, dz) + 4; return clamp(((dx * e.rx + dz * e.rz) / l) * 0.6, -0.6, 0.6); }, o = { dt: step, random: r };
    b.leaves.set(k.loop('leaves'), q.leaves, { ...o, hz: q.leavesTone, seconds: 0.8 }); b.air.set(k.loop('air'), q.air, { ...o, seconds: 0.7 }); b.rainLeaves.set(k.loop('rain-leaves'), q.rainLeaves, { ...o, seconds: 1.5 }); b.rainHard.set(k.loop('rain-hard'), q.rainHard, { ...o, seconds: 1.5 }); b.brolly.set(k.loop('rain-leaves'), 0.7 * Math.max(0, env.rain) ** 0.6 * (player.covered ?? 0), { ...o, hz: 2400, seconds: 0.4 });   // drops on taut cloth, close over the ears: softer and lower than on leaves
    b.crickets.set(k.loop('crickets'), q.crickets, { ...o, seconds: 3 }); b.chorus.set(k.loop('chorus'), q.chorus, { ...o, seconds: 3 }); b.cicadas.set(k.loop('cicadas'), q.cicadas, { ...o, seconds: 4 }); b.murmur.set(k.loop('murmur'), q.murmur, { ...o, seconds: 2.5 });
    b.traffic.set(k.loop('traffic'), q.traffic, { ...o, seconds: 1.5, hz: q.trafficTone, side: side(this.place.roadX, this.place.roadZ) }); b.brook.set(k.loop('brook'), q.brook, { ...o, seconds: 1, side: side(this.place.creekX, this.place.creekZ) }); d.birds.update(step, q.birds, env.dayOfYear, env.sunElevation, env.hour < 12, e);
    const v = Math.hypot(player.velocity.x, player.velocity.z), ride = player.mode === 'ride', p = player.position; d.bike.update(step, ride, this.bike?.speed ?? v, this.bike?.pedalling ?? null, ride ? (world?.surfaceAt(p.x, p.z) ?? 'concrete') : 'concrete', env, ride ? this.under(p, 0, 0.5 + 0.05 * v, 0.02, 0) : this.lie); d.cabin.update(step, v); d.rotors.update(step, this.drone?.() ?? null, e); if (this.cars) d.street.update(step, this.cars(), e, env);
  }
  /** Sounds of the night, of summer days, of bad weather and of the drone are fetched when they are first needed. */
  private fetch(): void {
    const e = this.ctx.env, need: Pack[] = []; if (e.rain > 0 || e.weather === 'rain' || e.weather === 'storm') need.push('rain'); if (e.weather === 'storm') need.push('thunder'); if (e.sunElevation < 0.06 && foliage(e.dayOfYear) > 0.3) need.push('night'); if (e.dayOfYear > 176 && e.dayOfYear < 268 && e.hour > 9 && e.hour < 21) need.push('day'); if (this.out?.()) need.push('drone'); for (const n of need) void this.bank.load(n);
  }

  /** Thunder comes after the light by the time sound needs, duller and longer the further it is. `metres` as in the event. */
  private thunder(metres: number): void {
    void this.bank.load('thunder').then((ok) => {
      const d = this.desk; if (!ok || !d || this.rolls >= 3) return; const km = metres / 1000, l = km < 1.3 ? ['near-1', 'near-2'] : km < 2.8 ? ['mid-1', 'near-2', 'roll-2'] : ['roll-1', 'roll-2', 'mid-1'], shot = this.bank.shot(l[Math.floor(this.random() * l.length)]); if (!shot) return;
      const ac = d.ac, s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(), p = ac.createStereoPanner(), rate = 0.86 + 0.2 * this.random(); s.buffer = shot.buffer; s.playbackRate.value = rate; f.type = 'lowpass'; f.Q.value = 0.3; f.frequency.value = clamp(9000 * Math.exp(-km / 1.7), 240, 8000); g.gain.value = Math.min(1.1, (1.1 / Math.max(km, 0.5)) ** 0.8); p.pan.value = (this.random() - 0.5) * 0.7;
      s.connect(f).connect(g).connect(p).connect(d.bus.nature); s.start(ac.currentTime + Math.max(0, metres / 343 - 0.05), shot.at, shot.length); this.rolls++; s.onended = () => { this.rolls--; p.disconnect(); };
    });
  }
}
