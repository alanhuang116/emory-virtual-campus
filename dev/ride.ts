// The player's body, the bicycle, the disc and the shuttle, to be tried by hand, looked at frame by frame, and measured.
//   ?world=lab (default: a course with known slopes, stairs, walls)   ?world=campus&skip=vegetation,…   &quality=medium &hour=15 &x= &z= &yaw= &avatar=
// In the page: __test('player') runs the measurements of ride-tests.ts (edges, posts, player, bike, kerbs, disc, frisbee, rough), __test('shuttle') both bus lines on the real streets (also people, traffic, roam, tops); __sheet(columns, rows, everyFrames, script) films a script into one picture.
import * as THREE from 'three';
import { AvatarLibrary } from '../src/characters/avatars.ts';
import { Engine } from '../src/core/engine.ts';
import type { GameContext, QualityTier } from '../src/core/types.ts';
import { BikeSystem, type BikeDeps } from '../src/play/bike.ts';
import { createCampus, loadCollision, loadModules, type Campus } from '../src/play/boot.ts';
import type { PropSpots } from '../src/play/contracts.ts';
import { FrisbeeSystem, type FrisbeeDeps } from '../src/play/frisbee.ts';
import { InteractSystem } from '../src/play/interact.ts';
import { ShuttleSystem, type ShuttleDeps } from '../src/play/shuttle.ts';
import { Input } from '../src/player/input.ts';
import { PlayerSystem, type AvatarLike } from '../src/player/player.ts';
import { loadBakedLight } from '../src/render/bakedLight.ts';
import { PropField, type Placed } from '../src/world/props/field.ts';
import { loadLibrary } from '../src/world/props/library.ts';
import { makeBicycle, makeDisc, makeShuttle } from '../src/world/props/rides.ts';
import { BOXES, Folk, labHeight, labWorld, LANE, plain, POSTS, RACK, wireProps, type Line } from './ride-lab.ts';
import * as tests from './ride-tests.ts';
import type { Real } from './ride-world.ts';

const q = new URLSearchParams(location.search), n = (k: string, d: number): number => (q.has(k) ? Number(q.get(k)) : d), host = document.getElementById('app')!, tier = (q.get('quality') as QualityTier) ?? 'medium', campus = q.get('world') === 'campus';
const std = (color: number, roughness = 0.85): THREE.MeshStandardMaterial => new THREE.MeshStandardMaterial({ color, roughness });

/** The course of ride-lab.ts as something to look at. */
function lab(engine: Engine): void {
  const w = 420, d = 180, x0 = -20, z0 = -110, g = new THREE.PlaneGeometry(w, d, w, d).rotateX(-Math.PI / 2).translate(x0 + w / 2, 0, z0 + d / 2), p = g.getAttribute('position'), c = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i); p.setY(i, labHeight(x, z)); const k = x > 180 ? [0.12, 0.2, 0.06] : (Math.floor(x) + Math.floor(z)) % 2 ? [0.3, 0.29, 0.28] : [0.26, 0.255, 0.25]; c.set(k, i * 3); } g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeVertexNormals();
  const ground = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 })); ground.receiveShadow = true; engine.scene.add(ground); const stone = std(0xb9b0a2), step = std(0xcfc8bb), bark = std(0x5b4a3b);
  for (const b of BOXES) { const m = new THREE.Mesh(new THREE.BoxGeometry(b.w, b.h, b.d), b.walk ? step : stone); m.position.set(b.x, b.y + b.h / 2, b.z); m.castShadow = m.receiveShadow = true; engine.scene.add(m); }
  for (let i = 0; i < POSTS.length; i += 5) { const h = POSTS[i + 4] - POSTS[i + 3], m = new THREE.Mesh(new THREE.CylinderGeometry(POSTS[i + 2] * 0.8, POSTS[i + 2], h, 14), bark); m.position.set(POSTS[i], POSTS[i + 3] + h / 2, POSTS[i + 1]); m.castShadow = m.receiveShadow = true; engine.scene.add(m); }
  engine.scene.background = new THREE.Color(0.35, 0.5, 0.8); engine.post.exposure = 0.62;
  const dome = new THREE.SphereGeometry(50, 24, 16), dp = dome.getAttribute('position'), dc = new Float32Array(dp.count * 3); for (let i = 0; i < dp.count; i++) { const y = dp.getY(i) / 50; dc.set(y > 0 ? [0.5 - 0.3 * y, 0.6 - 0.22 * y, 0.75] : [0.2, 0.19, 0.17], i * 3); } dome.setAttribute('color', new THREE.BufferAttribute(dc, 3)); // the props' materials want something to mirror
  const sky = new THREE.Scene(); sky.add(new THREE.Mesh(dome, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide }))); engine.scene.environment = new THREE.PMREMGenerator(engine.renderer).fromScene(sky).texture;
}

/** The real models on the lab's lawn: the library of the props without the campus. */
type LabProps = Partial<PropSpots> & { release?(o: THREE.Object3D): void; field?: PropField };
async function labProps(engine: Engine): Promise<LabProps> {
  const a = engine.assets, lib = await loadLibrary(a), f = new PropField(lib, engine.scene); f.setQuality(engine.ctx.quality); f.uniforms.uPropDetail.value = await a.texture('props/detail.ktx2', { repeat: true }); f.uniforms.uPropSigns.value = await a.texture('props/signs.ktx2'); f.uniforms.uPropCars.value = await a.texture('props/cars.ktx2');
  const type = lib.index.get('bike')!, hoop = lib.index.get('hoop') ?? type, colours = [0x2f5d73, 0x6d1518, 0x3d4a2c, 0xc8c9c4, 0x0f3f7a], items: Placed[] = RACK.map(([x, z, heading], i) => ({ type, x, y: labHeight(x, z), z, heading, color: colours[i] })); for (const z of [20.3, 21.5]) items.push({ type: hoop, x: LANE.flat - 7, y: 0, z, heading: 90 }); f.set(items);
  engine.onFrame(() => f.update(engine.camera, engine.ctx.player.position, engine.renderer.domElement.height)); const l = RACK.map(([x, z, heading], i) => ({ x, y: labHeight(x, z), z, heading, colour: colours[i], take: () => f.hide(i, true), put: () => f.hide(i, false) }));
  return { field: f, bikes: () => l, bicycle: (k) => makeBicycle(f, k), shuttle: () => makeShuttle(f), disc: () => makeDisc(f), release: (o) => { o.removeFromParent(); f.release(o); } };
}

let c: Campus, props: LabProps = {};
if (campus) { c = await createCampus(host, tier); await loadModules(c, new Set((q.get('skip') ?? '').split(','))); await loadCollision(c); const sky = c.systems.sky as unknown as { setTime(h: number): void; timeScale: number } | undefined; if (sky) { sky.timeScale = 0; sky.setTime(n('hour', 15)); } }
else { const engine = new Engine(host, tier), world = labWorld(); engine.ctx.world = world; await loadBakedLight(engine.assets); lab(engine); const input = new Input(engine.renderer.domElement), player = new PlayerSystem(input); await player.init(engine.ctx); player.setAvatar(plain()); engine.add(player); const interact = new InteractSystem(); await interact.init(engine.ctx); interact.seated = () => player.seated; interact.heading = () => player.yaw; interact.onSit = (s) => player.sit(s); interact.onStand = () => player.stand(); c = { engine, world, input, player, interact, systems: {}, failed: {} }; try { props = await labProps(engine); } catch (e) { console.warn('props', e); } }
const { engine, player, input } = c, ctx: GameContext = engine.ctx; engine.frozenScale = 1; engine.resize(); input.setEnabled(true); player.cameraEnabled = true;
// The real figure when it is there, otherwise two boxes: nothing here may depend on it.
try { const l = await AvatarLibrary.shared(ctx.renderer, ctx.assets, ctx.quality); player.setAvatar(await l.create(q.get('avatar') ?? l.list()[0].id)); }
catch (e) { console.warn('stand-in figure', e); const o = new THREE.Group(), body = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 1.2, 6, 16), std(0x2b4a7a)), nose = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.1, 0.3), std(0xc89f80)); body.position.y = 0.86; nose.position.set(0, 1.5, 0.25); body.castShadow = true; o.add(body, nose); player.setAvatar({ object3D: o, update() {} } satisfies AvatarLike); }
// ---- what there is to play with ----
if (campus) props = (c.systems.props ?? wireProps([[-57, 27, 90], [-57, 27.6, 90], [-57, 28.2, 90], [-57, 28.8, 90], [-57, 29.4, 90]], (x, z) => c.world.groundHeight(x, z))) as LabProps; const folk = new Folk(), crowd = (campus ? c.systems.crowd : folk) as unknown as BikeDeps['crowd'], bike = new BikeSystem({ player, interact: c.interact, props, crowd }); await bike.init(ctx); engine.add(bike); const frisbee = new FrisbeeSystem({ player, interact: c.interact, props, crowd: (campus ? c.systems.crowd : undefined) as unknown as FrisbeeDeps['crowd'] }); await frisbee.init(ctx); engine.add(frisbee); const shuttle = new ShuttleSystem({ player, interact: c.interact, props: props as unknown as ShuttleDeps['props'], crowd: (campus ? c.systems.crowd : undefined) as unknown as ShuttleDeps['crowd'] }); if (campus) { await shuttle.init(ctx); engine.add(shuttle); } engine.add(c.interact); if (!campus) { const g = new THREE.CapsuleGeometry(0.24, 1.2, 6, 16), m = std(0x9a5b2c), ms: THREE.Mesh[] = []; engine.onFrame((dt) => { folk.update(dt); while (ms.length < folk.l.length) { const b = new THREE.Mesh(g, m); b.castShadow = true; ms.push(b); engine.scene.add(b); } ms.forEach((b, i) => { const p = folk.l[i]; b.visible = !!p; if (p) b.position.set(p[0], labHeight(p[0], p[1]) + 0.84, p[1]); }); }); }
input.onAction((a) => { if (a === 'use') { if (bike.riding) bike.getOff(); else c.interact.interactable()?.use(); } if (a === 'guide' && !bike.quit() && !frisbee.quit()) shuttle.quit(); }); const say = document.getElementById('say')!; engine.onFrame(() => { const it = bike.riding ? null : c.interact.interactable(), a = bike.activity() ?? frisbee.activity() ?? shuttle.activity(), t = it ? `E  ${it.label?.en ?? it.kind}` : a ? `${a.hints.map((h) => `${h.key} ${h.text.en}`).join('   ')}   ${a.value?.en ?? ''} ${bike.riding ? (bike.speed * 3.6).toFixed(0) + ' km/h' : ''}` : ''; if (say.textContent !== t) say.textContent = t; });
player.teleport(n('x', campus ? -60 : LANE.stairs), n('z', campus ? 30 : -2), n('yaw', campus ? 40 : 0)); engine.onFrame(() => engine.focus.copy(ctx.player.position));

/** One frame of exactly 1/60 s through the whole engine, whatever the machine needs for it. */
function frame(): void { engine.paused = true; engine.renderOnce(); engine.paused = false; engine.renderOnce(); }
let held: string[] = []; const keys = (k: string): void => { for (const a of held) input.press(a, false); held = k.split(' ').filter(Boolean); for (const a of held) input.press(a, true); };
/** Plays a script and films every nth frame into one picture; `crop` cuts a part around the middle (0…1). */
function sheet(cols: number, rows: number, every: number, script: Line[], o: { crop?: number; skip?: number; free?: (f: number) => void; /** Goes on without filming until this is so. */ until?: () => boolean } = {}): void {
  engine.stop(); for (let f = 0; o.until && f < 1500 && !o.until(); f++) { o.free?.(-1); frame(); } document.getElementById('sheet')?.remove(); const out = document.createElement('canvas'), src = engine.renderer.domElement; out.id = 'sheet'; out.width = innerWidth; out.height = innerHeight; out.style.cssText = 'width:100%;height:100%'; const g = out.getContext('2d')!, w = out.width / cols, h = out.height / rows, k = o.crop ?? 1, sw = src.width * k, sh = sw * (h / w);
  let i = 0; const total = (o.skip ?? 0) + cols * rows * every;
  for (let f = 0; f < total; f++) {
    while (i < script.length && script[i].at <= f / 60 + 1e-9) { const s = script[i++]; if (s.keys !== undefined) keys(s.keys); if (s.yaw !== undefined) player.yaw = s.yaw; s.run?.(); if (s.act) input.fire(s.act); }
    o.free?.(f); frame(); const t = f - (o.skip ?? 0); if (t >= 0 && t % every === 0) { const j = t / every; g.drawImage(src, (src.width - sw) / 2, Math.max(0, (src.height - sh) / 2), sw, Math.min(src.height, sh), (j % cols) * w, Math.floor(j / cols) * h, w - 2, h - 2); g.fillStyle = '#fff'; g.font = '12px monospace'; g.fillText((f / 60).toFixed(2), (j % cols) * w + 6, Math.floor(j / cols) * h + 14); }
  }
  keys(''); document.body.append(out);
}
const clear = (): void => { document.getElementById('sheet')?.remove(); engine.start(); };
/** The real campus without its pictures, whichever world the page shows: `shuttle` drives both lines from end to end, the others are for whoever asks for them by name. */
let whole: Promise<Real> | null = null; const real = (): Promise<Real> => (whole ??= import('./ride-world.ts').then((m) => m.makeWorld(engine.assets))), streets = async (part: string): Promise<unknown> => (await import('./ride-road.ts')).shuttle({ ...(await real()), bytes: await engine.assets.bytes('play/shuttle.bin') }, part);
const campusTests: Record<string, () => Promise<unknown>> = { shuttle: () => streets('line'), people: () => streets('people'), traffic: () => streets('traffic'), roam: async () => (await import('./ride-ways.ts')).roam(await real(), '', 'run', '40'), tops: async () => (await import('./ride-real.ts')).tops(await real()) };
async function test(part = 'all'): Promise<tests.Results> { const out: tests.Results = {}; for (const [k, f] of Object.entries(tests)) if (typeof f === 'function' && (part === 'all' || part === k)) out[k] = await (f as (a?: unknown) => unknown)(); for (const [k, f] of Object.entries(campusTests)) if (part === k || (part === 'all' && k === 'shuttle')) out[k] = await f(); return out; }
Object.assign(window, { __bike: bike, __frisbee: frisbee, __shuttle: shuttle, __folk: folk, __props: props, __campus: c, __engine: engine, __player: player, __input: input, __sheet: sheet, __clear: clear, __keys: keys, __test: test, __lane: LANE, THREE }); engine.start(); let warm = 0; engine.onFrame(() => { if (++warm === 20) (window as unknown as { __ready: boolean }).__ready = true; });
