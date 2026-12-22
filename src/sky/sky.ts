import * as THREE from 'three';
import { Assets } from '../core/assets.ts';
import type { EnvironmentState, GameContext, GameSystem, QualitySettings, Season, WeatherId } from '../core/types.ts';
import { G } from '../render/globals.ts';
import { daylight } from '../render/post.ts';
import { Atmosphere } from './atmosphere.ts';
import { Clouds, type CloudParams, type CloudQuality } from './clouds.ts';
import { createDome, domeUniforms } from './dome.ts';
import { julianDate, moonPosition, skyVector, sunPosition } from './ephemeris.ts';
import { LightProbe } from './light.ts';
import { Lightning } from './lightning.ts';
import { CloudNoise, NOISE_FILE } from './noise.ts';
import { compileAhead, Passes, type Uniforms } from './pass.ts';
import { Precipitation } from './precipitation.ts';
import { Shelter } from './shelter.ts';
import { Stars } from './stars.ts';
import { copyWeather, mixWeather, SEASON_DAY, seasonHaze, seasonWeights, WEATHER, type WeatherState } from './weather.ts';

const DEG = Math.PI / 180;
const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (x: number, a: number, b: number) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const lum = (c: { r: number; g: number; b: number }) => 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
const lumV = (c: THREE.Vector3) => 0.2126 * c.x + 0.7152 * c.y + 0.0722 * c.z;
/** Very deep cloud swallows some red. */
const cool = (c: THREE.Color, g: number) => c.setRGB(c.r * (1 - 0.13 * g), c.g, c.b * (1 + 0.1 * g));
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
  low: { size: 768, steps: 72, lightSteps: 4, tiles: 16 }, medium: { size: 1024, steps: 96, lightSteps: 5, tiles: 16 },
  high: { size: 1536, steps: 128, lightSteps: 6, tiles: 16 }, ultra: { size: 2048, steps: 160, lightSteps: 6, tiles: 16 },
};

export { EM_RIPPLES } from './precipitation.ts';

export class SkySystem implements GameSystem {
  readonly name = 'sky';
  /** Game seconds per real second: 0 freezes the sun, 1 is real time. */
  timeScale = 1;
  /** World height (Y) at which fog and haze densities are quoted. */
  fogBase = 0;
  /** Calendar year used for the moon and daylight saving. */
  year = new Date().getFullYear();

  private ctx!: GameContext; private passes!: Passes; private atmosphere!: Atmosphere; private clouds!: Clouds; private probe!: LightProbe; private noise!: CloudNoise;
  private dome!: THREE.Mesh; private falling!: Precipitation; private stars!: Stars; private storm = new Lightning(); private sh = new Float32Array(27); private jd = 0; private u!: Uniforms; private sunLight: THREE.DirectionalLight | null = null;
  private from: WeatherState = { ...WEATHER.clear }; private to: WeatherState = { ...WEATHER.clear }; private now: WeatherState = { ...WEATHER.clear }; private blend = 1; private blendTime = 1;
  private sun = new THREE.Vector3(0, 1, 0); private moon = new THREE.Vector3(0, -1, 0); private sunAlt = 1; private moonAlt = -1; private moonPhase = 0; private usingMoon = false;
  private groundSun = new THREE.Color(); private cloudSun = new THREE.Color(); private cirrusSun = new THREE.Color(); private limb = new THREE.Color(); private lightKey = 9; private hazeKey = -1;
  private cloudParams: CloudParams = { cover: 0, stratus: 0, base: 1400, thickness: 600, density: 0.05, ragged: 0.5, gloom: 0 };
  private aod = 0.1; private gain = 1; private dirty = 0; private probeAge = 0; private tmp = new THREE.Vector3(); private col = new THREE.Color(); private jump = true; private warm = false;
  private diffuse = new THREE.Vector3(); private fogC = new THREE.Color(); private fogS = new THREE.Color(); private fit = new Float64Array(6); private wetness = 0; private closed = 0; private puddles = 0; private snowCover = 0; private exposureNow = 0.6;

  /** Initial state; set before init() if something else is wanted. */
  constructor(initial: { hour?: number; dayOfYear?: number; weather?: WeatherId } = {}) {
    this.start = { hour: initial.hour ?? 10.5, dayOfYear: initial.dayOfYear ?? 295, weather: initial.weather ?? 'partly' };
  }
  private start: { hour: number; dayOfYear: number; weather: WeatherId };

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const r = ctx.renderer, e = ctx.env; e.hour = this.start.hour; e.dayOfYear = this.start.dayOfYear; e.weather = this.start.weather;
    this.passes = new Passes(r); const [noise, stars] = await Promise.all([ctx.assets.bytes(NOISE_FILE), ctx.assets.bytes('sky/stars.bin')]); this.noise = new CloudNoise(noise);
    this.atmosphere = new Atmosphere(this.passes); this.clouds = new Clouds(this.passes, this.noise, CLOUD_QUALITY[ctx.quality.tier]);
    this.u = domeUniforms({ tSkyView: { value: this.atmosphere.view.texture }, uSunVec: { value: this.sun }, ...(this.clouds.lookup as unknown as Uniforms) }); this.u.tCirrus.value = this.noise.cirrus;
    this.probe = new LightProbe(this.passes, this.u, this.clouds.shadow.texture); this.dome = createDome(this.u);
    this.falling = new Precipitation(ctx, ctx.quality.particles, new Shelter(r, ctx.scene)); this.falling.exact = ctx.quality.tier === 'high' || ctx.quality.tier === 'ultra'; this.stars = new Stars(stars, this.clouds.lookup as unknown as Uniforms); ctx.scene.add(this.dome, this.stars.points, this.storm.bolt, this.falling.group); ctx.scene.environment = this.probe.env.texture; ctx.scene.background = null;
    G.uEmCloudTex.value = this.clouds.shadow.texture;
    const drawn = [this.dome, this.stars.points, this.storm.bolt, ...this.falling.group.children].map((o) => (o as THREE.Mesh).material as THREE.Material); await compileAhead(r, [...this.atmosphere.materials, ...this.clouds.materials, ...this.probe.materials, ...drawn]);
    this.setWeather(e.weather, 0); this.setDay(e.dayOfYear); this.snap(true);
  }

  // ---- Public controls ----------------------------------------------------------------------------------------------
  /** Eastern clock time, 0–24. */
  setTime(hour: number): void { this.ctx.env.hour = ((hour % 24) + 24) % 24; this.jump = true; }
  setDay(dayOfYear: number): void {
    const e = this.ctx.env, before = e.season; e.dayOfYear = ((Math.round(dayOfYear) - 1 + 365) % 365) + 1; const w: [number, number, number, number] = [0, 0, 0, 0]; seasonWeights(e.dayOfYear, w); G.uEmSeason.value.set(...w);
    e.season = (['spring', 'summer', 'autumn', 'winter'] as const)[w.indexOf(Math.max(...w))]; this.jump = true; if (before !== e.season) this.ctx.events.emit('env:changed', { weather: e.weather, season: e.season });
  }
  setSeason(s: Season): void { this.setDay(SEASON_DAY[s]); }
  setWeather(id: WeatherId, transitionSeconds = 12): void {
    copyWeather(this.from, this.now); copyWeather(this.to, WEATHER[id]); this.blend = 0; this.blendTime = Math.max(transitionSeconds, 1e-3); this.ctx.env.weather = id;
    if (transitionSeconds <= 0) { copyWeather(this.now, this.to); this.blend = 1; this.settle(); this.jump = true; this.warm = false; }
    this.ctx.events.emit('env:changed', { weather: id, season: this.ctx.env.season });
  }
  /** Finish every running transition and light update now. Blocks for a few milliseconds; use behind a fade or at start-up. `sunny` = move broken clouds so that the viewer starts in the sun. */
  snap(sunny = false): void {
    if (this.blend < 1) { copyWeather(this.now, this.to); this.blend = 1; } this.settle(); this.astronomy(true); this.weather(0); const cam = this.ctx.camera.getWorldPosition(this.tmp);
    if (sunny && this.now.cover > 0.02 && this.now.stratus < 0.25 && this.sunAlt > 0.05) this.clouds.seekSun(this.cloudParams, this.sun, this.ctx.env.wind, cam);
    this.clouds.snap(this.cloudParams, this.cloudLight(), cam); this.probe.clear(); for (let i = 0; i < 5; i++) { this.shade(1); this.probe.snap(i === 4); } this.shade(1); this.jump = false; this.warm = true;   // clouds, haze and light depend on each other
  }
  setQuality(q: QualitySettings): void { this.clouds.setQuality(CLOUD_QUALITY[q.tier]); this.falling.setAmount(q.particles); this.falling.exact = q.tier === 'high' || q.tier === 'ultra'; this.snap(); }

  // ---- Frame --------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    const e = this.ctx.env; if (this.jump && !this.warm) { this.snap(); return; }
    if (this.timeScale > 0) { e.hour += (dt * this.timeScale) / 3600; if (e.hour >= 24) { e.hour -= 24; this.setDay(e.dayOfYear + 1); this.jump = false; } }
    if (this.blend < 1) { this.blend = Math.min(1, this.blend + dt / this.blendTime); mixWeather(this.now, this.from, this.to, smooth(this.blend, 0, 1)); }
    this.weather(dt); const moved = this.astronomy(false); const cam = this.ctx.camera.getWorldPosition(this.tmp);
    const rush = this.jump || this.blend < 1 ? 8 : 1; this.clouds.update(dt, rush, this.cloudParams, this.cloudLight(), e.wind, cam);
    this.probeAge += dt; if (moved || rush > 1) this.dirty = 1; const period = this.dirty ? 0.12 : this.now.cover > 0.02 ? 1.2 : 6;
    if (this.probe.idle && this.probeAge > period) { this.probe.request(); this.probeAge = 0; this.dirty = 0; this.jump = false; }
    this.probe.advance(this.dirty || rush > 1 ? 4 : 2, 0.5); this.shade(1 - Math.exp(-dt / 0.35)); this.falling.update(dt, this.now.rain, this.now.snow, e.wind); this.lightning(dt);
    this.stars.update(this.jd, smooth(-this.sunAlt / DEG, 4, 13) * (1 - 0.35 * smooth(this.moonAlt / DEG, 0, 25) * (1 - this.moonPhase / 180)), G.uEmTime.value, this.u.uAirTau.value, this.u.uFogSky.value.x);
  }

  /** Thunderstorm flashes light the clouds from inside, the ground and the drops for a few tenths of a second. */
  private lightning(dt: number): void {
    const s = this.storm, hit = s.update(dt, this.now.strokes, this.now.base, this.ctx.camera); if (hit) this.ctx.events.emit('env:thunder', { distance: hit });
    const f = s.strength; this.u.uFlash.value.set(s.dir.x, s.dir.y, s.dir.z, f * 1.6); this.falling.flash.setRGB(0.76 * f, 0.84 * f, f); this.ctx.scene.environmentIntensity = 1 + f * 1.5; if (f === 0) return;
    const E = f * 0.55, sh = G.uEmSH.value, v = this.tmp, add = (i: number, a: number) => { sh[i].x += 0.76 * a; sh[i].y += 0.84 * a; sh[i].z += a; }; v.copy(s.dir); add(0, E * 0.35); add(1, E * 0.35 * v.y); add(2, E * 0.35 * v.z); add(3, E * 0.35 * v.x); G.uEmFogColor.value.r += E * 0.05; G.uEmFogColor.value.g += E * 0.055; G.uEmFogColor.value.b += E * 0.066;
  }
  /** Let lightning strike now (photo mode, tests). */
  strike(km?: number, azimuth?: number): void { const d = this.storm.strike(this.now.base, this.ctx.camera, km, azimuth); this.ctx.events.emit('env:thunder', { distance: d }); }

  private cloudLight(): THREE.Vector3 { return this.sunAlt > -4 * DEG || this.moonAlt < 0.02 ? this.sun : this.moon; }
  private settle(): void { const w = this.to; this.wetness = w.rain > 0 ? 1 : w.fog > 0.01 ? 0.25 : 0; this.puddles = clamp(w.rain * 1.4); this.snowCover = w.snow > 0 ? 0.85 : 0; }

  /** Sun, moon and everything that follows from where they stand. Returns true when the light changed. */
  private astronomy(force: boolean): boolean {
    const e = this.ctx.env, jd = this.jd = julianDate(this.year, e.dayOfYear, e.hour), s = sunPosition(jd), m = moonPosition(jd); skyVector(s, this.sun); skyVector(m, this.moon);
    this.sunAlt = s.alt; this.moonAlt = m.alt; this.moonPhase = m.phase; const deg = s.alt / DEG; this.gain = duskGain(deg); this.aod = seasonHaze(e.dayOfYear) + this.now.haze;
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
    const n = this.now, e = this.ctx.env, p = this.cloudParams; p.cover = n.cover; p.stratus = n.stratus; p.base = n.base; p.thickness = n.thickness; p.density = n.density; p.ragged = n.ragged; p.gloom = n.gloom;
    const up = (v: number, t: number, a: number, b: number) => v + clamp(t - v, -dt / b, dt / a);
    this.wetness = up(this.wetness, n.rain > 0.02 ? clamp(0.55 + n.rain) : n.fog > 0.01 ? 0.25 : 0, 14, 150); this.puddles = up(this.puddles, clamp(n.rain * 1.4), 50, 220); this.snowCover = up(this.snowCover, n.snow > 0.02 ? 0.35 + 0.65 * n.snow : 0, 80, e.season === 'winter' ? 300 : 90);
    G.uEmWeather.value.set(this.wetness, this.puddles, this.snowCover, n.rain); e.rain = n.rain; e.snowfall = n.snow; e.wetness = this.wetness; e.snowCover = this.snowCover; e.fog = n.fog; e.cloudCover = n.cover;
    const t = G.uEmTime.value, a = 0.62 + 0.18 * Math.sin(t * 0.011) + 0.05 * Math.sin(t * 0.047), v = n.wind * (1 + n.gust * 0.28 * (Math.sin(t * 0.31) * 0.6 + Math.sin(t * 0.83 + 1.7) * 0.4)); e.wind.set(Math.cos(a) * v, 0, Math.sin(a) * v);
    G.uEmWind.value.set(Math.cos(a), Math.sin(a), clamp(v / 12), n.gust);
  }

  /** Write every light-related uniform. k = how far to move toward the newest probe result. */
  private shade(k: number): void {
    const e = this.ctx.env, u = this.u, n = this.now, pr = this.probe.result, deg = this.sunAlt / DEG;
    for (let i = 0; i < 27; i++) this.sh[i] += (pr.sh[i] - this.sh[i]) * k; for (let i = 0; i < 9; i++) { const v = G.uEmSH.value[i].fromArray(this.sh, i * 3), y = 0.2126 * v.x + 0.7152 * v.y + 0.0722 * v.z, q = 0.18; v.set(v.x + (y - v.x) * q, v.y + (y - v.y) * q, v.z + (y - v.z) * q); } // light between things is less blue than the open sky: photographs of the marble in shade have blue/red about 1.4

    // Which body casts the shadows. The change-over happens at −6.5° where both contribute nothing.
    const moonUp = smooth(this.moonAlt / DEG, 0.5, 8) * smooth(-deg, 6.5, 10); this.usingMoon = deg < -6.5 && this.moonAlt > 0.004;
    const dir = this.usingMoon ? this.moon : this.sun; const L = G.uEmSunColor.value;
    if (this.usingMoon) { const f = Math.pow(10, -0.4 * 0.65 * (0.026 * this.moonPhase + 4e-9 * this.moonPhase ** 4)) * 0.034 * moonUp; L.setRGB(0.86 * f, 0.97 * f, 1.12 * f); } else L.copy(this.groundSun);
    const closed = this.closed = smooth(n.stratus, 0.25, 0.75) * smooth(n.cover, 0.75, 0.98), deck = 1 - closed * (1 - 0.06 * Math.exp((-n.density * n.thickness) / 22)); u.uDeck.value.set(pr.under.x * (1 - 0.10 * n.gloom), pr.under.y, pr.under.z * (1 + 0.10 * n.gloom), 0).multiplyScalar(0.24); u.uDeck.value.w = closed; L.multiplyScalar(deck);   // closed decks scatter the beam before it reaches the ground
    this.tmp.copy(dir); if (this.tmp.y < 0.01) { this.tmp.y = 0.01; this.tmp.normalize(); } G.uEmSunDir.value.copy(this.tmp); e.lightDir.copy(this.tmp);
    // Fog turns the beam into diffuse light, most of which still arrives.
    const above = Math.max(this.tmp.y, 0), beam = n.fog > 0 ? Math.exp(-0.75 * Math.min(n.fog / n.fogFall / Math.max(above, 0.12), 8)) : 1, un = pr.under; this.diffuse.set(un.x + L.r * above * (1 - beam), un.y + L.g * above * (1 - beam), un.z + L.b * above * (1 - beam)); if (n.fog > 0) this.diffuse.multiplyScalar(1 - 0.12 * clamp(n.fog / n.fogFall)); L.multiplyScalar(beam);
    if (!this.sunLight) this.sunLight = this.ctx.scene.getObjectByName('sun-cascade-0') as THREE.DirectionalLight | null; if (this.sunLight) { this.sunLight.color.copy(L); this.sunLight.intensity = 1; }

    // Street lamps follow the light on the ground, not the clock: thick cloud brings them on degrees earlier.
    e.night = 1 - smooth(deg - closed * 1.75 * Math.log(1 + 0.08 * n.density * n.thickness), -7.5, -0.8); G.uEmNight.value = e.night;
    // Cloud lighting: sun or moon above, clear sky on top, lit ground and city lights below.
    const c = u.uCloudSun.value as THREE.Color; if (this.sunAlt > -4 * DEG || this.moonAlt < 0.02) c.copy(this.cloudSun); else c.setRGB(0.86, 0.97, 1.12).multiplyScalar(0.016 * moonUp * Math.pow(10, -0.4 * 0.026 * this.moonPhase));
    const amb = u.uCloudSky.value as THREE.Color; amb.setRGB(pr.clear.x, pr.clear.y, pr.clear.z);
    const sy = Math.max(this.sun.y, 0), ga = 0.16 + 0.55 * this.snowCover, city = e.night * e.night * (0.007 + 0.015 * closed); (u.uCloudGnd.value as THREE.Color).setRGB((this.groundSun.r * sy * deck + pr.under.x) * ga + city * 1.25, (this.groundSun.g * sy * deck + pr.under.y) * ga * 0.98 + city, (this.groundSun.b * sy * deck + pr.under.z) * ga * (0.85 + 0.18 * this.snowCover) + city * 0.74);
    if (n.gloom > 0) { cool(c, n.gloom); cool(amb, n.gloom); }
    (u.uCirrusSun.value as THREE.Color).copy(this.cirrusSun); (u.uCirrusSky.value as THREE.Color).setRGB(pr.clear.x, pr.clear.y, pr.clear.z).multiplyScalar(0.12);
    const w = G.uEmTime.value * 0.00045; u.uCirrus.value.set(n.cirrus, w, w * 0.35, 0);
    const hz = 0.61 * this.aod; u.uAirTau.value.set(hz * 0.88 + 0.010, hz + 0.018, hz * 1.3 + 0.042);
    const mg = this.usingMoon ? lum(L) : 0; (u.uNightZenith.value as THREE.Color).setRGB(0.0006 + mg * 0.018, 0.0009 + mg * 0.027, 0.0017 + mg * 0.05).multiplyScalar(e.night); (u.uNightHorizon.value as THREE.Color).setRGB(0.012, 0.0092, 0.0068).multiplyScalar(e.night); u.uGlow.value.set(-0.883, 0.469, 1);   // Downtown and Midtown Atlanta, west-south-west of campus
    u.uMoon.value.set(this.moon.x, this.moon.y, this.moon.z, this.moonAlt > -0.006 ? 1 : 0); (u.uMoonGlow.value as THREE.Color).copy(L).multiplyScalar(this.usingMoon ? 1 : 0);

    // Stray light from windows and lamps beyond the pools baked into the lamp map: too faint to see in the sky, enough to find the path.
    if (e.night > 0.01) { const a = e.night * (0.074 + 0.022 * closed), sh = G.uEmSH.value; sh[0].x += 0.5642 * a * 1.05; sh[0].y += 0.5642 * a * 0.97; sh[0].z += 0.5642 * a * 0.9; sh[1].x += 0.4886 * a * 1.05; sh[1].y += 0.4886 * a * 0.97; sh[1].z += 0.4886 * a * 0.9; }
    this.haze(k); this.expose(k);
    this.probe.ground.setRGB((L.r * above + this.diffuse.x) * ga * 0.31, (L.g * above + this.diffuse.y) * ga * 0.31, (L.b * above + this.diffuse.z) * ga * 0.27);
    this.clouds.shadowOffset(G.uEmCloudXf.value); G.uEmCloudXf.value.w = n.cover > 0.004 ? 1 - closed : 0;
    const cam = this.ctx.camera.position, d = G.uEmSunDir.value, x = G.uEmCloudXf.value, s = (900 - cam.y) / Math.max(d.y, 0.12); this.probe.shadeUv.set((cam.x + d.x * s) * x.x + x.y, (cam.z + d.z * s) * x.x + x.z);
  }

  /**
   * Haze and fog. Distant ground fades into the colour of this very sky along the horizon. By day that equals the light scattered by the air on
   * campus; around sunset the horizon, whose upper layers still stand in the sun, is brighter and redder than the few kilometres seen from here.
   */
  private haze(k: number): void {
    const n = this.now, h = this.probe.result.horizon, C = this.fogC, S = this.fogS, un = this.diffuse, L = G.uEmSunColor.value, high = this.sunAlt > 0.2; const sun = this.usingMoon ? this.moon : this.sun;
    for (let c = 0; c < 3; c++) { // least squares: horizon( azimuth ) = C + S · lobe
      let a = 0, b = 0, ab = 0, y = 0, yb = 0; for (let i = 0; i < 8; i++) { const t = i * Math.PI / 4; let s = Math.max(0, (Math.sin(t) * sun.x - Math.cos(t) * sun.z)); s *= s; s *= s; const l = s * 0.35 + s * s * s * 0.65, v = h[i * 3 + c]; a++; b += l * l; ab += l; y += v; yb += v * l; }
      const det = a * b - ab * ab; let q = det > 1e-6 ? (a * yb - ab * y) / det : 0; q = clamp(q, 0, high ? 1.3 * (c === 0 ? L.r : c === 1 ? L.g : L.b) : 1e9); this.fit[c] = Math.max(0, (y - q * ab) / a); this.fit[c + 3] = q;
    }
    C.setRGB(this.fit[0], this.fit[1], this.fit[2]); S.setRGB(this.fit[3], this.fit[4], this.fit[5]);
    const near = 0.75 * (1 - G.uEmNight.value), lit = 1 - 0.55 * n.cover * (1 - this.closed), a = 0.185 + 0.055 * this.closed, b = 0.045 * lit;
    C.lerp(this.col.setRGB(un.x * a + L.r * b, un.y * a + L.g * b, un.z * a + L.b * b), near); S.lerp(this.col.copy(L).multiplyScalar(lit), near);
    const base = this.aod / (1000 * 1.6), f = n.fog, w = f / (f + base + 1e-9);
    const lamp = G.uEmNight.value * (0.0035 + 0.0085 * clamp(f / 0.012)) * w; // street lamps light the fog at night
    C.setRGB(C.r + (fogGlow(un.x, lamp) - C.r) * w, C.g + (fogGlow(un.y, lamp * 0.78) - C.g) * w, C.b + (fogGlow(un.z, lamp * 0.5) - C.b) * w); S.multiplyScalar(1 - w).add(this.col.copy(L).multiplyScalar(0.5 * w));
    G.uEmFogColor.value.lerp(C, k); G.uEmFogSun.value.lerp(S, k); const fall = (base / 1600 + f * n.fogFall) / (base + f); G.uEmFog.value.set(base + f, fall, this.fogBase, 1);
    (this.u.uFogC.value as THREE.Color).copy(G.uEmFogColor.value); (this.u.uFogS.value as THREE.Color).copy(G.uEmFogSun.value);
    this.u.uFogSky.value.x = f > 0 ? (f / n.fogFall) * Math.exp(-clamp((this.ctx.camera.position.y - this.fogBase) * n.fogFall, -2, 6)) : 0;
  }

  /** Incident-light metering: expose for what stands in this light, not for the sky. */
  private expose(k: number): void {
    const e = this.ctx.env, L = lum(G.uEmSunColor.value), sy = Math.max(G.uEmSunDir.value.y, 0), through = G.uEmCloudXf.value.w > 0 ? 0.25 + 0.75 * this.probe.result.sunThrough : 1;
    const beam = L * through * Math.max(sy, 0.55 * Math.sqrt(1 - sy * sy)) * 0.8, dome = lumV(this.diffuse) * 0.8, key = beam + dome + e.night * 0.36 + 0.004;
    const mood = Math.pow(this.now.mood, 1 - 0.7 * e.night);   // after dark a storm is dark enough
    // Under a grey sky the picture may be brighter than the meter says; in sunshine a photographer exposes for the light parts, so that grass stays green, marble keeps its veins and clouds their shape.
    // Evening light is given a little less than the meter asks for, which keeps its colours.
    const day = 1 + 0.75 * (1 - e.night) * (1 - beam / (beam + dome + 1e-6)), want = 2.42 * day * Math.pow(key, -0.88) * mood * (1 - 0.2 * Math.exp(-(((this.sunAlt / DEG - 1) / 4.5) ** 2)));
    const e1 = want < 9 ? Math.max(want, 0.45) : Math.min(9 * Math.sqrt(want / 9), 30);   // what is darker than dusk may stay darker
    this.exposureNow += (e1 - this.exposureNow) * (k >= 1 ? 1 : k * 0.35); e.exposure = daylight.exposure = this.exposureNow; daylight.key = (0.13 - 0.066 * e.night) * mood * day; daylight.flash = this.storm.strength; daylight.reach = 2.6 + 2.1 * e.night; daylight.skyKey = 0.70 - 0.55 * e.night - 0.22 * Math.exp(-(((this.sunAlt / DEG - 2) / 5) ** 2));
    // White balance: a camera takes out most of the colour of midday light, but leaves evening light warm. In sunshine it balances for the sunlit side, so that white marble is white and the shade a little blue.
    const c = G.uEmSunColor.value, u = this.diffuse, w = through * Math.max(sy, 0.45), low = 0.38 + 0.50 * smooth(this.sunAlt / DEG, 4, 30), sk = 0.8 - 0.6 * smooth(this.sunAlt / DEG, 8, 30) * (1 - this.closed), p = low + (0.82 - 0.3 * this.now.gloom - low) * Math.max(this.closed, smooth(this.now.fog, 0.003, 0.014)), lamp = G.uEmLampColor.value, a = e.night * 0.3 + 1e-4, g = c.g * w + u.y * sk + lamp.g * a, r = (c.r * w + u.x * sk + lamp.r * a) / g, b = (c.b * w + u.z * sk + lamp.b * a) / g; daylight.saturation = (1 - (0.14 + 0.08 * this.closed) * e.night) * (1 - 0.1 * Math.exp(-(((this.sunAlt / DEG - 5) / 6) ** 2)));
    daylight.sunDir.copy(this.sun); const open = this.usingMoon || this.sun.y < -0.01 ? 0 : (1 - this.closed) * (0.4 + 0.6 * this.probe.result.sunThrough); daylight.shafts = open; daylight.shaftColor.copy(c).multiplyScalar(0.03 + 0.10 * clamp(this.aod - 0.06) + 0.10 * clamp(this.now.fog * 60));
    const R = r ** -p, B = b ** -p, n = 1 / (0.2126 * R + 0.7152 + 0.0722 * B); this.col.setRGB(R * n, n, B * n); daylight.balance.lerp(this.col, k >= 1 ? 1 : k * 0.35);
    const d = u.y + 1e-4, R2 = ((u.x + 1e-4) / d) ** -0.75, B2 = ((u.z + 1e-4) / d) ** -0.75, m = 1 / (0.2126 * R2 + 0.7152 + 0.0722 * B2); this.col.setRGB(R2 * m, m, B2 * m).lerp(daylight.balance, e.night); daylight.shade.lerp(this.col, k >= 1 ? 1 : k * 0.35);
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
