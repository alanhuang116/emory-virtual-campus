import '../render/shaderCore.ts';
import * as THREE from 'three';
import { G } from '../render/globals.ts';
import { PostChain } from '../render/post.ts';
import { SunShadows } from '../render/sunShadows.ts';
import { Assets } from './assets.ts';
import { Events } from './events.ts';
import { PerfProbe } from './perf.ts';
import { guessTier, QUALITY } from './quality.ts';
import type { EnvironmentState, GameContext, GameSystem, PlayerState, QualityTier, WorldQuery } from './types.ts';

const defaultEnv = (): EnvironmentState => ({ hour: 10.5, dayOfYear: 288, season: 'autumn', weather: 'clear', lightDir: new THREE.Vector3(0.4, 0.75, 0.3).normalize(), sunElevation: 0.8, night: 0, cloudCover: 0.2, rain: 0, snowfall: 0, wetness: 0, snowCover: 0, fog: 0, wind: new THREE.Vector3(1.2, 0, 0.6), exposure: 1 });

/** Keeps the frame rate by trading internal resolution. Changing it costs nothing (the post chain only narrows its viewports), so it moves in small, invisible steps. */
class Governor {
  scale = 1; private t = 0; private n = 0; private gpu = 0; private wall = 0; private ceiling = 1; private hold = 0; private calm = 0; strained = 0;
  reset(scale: number): void { this.scale = scale; this.ceiling = scale; this.t = this.n = this.gpu = this.wall = 0; this.hold = 1.5; this.strained = this.calm = 0; }
  /** Returns a new scale when it should change. */
  sample(dt: number, gpuMs: number, cpuMs: number, min: number, max: number, fps: number): number | null {
    if (dt > 0.25) return null; this.hold -= dt; if (this.hold > 0) return null;
    this.t += dt; this.n++; this.gpu += gpuMs; this.wall += dt; if (this.t < 0.7 || this.n < 10) return null;
    const g = this.gpu / this.n, w = (this.wall / this.n) * 1000, budget = 1000 / fps; this.t = this.n = this.gpu = this.wall = 0;
    const cpuBound = cpuMs > budget * 0.8, load = g > 0 ? g / (budget * 0.86) : w / (budget * 1.12); let s = this.scale;
    if (cpuBound) { if (w > budget * 1.2) this.strained += 0.6; } // fewer pixels do not help here, a lower quality does
    else if (load > 1) { s = Math.max(min, this.scale * Math.max(0.78, Math.sqrt(1 / load))); this.ceiling = Math.min(max, this.scale * 0.97); this.strained = this.scale <= min + 0.01 ? this.strained + 1 : 0; this.hold = 0.35; this.calm = -20; }
    else {
      this.strained = 0; // Safari and Firefox do not tell what the graphics unit needs, and a frame never takes less than one turn of the screen: after some quiet seconds one step up is simply tried
      if (g > 0 ? load < 0.62 : ++this.calm > 8) { this.calm = 0; this.ceiling = Math.min(max, this.ceiling + 0.02); s = Math.min(this.ceiling, this.scale * 1.06); this.hold = 1.6; }
    }
    s = Math.round(s * 50) / 50; if (Math.abs(s - this.scale) < 0.019) return null; this.scale = s; return s;
  }
}

/** What this computer turned out to manage last time, so that a slow one starts gently on the next visit. Forgotten after a week: perhaps it was only busy. */
const MEMORY = 'campus.auto', WEEK = 7 * 864e5;
function firstTier(gpu: string): QualityTier { try { const m = JSON.parse(localStorage.getItem(MEMORY) ?? 'null') as { gpu: string; tier: QualityTier; at?: number } | null; if (m && m.gpu === gpu && m.tier in QUALITY && Date.now() - (m.at ?? 0) < WEEK) return m.tier; } catch { /* private mode */ } return guessTier(gpu); }
function rememberTier(gpu: string, tier: QualityTier): void { try { localStorage.setItem(MEMORY, JSON.stringify({ gpu, tier, at: Date.now() })); } catch { /* private mode */ } }
/** Screens of 120 Hz and more get every second or third picture: 60 to 80 even frames look the same and leave a laptop cool and quiet. */
const SHORTEST = 9.5;

export class Engine {
  readonly renderer: THREE.WebGLRenderer; readonly scene = new THREE.Scene(); readonly camera = new THREE.PerspectiveCamera(62, 1, 0.12, 3500);
  readonly assets: Assets; readonly events = new Events(); readonly probe: PerfProbe; readonly shadows: SunShadows; readonly post: PostChain; readonly ctx: GameContext; readonly gpu: string;
  readonly systems: GameSystem[] = []; private gov = new Governor(); auto = true; /** Shadows and streaming follow this point. */ readonly focus = new THREE.Vector3();
  private last = 0; private running = false; private after: (() => void)[] = []; private hooks: ((dt: number) => void)[] = []; paused = false; frozenScale: number | null = null; private fpsEma = 60; private cssW = 1; private cssH = 1;
  private faults = new Map<unknown, number>(); /** Measuring tools switch this off. */ capped = true;

  constructor(host: HTMLElement, tier: QualityTier | 'auto' = 'auto') {
    this.renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', stencil: false, depth: true, alpha: false }); const gl = this.renderer.getContext();
    this.renderer.debug.checkShaderErrors = import.meta.env.DEV; // asking a program for its log makes the page wait for the graphics card
    const dbg = gl.getExtension('WEBGL_debug_renderer_info'); this.gpu = String(dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER));
    this.auto = tier === 'auto'; const q = { ...QUALITY[tier === 'auto' ? firstTier(this.gpu) : tier] };
    host.append(this.renderer.domElement); this.renderer.domElement.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;outline:none'; this.renderer.domElement.tabIndex = -1;
    this.renderer.setPixelRatio(1); this.scene.matrixWorldAutoUpdate = true; this.camera.layers.enable(1); this.probe = new PerfProbe(this.renderer); this.assets = new Assets(this.renderer);
    this.shadows = new SunShadows(this.scene, this.renderer, q); this.post = new PostChain(this.renderer, this.scene, this.camera, q);
    const player: PlayerState = { position: new THREE.Vector3(), velocity: new THREE.Vector3(), heading: 0, mode: 'walk', grounded: true, avatar: '' };
    this.ctx = { renderer: this.renderer, scene: this.scene, camera: this.camera, quality: q, env: defaultEnv(), world: null as unknown as WorldQuery, player, assets: this.assets, events: this.events, time: { now: 0, dt: 0, frame: 0 } };
    this.gov.reset(q.maxScale); this.resize(); addEventListener('resize', () => this.resize()); document.addEventListener('visibilitychange', () => { this.last = 0; });
    this.renderer.domElement.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.stop(); document.dispatchEvent(new CustomEvent('em:gpu-lost')); });
  }
  add<T extends GameSystem>(s: T): T { this.systems.push(s); return s; }
  onFrame(fn: (dt: number) => void): void { this.hooks.push(fn); }
  get fps(): number { return this.fpsEma; }
  get scale(): number { return this.gov.scale; }
  get tier(): QualityTier { return this.ctx.quality.tier; }

  setTier(t: QualityTier | 'auto'): void {
    this.auto = t === 'auto'; const q = QUALITY[t === 'auto' ? firstTier(this.gpu) : t]; if (q.tier === this.ctx.quality.tier) return; this.apply(q.tier);
  }
  private apply(t: QualityTier): void {
    Object.assign(this.ctx.quality, structuredClone(QUALITY[t])); const q = this.ctx.quality; this.shadows.setQuality(q); this.post.setQuality(q); this.gov.reset(q.maxScale); this.resize();
    for (const s of this.systems) s.setQuality?.(q); this.events.emit('quality:changed', q); this.shadows.invalidate();
  }
  resize(): void {
    const el = this.renderer.domElement.parentElement; this.cssW = Math.max(16, el?.clientWidth || innerWidth); this.cssH = Math.max(16, el?.clientHeight || innerHeight); this.applySize();
  }
  private applySize(): void {
    const q = this.ctx.quality; let r = Math.min(devicePixelRatio || 1, q.maxDpr); this.post.scale = this.frozenScale ?? this.gov.scale;
    const cap = { low: 1.1e6, medium: 1.8e6, high: 3.8e6, ultra: 8.4e6 }[q.tier], px = this.cssW * this.cssH * r * r; if (px > cap) r *= Math.sqrt(cap / px); // a 4K laptop panel must not quadruple the work
    const w = Math.max(16, Math.round(this.cssW * r)), h = Math.max(16, Math.round(this.cssH * r)); this.renderer.setSize(w, h, false); this.post.setSize(w, h); this.camera.aspect = this.cssW / this.cssH; this.camera.updateProjectionMatrix();
  }
  start(): void { if (!this.running) { this.running = true; this.last = 0; this.renderer.setAnimationLoop((t) => { try { this.frame(t); } catch (e) { this.fault(this, 'frame', e); } }); } }
  stop(): void { this.running = false; this.renderer.setAnimationLoop(null); }

  /** One part that fails must not stop the campus: it is reported once, and everything else goes on. */
  private fault(who: unknown, name: string, e: unknown): void { const n = (this.faults.get(who) ?? 0) + 1; this.faults.set(who, n); if (n === 1) { console.error(`${name} failed`, e); if (typeof reportError === 'function') reportError(e); } }

  private frame(t: number): void {
    if (this.paused) { this.last = 0; return; } // an opaque page covers the view: leave the machine alone
    if (this.capped && this.last && t - this.last < SHORTEST && this.tier !== 'ultra') return;
    const raw = this.last ? (t - this.last) / 1000 : 1 / 60; this.last = t; const dt = Math.min(raw, 1 / 12), c = this.ctx; c.time.now = t / 1000; c.time.dt = dt; c.time.frame++; G.uEmTime.value = (G.uEmTime.value + dt) % 3600; if (raw < 0.5) this.fpsEma += (1 / Math.max(raw, 1e-3) - this.fpsEma) * 0.06;
    this.probe.begin();
    for (const s of this.systems) try { s.update(dt); } catch (e) { this.fault(s, s.name, e); }
    for (const f of this.hooks) try { f(dt); } catch (e) { this.fault(f, 'frame hook', e); }
    this.shadows.sun.color.copy(G.uEmSunColor.value); this.shadows.update(this.camera, this.focus, G.uEmSunDir.value); this.post.render(raw);
    this.probe.end(); if (this.after.length) { const a = this.after; this.after = []; for (const f of a) f(); }
    if (this.frozenScale === null && !document.hidden) {
      const q = c.quality, s = this.gov.sample(raw, this.probe.lastGpuMs, this.probe.lastCpuMs, q.minScale, q.maxScale, q.targetFps); if (s !== null) this.post.scale = s;
      if (this.auto && this.gov.strained >= 4) { const down: Partial<Record<QualityTier, QualityTier>> = { ultra: 'high', high: 'medium', medium: 'low' }, n = down[q.tier]; this.gov.strained = 0; if (n) { rememberTier(this.gpu, n); this.apply(n); } }
    }
  }
  /** One frame outside the loop, for warming up behind the loading screen. */
  renderOnce(): void { const run = this.running; if (run) return; this.frame(performance.now()); }
  /** PNG of the next frame at screen resolution, without the interface. */
  capture(): Promise<Blob> { return new Promise((ok, no) => this.after.push(() => this.renderer.domElement.toBlob((b) => (b ? ok(b) : no(new Error('capture failed'))), 'image/png'))); }
}
