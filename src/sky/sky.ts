import * as THREE from 'three';
import { Assets } from '../core/assets.ts';
import type { Air, EnvironmentState, GameContext, GameSystem, QualitySettings, Season, WeatherId } from '../core/types.ts';
import { G } from '../render/globals.ts';
import { pace } from '../core/pace.ts';
import { daylight } from '../render/post.ts';
import { Atmosphere } from './atmosphere.ts';
import { Clouds, type CloudParams, type CloudQuality } from './clouds.ts';
import { createDome, DomeNumbers } from './dome.ts';
import { brightNight, julianDate, moonPosition, moonPower, skyVector, sunPosition } from './ephemeris.ts';
import { Reflections } from './light.ts';
import { Lightning } from './lightning.ts';
import { CloudNoise } from './noise.ts';
import { compileAhead, Passes, type Uniforms } from './pass.ts';
import { Precipitation } from './precipitation.ts';
import { Shelter } from './shelter.ts';
import { dark, KINDS, type Light, SkyLight } from './skylight.ts';
import { Stars } from './stars.ts';
import { copyWeather, mixWeather, SEASON_DAY, seasonHaze, seasonWeights, WEATHER, type WeatherState } from './weather.ts';

const DEG = Math.PI / 180;
const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (x: number, a: number, b: number) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const lum = (c: { r: number; g: number; b: number }) => 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
const lumV = (c: THREE.Vector3) => 0.2126 * c.x + 0.7152 * c.y + 0.0722 * c.z;
/** Very deep cloud swallows some red. */
const cool = (c: THREE.Color, g: number) => c.setRGB(c.r * (1 - 0.13 * g), c.g, c.b * (1 + 0.1 * g));
/** The usual wind of Atlanta comes from the west-north-west. */ const WEST = 0.62;
const FOG = KINDS.indexOf('fog'), SHUT = KINDS.map((k) => WEATHER[k].stratus * WEATHER[k].cover > 0.5);
/** Share of the light of the sky that comes from fog instead of from behind it. */
const hides = (a: WeatherState): number => 1 - Math.exp((-1.6 * a.fog) / a.fogFall);
/** Radiance of dense fog under this much skylight, plus the light of lamps. */
const fogGlow = (sky: number, lamps: number) => (0.92 * sky) / Math.PI + lamps;

/**
 * Dusk spans a factor of a million in brightness, more than a frame buffer or a street lamp of fixed strength can follow. Below 5° of sun
 * the whole sky is therefore lifted by a smooth gain (same colours, compressed range) so that lamps, dusk and moonlight share one scale.
 * Columns: sun altitude (°), physical clear-sky illuminance (reference model), wanted illuminance.
 */
const DUSK = [[8, 0.29, 0.29], [5, 0.19, 0.21], [3, 0.122, 0.165], [1.5, 0.0775, 0.138], [0, 0.0406, 0.115], [-1, 0.0257, 0.1], [-2, 0.01433, 0.086], [-3, 0.00609, 0.072], [-4, 0.00254, 0.058], [-5, 0.00117, 0.045],
  [-6, 0.000437, 0.033], [-8, 4.2e-5, 0.015], [-10, 3.8e-6, 0.0055], [-12, 6e-7, 0.0018], [-14, 1.5e-7, 0.0004], [-16, 6e-8, 0.00005]];
function duskGain(deg: number): number {
  if (deg >= DUSK[0][0]) return 1; const n = DUSK.length; if (deg <= DUSK[n - 1][0]) return DUSK[n - 1][2] / DUSK[n - 1][1];
  let i = 0; while (deg < DUSK[i + 1][0]) i++; const a = DUSK[i], b = DUSK[i + 1], t = (deg - a[0]) / (b[0] - a[0]); return Math.exp(Math.log(a[2] / a[1]) * (1 - t) + Math.log(b[2] / b[1]) * t);
}

const CLOUD_QUALITY: Record<QualitySettings['tier'], CloudQuality> = {
  mini: { size: 512, shadow: 256, steps: 48, lightSteps: 3, life: 45, rush: 3 }, low: { size: 768, shadow: 512, steps: 72, lightSteps: 4, life: 32, rush: 4 }, medium: { size: 1024, shadow: 512, steps: 96, lightSteps: 5, life: 18, rush: 8 },
  high: { size: 1536, shadow: 512, steps: 128, lightSteps: 6, life: 9, rush: 8 }, ultra: { size: 2048, shadow: 512, steps: 160, lightSteps: 6, life: 7, rush: 8 },
};
const cloudsOf = (q: QualitySettings): CloudQuality => CLOUD_QUALITY[q.light && q.tier === 'ultra' ? 'high' : q.tier];
/** Whose clouds deserve the fine noise, and who may even wait for it at the start. */
const FINE = { mini: 0, low: 0, medium: 1, high: 2, ultra: 2 } as const;
/** Seconds after which windows and water show the clouds where they are now, and steps of that work in one frame. */
const LOOK: Record<QualitySettings['tier'], [period: number, steps: number]> = { mini: [8, 1], low: [5, 1], medium: [2.5, 2], high: [2, 2], ultra: [2, 2] };

export { EM_RIPPLES } from './precipitation.ts';

export class SkySystem implements GameSystem {
  readonly name = 'sky';
  /** Game seconds per real second: 0 freezes the sun, 1 is real time. */
  timeScale = 1;
  /** World height (Y) at which fog and haze densities are quoted. */
  fogBase = 0;
  /** Calendar year used for the moon and daylight saving. */
  year = new Date().getFullYear();

  private ctx!: GameContext; private passes!: Passes; private atmosphere!: Atmosphere; private clouds!: Clouds; private mirror!: Reflections; private fine = false; private table: SkyLight | null = null; /** Light of the sky as the table has it, and as it has come through to the eye. */ private lit: Light = dark(); private light: Light = dark(); /** Share of the sun that the clouds over the visitor let through. */ private through = 1; private ask = 0;
  /** How much of each weather there is (see KINDS): before the change, after it, now. */ private kinds = { from: new Float32Array(KINDS.length), to: new Float32Array(KINDS.length), now: new Float32Array(KINDS.length), /** the same as shares of the light, and how bright its deck would be over the visitor */ lit: new Float32Array(KINDS.length), deck: new Float32Array(KINDS.length).fill(1) };
  /** For tools: lights where the calendar does not put them. */ held: { sun: { alt: number; az: number }; moon: { alt: number; az: number; phase: number }; haze: number; night?: number } | null = null;
  private dome!: THREE.Mesh; private falling!: Precipitation; private stars!: Stars; private storm = new Lightning(); private jd = 0; private numbers = new DomeNumbers(); private u = this.numbers.by; private called = new Set<THREE.Object3D>(); private stands = false; /** Seconds the visitor has seen this sky. */ private seen = 0; private starry = false; private sunLight: THREE.DirectionalLight | null = null;
  private from: WeatherState = { ...WEATHER.clear }; private to: WeatherState = { ...WEATHER.clear }; private now: WeatherState = { ...WEATHER.clear }; private soon: WeatherState = { ...WEATHER.clear }; private blend = 1; private blendTime = 1;
  private sun = new THREE.Vector3(0, 1, 0); private moon = new THREE.Vector3(0, -1, 0); private sunAlt = 1; private moonAlt = -1; private moonPhase = 0; private usingMoon = false;
  private groundSun = new THREE.Color(); private cloudSun = new THREE.Color(); private cirrusSun = new THREE.Color(); private limb = new THREE.Color(); private lightKey = 9; private hazeKey = -1;
  private cloudParams: CloudParams = { cover: 0, stratus: 0, base: 1400, thickness: 600, density: 0.05, ragged: 0.5, gloom: 0 };
  private aod = 0.1; private gain = 1; private dirty = 0; private mirrorAge = 0; private tmp = new THREE.Vector3(); private col = new THREE.Color(); private jump = true; private warm = false;
  private diffuse = new THREE.Vector3(); private fogC = new THREE.Color(); private fogS = new THREE.Color(); private wetness = 0; private closed = 0; private puddles = 0; private snowCover = 0; private exposureNow = 0.6;

  /** Initial state; set before init() if something else is wanted. */
  constructor(initial: { hour?: number; dayOfYear?: number; weather?: WeatherId } = {}) {
    this.start = { hour: initial.hour ?? 10.5, dayOfYear: initial.dayOfYear ?? 295, weather: initial.weather ?? 'partly' };
  }
  private start: { hour: number; dayOfYear: number; weather: WeatherId };

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const r = ctx.renderer, e = ctx.env; e.hour = this.start.hour; e.dayOfYear = this.start.dayOfYear; e.weather = this.start.weather;
    this.passes = new Passes(r); const { tier } = ctx.quality; this.fine = FINE[tier] === 2; const [noise, light] = await Promise.all([CloudNoise.load((p) => ctx.assets.bytes(p), this.fine), ctx.assets.bytes('sky/light.bin.gz')]); this.table = new SkyLight(light);
    this.atmosphere = new Atmosphere(this.passes); this.clouds = new Clouds(this.passes, noise, cloudsOf(ctx.quality)); this.u.uCloudShift = this.clouds.shift; this.u.uCloudMix = this.clouds.mix; this.u.uSunVec.value = this.sun; this.numbers.refresh();
    const sky: Uniforms = { uD: this.numbers.uD, tSkyView: { value: this.atmosphere.view.texture }, ...(this.clouds.lookup as unknown as Uniforms) }; this.mirror = new Reflections(this.passes, sky); this.dome = createDome(sky, (x, z) => this.ctx.world?.groundHeight(x, z) ?? 0);
    this.falling = new Precipitation(ctx, ctx.quality.particles, new Shelter(r, ctx.scene)); this.falling.exact = FINE[tier] === 2; this.stars = new Stars(sky); this.falling.group.clear(); ctx.scene.add(this.dome, this.falling.group); ctx.scene.environment = this.mirror.env.texture; ctx.scene.background = null;
    G.uEmCloudTex.value = this.clouds.shadow.texture; await compileAhead(r, [...this.atmosphere.materials, ...this.clouds.materials, ...this.mirror.materials, this.dome.material as THREE.Material]);
    this.setWeather(e.weather, 0); this.setDay(e.dayOfYear); await this.settle(true); if (this.sunAlt < 0) await this.night();
  }
  /** Rain, snow, lightning and the stars join the scene when somebody will need them soon, as soon as the browser has made their programs in the background. Until then they cost nothing, not even at the start. */
  private call(o: THREE.Mesh | THREE.Points, into: THREE.Object3D): void { if (this.called.has(o)) return; this.called.add(o); void compileAhead(this.ctx.renderer, [o.material as THREE.Material]).catch(() => {}).then(() => into.add(o)); }
  private foresee(): void {
    const { now: a, to: b, falling: f, ctx } = this, rain = a.rain + b.rain, snow = a.snow + b.snow; if (rain > 0) { this.call(f.rain, f.group); this.call(f.splash, f.group); } if (snow > 0) this.call(f.snow, f.group); if (a.strokes + b.strokes > 0) this.call(this.storm.bolt, ctx.scene);
    if (this.sunAlt < 0.02) { this.call(this.stars.points, ctx.scene); void this.night(); }
  }
  /** The catalogue of the stars, at the first dusk. */
  private async night(): Promise<void> { if (this.starry) return; this.starry = true; try { this.stars.fill(await this.ctx.assets.bytes('sky/stars.bin')); } catch (e) { this.starry = false; console.warn('stars', e); } }
  /** Finer noise for the clouds, when the visitor is under way already. */
  private async refine(): Promise<void> { if (this.fine) return; this.fine = true; try { const n = await CloudNoise.load((p) => this.ctx.assets.bytes(p), true); for (const t of n.textures) { this.ctx.renderer.initTexture(t); await pace(1); } this.clouds.refine(n); } catch (e) { console.warn('clouds', e); } }

  // ---- Public controls ----------------------------------------------------------------------------------------------
  /** Eastern clock time, 0–24. */
  setTime(hour: number): void { this.ctx.env.hour = ((hour % 24) + 24) % 24; this.jump = true; }
  /** `on`: midnight has passed. */
  setDay(dayOfYear: number, on = false): void {
    const e = this.ctx.env, before = e.season; e.dayOfYear = ((Math.round(dayOfYear) - 1 + 365) % 365) + 1; const w: [number, number, number, number] = [0, 0, 0, 0]; seasonWeights(e.dayOfYear, w); G.uEmSeason.value.set(...w);
    e.season = (['spring', 'summer', 'autumn', 'winter'] as const)[w.indexOf(Math.max(...w))]; this.jump = true; if (!on) this.lunar = Object.values(SEASON_DAY).includes(e.dayOfYear) ? brightNight(this.year, e.dayOfYear) : 0; if (before !== e.season) this.ctx.events.emit('env:changed', { weather: e.weather, season: e.season });
  }
  setSeason(s: Season): void { this.setDay(SEASON_DAY[s]); }
  /** A season stands for any of its days, and its moon for that of the night near by on which it shines brightest: so many days later. A real date has its own moon. */
  private lunar = 0;
  /** `air`: what is known of the real weather, instead of what is usual in this kind of it. */
  setWeather(id: WeatherId, transitionSeconds = 12, air?: Air): void {
    copyWeather(this.from, this.now); copyWeather(this.to, WEATHER[id]); if (air) { const to = this.to as unknown as Record<string, number>, own = air as Record<string, number | undefined>; for (const k in to) if (own[k] !== undefined) to[k] = own[k]!; }
    this.ctx.env.degrees = air?.degrees ?? null; const b = air?.from === undefined ? null : (air.from + 180) * DEG; this.bound = b === null ? WEST : Math.atan2(-Math.cos(b), Math.sin(b)); if (transitionSeconds <= 0) this.course = this.bound; const m = this.kinds; m.from.set(m.now); KINDS.forEach((k, i) => { m.to[i] = k === id ? 1 : 0; }); this.blend = 0; this.blendTime = Math.max(transitionSeconds, 1e-3); this.ctx.env.weather = id;
    if (transitionSeconds <= 0) { copyWeather(this.now, this.to); m.now.set(m.to); this.blend = 1; this.soak(); this.jump = true; this.warm = false; } if (this.falling) this.foresee();
    this.ctx.events.emit('env:changed', { weather: id, season: this.ctx.env.season });
  }
  /** Finishes every running transition and light update now. The page stands still for it, a tenth of a second and more: for tools. `sunny` = move broken clouds so that the viewer starts in the sun. */
  snap(sunny = false): void { this.turn++; this.stands = false; for (const _ of this.steps(sunny)); }
  /** The same in small portions: the page goes on listening, and this sky stands still until the promise resolves. For the start, and wherever a picture or a fade covers the change. */
  async settle(sunny = false): Promise<void> {
    const mine = ++this.turn; this.stands = true;
    try { for (const _ of this.steps(sunny)) { await pace(); if (mine !== this.turn) return; } } finally { if (mine === this.turn) this.stands = false; }
  }
  /** Where the wind blows to, now and in a while: radians from east over south. */ private course = WEST; private bound = WEST;
  private turn = 0; private eye = new THREE.Vector3(); private turnOver = 0; private wait = 0;
  private *steps(sunny: boolean): Generator<void> {
    if (this.blend < 1) { copyWeather(this.now, this.to); this.kinds.now.set(this.kinds.to); this.blend = 1; } this.soak(); this.jump = false; this.warm = true; this.astronomy(true); this.weather(0); const cam = this.ctx.camera.getWorldPosition(this.eye); yield;
    if (sunny && this.now.cover > 0.02 && this.now.stratus < 0.25 && this.sunAlt > 0.05) this.clouds.seekSun(this.cloudParams, this.sun, this.ctx.env.wind, cam);
    yield* this.clouds.whole(this.cloudParams, this.cloudLight(), cam); this.ask = 0; this.shade(1); yield* this.mirror.whole();
  }
  setQuality(q: QualitySettings): void { this.clouds.setQuality(cloudsOf(q)); this.falling.setAmount(q.particles); this.falling.exact = FINE[q.tier] === 2; }

  // ---- Frame --------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    const e = this.ctx.env; if (this.stands) return; if (this.jump && !this.warm) { this.snap(); return; }
    if ((this.seen += dt) > 4 && !this.fine && FINE[this.ctx.quality.tier]) void this.refine();
    if (this.timeScale > 0) { e.hour += (dt * this.timeScale) / 3600; if (e.hour >= 24) { e.hour -= 24; this.setDay(e.dayOfYear + 1, true); this.jump = false; } }
    if (this.blend < 1) { this.blend = Math.min(1, this.blend + dt / this.blendTime); const t = smooth(this.blend, 0, 1), { from, to, now } = this.kinds; mixWeather(this.now, this.from, this.to, t); for (let i = 0; i < now.length; i++) now[i] = from[i] + (to[i] - from[i]) * t; mixWeather(this.soon, this.from, this.to, smooth(this.blend + this.clouds.lead / this.blendTime, 0, 1)); }
    // As long as nothing changes fast, sun and light are worked out in every fourth frame.
    const rush = this.jump || this.blend < 1, full = rush || this.timeScale > 20 || this.now.strokes > 0 || this.storm.strength > 0 || (++this.turnOver & 3) === 0; this.wait += dt;
    this.weather(dt); const moved = full && this.astronomy(false), cam = this.ctx.camera.getWorldPosition(this.tmp); this.clouds.update(dt, this.cloudParams, this.cloudLight(), e.wind, cam); this.numbers.pack();
    this.mirrorAge += dt; if (moved || rush) this.dirty = 1; const [calm, steps] = LOOK[this.ctx.quality.tier], period = this.dirty ? 0.12 : this.now.cover > 0.02 ? calm : 10;
    if (this.mirror.idle && this.mirrorAge > period) { this.mirror.request(); this.mirrorAge = 0; this.dirty = 0; this.jump = false; }
    this.mirror.advance(this.dirty || rush ? steps * 2 : steps, 0.5); if (full) { this.shade(1 - Math.exp(-this.wait / 0.35)); this.wait = 0; } this.falling.update(dt, this.now.rain, this.now.snow, e.wind); this.lightning(dt); if (this.sunAlt < 0.02) this.foresee();
    this.stars.update(this.jd, smooth(-this.sunAlt / DEG, 4, 13) * (1 - 0.35 * smooth(this.moonAlt / DEG, 0, 25) * (1 - this.moonPhase / 180)), this.u.uFogSky.value.x); this.numbers.pack();
  }

  /** What the last flash added to the colour of the haze. That colour only drifts towards its aim: without taking the flash away again every frame of it was added to the one before, and the distance stayed white for more than a second. */
  private flashed = new THREE.Color(0, 0, 0);
  private unflash(): void { G.uEmFogColor.value.sub(this.flashed); this.flashed.setRGB(0, 0, 0); }
  /** Thunderstorm flashes light the clouds from inside, the ground and the drops for a few tenths of a second. */
  private lightning(dt: number): void {
    const s = this.storm, hit = s.update(dt, this.now.strokes, this.now.base, this.ctx.camera); if (hit) this.ctx.events.emit('env:thunder', { distance: hit });
    const f = s.strength; this.u.uFlash.value.set(s.dir.x, s.dir.y, s.dir.z, f * 1.6); this.falling.flash.setRGB(0.76 * f, 0.84 * f, f); this.ctx.scene.environmentIntensity = 1 + f * 1.5; this.unflash(); if (f === 0) return;
    const E = f * 0.55, sh = G.uEmSH.value, v = this.tmp, add = (i: number, a: number) => { sh[i].x += 0.76 * a; sh[i].y += 0.84 * a; sh[i].z += a; }; v.copy(s.dir); add(0, E * 0.35); add(1, E * 0.35 * v.y); add(2, E * 0.35 * v.z); add(3, E * 0.35 * v.x); G.uEmFogColor.value.add(this.flashed.setRGB(E * 0.05, E * 0.055, E * 0.066));
  }
  /** Let lightning strike now (photo mode, tests). */
  strike(km?: number, azimuth?: number): void { const d = this.storm.strike(this.now.base, this.ctx.camera, km, azimuth); this.ctx.events.emit('env:thunder', { distance: d }); }

  private cloudLight(): THREE.Vector3 { return this.sunAlt > -4 * DEG || this.moonAlt < 0.02 ? this.sun : this.moon; }
  private soak(): void { const w = this.to; this.wetness = w.rain > 0 ? 1 : w.fog > 0.01 ? 0.25 : 0; this.puddles = clamp(w.rain * 1.4); this.snowCover = w.snow > 0 ? 0.85 : 0; }

  /** Haze of the season. */ private season = 0.1;
  /** Sun, moon and everything that follows from where they stand. Returns true when the light changed. */
  private astronomy(force: boolean): boolean {
    const e = this.ctx.env, jd = this.jd = julianDate(this.year, e.dayOfYear, e.hour), h = this.held, s = h?.sun ?? sunPosition(jd), m = h?.moon ?? moonPosition(jd + this.lunar); skyVector(s, this.sun); skyVector(m, this.moon);
    this.sunAlt = s.alt; this.moonAlt = m.alt; this.moonPhase = m.phase; const deg = s.alt / DEG; this.gain = duskGain(deg); this.season = h?.haze ?? seasonHaze(e.dayOfYear); this.aod = this.season + this.now.haze;
    const albedo = 0.16 + 0.5 * this.snowCover; let moved = this.atmosphere.update(s.alt, this.aod, albedo, this.gain, force);
    if (force || Math.abs(s.alt - this.lightKey) > 0.0006 || Math.abs(this.aod - this.hazeKey) > 0.004) {
      this.lightKey = s.alt; this.hazeKey = this.aod; moved = true; const g = this.gain;
      Atmosphere.sunlight(s.alt, 0.02, this.aod, this.groundSun).multiplyScalar(g); Atmosphere.sunlight(s.alt, (this.now.base + this.now.thickness * 0.5) / 1000, this.aod, this.cloudSun).multiplyScalar(g); Atmosphere.sunlight(s.alt, 9, this.aod, this.cirrusSun).multiplyScalar(g);
      const up = Atmosphere.sunlight(s.alt + 0.0035, 0.02, this.aod, this.limb), a = [up.r, up.g, up.b], lo = Atmosphere.sunlight(s.alt - 0.0035, 0.02, this.aod, this.col); this.u.uDiscLow.value.set(clamp(lo.r / Math.max(a[0], 1e-6)), clamp(lo.g / Math.max(a[1], 1e-6)), clamp(lo.b / Math.max(a[2], 1e-6)));
      const peak = Math.max(...a) / 6.8e-5, k = Math.min(1, 90 / Math.max(peak, 1e-3)) / 6.8e-5; this.u.uDiscSun.value.set(a[0] * k, a[1] * k, a[2] * k, deg > -1.2 ? 1 : 0);
    }
    e.sunElevation = s.alt; return moved;
  }

  private weather(dt: number): void {
    const n = this.now, e = this.ctx.env, p = this.cloudParams, s = this.blend < 1 ? this.soon : n; p.cover = s.cover; p.stratus = s.stratus; p.base = s.base; p.thickness = s.thickness; p.density = s.density; p.ragged = s.ragged; p.gloom = s.gloom;
    const up = (v: number, t: number, a: number, b: number) => v + clamp(t - v, -dt / b, dt / a);
    this.wetness = up(this.wetness, n.rain > 0.02 ? clamp(0.55 + n.rain) : n.fog > 0.01 ? 0.25 : 0, 14, 150); this.puddles = up(this.puddles, clamp(n.rain * 1.4), 50, 220); this.snowCover = up(this.snowCover, n.snow > 0.02 ? 0.35 + 0.65 * n.snow : 0, 80, e.season === 'winter' ? 300 : 90);
    G.uEmWeather.value.set(this.wetness, this.puddles, this.snowCover, n.rain); e.rain = n.rain; e.snowfall = n.snow; e.wetness = this.wetness; e.snowCover = this.snowCover; e.fog = n.fog; e.cloudCover = n.cover;
    if (this.course !== this.bound) { const d = Math.atan2(Math.sin(this.bound - this.course), Math.cos(this.bound - this.course)); this.course = Math.abs(d) < 0.002 ? this.bound : this.course + d * Math.min(1, dt / 5); }
    const t = G.uEmTime.value, a = this.course + 0.18 * Math.sin(t * 0.011) + 0.05 * Math.sin(t * 0.047), v = n.wind * (1 + n.gust * 0.28 * (Math.sin(t * 0.31) * 0.6 + Math.sin(t * 0.83 + 1.7) * 0.4)); e.wind.set(Math.cos(a) * v, 0, Math.sin(a) * v);
    G.uEmWind.value.set(Math.cos(a), Math.sin(a), clamp(v / 12), n.gust);
  }

  /** Light of the sky for this hour and weather, k = how far to move toward it. Now and then also what the clouds over the visitor leave of the sun. */
  private look(k: number): void {
    const { lit: a, light: b } = this, deg = this.sunAlt / DEG; this.weigh(k); this.table?.read(a, this.kinds.lit, this.kinds.deck, deg, this.season, this.sun, this.moon, deg < -6.5 && this.moonAlt > 0.004 ? this.moonlight() : 0, this.ctx.env.night ** 1.5);
    const go = (p: Float32Array, q: Float32Array): void => { for (let i = 0; i < p.length; i++) p[i] += (q[i] - p[i]) * k; }; go(b.sh, a.sh); go(b.far, a.far); go(b.lobe, a.lobe); b.clear.lerp(a.clear, k); b.under.lerp(a.under, k);
    if (this.ask-- <= 0) { this.ask = 3; const s = this.now.cover > 0.004 ? this.clouds.through(this.ctx.camera.position, G.uEmSunDir.value) : 1; this.through += (s - this.through) * (k >= 1 ? 1 : 0.4); }
  }
  /** How much the light of each weather counts now. It is not just the time since the change that decides: a deck closes late, and fog counts by how much of the sky it hides already. */
  private weigh(k: number): void {
    const { now, lit: w, deck } = this.kinds, n = this.now, F = FOG; let c = 0; for (let i = 0; i < w.length; i++) if (SHUT[i]) c += now[i]; const a = c > 0 ? c ** 0.6 : 0, b = c < 0.9999 ? (1 - c * a) / (1 - c) : 0; for (let i = 0; i < w.length; i++) w[i] = now[i] * (SHUT[i] ? a : b); let fog = w[F];
    if (fog > 0 && fog < 1) { let rest = 0; for (let i = 0; i < w.length; i++) if (i !== F) rest += (w[i] / (1 - fog)) * hides(WEATHER[KINDS[i]]); fog = clamp((hides(n) - rest) / (hides(WEATHER.fog) - rest)); }
    const slow = this.ask <= 0; const old = w[F]; for (let i = 0; i < w.length; i++) { if (!w[i]) { deck[i] = 0; continue; } if (slow || k >= 1 || !deck[i]) { const d = this.clouds.deck(WEATHER[KINDS[i]], this.ctx.camera.position); deck[i] += (d - deck[i]) * (k >= 1 || !deck[i] ? 1 : 0.3); } w[i] = i === F ? fog : (w[i] * (1 - fog)) / Math.max(1e-6, 1 - old); }
  }
  /** Brightness of the moon's light on a surface that faces it. An eye that has got used to the dark sees the shadows of the trees on a moonlit lawn: next to the glow of the city it is therefore two and a half times what the scale of the lamps would give it. */
  private moonlight(): number { return moonPower(this.moonPhase) * 0.225 * smooth(this.moonAlt / DEG, 0.5, 8) * smooth(-this.sunAlt / DEG, 6.5, 10); }
  /** Write every light-related uniform. k = how far to move toward the light that the table names. */
  private shade(k: number): void {
    const e = this.ctx.env, u = this.u, n = this.now, pr = this.light, deg = this.sunAlt / DEG; this.look(k);
    for (let i = 0; i < 9; i++) { const v = G.uEmSH.value[i].fromArray(pr.sh, i * 3), y = 0.2126 * v.x + 0.7152 * v.y + 0.0722 * v.z, q = 0.18; v.set(v.x + (y - v.x) * q, v.y + (y - v.y) * q, v.z + (y - v.z) * q); } // light between things is less blue than the open sky: photographs of the marble in shade have blue/red about 1.4

    // Which body casts the shadows. The change-over happens at −6.5° where both contribute nothing.
    const moonUp = smooth(this.moonAlt / DEG, 0.5, 8) * smooth(-deg, 6.5, 10); this.usingMoon = deg < -6.5 && this.moonAlt > 0.004;
    const dir = this.usingMoon ? this.moon : this.sun; const L = G.uEmSunColor.value;
    if (this.usingMoon) { const f = this.moonlight(); L.setRGB(0.88 * f, 0.955 * f, 1.14 * f); } else L.copy(this.groundSun);
    const closed = this.closed = smooth(n.stratus, 0.25, 0.75) * smooth(n.cover, 0.75, 0.98), deck = 1 - closed * (1 - 0.06 * Math.exp((-n.density * n.thickness) / 22)); u.uDeck.value.set(pr.under.x * (1 - 0.10 * n.gloom), pr.under.y, pr.under.z * (1 + 0.10 * n.gloom), 0).multiplyScalar(0.24); u.uDeck.value.w = closed; L.multiplyScalar(deck);   // closed decks scatter the beam before it reaches the ground
    this.tmp.copy(dir); if (this.tmp.y < 0.01) { this.tmp.y = 0.01; this.tmp.normalize(); } G.uEmSunDir.value.copy(this.tmp); e.lightDir.copy(this.tmp);
    // Fog turns the beam into diffuse light, most of which still arrives.
    const above = Math.max(this.tmp.y, 0), beam = n.fog > 0 ? Math.exp(-0.75 * Math.min(n.fog / n.fogFall / Math.max(above, 0.12), 8)) : 1, un = pr.under; this.diffuse.set(un.x + L.r * above * (1 - beam), un.y + L.g * above * (1 - beam), un.z + L.b * above * (1 - beam)); if (n.fog > 0) this.diffuse.multiplyScalar(1 - 0.12 * clamp(n.fog / n.fogFall)); L.multiplyScalar(beam);
    if (!this.sunLight) this.sunLight = this.ctx.scene.getObjectByName('sun-cascade-0') as THREE.DirectionalLight | null; if (this.sunLight) { this.sunLight.color.copy(L); this.sunLight.intensity = 1; }

    // Street lamps follow the light on the ground, not the clock: thick cloud brings them on degrees earlier.
    e.night = this.held?.night ?? 1 - smooth(deg - closed * 1.75 * Math.log(1 + 0.08 * n.density * n.thickness), -7.5, -0.8); G.uEmNight.value = e.night;
    // Cloud lighting: sun or moon above, clear sky on top, lit ground and city lights below.
    const c = u.uCloudSun.value as THREE.Color; if (this.sunAlt > -4 * DEG || this.moonAlt < 0.02) c.copy(this.cloudSun); else c.setRGB(0.86, 0.97, 1.12).multiplyScalar(0.016 * moonUp * Math.pow(10, -0.4 * 0.026 * this.moonPhase));
    const amb = u.uCloudSky.value as THREE.Color; amb.setRGB(pr.clear.x, pr.clear.y, pr.clear.z);
    const sy = Math.max(this.sun.y, 0), ga = 0.16 + 0.55 * this.snowCover, city = e.night * e.night * (0.007 + 0.015 * closed); (u.uCloudGnd.value as THREE.Color).setRGB((this.groundSun.r * sy * deck + pr.under.x) * ga + city * 1.25, (this.groundSun.g * sy * deck + pr.under.y) * ga * 0.98 + city, (this.groundSun.b * sy * deck + pr.under.z) * ga * (0.85 + 0.18 * this.snowCover) + city * 0.74);
    if (n.gloom > 0) { cool(c, n.gloom); cool(amb, n.gloom); }
    (u.uCirrusSun.value as THREE.Color).copy(this.cirrusSun); (u.uCirrusSky.value as THREE.Color).setRGB(pr.clear.x, pr.clear.y, pr.clear.z).multiplyScalar(0.12);
    const w = G.uEmTime.value * 0.00045; u.uCirrus.value.set(n.cirrus, w, w * 0.35, 0);
    const hz = 0.61 * this.aod; u.uAirTau.value.set(hz * 0.88 + 0.010, hz + 0.018, hz * 1.3 + 0.042);
    const mg = this.usingMoon ? lum(L) : 0; (u.uNightZenith.value as THREE.Color).setRGB(0.0006 + mg * 0.018, 0.0009 + mg * 0.027, 0.0017 + mg * 0.05).multiplyScalar(e.night); (u.uNightHorizon.value as THREE.Color).setRGB(0.012, 0.0092, 0.0068).multiplyScalar(e.night); u.uGlow.value.set(-0.883, 0.469, 1);   // Downtown and Midtown Atlanta, west-south-west of campus
    u.uMoon.value.set(this.moon.x, this.moon.y, this.moon.z, this.moonAlt > -0.006 ? 1 : 0); (u.uMoonGlow.value as THREE.Color).copy(L).multiplyScalar(this.usingMoon ? 0.5 : 0);

    // The glow of the city beyond the light of the lamps: too faint to see in the sky, enough to find the path. Under a clear sky it is blue, so that what a lamp lights looks warm; a closed deck throws the light of the streets back.
    if (e.night > 0.01) { const a = e.night * (0.038 + 0.030 * closed), r = a * (0.80 + 0.26 * closed), g = a * (0.90 + 0.05 * closed), b = a * (1.12 - 0.26 * closed), sh = G.uEmSH.value; sh[0].x += 0.5642 * r; sh[0].y += 0.5642 * g; sh[0].z += 0.5642 * b; sh[1].x += 0.4886 * r; sh[1].y += 0.4886 * g; sh[1].z += 0.4886 * b; }
    this.haze(k); this.expose(k);
    this.mirror.ground.setRGB((L.r * above + this.diffuse.x) * ga * 0.31, (L.g * above + this.diffuse.y) * ga * 0.31, (L.b * above + this.diffuse.z) * ga * 0.27);
    this.clouds.shadowOffset(G.uEmCloudXf.value); G.uEmCloudXf.value.w = n.cover > 0.004 ? 1 - closed : 0; this.numbers.pack();
  }

  /**
   * Haze and fog. Distant ground fades into the colour of this very sky along the horizon. By day that equals the light scattered by the air on
   * campus; around sunset the horizon, whose upper layers still stand in the sun, is brighter and redder than the few kilometres seen from here.
   */
  private haze(k: number): void {
    const n = this.now, { far, lobe } = this.light, C = this.fogC, S = this.fogS, un = this.diffuse, L = G.uEmSunColor.value, high = this.sunAlt > 0.2;
    S.setRGB(lobe[0], lobe[1], lobe[2]); C.setRGB(far[0], far[1], far[2]); // horizon( azimuth ) = C + S · lobe
    if (high) { const c = 1 - G.uEmSunDir.value.y ** 2, m = c * c * (0.0656 + 0.0733 * c ** 4), cut = (a: number, l: number): number => Math.max(0, a - 1.3 * l); C.setRGB(C.r + cut(S.r, L.r) * m, C.g + cut(S.g, L.g) * m, C.b + cut(S.b, L.b) * m); S.setRGB(Math.min(S.r, 1.3 * L.r), Math.min(S.g, 1.3 * L.g), Math.min(S.b, 1.3 * L.b)); } // m: mean of the lobe all round
    const near = 0.75 * (1 - G.uEmNight.value), lit = 1 - 0.55 * n.cover * (1 - this.closed), a = 0.185 + 0.055 * this.closed, b = 0.045 * lit;
    C.lerp(this.col.setRGB(un.x * a + L.r * b, un.y * a + L.g * b, un.z * a + L.b * b), near); S.lerp(this.col.copy(L).multiplyScalar(lit), near);
    const base = this.aod / (1000 * 1.6), f = n.fog, w = f / (f + base + 1e-9);
    const lamp = G.uEmNight.value * (0.0025 + 0.0035 * clamp(f / 0.012)) * w; // the lamps of the town light the fog at night; those near by have their own light in it (post.ts, HALO_FRAG)
    C.setRGB(C.r + (fogGlow(un.x, lamp) - C.r) * w, C.g + (fogGlow(un.y, lamp * 0.78) - C.g) * w, C.b + (fogGlow(un.z, lamp * 0.5) - C.b) * w); S.multiplyScalar(1 - w).add(this.col.copy(L).multiplyScalar(0.5 * w));
    this.unflash(); G.uEmFogColor.value.lerp(C, k); G.uEmFogSun.value.lerp(S, k); const fall = (base / 1600 + f * n.fogFall) / (base + f); G.uEmFog.value.set(base + f, fall, this.fogBase, 1);
    (this.u.uFogC.value as THREE.Color).copy(G.uEmFogColor.value); (this.u.uFogS.value as THREE.Color).copy(G.uEmFogSun.value);
    this.u.uFogSky.value.x = f > 0 ? (f / n.fogFall) * Math.exp(-clamp((this.ctx.camera.position.y - this.fogBase) * n.fogFall, -2, 6)) : 0;
  }

  /** Incident-light metering: expose for what stands in this light, not for the sky. */
  private expose(k: number): void {
    const e = this.ctx.env, L = lum(G.uEmSunColor.value), sy = Math.max(G.uEmSunDir.value.y, 0), through = G.uEmCloudXf.value.w > 0 ? 0.25 + 0.75 * this.through : 1;
    const beam = L * through * Math.max(sy, 0.55 * Math.sqrt(1 - sy * sy)) * 0.8, dome = lumV(this.diffuse) * 0.8, key = beam + dome + e.night * 0.36 + 0.004;
    const mood = Math.pow(this.now.mood, 1 - 0.7 * e.night);   // after dark a storm is dark enough
    // Under a grey sky the picture may be brighter than the meter says; in sunshine a photographer exposes for the light parts, so that grass stays green, marble keeps its veins and clouds their shape.
    // Evening light is given a little less than the meter asks for, which keeps its colours.
    const day = 1 + 0.75 * (1 - e.night) * (1 - beam / (beam + dome + 1e-6)), want = 2.42 * day * Math.pow(key, -0.88) * mood * (1 - 0.2 * Math.exp(-(((this.sunAlt / DEG - 1) / 4.5) ** 2)));
    const e1 = want < 9 ? Math.max(want, 0.45) : Math.min(9 * Math.sqrt(want / 9), 30);   // what is darker than dusk may stay darker
    this.exposureNow += (e1 - this.exposureNow) * (k >= 1 ? 1 : k * 0.35); e.exposure = daylight.exposure = this.exposureNow; daylight.key = (0.13 - 0.066 * e.night) * mood * day; daylight.flash = this.storm.strength; daylight.reach = 4 + 2.4 * e.night; daylight.follow = 0.8 - 0.22 * e.night; daylight.night = e.night; daylight.skyKey = 0.70 - 0.55 * e.night - 0.22 * Math.exp(-(((this.sunAlt / DEG - 2) / 5) ** 2));
    // White balance: a camera takes out most of the colour of midday light, but leaves evening light warm. In sunshine it balances for the sunlit side, so that white marble is white and the shade a little blue.
    const c = G.uEmSunColor.value, u = this.diffuse, w = through * Math.max(sy, 0.45), low = 0.38 + 0.50 * smooth(this.sunAlt / DEG, 4, 30), sk = 0.8 - 0.6 * smooth(this.sunAlt / DEG, 8, 30) * (1 - this.closed), p = (low + (0.82 - 0.3 * this.now.gloom - low) * Math.max(this.closed, smooth(this.now.fog, 0.003, 0.014))) * (1 - 0.6 * e.night) /* eyes leave lamps their gold and the moon its silver */, lamp = G.uEmLampColor.value, a = e.night * 0.3 + 1e-4, g = c.g * w + u.y * sk + lamp.g * a, r = (c.r * w + u.x * sk + lamp.r * a) / g, b = (c.b * w + u.z * sk + lamp.b * a) / g; daylight.saturation = (1 - (0.14 + 0.08 * this.closed) * e.night) * (1 - 0.1 * Math.exp(-(((this.sunAlt / DEG - 5) / 6) ** 2)));
    daylight.sunDir.copy(this.sun); const open = this.usingMoon || this.sun.y < -0.01 ? 0 : (1 - this.closed) * (0.4 + 0.6 * this.through); daylight.shafts = open; daylight.shaftColor.copy(c).multiplyScalar(0.03 + 0.10 * clamp(this.aod - 0.06) + 0.10 * clamp(this.now.fog * 60));
    const R = r ** -p, B = b ** -p, n = 1 / (0.2126 * R + 0.7152 + 0.0722 * B); this.col.setRGB(R * n, n, B * n); daylight.balance.lerp(this.col, k >= 1 ? 1 : k * 0.35);
    const d = u.y + 1e-4, R2 = 1 / Math.sqrt((u.x + 1e-4) / d), B2 = 1 / Math.sqrt((u.z + 1e-4) / d), // half of the blue stays: marble in the shade of Carlos Hall and the museum has blue/red 1.05 to 1.2 in photographs
      m = 1 / (0.2126 * R2 + 0.7152 + 0.0722 * B2); this.col.setRGB(R2 * m, m, B2 * m).lerp(daylight.balance, e.night); daylight.shade.lerp(this.col, k >= 1 ? 1 : k * 0.35);
  }
}

/** Replace the stand-in sky of dev/stage.ts with the real one. URL: hour, day, season, weather, timescale. */
export async function attachToStage(stage: { renderer: THREE.WebGLRenderer; scene: THREE.Scene; camera: THREE.PerspectiveCamera; quality: QualitySettings; onFrame(fn: (dt: number, now: number) => void): void }, init?: { hour?: number; day?: number; weather?: WeatherId; season?: Season }): Promise<SkySystem> {
  const q = new URLSearchParams(location.search), pick = <T extends string>(k: string) => (q.get(k) as T | null) ?? undefined; const { scene, camera, renderer } = stage;
  for (const o of [...scene.children]) if ((o as unknown as { isSky?: boolean }).isSky) scene.remove(o);
  const env: EnvironmentState = { hour: 12, dayOfYear: 295, season: 'autumn', weather: 'clear', lightDir: new THREE.Vector3(0, 1, 0), sunElevation: 1, night: 0, cloudCover: 0, rain: 0, snowfall: 0, wetness: 0, snowCover: 0, fog: 0, wind: new THREE.Vector3(), exposure: 0.6 };
  const listeners = new Map<string, Set<(e: unknown) => void>>();
  const ctx = { renderer, scene, camera, assets: new Assets(renderer), quality: stage.quality, env, world: { floorHeight: () => 0, groundHeight: () => 0, surfaceAt: () => 'concrete' }, player: { position: camera.position }, time: { now: 0, dt: 0, frame: 0 },
    events: { on: (t: string, f: (e: unknown) => void) => { (listeners.get(t) ?? listeners.set(t, new Set()).get(t)!).add(f); return () => listeners.get(t)!.delete(f); }, emit: (t: string, e: unknown) => listeners.get(t)?.forEach((f) => f(e)) } } as unknown as GameContext;
  const season = pick<Season>('season') ?? init?.season; const sky = new SkySystem({ hour: q.has('hour') ? Number(q.get('hour')) : init?.hour, dayOfYear: q.has('day') ? Number(q.get('day')) : season ? SEASON_DAY[season] : init?.day, weather: pick<WeatherId>('weather') ?? init?.weather });
  sky.timeScale = Number(q.get('timescale') ?? 0); await sky.init(ctx); (sky as unknown as { context: GameContext }).context = ctx;
  // The stage's own stand-in light probe answers late, so settle twice more.
  let n = 0; stage.onFrame((dt) => { if (++n === 4 || n === 16) sky.snap(); sky.update(dt); }); Object.assign(window, { __sky: sky, __env: env, __daylight: daylight }); return sky;
}
