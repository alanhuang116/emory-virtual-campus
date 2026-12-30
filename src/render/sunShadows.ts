import * as THREE from 'three';
import type { QualitySettings, QualityTier } from '../core/types.ts';
import { CAST, G, goes, LAYER_SHADOW_MOVING, LAYER_SHADOW_PROXY, LAYER_SHADOW_ROOFS } from './globals.ts';
import { setShadowTaps } from './shaderCore.ts';
import { depthOnly } from '../sky/pass.ts';
import { flushShared, rehearsal } from './share.ts';
import { LampShadows } from './lamps.ts';
import { SunMap } from './sunMap.ts';

/**
 * Shadows of the sun and the moon: nested square shadow maps round the visitor, and the map of the whole campus (sunMap.ts) for everything beyond them.
 *
 * From `medium` upwards the maps near by are drawn again all the time, so that the light under the trees moves with the wind. Small devices keep them: standing things
 * are drawn once and stay until the visitor has walked some metres, the sun has moved on or something has been added (`CAST.still`); whatever moves (`userData.moves`)
 * has a small map of its own, which costs next to nothing.
 */
interface Cascade { light: THREE.DirectionalLight; half: number; every: number; center: THREE.Vector3; dir: THREE.Vector3; age: number; still: number; /** frames in which it is drawn again after a jump, until everybody's lists have followed */ again: number }

/** Half sizes in metres; whether the near maps are kept. */
const PLAN: Record<QualityTier, { half: number[]; keep: boolean }> = { mini: { half: [19.5], keep: true }, low: { half: [15, 48], keep: true }, medium: { half: [11, 42], keep: false }, high: { half: [11, 42, 150], keep: false }, ultra: { half: [11, 42, 150], keep: false } };
const EVERY = [1, 2, 24], /** half size of the map of moving things, and how far ahead of the visitor its middle is */ MOVERS = 14, AHEAD = 0.55;
/** What moves, for modules that have not marked it yet. */
const MOVING = /^(crowd|crowd-hair|body|life-shadow|props-shadow-moving)$/;

function shadowTarget(r: THREE.WebGLRenderer, size: number, fine: boolean): THREE.WebGLRenderTarget {
  const t = new THREE.WebGLRenderTarget(size, size, { format: THREE.RedFormat, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }), d = (t.depthTexture = new THREE.DepthTexture(size, size, fine ? THREE.UnsignedIntType : THREE.UnsignedShortType));
  d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter; return depthOnly(r, t);
}

/** So far off its own surface a house asks the farthest map (metres), because the plain solids drawn there do not agree with the real roofs. For somebody in the air the real houses are drawn there: asked at the surface itself, vents and skylights keep their shadows. */
const PLAIN = 0.55;
export class SunShadows {
  readonly sun: THREE.DirectionalLight; readonly map: SunMap; readonly lamps: LampShadows; /** Which map the lamps have at the moment, and what belongs there by day. */ private lent = -1; private kept: THREE.WebGLRenderTarget | null = null; private readonly away = new THREE.Matrix4().makeScale(1e-3, 1e-3, 1e-3).setPosition(1e3, 1e3, 0);
  private cascades: Cascade[] = []; private keep = false; private frame = 0; private still = 0; private comers = 0; private calm = 0;
  private movers: { light: THREE.DirectionalLight; list: THREE.Object3D[]; root: THREE.Object3D; at: THREE.Vector3; age: number } | null = null;
  private x = new THREE.Vector3(); private y = new THREE.Vector3(); private c = new THREE.Vector3(); private f = new THREE.Vector3(); private v = new THREE.Vector4(); private readonly up = new THREE.Vector3(0, 1, 0);

  constructor(private scene: THREE.Scene, private renderer: THREE.WebGLRenderer, q: QualitySettings) {
    renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; this.map = new SunMap(renderer, scene, q.tier); this.lamps = new LampShadows(renderer, scene, (size) => shadowTarget(renderer, size, false)); this.setQuality(q); this.sun = this.cascades[0].light;
    // three draws the maps of all lights with the whole scene; what has other wishes is drawn just before
    const s = renderer.shadowMap, draw = (this.draw = s.render.bind(s)); s.render = (lights, root, camera) => { if (lights.includes(this.sun)) this.before(draw, lights, camera); draw(lights, root, camera); flushShared(); };
  }
  setQuality(q: QualitySettings): void {
    this.lend(false); this.lamps.setQuality(q); const plan = PLAN[q.tier], half = plan.half, size = q.shadows.mapSize; this.keep = plan.keep; this.map.setQuality(q.tier);
    while (this.cascades.length > half.length) { const c = this.cascades.pop()!; this.scene.remove(c.light, c.light.target); c.light.shadow.dispose(); }
    half.forEach((h, i) => {
      let c = this.cascades[i];
      if (!c) { const light = new THREE.DirectionalLight(0xffffff, i === 0 ? 1 : 0); light.name = `sun-cascade-${i}`; light.castShadow = true; light.shadow.autoUpdate = false; c = { light, half: h, every: EVERY[i], center: new THREE.Vector3(1e9, 0, 0), dir: new THREE.Vector3(), age: 1e9, still: 0, again: 0 }; this.cascades[i] = c; this.scene.add(light, light.target); }
      c.half = h; c.age = 1e9; this.shape(c.light, h, size, !plan.keep); G.uEmCascade.value[i] = c.light.shadow.matrix; G.uEmCascadeFit.value[i].set(c.light.shadow.bias, c.light.shadow.normalBias, size, i < 2 || this.high ? 0 : PLAIN); const cam = c.light.shadow.camera; if (i >= 2) { cam.layers.set(LAYER_SHADOW_PROXY); if (this.high) cam.layers.enable(LAYER_SHADOW_ROOFS); } else { cam.layers.set(0); cam.layers.enable(1); if (!plan.keep) cam.layers.enable(LAYER_SHADOW_MOVING); }
    });
    if (plan.keep) {
      if (!this.movers) { const light = new THREE.DirectionalLight(); light.name = 'sun-movers'; light.castShadow = true; light.shadow.autoUpdate = false; const l = light.shadow.camera.layers; l.set(0); l.enable(1); l.enable(LAYER_SHADOW_MOVING); this.movers = { light, list: [], root: new THREE.Object3D(), at: new THREE.Vector3(1e9, 0, 0), age: 1e9 }; }
      this.movers.age = 1e9; this.shape(this.movers.light, MOVERS, q.tier === 'mini' ? size / 2 : size, false); G.uEmMovers.value = this.movers.light.shadow.map!.depthTexture; G.uEmMoversXf.value = this.movers.light.shadow.matrix; G.uEmSunMapOn.value.z = 0.30; G.uEmSunMapOn.value.w = 0.44;
    } else { if (this.movers) { G.uEmMovers.value = null; this.movers.light.shadow.dispose(); this.movers = null; } G.uEmSunMapOn.value.z = 0.39; G.uEmSunMapOn.value.w = 0.485; G.uEmNear.value.setScalar(0.5); }
    setShadowTaps(q.shadows.taps, this.scene, plan.keep);
  }
  private shape(light: THREE.DirectionalLight, half: number, size: number, fine: boolean): void {
    const s = light.shadow, cam = s.camera, texel = (2 * half) / size; if (s.mapSize.x !== size || !s.map || (s.map.depthTexture!.type === THREE.UnsignedIntType) !== fine) { s.mapSize.set(size, size); s.map?.depthTexture?.dispose(); s.map?.dispose(); s.map = shadowTarget(this.renderer, size, fine); }
    cam.left = cam.bottom = -half; cam.right = cam.top = half; cam.near = 1; cam.far = 700; cam.updateProjectionMatrix(); s.bias = -0.00012 - texel * 0.0004; s.normalBias = Math.max(0.02, texel * 1.6);
  }
  private high = false;
  /** Somebody looks down from the air: then the farthest map has everything that stands on the roofs. */
  set aloft(on: boolean) { if (on === this.high) return; this.high = on; const c = this.cascades[2]; if (!c) return; c.age = 1e9; const l = c.light.shadow.camera.layers; if (on) l.enable(LAYER_SHADOW_ROOFS); else l.disable(LAYER_SHADOW_ROOFS); G.uEmCascadeFit.value[2].w = on ? 0 : PLAIN; }
  /** Draw everything anew, for example after a jump to another place or when much has been added. */
  invalidate(): void { this.lamps.forget(); for (const c of this.cascades) c.age = 1e9; if (this.movers) this.movers.age = 1e9; }

  private draw: typeof this.renderer.shadowMap.render;
  /**
   * Draws one corner of every kind of caster into small maps of the same make, whether it casts a shadow at this moment or not: many graphics systems finish a program only when it meets its first vertices and its first target,
   * and the picture would stand still when the first person or car comes near. Nothing of the real maps changes. See GameSystem.rehearse.
   */
  rehearse(): void {
    this.map.rehearse(); const r = this.renderer, maps = r.shadowMap, { render } = maps, on = rehearsal.on, kinds = new Map<string, THREE.Object3D>(), root = new THREE.Object3D() as unknown as { children: THREE.Object3D[] }, stage = new THREE.Scene(), t = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false }), old = r.getRenderTarget();
    this.scene.traverse((o) => { const m = o as THREE.Mesh, g = m.geometry as THREE.BufferGeometry | undefined; if (!m.isMesh || !m.castShadow || !g) return; const d = m.customDepthMaterial ?? m.material; kinds.set(`${[d].flat().map((x) => x.id)} ${!!g.index} ${Object.entries(g.attributes as Record<string, { itemSize: number; normalized: boolean; array?: ArrayLike<number>; type?: number }>).map(([n, a]) => `${n}${a.itemSize}${a.array?.constructor.name ?? a.type}${a.normalized}`)}`, o); });
    const all = [...kinds.values()], was = all.map((o) => [o.visible, o.frustumCulled]), light = new THREE.DirectionalLight(); this.shape(light, 11, 16, !this.keep); light.castShadow = true; light.shadow.camera.layers.enableAll(); light.shadow.needsUpdate = true;
    stage.add(light); // three asks for shadow maps only while it draws something that has a light
    try { rehearsal.on = true; root.children = all; for (const o of all) { o.visible = true; o.frustumCulled = false; } maps.render = (_l, _s, camera) => this.draw([light], root as unknown as THREE.Scene, camera); r.setRenderTarget(t); r.render(stage, new THREE.Camera()); }
    finally { rehearsal.on = on; maps.render = render; r.setRenderTarget(old); all.forEach((o, i) => { [o.visible, o.frustumCulled] = was[i]; }); light.shadow.map!.depthTexture!.dispose(); light.dispose(); t.dispose(); this.invalidate(); }
  }
  private plain = new Map<string, THREE.MeshDepthMaterial>();
  /**
   * Starts the programs of the shadow maps together with all the others. Left to themselves they are made when the first shadow is drawn,
   * one after the other, and the page stands still meanwhile. Same choice of material as three's WebGLShadowMap.
   */
  compile(camera: THREE.Camera): void {
    const r = this.renderer, was = r.getRenderTarget(), rt = new THREE.WebGLRenderTarget(4, 4), back: [THREE.Mesh, THREE.Material | THREE.Material[]][] = [], other = { [THREE.FrontSide]: THREE.BackSide, [THREE.BackSide]: THREE.FrontSide, [THREE.DoubleSide]: THREE.DoubleSide }; this.map.compile();
    this.scene.traverse((o) => {
      const m = o as THREE.Mesh; if (!m.isMesh || !m.castShadow || !m.material) return; const a = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.MeshStandardMaterial, side = a.shadowSide ?? other[a.side], cut = a.alphaTest > 0, k = `${side} ${cut && a.map ? 1 : 0} ${cut && a.alphaMap ? 1 : 0}`;
      let d = m.customDepthMaterial as THREE.MeshDepthMaterial | undefined; if (!d) { d = this.plain.get(k); if (!d) this.plain.set(k, (d = new THREE.MeshDepthMaterial())); d.map = a.map ?? null; d.alphaMap = a.alphaMap ?? null; d.alphaTest = a.alphaTest; }
      d.side = side; back.push([m, m.material]); m.material = d;
    });
    try { r.setRenderTarget(rt); r.compile(this.scene, camera); } finally { for (const [m, a] of back) m.material = a; r.setRenderTarget(was); rt.dispose(); }
  }

  update(camera: THREE.Camera, focus: THREE.Vector3, dir: THREE.Vector3): void {
    this.frame++; this.x.crossVectors(this.up, dir).normalize(); this.y.crossVectors(dir, this.x); camera.getWorldDirection(this.f); this.f.y = 0; this.f.normalize();
    this.lend(this.lamps.update(focus, this.f)); if (this.keep) this.keepUp(focus, dir); else this.follow(focus, dir); this.map.update(dir, focus.x + this.f.x * 60, focus.z + this.f.z * 60);
  }
  /** By night the lamps take the place of the last map (lamps.ts). Every shader finds itself far outside of it then, and asks the map of the campus. */
  private lend(on: boolean): void {
    if (on === this.lent >= 0) return; const i = on ? this.cascades.length - 1 : this.lent, c = this.cascades[i], s = c.light.shadow;
    if (on) { this.kept = s.map as THREE.WebGLRenderTarget; s.map = this.lamps.map; s.needsUpdate = false; this.lent = i; G.uEmCascade.value[i] = this.away; } else { s.map = this.kept; this.kept = null; this.lent = -1; G.uEmCascade.value[i] = s.matrix; c.age = 1e9; }
  }
  /** Maps that are drawn all the time, half a map ahead of the visitor. */
  private follow(focus: THREE.Vector3, dir: THREE.Vector3): void {
    const news = this.high && this.still !== CAST.still && this.cascades[2]?.age > 30; if (news) this.still = CAST.still; // seen from the air, houses that have just been loaded show their machines and chimneys at once
    this.cascades.forEach((c, i) => {
      if (i === this.lent) return; c.age++; this.c.copy(focus); if (i < 2) this.c.addScaledVector(this.f, c.half * AHEAD);
      const moved = this.c.distanceTo(c.center), turned = 1 - c.dir.dot(dir), jump = i > 1 && (moved > c.half * 0.3 || c.age > 6e8), due = i < 2 ? c.age >= c.every || moved > c.half * 0.12 : jump || news || c.again > 0 || moved > c.half * 0.1 || turned > 2e-6 * c.every; if (jump) c.again = 3; else if (c.again) c.again--;
      if (due) this.move(c, dir); else if (i === 0) this.aim(c.light, c.center, dir);
    });
  }
  /** Maps of standing things: drawn when the visitor has walked a tenth of their size, the sun has moved or something has changed; one in a frame, but both after a jump. */
  private keepUp(focus: THREE.Vector3, dir: THREE.Vector3): void {
    if (this.still !== CAST.still) { this.still = CAST.still; for (const c of this.cascades) c.still = 1; } let budget = 1; const tip = Math.max(5e-9, 3.6e-6 * dir.y ** 4); // 1 - cosine of the angle by which the shadow of a tree 15 m high grows by 4 cm
    this.cascades.forEach((c, i) => {
      c.age++; this.c.copy(focus); const far = focus.distanceTo(c.center) / c.half, turned = 1 - c.dir.dot(dir), jump = c.age > 1e8 || far > 0.3 || turned > 1e-4; if (jump) c.again = 4; else if (c.again) c.again--;
      if (jump || c.again || (budget > 0 && (far > 0.1 || (c.age > 3 && turned > tip) || (c.age > 20 && c.still) || c.age > 400))) { budget--; this.move(c, dir); }
      this.c.copy(focus).applyMatrix4(this.matrix(c.light)); if (i) { this.v.z = this.c.x; this.v.w = this.c.y; } else { this.v.x = this.c.x; this.v.y = this.c.y; }
    });
    G.uEmNear.value.copy(this.v); const m = this.movers!; m.age++; if (m.age > 1e8 || this.frame % 45 === 0 || this.comers !== CAST.comers) { this.comers = CAST.comers; this.collect(); }
    this.c.copy(focus).addScaledVector(this.f, MOVERS * AHEAD); if (m.age >= (focus.distanceTo(m.at) > 0.02 ? 1 : 2)) { m.at.copy(focus); m.age = 0; this.snap(m.light, MOVERS, dir); m.light.shadow.needsUpdate = true; }
  }
  /** World to place in the shadow map, as it will be drawn with the light where it is now. */
  private matrix(light: THREE.DirectionalLight): THREE.Matrix4 { const s = light.shadow; if (s.needsUpdate) s.updateMatrices(light); return s.matrix; }
  private move(c: Cascade, dir: THREE.Vector3): void { this.snap(c.light, c.half, dir); c.center.copy(this.c); c.dir.copy(dir); c.age = 0; c.still = 0; const s = c.light.shadow; s.needsUpdate = true; s.updateMatrices(c.light); }
  /** Puts the light over this.c, moved by whole texels only: the edges of the shadows stand still. When the sun moves on, the grid of texels turns round this point and not round the middle of the campus, or all edges would crawl. */
  private snap(light: THREE.DirectionalLight, half: number, dir: THREE.Vector3): void {
    const c = this.c, texel = (2 * half) / light.shadow.mapSize.x, g = (light.userData.grid ??= { x: this.x.clone(), y: this.y.clone(), u: 0, v: 0 }) as { x: THREE.Vector3; y: THREE.Vector3; u: number; v: number };
    let u = c.dot(this.x), v = c.dot(this.y); g.u += u - c.dot(g.x); g.v += v - c.dot(g.y); g.u -= Math.round(g.u / texel) * texel; g.v -= Math.round(g.v / texel) * texel; g.x.copy(this.x); g.y.copy(this.y);
    u -= g.u; v -= g.v; c.addScaledVector(this.x, Math.round(u / texel) * texel - u).addScaledVector(this.y, Math.round(v / texel) * texel - v); this.aim(light, c, dir);
  }
  private aim(light: THREE.DirectionalLight, at: THREE.Vector3, dir: THREE.Vector3): void { light.position.copy(at).addScaledVector(dir, 350); light.target.position.copy(at); light.updateMatrixWorld(); light.target.updateMatrixWorld(); }

  private collect(): void { const l = this.movers!.list; l.length = 0; this.scene.traverse((o) => { if (o.castShadow && (o as THREE.Mesh).isMesh && (MOVING.test(o.name) || goes(o))) l.push(o); }); }
  /** Seen, and still a part of the scene: in another quality the crowd may have been changed for a new one since the last look round, and the lists of the old one know nobody any more. */
  private shown(o: THREE.Object3D | null): boolean { for (; o; o = o.parent) { if (!o.visible) return false; if (o === this.scene) return true; } return false; }
  /** Just before three draws the shadow maps. */
  private before(draw: typeof this.renderer.shadowMap.render, lights: THREE.Light[], camera: THREE.Camera): void {
    this.map.drawSolid(draw as unknown as Parameters<SunMap['drawSolid']>[0], camera); if (this.lent >= 0) { this.cascades[this.lent].light.shadow.needsUpdate = false; this.lamps.draw(draw as unknown as Parameters<LampShadows['draw']>[0], camera); } const m = this.movers; if (!this.keep || !m) return;
    if (this.cascades.some((c) => c.light.shadow.needsUpdate)) { // standing things alone, and in still air: leaves that were caught in a gust would jump with every new map
      const w = G.uEmWind.value, z = w.z; w.z = 0; flushShared(); for (const o of m.list) o.castShadow = false; try { draw(lights, this.scene, camera); } finally { for (const o of m.list) o.castShadow = true; w.z = z; flushShared(); }
    }
    if (m.light.shadow.needsUpdate) { const r = m.root as { children: THREE.Object3D[] }; r.children = m.list.filter((o) => this.shown(o)); draw([m.light], m.root as THREE.Scene, camera); r.children = []; }
  }
}
