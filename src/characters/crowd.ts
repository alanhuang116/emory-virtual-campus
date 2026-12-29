import * as THREE from 'three';
import type { GameContext, GameSystem, QualitySettings, QualityTier } from '../core/types.ts';
import type { CastSpec, Role, Spot3, Stage } from '../play/contracts.ts';
import { AvatarLibrary, BAG_COLOURS, dress } from './avatars.ts';
import { Climbs } from './climb.ts';
import { recall } from '../core/here.ts';
import { suits, useful, weather, type Weather } from './clothes.ts';
import { AnimSet, kept, type Gender, type Outfit, type PersonInfo } from './data.ts';
import { Dialogue } from './dialogue.ts';
import { Doings, type DoingsHost } from './doings.ts';
import { Sim, SPEAKS, type Agent, type Seat, type Wear } from './npc.ts';
import { Outlines, type MapFile } from './outlines.ts';
import { pastimes } from './pastimes.ts';
import { nextFrame } from './people.ts';
import { FACE_OFFSET, Poses, ROW_FLOATS, type Exact } from './poses.ts';
import { Shield } from './shield.ts';
import { Part, yawOf, type Helm, type PartHost, type Ride } from './stage.ts';
import { Things } from './things.ts';
import { Tour } from './tour.ts';
import { busy, Town, type LifeFile } from './town.ts';
import { SEATED, Wheels } from './wheels.ts';
import { WalkGraph, type NavFile } from './walkGraph.ts';
import { Wardrobe, type Member, type Plan } from './wardrobe.ts';

/** What a tier can afford. lod: metres at which each level of detail gives way to the next; full: how many may use the best one; late: how many pixels wrong a pose may be before it is renewed; wheels: how many wheelchairs; stairs: how many put their feet on the steps of stairs, and up to how many metres away; the rest is explained in wardrobe.ts. */
interface Tier extends Plan { readonly lod: readonly [number, number, number]; readonly full: number; readonly late: number; readonly wheels: number; readonly stairs: readonly [number, number] }
const TIER: Record<QualityTier, Tier> = {
  mini: { rich: false, lod: [0, 4.5, 14], full: 0, late: 2, wheels: 0, stairs: [1, 9], cast: 18, near: 4, first: [5, 0] }, low: { rich: false, lod: [0, 7, 20], full: 0, late: 1.5, wheels: 1, stairs: [2, 14], cast: 40, near: 6, first: [10, 0] }, medium: { rich: true, lod: [4.4, 13, 36], full: 3, late: 1, wheels: 1, stairs: [2, 18], cast: 64, near: 6, first: [17, 4] },
  high: { rich: true, lod: [8, 24, 62], full: 8, late: 1, wheels: 2, stairs: [4, 26], cast: 72, near: 8, first: [17, 4] }, ultra: { rich: true, lod: [13, 36, 95], full: 8, late: 1, wheels: 2, stairs: [6, 34], cast: 72, near: 8, first: [18, 5] },
};
/** Rows: the largest crowd, and those who come on top of it: people with a part, a tour, all who play, dance or learn together, and all who sit in vehicles (BESIDES). */
const MAX = 692, BESIDES = 238;
/** So many bodies may wear one face, as long as they are far apart. */
const TWINS = 9;
/** Seconds in which everybody changes for another season. */
const TURN = 20;
/** Metres within which nobody is met twice, whatever they wear; and the same for whoever takes part in something, if nobody else is there. Which share of the people who are loaded can play or practise something, on a day for it. */
const APART = 26, CLOSER = 14, SPORTY = 0.25, PLAY: readonly Wear[] = ['yoga', 'sport', 'dance', 'run', 'soccer'], BOTH: readonly Gender[] = ['f', 'm'], NOBODY: LifeFile = { spots: [], quiet: [], doors: [], stops: [], tour: [] };
export interface NearPerson { id: number; distance: number; x: number; z: number; role: Role }

export { busy };

/** What is asked of somebody on a seat of a vehicle: `staff`: nobody who studies; `look`: a uniform; `most`: no bigger than this; `legs`: there is room to stretch them. */
interface Fare { staff?: boolean; look?: Outfit; most?: number; legs?: boolean }
/** Makes a model of the props that can be moved, and takes it back. */
export interface ThingMaker { thing(type: string, colour?: number): THREE.Object3D; release(o: THREE.Object3D): void; /** What lies about on the lawns: x, z and how far it reaches. */ about?(): readonly (readonly [number, number, number])[] }

/** The people of campus: passers-by who live on their own, and actors who do as the game asks. */
export class CrowdSystem implements GameSystem, Stage {
  readonly name = 'crowd'; library!: AvatarLibrary; sim!: Sim; readonly stats = { alive: 0, triangles: 0, drawn: 0, ms: 0, people: 0, /** Poses solved since the start. */ posed: 0 };
  /** Ids and categories of the places around the player, for lines that belong to a place. Optional; set by the game. */
  placeTags: () => Iterable<string> = () => [];
  private ctx!: GameContext; private poses!: Poses; private wardrobe!: Wardrobe; private things!: Things; private gap = new Float32Array(256); private twinOf = new Int32Array(256); private twin = 0; private parts = new Map<string, Part>(); private roles = new Map<Agent, { spec: CastSpec; info: PersonInfo; look?: Outfit }>(); private host!: PartHost; private seen = 0;
  /** Everybody, those who are closest to the lens first. */ private live: Agent[] = []; private view = new THREE.Frustum(); private m = new THREE.Matrix4(); private v = new THREE.Vector3(); private d = new THREE.Vector3(); private sphere = new THREE.Sphere(new THREE.Vector3(), 1.25); private centre = new THREE.Vector3(1e9, 0, 0); private eye = new THREE.Vector3(); private town: Town | null = null; private tour: Tour | null = null; private doings: Doings | null = null; private props: ThingMaker | null = null; private clock = 0; private wait = 0; private near: NearPerson = { id: 0, distance: 0, x: 0, z: 0, role: 'student' }; private heldFor = new Map<number, number>(); private talk = new Dialogue(); private zoom = 1; private target = 0; private frame = 0; private ready = false;
  private get members(): Member[] { return this.wardrobe.members; }

  // ---- loading ------------------------------------------------------------------------------------------------------------------------------
  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const { renderer, assets, quality: q } = ctx, T = TIER[q.tier]; const [lib, nav, life, map] = await Promise.all([AvatarLibrary.shared(renderer, assets, q), assets.json<NavFile>('world/nav.json').catch(() => null), assets.json<LifeFile>('characters/life.json').catch(() => NOBODY), assets.json<MapFile>('world/map.json').catch(() => null), this.talk.load()]); this.library = lib; lib.world = ctx.world; this.zones = life.zones ?? {};
    this.poses = new Poses(renderer, lib.anim, MAX); const s = (this.sim = new Sim(lib.anim, MAX, { visible: (x, y, z, r) => this.inView(x, y, z, r), dress: (a, x, z, as, gender) => this.dressUp(a, x, z, null, as, gender), vanish: (a) => this.release(a) })); s.agents.forEach((a, i) => { a.row = i; }); s.world = ctx.world; s.treads = lib.treads; s.climbs = new Climbs(lib.anim, lib.ground, ctx.world); [s.climbs.most, s.climbs.reach] = T.stairs; this.things = s.things = new Things(this.poses, () => this.ctx.world); s.wheels = new Wheels(s); s.wheels.fit = (a, c) => { this.poses.fit(c, a.gender, a.scale); }; const plans = new Outlines(map); s.indoors = (x, z) => plans.inside(x, z, 0.8);
    this.host = { sim: s, anim: lib.anim, route: (x0, z0, x1, z1) => this.route(x0, z0, x1, z1), handOf: (a, side, out) => { this.now(a); return this.poses.hand(a.row, a.gender, side, out); }, headOf: (a, out) => { this.now(a); return this.poses.eyes(a.row, a.gender, out); }, letGo: (p) => this.letGo(p) };
    if (nav) { const g = (s.graph = new WalkGraph(nav, life.quiet, life.doors, life.links)); g.floors(life.floors); g.level(life.wheels); g.stairs(life.stairs); g.prune(); this.town = new Town(s, g, life, ctx, { hidden: (x, y, z) => this.hidden(x, y, z), inView: (x, y, z, r) => this.inView(x, y, z, r), release: (a) => this.release(a) }, this.v); const t = this.town; if (life.tour.length > 1) this.tour = new Tour({ sim: s, world: () => this.ctx.world, route: (x0, z0, x1, z1) => this.route(x0, z0, x1, z1), may: (x, z) => t.may(x, z, t.fresh || (this.chosen && this.turning)), guide: (x, z, heading) => this.guide(x, z, heading), release: (a) => this.release(a) }, life.tour);
      const D: DoingsHost = { sim: s, anim: lib.anim, scene: ctx.scene, world: () => this.ctx.world, may: (x, z, open) => t.may(x, z, open || t.fresh), release: (a) => this.release(a), load: async (f) => lib.anim.add(await AnimSet.late(assets, `characters/doings/${f}.bin.gz`)), need: (as, n) => this.need(as, n), thing: (type, colour) => { try { return this.props?.thing(type, colour) ?? null; } catch { return null; } }, drop: (o) => this.props?.release(o), press: (l) => this.things.lay(l), sound: (how, at, power) => ctx.events.emit('ball:hit', { how, position: at, power: Math.min(1, power) }), hand: (a, out) => { this.now(a); return this.poses.hand(a.row, a.gender, 'right', out); } }, d = (this.doings = new Doings(D, pastimes(D))); ctx.events.on('ui:mode', (e) => { d.covered = this.covered = e.mode !== 'play' && e.mode !== 'photo'; }); }
    const has = await kept(assets), here = (p: PersonInfo): boolean => has(`characters/p/${p.id}.far.bin.gz`), off = navigator.onLine === false; for (const p of lib.people) this.dice.set(p, Math.random() * 0.8 + (here(p) ? (off ? 9 : 0.5) : 0)); const back = recall(); /* a visit that goes on has its own weather from the first picture on */ this.air = weather(back ? { ...ctx.env, season: back.season, weather: back.weather, night: back.hour < 6 || back.hour > 20 ? 1 : 0 } : ctx.env); const order = this.order(T);
    this.wardrobe = this.outfit(new Wardrobe(ctx, lib, s, this.poses, T, order), order); await this.wardrobe.open(0, off ? order.filter(here).length || 1 : undefined); this.arrived();
    ctx.events.on('player:teleport', () => { this.town?.renew(); }); this.ready = true;
  }
  /** Somebody new has come: a part may have waited for exactly this face. */
  private arrived(): void { this.seen = this.wardrobe.arrivals; this.stats.people = this.members.length; for (const [a, r] of this.roles) if (!a.dressed) this.costume(a, r.spec, r.info, r.look); }
  private outfit(w: Wardrobe, order: PersonInfo[]): Wardrobe { w.things = this.things; w.suits = (p) => this.fits(p) > 0 || this.plays(p); w.plans(order); return w; }
  /** Chance decides anew on every visit who is met first; rather somebody the browser already has, and without a connection only those. */ private dice = new Map<PersonInfo, number>();
  /**
   * Who should be loaded, the most important ones first: dressed for the weather, each face in the clothes that suit it best, mostly students, women and men in turn. Behind the first ten come some who can play or practise something,
   * if it is a day for that: what goes on near the start is then complete when the visitor arrives. Whoever is here already stays, unless they have something better to wear.
   */
  private order(plan: Plan = this.wardrobe.plan): PersonInfo[] {
    const w = this.air, all = this.library.people, here = new Set(this.wardrobe?.members.map((m) => m.info)), k = new Map<PersonInfo, number>(), best = new Map<number, PersonInfo>(), off = navigator.onLine === false;
    for (const p of all) { const u = Math.min(1, useful(p, w)); if (u) k.set(p, this.dice.get(p)! + 1.4 * Math.min(1, this.fits(p)) + 0.5 * u - (p.role === 'student' ? 0 : 0.15) - (p.runner ? 0.35 : 0) + (here.has(p) ? 0.9 : 0)); }
    const turns = (l: PersonInfo[]): PersonInfo[] => { l.sort((a, b) => k.get(b)! - k.get(a)!); if (off) return l; const f = l.filter((p) => p.gender === 'f'), m = l.filter((p) => p.gender === 'm'), out: PersonInfo[] = [], first = this.dice.get(all[0])! % 0.1 < 0.05 ? [f, m] : [m, f]; while (f.length || m.length) for (const q of first) { const p = q.shift(); if (p) out.push(p); } return out; };
    const worth = (p: PersonInfo): number => this.fits(p) + 0.3 * useful(p, w) + (p.of ? 0 : 0.01); for (const p of k.keys()) { const q = best.get(p.face); if (!p.runner && (!q || worth(p) > worth(q))) best.set(p.face, p); } const joggers = [...k.keys()].filter((p) => p.runner).sort((a, b) => k.get(b)! - k.get(a)!).slice(0, 3), day = turns([...best.values(), ...joggers]), rest = turns([...k.keys()].filter((p) => !day.includes(p)));
    const play = !w.wet && !w.snow && w.now > w.day - 3, can = (p: PersonInfo, as: Wear): boolean => suits(p, w.now, w, as) > 0, groups = ([['m', 0], ['f', 0], ['m', 0], ['f', 0], ['m', 1], ['f', 1]] as const).map(([g, ball]) => (play ? all.filter((p) => p.gender === g && p.of && (ball ? can(p, 'soccer') : can(p, 'yoga') && can(p, 'sport'))).sort((a, b) => this.dice.get(b)! - this.dice.get(a)!) : [])), sport: PersonInfo[] = [], most = Math.round(plan.cast * SPORTY);
    for (let i = 0, none = 0; sport.length < most && none < groups.length; i++) { const p = groups[i % groups.length].find((q) => !sport.includes(q)); if (p) { sport.push(p); none = 0; } else none++; }
    const out: PersonInfo[] = [], add = (p: PersonInfo | undefined): void => { if (p && !out.includes(p)) out.push(p); }; for (let d = 0, s = 0; d < day.length || s < sport.length; ) { const n = out.length; if (s < sport.length && (d >= day.length || (n >= 10 && (n < 17 || n % 3 === 0)))) add(sport[s++]); else add(day[d++]); } rest.forEach(add); return out;
  }
  /** How likely somebody is met here who works in a certain part of campus: white coats and scrubs belong to the hospital and the clinics. */
  private home(zone: string, x: number, z: number): number { let k = 0; for (const [a, b, r] of this.zones[zone] ?? []) k = Math.max(k, 1 - THREE.MathUtils.smoothstep(Math.hypot(a - x, b - z), r, r + 70)); return 0.05 + 2.6 * k; }
  private zones: Record<string, number[][]> = {};
  /** The weather as far as clothes are concerned. */ private air: Weather = { now: 17, day: 17, night: 11, wet: false, snow: false }; private day = ''; private felt = 0; /** So many people can be met out of doors now, dressed as they should be. */ private able = 0; private few = false; /** When the last season came from one moment to the next, whether the groups have changed since, and whether the visitor has chosen it on a page: then everybody may change with it, otherwise only where nobody looks. */ private sudden = -99; private get turning(): boolean { return this.clock < this.sudden + TURN; } private renewed = true; private chosen = false;
  /** A page lies in front of the campus. */ private covered = true; /** Those who fade away and come back as somebody else, or in other clothes; and until when that is not tried again: nobody does it twice in a row, and it is no use if there was nobody else. */ private fading = new Set<Agent>(); private tired = new Float64Array(MAX); private dissolve(a: Agent): void { if (this.clock > this.tired[a.row]) this.fading.add(a); }
  /** 0 … 2: would somebody wear this now, and for this? 0: nobody would. */
  private fits(p: PersonInfo, as?: Wear): number { return suits(p, this.air.now, this.air, as); }
  private plays(p: PersonInfo): boolean { return !!p.sport && PLAY.some((as) => this.fits(p, as) > 0); }
  /** The same face in the clothes that suit the day, and what they do, best. */
  private suited(p: PersonInfo, as?: Wear): PersonInfo { let best = p, top = this.fits(p, as); for (const q of this.library.people) if (q.face === p.face && (as || !q.runner) && this.fits(q, as) > top) { top = this.fits(q, as); best = q; } return best; }
  /** Ten times a second: is it still the same weather, and is everybody dressed for it? As it gets dark or begins to rain, others come whenever nobody looks (`mingle`). */
  private change(): void {
    const W = this.wardrobe, w = (this.air = weather(this.ctx.env)), real = this.ctx.env.degrees, day = `${this.ctx.env.season} ${w.wet} ${w.snow} ${real == null ? w.now > w.day - 3 : Math.round(real / 4)}`;
    if (day !== this.day) {
      const far = Math.abs(w.now - this.felt) > 7; if (this.day && (this.covered || (far && !w.snow))) { this.sudden = this.clock; this.renewed = !far; this.chosen = this.covered; } this.day = day; this.felt = w.now; W.plans(this.order());
      for (const r of this.roles.values()) { const as = r.spec.wear; if (this.fits(r.info, as) > 0) continue; let p = this.suited(r.info, as); if (this.covered && !this.fits(p, as)) p = this.somebody(r.spec, r.info.gender); if (p !== r.info) { r.info = p; W.want(p); } }
    }
    let n = 0, all = 0; for (const m of W.members) { if (m.leaving) continue; const f = this.fits(m.info) > 0; if (f && !m.info.runner) n++; if (!m.extra && (f || this.plays(m.info))) all++; } this.able = n; W.able = all; this.few = n < Math.min(9, W.plan.cast / 3);
    for (const a of this.sim.here) if (a.dressed && (a.part || a.tour)) W.hold(this.members[a.who], 3); for (const [a, r] of this.roles) this.redress(a, r.info); if (this.turning) this.turn();
  }
  /** Somebody with a part has something better to wear in this weather: they change as soon as it is here and nobody looks. */
  private redress(a: Agent, info: PersonInfo): void { if (!a.dressed || this.members[a.who].info === info) return; const m = this.members.find((q) => q.info === info && !q.leaving); if (!m) return; this.wardrobe.hold(m, 3); if (a.unseen > 0.3) this.swap(a); else if (this.covered || (this.chosen && this.turning)) this.dissolve(a); }
  /**
   * Another season from one moment to the next: everybody changes where they are, as soon as there is enough to change into. Whoever cannot be seen goes without a body until then, which makes room for the new clothes.
   * Those in the picture fade over to the new clothes while the leaves of the trees change as well, if the visitor has chosen the season; otherwise they keep what they wear until nobody looks (`mingle`).
   */
  private turn(): void {
    const ready = !this.few && (this.able >= this.wardrobe.least * 0.6 || this.clock > this.sudden + 3); if (ready && !this.renewed) { this.renewed = true; if (this.chosen) { this.doings?.renew(); this.tour?.renew(); } }
    for (const a of this.sim.agents) {
      const ride = this.fares.get(a); if (!a.alive || (a.part && !ride) || a.held || a.gone) continue; if (!a.dressed) { if (this.become(a, null) && a.unseen <= 0) a.shade = 0; continue; } const m = this.members[a.who], bare = this.air.wet && this.chosen && !m.info.rain && !a.umbrella && !a.packed && !a.chair && !ride && this.tired[a.row] < this.sudden; if (this.fits(m.info, this.task(a)) > 0 && !bare) continue;
      if (a.unseen <= 0.1) { if (ready && this.chosen) this.dissolve(a); } else if (ride) { if (ready) this.reseat(a, ride); } else if (!(ready && this.become(a, m)) && !a.chair && !a.tour) { m.count--; a.dressed = false; }
    }
  }
  /** Every frame: they fade away in a third of a second; then somebody else is there, or they in other clothes, and comes into sight (the simulation sees to that). In a season somebody has chosen, whoever finds nothing to wear yet stays away until it is here. */
  private fade(dt: number): void { for (const a of this.fading) { if (!a.alive || !a.dressed || a.gone || a.held || (a.part && !this.roles.has(a) && !this.fares.has(a))) { this.fading.delete(a); continue; } a.shade = a.unseen > 0.1 ? 0 : a.shade - 4.1 * dt; if (a.shade > 0) continue; a.shade = 0; this.fading.delete(a); this.swap(a); } }
  private swap(a: Agent): void { const r = this.roles.get(a), ride = this.fares.get(a); let ok = true; if (r) this.costume(a, r.spec, r.info, r.look); else if (ride) ok = this.reseat(a, ride); else { const m = this.members[a.who]; ok = this.become(a, m); if (!ok && this.chosen && this.turning && !a.chair && !a.tour && !(this.fits(m.info, this.task(a)) > 0)) { m.count--; a.dressed = false; } } this.tired[a.row] = this.clock + (ok ? 5 : this.turning ? 1.5 : 20); }

  // ---- who is it, and what do they wear -----------------------------------------------------------------------------------------------------
  /** What each of them was dressed as, and in which of the outfits of that person. */ private as: (Wear | undefined)[] = []; /** For what they have to be dressed as long as they do it. */ private task(a: Agent): Wear | undefined { return a.tour || a.runner ? this.as[a.row] : undefined; } private suit = new Uint8Array(MAX);
  /**
   * Pick somebody for a place in the world: rarely seen, right for the weather and for what they are going to do there (`as`), and never within sight of their own twin, in whatever clothes, or of the visitor's figure.
   * Where people do something together a twin may be a little closer, if nobody else is there: in another outfit.
   */
  private dressUp(a: Agent, x: number, z: number, not: Member | null = null, as?: Wear, gender?: Gender): boolean {
    const M = this.members, near = this.gap, p = this.ctx.player, night = this.ctx.env.night > 0.6, close = (this.eye.x - x) ** 2 + (this.eye.z - z) ** 2 < 16 * 16, own = (p.position.x - x) ** 2 + (p.position.z - z) ** 2 < 70 * 70 ? this.library.info(p.avatar).face : -1, play = as !== undefined && PLAY.includes(as); near.fill(1e9);
    for (const q of this.sim.agents) if (q.alive && q.dressed && q !== a) { const f = M[q.who].info.face, d = (q.x - x) ** 2 + (q.z - z) ** 2; if (d < near[f]) { near[f] = d; this.twinOf[f] = q.row; } }
    let best: Member | null = null, top = -1, spare: Member | null = null, high = -1;
    for (const m of M) {
      const i = m.info, d = near[i.face]; if (m === not || m.leaving || i.face === own || (gender && i.gender !== gender) || d < (as ? CLOSER * CLOSER : APART * APART) || (as === 'lawn' && i.skirt) || (as === 'chair' && !SEATED.has(i.id)) || (as === undefined && i.runner && (m.count > 0 || this.ctx.env.rain > 0.3))) continue;
      const fit = this.few && !play ? Math.max(0.02, this.fits(i, as)) : this.fits(i, as); if (!fit) continue; const role = play ? 1 : i.role === 'student' ? (as === 'visitor' ? 0.5 : as === 'teacher' ? 0.02 : 1) : as === 'teacher' ? (i.role === 'faculty' && !i.zone ? 3 : 0) : as === 'guide' ? 0 : as === 'visitor' ? 1.6 : night ? 0.15 : 0.5;
      const w = (fit * (close && !m.slot ? 0.05 : 1) * role * (i.runner && !play ? 0.25 : 1) * (m.extra ? 0.15 : 1) * (i.zone ? this.home(i.zone, x, z) : 1)) / (1 + m.count) ** 2.2, s = Math.pow(this.sim.rnd(), 0.02 / Math.max(1e-4, w)); if (d < APART * APART) { if (s > high) { high = s; spare = m; } } else if (s > top) { top = s; best = m; }
    }
    const m = best ?? spare; if (!m) return false; const twin = this.twinOf[m.info.face], also = best ? null : this.sim.agents[twin]; this.wear(a, m, this.sim.rnd, undefined, undefined, also && M[also.who] === m ? this.suit[twin] : -1); this.as[a.row] = as; if (as !== undefined) a.runner = false;
    if (as === 'chair') { a.scale = THREE.MathUtils.clamp(a.scale, 0.97, 1.02); if (a.bag !== 'backpack') a.bag = ''; } else if (this.air.wet) { if (!a.group || !a.packed) a.umbrella = this.sim.rnd() < (m.info.rain ? 0.35 : 0.85); a.packed = true; } return true;   // they knew of the rain when they went out
  }
  /** Turn an agent into a certain person; `r` decides size, outfit and bag, so the same numbers give the same look. `not`: rather not in this outfit. */
  private wear(a: Agent, m: Member, r: () => number, bag?: boolean, look?: Outfit, not = -1): void {
    this.sim.climbs?.end(a); if (a.dressed) this.members[a.who].count--; a.dressed = true; a.who = this.members.indexOf(m); m.count++; const p = m.info; a.gender = p.gender; a.runner = !!p.runner; a.scale = p.height[0] + (p.height[1] - p.height[0]) * r(); a.layer = m.layer;
    const O = p.outfits, any = (): Outfit => O[Math.floor(r() * O.length)], kit = !!p.sport?.includes('soccer'); /* shirt and shorts belong together */ let k = (a.part ? Math.floor(r() * 64) : m.turn++) % O.length; if (k === not) k = (k + 1) % O.length; this.suit[a.row] = k; const outfit: Outfit = { ...O[k] }; if (p.role !== 'staff' && !kit) { outfit.bottom = any().bottom; outfit.shoes = any().shoes; outfit.hair = any().hair; }
    const b = r(), some = p.role === 'student' ? (b < 0.62 && p.bags.includes('backpack') ? 'backpack' : b < 0.76 && p.bags.includes('messenger') ? 'messenger' : b < 0.4 && p.bags.length ? p.bags[0] : '') : b < 0.5 ? p.bags[0] ?? '' : ''; a.bag = bag === undefined ? some : bag ? p.bags[0] ?? '' : ''; outfit.bag = BAG_COLOURS[Math.floor(r() * BAG_COLOURS.length)]; if (look) Object.assign(outfit, look);
    a.posed = -1e9; dress(this.poses.nums, a.row * ROW_FLOATS, { tints: { ...p.tints, ...this.library.bags[a.bag === 'backpack' ? 'backpack' : 'kit'] } }, outfit, kit ? () => 0.5 : r);
  }
  /**
   * So many different people who are dressed for something should be among those who are loaded, women and men, or only of one `gender`, besides those who are taking part in something already. Says how many there are; whoever is missing is sent for, and nobody else gets their places.
   * To be asked again and again, as long as somebody is missing.
   */
  need(as: Wear, n: number, gender?: Gender): number {
    if (!this.ready) return 0; const W = this.wardrobe, seen = this.counted; let there = 0; seen.clear(); for (const a of this.sim.here) if (a.tour && a.dressed) seen.add(this.members[a.who].info.face);
    for (const g of BOTH) {
      if (gender && g !== gender) continue; let left = (gender ? n : Math.max(Math.ceil(n / 2), as === 'sport' && g === 'm' ? 2 : 1)) + 1; for (const m of W.members) if (m.info.gender === g && !m.leaving && !seen.has(m.info.face) && this.fits(m.info, as) > 0) { seen.add(m.info.face); there++; if (left-- > 0) W.hold(m); }
      if (left > 0) for (const [p] of this.byChance) if (p.gender === g && !seen.has(p.face) && this.fits(p, as) > 0) { seen.add(p.face); W.ask(p); if (--left <= 0) break; }
    }
    return there;
  }
  private counted = new Set<number>(); private chances: [PersonInfo, number][] | null = null; private get byChance(): [PersonInfo, number][] { return (this.chances ??= [...this.dice].sort((a, b) => b[1] - a[1])); }
  /** The things of the campus: whoever does something out of doors puts down what belongs to it. */
  connect(p: ThingMaker): void { this.props = p; for (const [x, z, r] of p.about?.() ?? []) this.sim?.keepFree(x, z, r); }
  private release(a: Agent): void { if (a.part) return; if (a.dressed) { this.members[a.who].count--; a.dressed = false; } this.sim.remove(a); this.heldFor.delete(a.row); }

  // ---- how many, and where --------------------------------------------------------------------------------------------------------------------
  private inView(x: number, y: number, z: number, r: number): boolean { this.sphere.center.set(x, y + 0.9, z); this.sphere.radius = r; return this.view.intersectsSphere(this.sphere); }
  private hidden(x: number, y: number, z: number): boolean {
    if (!this.inView(x, y, z, 1.5)) return true; const c = this.ctx.camera.position; this.d.set(x - c.x, y + 1.3 - c.y, z - c.z); const l = this.d.length(); if (l < 12) return false; const h = this.ctx.world.raycast(c, this.d.multiplyScalar(1 / l), l); return !!h && h.distance < l - 1.5;
  }
  private crowdSize(): number {
    const e = this.ctx.env, w = e.weather === 'storm' ? 0.35 : e.weather === 'rain' ? 0.6 : e.weather === 'snow' ? 0.55 : 1; return this.ctx.quality.crowd.total * busy(e.hour) * w * (e.season === 'summer' ? 0.7 : 1);
  }
  /** Seconds since `populate` ran. */ private due = 0;
  private populate(dt: number): void {
    const { camera, player, world } = this.ctx, cp = camera.position, far = cp.distanceTo(player.position) > 25, town = this.town; if (!town) return;
    if (far) { camera.getWorldDirection(this.d); const h = cp.y - world.groundHeight(cp.x, cp.z), k = Math.min(110, 8 + Math.max(0, h) * 1.6) / (Math.hypot(this.d.x, this.d.z) || 1); this.v.set(cp.x + this.d.x * k, 0, cp.z + this.d.z * k); this.eye.copy(cp); } else { this.v.copy(player.position).setY(0); this.eye.copy(player.position); this.eye.y += 1.65; }   // a camera away from the player: people belong where it looks
    town.land = player.soon ? player.position : null; if (this.v.distanceTo(this.centre) > 60) town.renew(); this.centre.copy(this.v); const now = (this.wait -= dt) < 0 || town.fresh; if (now) { this.wait = 0.1; this.change(); this.target = Math.round(Math.min(this.crowdSize(), (this.turning ? this.members.length : this.able) * TWINS, MAX - BESIDES)); } this.tour?.update(dt, this.ctx.env, this.v.x, this.v.z, this.target < 24 ? 0 : Math.max(4, Math.min(10, Math.round(this.target * 0.08))), town.fresh); this.doings?.update(dt, this.ctx.env, this.v.x, this.v.z, Math.floor(this.target * 0.3), town.fresh); town.update(dt, this.eye, this.v.x, this.v.z, this.target); if (now) this.mingle();
  }
  /** People wander, so two copies of one person can come within sight of each other: the one nobody is looking at (or who is far away) becomes somebody else. New faces are handed out the same way. */
  private mingle(): void {
    const L = this.sim.present(); if (!L.length) return;
    const free = (a: Agent): number => (a.held || a.part || a.tour || a.gone || a.runner || a.chair ? -1 : a.unseen > 0.3 ? 1000 : a.far > 48 ? a.far : -1), p = this.ctx.player, own = this.library.info(p.avatar).face, who = (a: Agent): boolean => this.members[a.who].info.face === own && (p.position.x - a.x) ** 2 + (p.position.z - a.z) ** 2 < 55 * 55;
    for (let n = Math.ceil(L.length / 30); n > 0; n--) {   // once round in three seconds
      const a = L[(this.twin = (this.twin + 1) % L.length)], ride = this.fares.get(a); if (ride && a.alive && a.dressed && !a.gone && !(this.fits(this.members[a.who].info) > 0)) { if (a.unseen > 0.3) this.reseat(a, ride); else if (a.far > 90) this.dissolve(a); } if (!a.alive || a.part) continue; if (!a.dressed) { if (this.become(a, null)) { if (a.unseen <= 0) a.shade = 0; } else if (a.unseen > 1) this.release(a); continue; } const m = this.members[a.who], f = m.info.face;
      if (m.leaving || !this.fits(m.info, this.task(a)) || (this.air.wet && !m.info.rain && !a.umbrella && !a.packed) || who(a)) {   // not dressed for this weather: nobody changes before the visitor's eyes, unless they are so far away that they fade over
        if (a.held || a.gone) continue; if (a.unseen > 0.3) { if (a.runner && !a.tour) this.release(a); else this.become(a, m); } else if (free(a) > 90) this.dissolve(a); continue;
      }
      for (const b of L) if (b !== a && b.alive && b.dressed && this.members[b.who].info.face === f && (a.x - b.x) ** 2 + (a.z - b.z) ** 2 < (APART + 4) ** 2) { const x = free(a) > free(b) ? a : b; if (free(x) > 0) this.other(x); break; }
    }
    if (this.members.length < 2) return; let m = this.members[0]; for (const q of this.members) if (q.count > m.count) m = q; if (m.count < 2 || m.count <= this.sim.alive / this.members.length + 1) return; const i = this.members.indexOf(m);
    for (const a of L) if (a.alive && a.dressed && a.who === i && a.unseen > 1.5 && free(a) > 0 && a.over === null) { this.become(a, m); return; }
  }
  /** The same, seen or unseen: whoever is in the picture fades over. */
  private other(a: Agent): void { if (a.unseen > 0.3) this.become(a, this.members[a.who]); else this.dissolve(a); }
  /** Somebody else, but not `not`, takes over where they are, dressed for the same. */
  private become(a: Agent, not: Member | null): boolean { const g = a.gender, sc = a.scale, was = a.runner, as = a.chair ? 'chair' : this.task(a) ?? (a.mode === 'lawn' ? 'lawn' : undefined); if (!this.dressUp(a, a.x, a.z, not, as, a.tour ? g : undefined)) return false; if (as === 'run') a.runner = true; if (a.chair) this.sim.wheels!.fit(a, a.chair); if (a.gender !== g) this.sim.regender(a); a.pace *= a.scale / sc; if (a.runner !== was) a.runner = false; if (a.nook) this.sim.furnish(a); return true; }

  // ---- one frame ------------------------------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    if (!this.ready) return; const { camera, env, player, quality } = this.ctx, s = this.sim, W = this.wardrobe, T = TIER[quality.tier]; this.frame++; nextFrame(dt, env.snowfall); this.clock += dt; W.reach = T.lod[1]; W.enough = T.cast; W.stream(dt); if (W.arrivals !== this.seen) this.arrived();
    const t0 = performance.now(); camera.updateMatrixWorld(); this.m.multiplyMatrices(camera.projectionMatrix, this.m.copy(camera.matrixWorld).invert()); this.view.setFromProjectionMatrix(this.m); this.zoom = Math.tan((camera.fov * Math.PI) / 360) / 0.6; s.world = this.ctx.world; this.due += dt; if (this.frame % 3 === 0 || this.town?.fresh) { this.populate(this.due); this.due = 0; } const pixel = (s.patience = (1.1 * T.late) / Math.max(200, this.ctx.renderer.domElement.height)); s.step(dt, player, env); if (this.fading.size) this.fade(dt); s.climbs!.tidy(); this.doings?.frame(dt);
    for (const [id, t] of this.heldFor) { const a = s.agents[id]; if (t + dt > 40 || a.dist > 5.5) this.endTalk(id); else this.heldFor.set(id, a.talking > 0 ? 0 : t + dt); }
    const top = this.rank(camera.position); let full = Math.min(T.full, W.plan.rich ? 99 : 0), near = Math.min(quality.crowd.near, W.plan.rich ? 99 : W.plan.near);
    for (const a of this.live) {
      const seen = this.inView(a.x, a.y, a.z, 1.3), m = a.dressed ? this.members[a.who] : null, best = m ? W.best(m) : 2; let l = a.far < T.lod[0] ? 0 : a.far < T.lod[1] ? 1 : a.far < T.lod[2] ? 2 : 3; if (l === a.lod + 1 && a.far < T.lod[a.lod] * 1.07) l = a.lod; if (l === 0 && (full <= 0 || best > 0)) l = 1; if (l < 2 && (near <= 0 || best > 1 || (a.carried && a.far > 11))) l = 2; /* behind a pane */
      if (seen) { a.unseen = 0; if (l === 0) full--; if (l <= 1) near--; } else if (a.part) a.unseen += dt; a.lod = l; if (a.far < SPEAKS) this.mien(a, dt, m?.fine?.slot?.jaw);
    }
    const w = s.wheels!; w.most = this.things.light?.parts.chair ? T.wheels : 0; w.tidy(); this.things.chairs(w.out, camera.position); this.things.update(dt, camera.position); W.live = this.live; W.frame = this.frame; W.zoom = this.zoom; W.ready(); this.pose(top, pixel); this.stats.alive = s.alive; this.stats.drawn = W.stats.drawn; this.stats.triangles = W.stats.triangles; this.stats.ms += (performance.now() - t0 - this.stats.ms) * 0.05;
  }
  /** Sorts everybody by their distance from the lens and writes down where they are. Returns how many rows are in use. */
  private rank(c: THREE.Vector3): number {
    const l = this.live; let n = 0, top = 0; for (const a of l) if (a.alive) l[n++] = a; else a.listed = false; l.length = n; for (const a of this.sim.here) if (a.alive && !a.listed) { a.listed = true; l.push(a); }
    for (const a of l) { if (a.row >= top) top = a.row + 1; if (a.moved) { a.moved = false; this.poses.place(a.row, a.x, a.y, a.z, a.yaw, a.scale, a.carried); } else if (a.unseen <= 0) this.poses.place(a.row, a.x + a.vx * a.lag, a.y + a.vy * a.lag, a.z + a.vz * a.lag, a.yaw, a.scale, a.carried); a.far = Math.hypot(a.x - c.x, a.y + 1 - c.y, a.z - c.z) * this.zoom; }
    for (let i = 1; i < l.length; i++) { const a = l[i], d = a.far; let j = i - 1; while (j >= 0 && l[j].far > d) { l[j + 1] = l[j]; j--; } l[j + 1] = a; } return top;
  }
  /** What a face shows: words, a laugh, a smile for a friend or for the visitor, and brows that rise with what is said. */
  private mien(a: Agent, dt: number, jaws: readonly number[] | undefined): void {
    const s = this.sim, c = s.clips[a.gender], t = s.time + a.mood * 97, g = a.group, laugh = ((a.b === c.laugh || a.b.name === 'laugh2' || a.b.name === 'cheer2') && a.mix > 0.4) || (a.over === c.laugh && a.ow > 0.4), wave = (n: number): number => 0.5 + 0.5 * Math.sin(t * n), M = a.part?.mien ?? null; let smile = 0.04 + 0.2 * a.mood, brow = 0, frown = 0, open = 0;
    if (laugh) { smile = 0.95; open = 0.24 + 0.14 * Math.abs(Math.sin(t * 8.5)); } else if (a.held || (a.part && a.talking > 0)) { smile = a.talking > 0 ? 0.14 + 0.3 * wave(0.7) : 0.34 + 0.2 * wave(0.4); brow = wave(0.43) * wave(1.3) * 0.5; } else if (a.glance > 0) smile = a.mood > 0.25 ? 0.6 : 0.15; else if (g && g.members.length > 1) { smile = Math.max(smile, 0.55 * wave(0.31) * wave(0.83)); if (a.talking > 0) brow = 0.6 * wave(0.51) * wave(1.7); }
    if (a.over === c.wave && a.ow > 0.3) { smile = 0.7; brow = 0.3; } if (a.duck > 0.3 || (s.storm && !a.umbrella)) frown = 0.6; if (M) { smile = Math.max(smile, M.smile); brow = Math.max(brow, M.brow); if (M.brow < -0.05) frown = Math.max(frown, -M.brow); open = Math.max(open, M.open * 0.6); }
    a.face.show(dt, a.talking > 0 && !laugh, t, smile, brow, frown, open, jaws, this.poses.nums, a.row * ROW_FLOATS + FACE_OFFSET);
  }
  /** New poses for everybody who can be seen; the farther away they are, the longer the old one will do: until it is wrong by more than about a pixel. */
  private pose(top: number, pixel: number): void {
    const t = this.clock;
    for (const a of this.live) { if (!a.dressed) continue; const e = this.exact(a), c = a.climb, wait = c ? 0 : a.unseen > 0 ? (a.dist < 14 ? 0.1 : 1e9) : e && a.far < 14 ? 0 : Math.min(0.12, a.far * pixel * (a.mode === 'walk' || a.timed ? 0.95 : 2)); if (t - a.posed < (a.lag > 0 ? 2 : 1) * wait) continue; a.posed = t; this.sim.write(a, this.poses.state); this.poses.solve(a.row, e, c); this.stats.posed++; }
    this.poses.send(0, top);
  }
  /** Somebody asks where a hand or a head is: the pose of this very frame. */
  private now(a: Agent): void { if (a.posed === this.clock) return; a.posed = this.clock; this.poses.place(a.row, a.x, a.y, a.z, a.yaw, a.scale, a.carried); this.sim.write(a, this.poses.state); this.poses.solve(a.row, this.exact(a), a.climb); }
  /** Hands that have to be in a certain place. */
  private exact(a: Agent): Exact | null { return a.part?.exact ? a.part : a.chair ?? (a.guard > 0 && a.far < 40 && a.dressed && !this.members[a.who].info.rain ? this.shield.up(a.guard) : null); } private shield = new Shield();
  /** Fewer or more people at once, a finer or a simpler way to draw them; if there is more to show than there is room for, everything is fetched again behind the scenes and changed over in one step. */
  setQuality(q: QualitySettings): void { if (!this.ready) return; this.library.restyle(q); this.wardrobe.arrange(); const T = TIER[q.tier], P = this.wardrobe.plan, C = this.sim.climbs!; [C.most, C.reach] = T.stairs; if ((T.rich && !P.rich) || T.cast > P.cast || (T.near > P.near && !P.rich)) void this.refit(T); }
  private fitting = false;
  private async refit(T: Tier): Promise<void> {
    if (this.fitting) return; this.fitting = true; const old = this.wardrobe; try { const order = this.order(T), w = await Wardrobe.again(old, T, order); this.wardrobe = this.outfit(w, order); this.seen = w.arrivals; old.dispose(); } catch (e) { console.warn('people', e); } finally { this.fitting = false; }
    const now = TIER[this.ctx.quality.tier]; if (now !== T) this.setQuality(this.ctx.quality);
  }

  // ---- for the game ---------------------------------------------------------------------------------------------------------------------------
  /** Places to sit. Heading in degrees, like everywhere: 0 looks north. */
  addSeats(l: readonly Seat[]): void { this.sim?.addSeats(l); this.town?.addSeats(l); }
  /** Some of the ways were shut: who goes where is thought over again. */
  settle(): void { this.sim?.graph?.prune(); this.town?.weigh(); }
  /** A round place where somebody plays: nobody settles down there, and those who stand or sit there leave. r = 0 gives it back. */
  keepFree(x: number, z: number, r: number): void { this.sim?.keepFree(x, z, r); }
  seatTaken(s: Seat): boolean { return !!this.sim && this.sim.seatTaken(s, false); }
  /** Whether somebody stands, sits or lies there, and does not just walk past. */
  stays(x: number, z: number, r: number): boolean { let n = false; this.sim?.within(x, z, r, (a) => { if (a.mode !== 'walk') n = true; }); return n; }
  /** Somebody of the crowd to talk to; people with a part belong to whoever cast them. The result is reused between calls. */
  nearest(pos: THREE.Vector3, radius: number): NearPerson | null {
    if (!this.ready) return null; this.found = null; this.foundAt = radius * radius; this.foundX = pos.x; this.foundY = pos.y; this.foundZ = pos.z; this.sim.within(pos.x, pos.z, radius, this.closer); const best = this.found as Agent | null; if (!best) return null; const n = this.near; n.id = best.row; n.distance = Math.sqrt(this.foundAt); n.x = best.x; n.z = best.z; n.role = this.members[best.who].info.role; return n;
  }
  private found: Agent | null = null; private foundAt = 0; private foundY = 0; private foundX = 0; private foundZ = 0;
  /** People who sit or lie are spoken to from the front half only: they cannot turn round. */
  private closer = (a: Agent, d2: number): void => {
    if (!a.dressed || a.runner || a.dash || a.part || a.tour || a.gone || d2 >= this.foundAt || Math.abs(a.y - this.foundY) >= 1.6) return; if ((a.mode === 'sit' || a.mode === 'lawn') && (this.foundX - a.x) * Math.sin(a.yaw) + (this.foundZ - a.z) * Math.cos(a.yaw) < 0) return; this.foundAt = d2; this.found = a;
  };
  /**
   * Who is within r metres of a point. With a list: their ids. With a height and a Float32Array: x, z and velocity in metres per second, four numbers each,
   * for people within 2.5 m of that height (those with a part included). Returns how many; nothing is allocated. Good for r up to about 120.
   */
  around(x: number, z: number, r: number, out: number[]): number; around(x: number, y: number, z: number, r: number, out: Float32Array): number;
  around(x: number, a: number, b: number, c: number | number[], out?: Float32Array): number {
    if (!this.ready) return 0; if (out) return this.sim.around(x, a, b, c as number, out); this.ids = c as number[]; this.idN = 0; this.sim.within(x, a, b, this.list); return this.idN;
  }
  private ids: number[] = []; private idN = 0; private list = (a: Agent): void => { this.ids[this.idN++] = a.row; };
  /** What somebody is doing and who is with them, themselves first. Whoever greets somebody in a wheelchair gets the answer from them and not from their friend. */
  about(id: number): { doing: 'walk' | 'run' | 'stand' | 'sit' | 'lawn'; phone: boolean; with: readonly number[]; who: string } | null {
    const a = this.sim?.agents[id]; if (!a?.alive || !a.dressed) return null; const l = [id]; if (a.group && !a.chair) for (const m of a.group.members) if (m !== a) l.push(m.row); return { doing: a.mode === 'walk' ? (a.runner || a.hurry ? 'run' : 'walk') : a.mode, phone: this.sim.prop(a).startsWith('phone'), with: l, who: this.members[a.who].info.id };
  }
  /** They stop, turn to the player and say something (`npc:talk`). Calling it again makes them say the next thing. */
  startTalk(id: number): string {
    const a = this.sim?.agents[id]; if (!a?.alive) return ''; for (const other of [...this.heldFor.keys()]) if (other !== id) this.endTalk(other); const again = a.held; a.held = true; if (a.ow > 0 && this.sim.prop(a) !== 'umbrella') a.overOn = false; const line = this.line(a); a.talking = 0.8 + Math.min(7, line.length * (/[\u4e00-\u9fff]/.test(line) ? 0.17 : 0.052)); a.greet = !again; this.heldFor.set(id, 0); if (line) this.ctx.events.emit('npc:talk', { id, line }); return line;
  }
  endTalk(id: number): void { const a = this.sim?.agents[id]; this.heldFor.delete(id); if (!a?.held) return; a.held = false; a.talking = 0; a.glance = 0.8; if (a.mode === 'stand' && !a.group) a.goal = Math.max(a.goal, 6); }
  private line(a: Agent): string {
    const e = this.ctx.env, h = e.hour, p = this.members[a.who].info, now = new Set<string>([p.role, e.season, e.weather, h < 5 || h >= 20.5 ? 'night' : h < 11 ? 'morning' : h < 13.5 ? 'noon' : h < 17.5 ? 'afternoon' : 'evening', ...(a.chair ? [] : [a.mode === 'sit' ? 'sit' : a.mode === 'lawn' ? 'lawn' : 'walk'])]); if (a.mode === 'sit') now.add('sitting'); if (a.mode === 'walk' && !a.chair) now.add('walking'); if (e.season === 'autumn') now.add('fall'); if (e.weather === 'storm') now.add('rain'); if (e.night < 0.5) now.add('day'); if (a.group) now.add('group'); const o = this.sim.prop(a); if (o === 'phone_text' || o === 'phone_call') now.add('phone');
    return this.talk.pick(now, new Set(this.placeTags()), this.sim.rnd, document.documentElement.lang.startsWith('zh') ? 'zh' : 'en', a.chair ? ON_FOOT : null);
  }
  /** Moves a point (the player's feet) out of people standing there; returns true if it touched somebody. */
  pushOut(pos: THREE.Vector3, radius = 0.3): boolean { if (!this.ready) return false; this.shoved = pos; this.shoveR = radius + 0.24; this.hit = false; this.sim.within(pos.x, pos.z, this.shoveR + 0.6, this.shove); return this.hit; }
  private shoved!: THREE.Vector3; private shoveR = 0; private hit = false; private shove = (a: Agent): void => { const p = this.shoved, R = this.shoveR + (a.chair ? 0.1 : 0); let dx = p.x - a.x, dz = p.z - a.z; if (a.chair) { const s = Math.sin(a.yaw), c = Math.cos(a.yaw), t = THREE.MathUtils.clamp(dx * s + dz * c, -0.1, 0.38); dx -= s * t; dz -= c * t; } const d = Math.hypot(dx, dz); if (Math.abs(a.y - p.y) > 1.5 || d >= R) return; const k = d > 1e-3 ? (R - d) / d : 0; p.x += dx * k; p.z += dz * k; this.hit = true; };
  // ---- people with a part ---------------------------------------------------------------------------------------------------------------------
  /** Asking twice for the same id gives the same person. They stand there at once; their body appears as soon as it has been loaded. */
  cast(spec: CastSpec, look?: Outfit): Part {
    const old = this.parts.get(spec.id); if (old?.alive) return old; const s = this.sim; let a = s.free(); if (!a) { a = s.agents.reduce((p, q) => (!q.part && !q.held && (p.part || q.dist > p.dist) ? q : p)); this.release(a); }
    const info = this.somebody(spec); s.blank(a); a.dressed = false; a.gender = info.gender; const part = new Part(spec.id, a, this.host, spec.role ?? info.role); a.part = part; this.parts.set(spec.id, part); a.umbrella = spec.wear !== 'sport'; a.yaw = yawOf(spec.heading ?? 180 - this.ctx.player.heading); s.put(a, spec.x, spec.z); a.floor = a.y; a.mode = spec.pose ?? 'stand'; a.pace = 1.4 * info.pace; const c = s.clips[a.gender]; a.gait = c.walk; s.snap(a, a.mode === 'sit' ? c.sit : a.mode === 'lawn' ? c.lawn : c.idle); if (a.mode === 'lawn') s.settle(a); else if (a.mode === 'sit') a.nook = { ground: null, rug: false, side: 1, back: false };
    part.face(null); part.position.set(a.x, a.y, a.z); this.roles.set(a, { spec, info, look }); this.wardrobe.want(info); this.costume(a, spec, info, look); return part;
  }
  /** So many of them sit in vehicles: they are not missing on the ways. */
  private riding(): number { let n = 0; for (const p of this.parts.values()) if (p.a.carried) n++; return n; }
  /**
   * Somebody on a seat of a vehicle: one of those who are loaded, whom one could meet today and nobody can see twice from there. `helm`: at the wheel; `staff`: nobody who studies;
   * `most`: no bigger than this; `legs`: there is room to stretch them. Null when there is nobody left.
   */
  passenger(id: string, seat: Ride, helm: Helm | null, o: Fare = {}): Part | null {
    const s = this.sim, a = this.ready ? s.free() : null, who = a && this.rider(seat.x, seat.z, o); if (!a || !who) return null; s.blank(a); a.dressed = false; this.wear(a, who, s.rnd, false, this.livery(o, who.info)); a.scale = Math.min(a.scale, o.most ?? 1.02); a.pace = 1.3;
    const part = new Part(id, a, this.host, who.info.role); a.part = part; this.parts.set(id, part); this.fares.set(a, o); s.put(a, seat.x, seat.z, seat.y); part.ride(seat, helm); if (!helm && !o.legs && a.gender === 'm') s.snap(a, s.clips.m.sit); return part;
  }
  /** Those on the seats of vehicles, and what was asked of them. */ private fares = new Map<Agent, Fare>();
  /** Who could sit there. `now`: somebody has to take over from them, dressed for the weather, if possible they themselves. */
  private rider(x: number, z: number, o: Fare, now: Agent | null = null): Member | null {
    const M = this.members, own = this.library.info(this.ctx.player.avatar).face, face = now?.dressed ? M[now.who].info.face : -1, near = this.gap; near.fill(1e9); for (const q of this.sim.present()) if (q.alive && q.dressed && q !== now) { const f = M[q.who].info.face; near[f] = Math.min(near[f], (q.x - x) ** 2 + (q.z - z) ** 2); }
    let best: Member | null = null, top = 0; for (const m of M) {
      const p = m.info, fit = this.fits(p); if (m.leaving || p.runner || p.face === own || near[p.face] < APART * APART || (now && p.gender !== now.gender) || !(fit || (this.few && !now))) continue;
      const w = Math.max(0.02, fit) * (p.face === face ? 50 : m.extra ? 0.15 : 1) * (p.role === 'student' ? (o.staff ? 0.001 : 1) : !o.staff ? 0.7 : p.zone ? 0.01 : p.role === 'staff' ? 1 : 0.1) * (p.zone ? this.home(p.zone, x, z) : 1), v = w > 0 ? Math.pow(this.sim.rnd(), 0.02 / w) : 0; if (v > top) { top = v; best = m; }
    }
    return best;
  }
  /** A uniform; a coat or a rain jacket over it is as dark as the trousers. */
  private livery(o: Fare, p: PersonInfo): Outfit | undefined { return o.look && p.of && !p.sport ? { ...o.look, top: o.look.bottom } : o.look; }
  /** They are not dressed for this weather any more: on the same seat sits, just as tall, somebody who is. */
  private reseat(a: Agent, o: Fare): boolean { const m = this.rider(a.x, a.z, o, a); if (!m) return false; const h = a.scale; this.wear(a, m, this.sim.rnd, false, this.livery(o, m.info)); a.scale = h; return true; }
  /** A student in the blue of the university who shows visitors round: somebody who is already loaded. */
  private guide(x: number, z: number, heading: number): Part | null {
    const own = this.library.info(this.ctx.player.avatar).face, L = this.members.filter((m) => m.info.role === 'student' && !m.leaving && !(m.info.of && m.info.sport) && !m.info.runner && !m.info.zone && m.info.face !== own && this.fits(m.info) > 0.35); if (!L.length) return null; const m = L[Math.floor(this.sim.rnd() * L.length)]; return this.cast({ id: `tour-${this.frame}`, x, z, heading, role: 'student', person: m.info.id, bag: false }, { top: '#14377d' });
  }
  hire(id: number): Part | null {
    const s = this.sim, a = s?.agents[id]; if (!a?.alive || !a.dressed || a.chair) return null; if (a.part) return a.part; a.held = false; this.heldFor.delete(id); if (s.prop(a).startsWith('phone')) a.overOn = false; a.rising = false; if (a.mode === 'walk') a.speed = Math.min(a.speed, 1.4); a.runner = false; a.gait = s.clips[a.gender].walk;
    const part = new Part(`crowd-${id}-${this.frame}`, a, this.host, this.members[a.who].info.role); a.part = part; this.parts.set(part.id, part); return part;
  }
  noticed(what: 'wave' | 'cheer' | 'bell' | 'frisbee' | 'fall', at: Spot3): void { if (this.ready) this.sim.noticed(what, at.x, at.y, at.z); }
  /** They carry on where they were: in their group, on their seat, or on their way. */
  private letGo(p: Part): void {
    const a = p.a, g = a.group, s = this.sim, off = a.carried || p.rode; a.carried = false; a.part = null; a.unseen = 0; this.parts.delete(p.id); this.roles.delete(a); this.fares.delete(a); if (off) { this.release(a); return; } if (a.mode === 'sit' || a.mode === 'lawn') { if (g?.kind !== a.mode) { if (g) s.leave(a); a.goal = 60; } return; }
    if (g && g.kind === 'stand') { a.mode = 'stand'; return; } if (g && g.kind !== 'walk') s.leave(a); a.mode = 'stand'; s.setOff(a, a.group ? a.group.members[0] : a);
  }
  /** The person a part is played by: the one asked for, otherwise always the same one for the same id, dressed for the weather and for what they do; for sport somebody who has something for it all the year round. Nobody plays two parts. */
  private somebody(spec: CastSpec, gender?: Gender): PersonInfo {
    const all = this.library.people, as = spec.wear, named = spec.person ? all.find((p) => p.id === spec.person) : undefined; if (named) return named; const role = spec.role ?? 'student', taken = new Set([this.library.info(this.ctx.player.avatar).face, ...[...this.roles.values()].map((r) => r.info.face)]), dry: Weather = { ...this.air, wet: false }, always = (p: PersonInfo): boolean => !as || [28, 17, 5].every((t) => all.some((q) => q.face === p.face && suits(q, t, dry, as) > 0));
    const l = all.filter((p) => p.role === role && !p.of && !p.runner && !p.zone && !taken.has(p.face) && (!gender || p.gender === gender) && always(p)).map((p) => this.suited(p, as)), ok = l.filter((p) => this.fits(p, as) > 0.35), k = ok.length ? ok : l.length ? l : all; return k[hash(spec.id) % k.length];
  }
  private costume(a: Agent, spec: CastSpec, info: PersonInfo, look?: Outfit): void { const m = this.members.find((q) => q.info === info && !q.leaving); if (!m) return; let h = hash(spec.id + (info.of ?? info.id)); this.wear(a, m, () => { h = Math.imul(h ^ (h >>> 15), 2246822519) >>> 0; h = (h ^ (h >>> 13)) >>> 0; return h / 4294967296; }, spec.bag, look); a.runner = false; a.pace = 1.4 * info.pace * (0.4 + 0.6 * a.scale); if (a.nook) this.sim.furnish(a); }
  private route(x0: number, z0: number, x1: number, z1: number): Float32Array {
    const d = Math.hypot(x1 - x0, z1 - z0), line = Float32Array.of(x0, z0, x1, z1); if (d < 1 || (d < 40 && this.open(x0, z0, x1, z1, d))) return line; const r = this.sim.graph?.route(x0, z0, x1, z1); return r ? Float32Array.from(back(this.short(back(this.short([...r]))))) : line;
  }
  /** A way that first leads back or round a corner begins straight over open ground. */
  private short(p: number[]): number[] {
    const [x, z] = p, at = [0]; for (let i = 2; i < p.length; i += 2) at.push(at[at.length - 1] + Math.hypot(p[i] - p[i - 2], p[i + 1] - p[i - 1]));
    for (let i = p.length - 2; i >= 4; i -= 2) { const d = Math.hypot(p[i] - x, p[i + 1] - z); if (d > 1 && d < 18 && at[i / 2] > d * 1.25 + 1 && this.open(x, z, p[i], p[i + 1], d)) return [x, z, ...p.slice(i)]; } return p;
  }
  /** Nothing in the way over the width of a person, no step and no bank to climb: they can walk straight over. */
  private open(x0: number, z0: number, x1: number, z1: number, d: number): boolean {
    const w = this.ctx.world, y0 = w.floorHeight(x0, z0, w.groundHeight(x0, z0) + 2.2), y1 = w.floorHeight(x1, z1, w.groundHeight(x1, z1) + 2.2); if (Math.abs(y1 - y0) > 0.6 + d * 0.16) return false;
    for (const h of [0.45, 1.2]) { this.v.set(x0, y0 + h, z0); this.d.set((x1 - x0) / d, (y1 - y0) / d, (z1 - z0) / d).normalize(); if (w.raycast(this.v, this.d, d)) return false; } const t = w.surfaceAt((x0 + x1) / 2, (z0 + z1) / 2); if (t === 'water' || (t === 'mulch' && d > 6)) return false;
    for (let n = Math.ceil(d / 0.45), i = 1, y = y0; d > 2.5 && i < n; i++) { const s = (d * i) / n, x = x0 + ((x1 - x0) * i) / n, z = z0 + ((z1 - z0) * i) / n, h = w.floorHeight(x, z, y + 1); if (Math.abs(h - y) > 0.4) return false; y = h; this.v.set(x, y, z); if (w.resolveCapsule(this.v, Math.min(s, d - s) < 0.8 ? 0.2 : 0.4, 1.7)) return false; } return true;
  }
  dispose(): void { this.ready = false; this.doings?.dispose(); this.things.dispose(); this.wardrobe.dispose(); this.poses.dispose(); }
}
/** Nobody in a wheelchair talks about their steps, stairs and shoes. */
const ON_FOOT = /\b(walk\w*|stairs?|steps?|foot|feet|legs?|calves|shoes?|run|running|sprint\w*|climb\w*|bike|riding)\b/i;
/** The same way from its end. */
const back = (p: number[]): number[] => { const o: number[] = []; for (let i = p.length - 2; i >= 0; i -= 2) o.push(p[i], p[i + 1]); return o; };
const hash = (s: string): number => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
