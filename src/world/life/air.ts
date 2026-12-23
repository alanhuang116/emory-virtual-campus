import * as THREE from 'three';
import { EM_PARS, G } from '../../render/globals.ts';
import type { LifeData } from './data.ts';
import type { Habitat } from './habitat.ts';
import { clamp, cos, ease1, len2, len3, sin, smooth, wrap } from './num.ts';

/** Tiles of the atlas, in the order of the shader. */
const TILES = ['swallowtail', 'fritillary', 'sulphur', 'moth_body', 'bee'] as const, BODY = 3, BEE = 4, TAU = Math.PI * 2;
/** Numbers of one board: a corner, how it looks | first edge, how solid it is | second edge, share of the sun | tint of the picture, or light of its own, share of the sky | place in the atlas; for spots −1 … 1. */
const W = 20, WING = 0, BUG = 1, GNAT = 2, MOTH = 3, SPARK = 4;
/** Most of each; the arrays are made for this. */
const FLIES = 6, BEES = 10, MOVING = FLIES * 3 + BEES, SWARMS = 3, SWARM = 70, SPARKS = 520, BOX = 64, LAMPS = 4, SWIRL = 12, MOTHS = LAMPS * SWIRL, /** fireflies that flash at the same moment, at most */ ALIGHT = 130, ROOM = MOVING + MOTHS + SWARMS * SWARM + ALIGHT;

/** Butterflies: tile, tint, metres from tip to tip, beats a second, speed, share of gliding, and how common each is in spring, summer and autumn. */
interface Wing { tile: number; tint: [number, number, number]; span: number; hz: number; v: number; glide: number; when: [number, number, number] }
const KINDS: Wing[] = [
  { tile: 0, tint: [1, 1, 1], span: 0.105, hz: 6, v: 2.3, glide: 0.45, when: [4, 5, 1.5] },
  { tile: 1, tint: [1, 1, 1], span: 0.078, hz: 8.5, v: 2.1, glide: 0.3, when: [0.5, 3, 4] },
  { tile: 2, tint: [0.90, 0.80, 0.115], span: 0.066, hz: 9.5, v: 2.5, glide: 0.08, when: [2, 2.5, 5] },
  { tile: 2, tint: [0.92, 0.92, 0.84], span: 0.049, hz: 10.5, v: 1.7, glide: 0.05, when: [4, 1.5, 0.5] },
];

/**
 * The card only draws boards that were laid out here. With the movement of every kind in the shader the visitor waited for this program as long as for a fully lit wall:
 * the compiler writes out all four of them, and whatever they call, again and again. Few of these animals are there at a time, and most fireflies are dark.
 */
const VERT = /* glsl */ `
precision highp sampler3D;
${EM_PARS}
in vec4 aO, aX, aY, aC, aT; out vec2 vUv; out vec4 vCol; out vec3 vHaze; flat out float vK;
void main() {
	vec3 at = aO.xyz + 0.5 * ( aX.xyz + aY.xyz ); vec4 vis = emVisCoeffs( at ); vec2 q = position.xy;
	// the sky as it falls on something small that lies more or less level; sun and sky already know their shares
	vec3 light = uEmSunColor * ( emCloudShadow( at ) * aY.w ) + ( uEmSH[ 0 ] + uEmSH[ 1 ] * 0.5 ) * ( ( vis.x + 0.5 * vis.z + 0.2 ) * aC.w );
	vCol = vec4( aO.w < ${BUG + 0.5} ? light * aC.rgb : light + aC.rgb, aX.w ); vHaze = uEmFogColor * ( 1.0 - exp( - uEmFog.x * distance( at, cameraPosition ) ) );
	vK = aO.w; vUv = aT.xy + q * aT.zw; gl_Position = projectionMatrix * viewMatrix * vec4( aO.xyz + aX.xyz * q.x + aY.xyz * q.y, 1.0 );
}`;
const FRAG = /* glsl */ `
uniform sampler2D uAtlas; in vec2 vUv; in vec4 vCol; in vec3 vHaze; flat in float vK; out vec4 o;
void main() {
	float r = dot( vUv, vUv ), e = max( 1.0 - r, 0.0 ), a; vec4 t = texture( uAtlas, vUv ); vec3 c = vCol.rgb;
	if ( vK < ${BUG + 0.5} ) { c *= t.rgb; a = vK < ${WING + 0.5} ? smoothstep( 0.12, 0.7, t.a ) : t.a; }
	else a = e * ( vK < ${GNAT + 0.5} ? 1.0 : vK < ${MOTH + 0.5} ? exp( - r * 2.6 ) : e * ( exp( - r * 34.0 ) * 5.0 + exp( - r * 7.0 ) * 0.55 ) ); // soft all the way: next to a lamp anything harder turns into a white chip
	a *= vCol.a; if ( a < 0.004 ) discard; o = vec4( ( c + vHaze ) * a, min( a, vK > ${MOTH + 0.5} ? 0.7 : 1.0 ) ); // a firefly is light, not matter: the lowered alpha only tells the temporal filter to believe this frame
}`;

/** A butterfly or a bee. */
class Fly {
  /** 0 not there, 1 in the air, 2 sitting */ state = 0; kind = 0; x = 0; y = 0; z = 0; a = 0; pitch = 0; v = 0; vy = 0; tx = 0; ty = 0; tz = 0; down = false; /** where it belongs for a while */ hx = 0; hz = 0; t = 0; wait = 0; veer = 0; rise = 0; ph = 0; glide = false; flap = 0; age = 0; life = 0; lit = 1; lamp = 1; look = 0; size = 1; leave = false; vx = 0; vz = 0;
}

/**
 * What flies and is smaller than a bird: butterflies and bees over lawns and beds on warm days, midges dancing in the low sun, moths about the lamps, fireflies at dusk in June and July.
 * One draw of small boards, only of those that can be seen at the moment.
 */
export class Air {
  readonly mesh: THREE.Mesh; readonly flies = Array.from({ length: FLIES }, () => new Fly()); readonly bees = Array.from({ length: BEES }, () => new Fly());
  /** wanted at most, set by the quality tier */ limit = { flies: 4, bees: 6, gnats: 40, sparks: 320, moths: 7 };
  private buf = new Float32Array(ROOM * W); private n = 0; private ib: THREE.InstancedInterleavedBuffer; private geo = new THREE.InstancedBufferGeometry(); private range = { start: 0, count: 0 }; private size: number[] = TILES.map(() => 0); private uniforms;
  /** place of each tile in the atlas; its height by its width, and where the wing is fastened */ private tile = new Float32Array(TILES.length * 4); private root = new Float32Array(TILES.length * 2); /** three numbers of chance for each moth, midge and firefly */ private dice: Float32Array;
  private spawnT = 0; private beeT = 0; private swarmT = 0; private swarms = Array.from({ length: SWARMS }, () => new THREE.Vector4(0, 0, 0, 0)); private full = new Float64Array(SWARMS); private lamps = Array.from({ length: LAMPS }, () => new THREE.Vector4(0, 0, 0, 0)); /** which lamp, −1 none */ private lit = new Int32Array(LAMPS).fill(-1); private lampT = 0;
  /** share of the fireflies that flash */ private spark = 0; /** where each of them flashed last: x, z, ground (NaN: a street) */ private spots = new Float32Array(SPARKS * 3).fill(1e9); private eyeX = 0; private eyeY = 0; private eyeZ = 0; /** size of a pixel at a metre */ private pix = 0.0012; private toSun = G.uEmSunDir.value;
  constructor(readonly hab: Habitat) {
    this.dice = Float32Array.from({ length: (MOTHS + SWARMS * SWARM + SPARKS) * 3 }, () => hab.rnd()); const g = this.geo; g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    this.ib = new THREE.InstancedInterleavedBuffer(this.buf, W); this.ib.setUsage(THREE.DynamicDrawUsage); ['aO', 'aX', 'aY', 'aC', 'aT'].forEach((k, i) => { g.setAttribute(k, new THREE.InterleavedBufferAttribute(this.ib, 4, i * 4)); }); g.instanceCount = 1; /* one without size, for the program's sake */ this.uniforms = { uAtlas: { value: null as THREE.Texture | null } };
    const m = new THREE.ShaderMaterial({ name: 'life-air', glslVersion: THREE.GLSL3, uniforms: { ...G, ...this.uniforms }, vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor });
    this.mesh = new THREE.Mesh(g, m); this.mesh.name = 'life-air'; this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.mesh.renderOrder = 2; this.mesh.raycast = () => {};
  }
  fill(data: LifeData): void {
    const [aw, ah] = data.meta.atlas, I = data.meta.insects; this.size = TILES.map((k) => I[k][4]); this.uniforms.uAtlas.value = data.atlas; TILES.forEach((k, i) => { const t = I[k]; this.tile.set([t[0] / aw, t[1] / ah, t[2] / aw, t[3] / ah], i * 4); this.root.set([t[3] / t[2], t[5]], i * 2); });
  }
  /** Lamps with moths. */
  get lamplit(): number { let n = 0; for (const l of this.lamps) if (l.w > 0) n++; return n; }
  /** How many there are of each: butterflies, bees, swarms of midges, share of fireflies that flash. */
  get census(): [number, number, number, number] { let a = 0, b = 0, c = 0; for (const f of this.flies) if (f.state) a++; for (const f of this.bees) if (f.state) b++; for (const s of this.swarms) if (s.w > 0) c++; return [a, b, c, this.spark]; }
  renew(): void { for (const f of this.flies) f.state = 0; for (const f of this.bees) f.state = 0; for (let i = 0; i < SWARMS; i++) { this.swarms[i].w = 0; this.full[i] = 0; } for (let i = 0; i < LAMPS; i++) { this.lamps[i].w = 0; this.lit[i] = -1; } this.lampT = 0; this.spawnT = this.beeT = this.swarmT = 0; }

  update(dt: number): void {
    const H = this.hab, env = H.ctx.env, el = env.sunElevation * 57.3, L = this.limit, calm = 1 - smooth((env.wind.length() - 4.5) / 5), dry = 1 - clamp(env.rain * 4 + env.snowfall * 4, 0, 1), sunny = H.warm * smooth((el - 3) / 6) * calm * dry, c = H.ctx.camera; this.n = 0; this.eyeX = H.cx; this.eyeY = H.cy; this.eyeZ = H.cz; this.pix = (2 * Math.tan((c.fov * Math.PI) / 360)) / Math.max(400, H.ctx.renderer.domElement.height || 900);
    // butterflies and bees
    if ((this.spawnT -= dt) < 0) { this.spawnT = 0.35; const want = Math.round(L.flies * sunny); let n = 0, free: Fly | null = null; for (const f of this.flies) if (f.state) n++; else free ??= f; if (free && n < want) this.arrive(free, false); }
    if ((this.beeT -= dt) < 0) { this.beeT = 0.4; const want = Math.round(L.bees * sunny * (env.season === 'autumn' ? 0.7 : 1)); let n = 0, free: Fly | null = null; for (const f of this.bees) if (f.state) n++; else free ??= f; if (free && n < want) this.arrive(free, true); }
    for (const f of this.flies) if (f.state) { this.flutter(f, dt, sunny); if (f.state) this.drawFly(f); }
    for (const f of this.bees) if (f.state) { this.buzz(f, dt, sunny); if (f.state) this.body(f, BEE, this.size[BEE] * f.size * smooth(f.age / 0.5), 0); }
    // midges, where the low sun shines past the visitor's head onto a lawn
    const low = H.warm > 0.3 && dry > 0.5 ? smooth((15 - el) / 5) * smooth((el + 0.5) / 1.5) * calm * (1 - smooth((env.cloudCover - 0.55) * 4)) : 0;
    for (let i = 0; i < SWARMS; i++) { const s = this.swarms[i], d = len2(s.x - H.fx, s.z - H.fz), aim = low > 0.25 && this.full[i] > 0 && d < 26 ? L.gnats / SWARM : 0; s.w += clamp(aim - s.w, -dt * 0.35, dt * 0.35); if (s.w <= 0) this.full[i] = 0; else this.dance(i); }
    if ((this.swarmT -= dt) < 0) { this.swarmT = 0.5; if (low > 0.25) for (let i = 0; i < (L.gnats > 30 ? SWARMS : 2); i++) if (!this.full[i]) { this.gather(i); break; } }
    // fireflies: from the middle of May to the middle of August, most around midsummer, only in the hour after sunset
    const day = env.dayOfYear, spark = smooth((day - 138) / 22) * (1 - smooth((day - 200) / 26)) * (H.dusk * smooth((-el - 1.5) / 3) + 0.14 * smooth((-el - 8) / 6)) * dry * calm; this.spark = Math.min(1, spark) * (L.sparks / SPARKS); if (this.spark > 0) this.flash();
    this.lure(dt, smooth((day - 112) / 35) * (1 - smooth((day - 262) / 32)) * smooth((-el - 4) / 5) * dry * calm); for (let i = 0; i < LAMPS; i++) if (this.lamps[i].w > 0) this.swirl(i);
    this.mesh.visible = this.n > 0; this.geo.instanceCount = this.n; if (this.n) { const u = this.ib.updateRanges; this.range.count = this.n * W; if (!u.length) u.push(this.range); this.ib.needsUpdate = true; }
  }
  /** Moths belong to the lamps nearest to the visitor; as one falls behind, they appear at another. */
  private lure(dt: number, on: number): void {
    const H = this.hab, L = H.spots.lamps, V = this.lamps; let free = -1; for (let i = 0; i < LAMPS; i++) { const v = V[i], j = this.lit[i]; if (j < 0) { free = i; continue; } const aim = on > 0.05 && len2(v.x - H.fx, v.z - H.fz) < 34 ? (on * this.limit.moths * (0.3 + 0.7 * wrap01(j * 0.0618))) / SWIRL : 0; v.w += clamp(aim - v.w, -dt * 0.5, dt * 0.5); if (v.w <= 0 && !aim) { v.w = 0; this.lit[i] = -1; } }
    if (on > 0.05 && free >= 0 && (this.lampT -= dt) < 0) { this.lampT = 0.5; let best = -1, d2 = 28 * 28; for (let k = 0; k < L.length; k += 3) { const e = (L[k] - H.fx) ** 2 + (L[k + 2] - H.fz) ** 2; if (e < d2 && !this.lit.includes(k)) { d2 = e; best = k; } } if (best >= 0) { this.lit[free] = best; V[free].set(L[best], L[best + 1], L[best + 2], 0.001); } }
  }
  /** Something for the eye in a beam of evening sun: 5 to 13 m off, within 50 degrees of the sun. */
  private gather(i: number): void {
    const H = this.hab, l = H.ctx.env.lightDir, a = Math.atan2(l.x, l.z) + (H.rnd() + H.rnd() - 1) * 0.9, d = H.between(4.5, 13), x = H.fx + sin(a) * d, z = H.fz + cos(a) * d, y = H.height(x, z) + H.between(1.45, 2.1); if (!H.soft(x, z) || H.shade(x, y, z) || l.y < 0.005) return; for (let k = 0; k < SWARMS; k++) if (this.full[k] && len2(this.swarms[k].x - x, this.swarms[k].z - z) < 3.5) return;
    if (!H.may(4) || H.ray(x, y, z, l.x, l.y, l.z, 70)) return; this.swarms[i].set(x, y, z, 0.001); this.full[i] = 1;
  }
  /** One comes from somewhere: beds are tried first, then lawns in the sun. */
  private arrive(f: Fly, bee: boolean): void {
    const H = this.hab, W2 = H.ctx.world; for (let i = 0; i < 6; i++) {
      const a = Math.atan2(H.gx, H.gz) + (H.rnd() + H.rnd() - 1) * 1.9, d = bee ? H.between(2.5, 12) : H.between(7, 19), x = H.fx + sin(a) * d, z = H.fz + cos(a) * d, s = W2.surfaceAt(x, z); if (i < 4 ? s !== 'mulch' : !H.soft(x, z)) continue; const y = H.height(x, z); if (Math.abs(y - H.fy) > 5 || H.shade(x, y + 0.5, z)) continue;
      const e = H.ctx.env, k = e.season === 'summer' ? 1 : e.season === 'autumn' ? 2 : 0; f.kind = 0; if (!bee) { let sum = 0; for (const q of KINDS) sum += q.when[k]; let r = H.rnd() * sum; for (let j = 0; j < KINDS.length; j++) if ((r -= KINDS[j].when[k]) < 0) { f.kind = j; break; } }
      if (H.trunks.near(x, z, 0.9, NEAR)) continue; f.hx = x; f.hz = z; f.x = x + H.between(-1, 1); f.z = z + H.between(-1, 1); const g = H.height(f.x, f.z); if (Math.abs(g - y) > 0.5) continue; f.y = g + (bee ? H.between(0.2, 0.7) : H.between(0.6, 1.8)); f.a = H.rnd() * TAU; f.tx = f.x; f.ty = f.y; f.tz = f.z;
      if (!bee && H.fresh < 2 && H.sees(f.x, f.y, f.z, 0.3)) { // in plain view nobody comes out of thin air: it flies in from the side
        const b = Math.atan2(H.gx, H.gz) + (H.rnd() < 0.5 ? -1 : 1) * H.between(1, 1.4), r = H.between(5, 11), u = H.cx + sin(b) * r, v = H.cz + cos(b) * r, g = H.height(u, v); if (Math.abs(g - y) > 3 || H.sees(u, g + 1.2, v, 0.3) || !H.may(3) || H.hits(u, g + 1.2, v, f.tx, f.ty, f.tz)) return; f.x = u; f.y = g + 1.2; f.z = v; f.a = Math.atan2(f.tx - u, f.tz - v);
      }
      f.state = 1; f.t = f.wait = 0; f.v = f.vy = f.vx = f.vz = 0; f.age = 0; f.life = H.between(35, 110); f.down = f.leave = false; f.lit = f.lamp = 1; f.look = 0; f.ph = H.rnd(); f.size = H.between(0.88, 1.1); return;
    }
  }
  /** In the sun or not? The crowns are asked for nothing, walls now and then. */
  private sun(f: Fly, dt: number): void { const H = this.hab, l = H.ctx.env.lightDir; if ((f.look -= dt) < 0) { f.look = H.between(0.4, 0.8); f.lamp = H.shade(f.x, f.y, f.z) ? 0.12 : l.y > 0.02 && H.may(4) && H.ray(f.x, f.y + 0.03, f.z, l.x, l.y, l.z, 60) ? 0 : 1; } f.lit += (f.lamp - f.lit) * ease1(dt * 6); }

  private flutter(f: Fly, dt: number, sunny: number): void {
    const H = this.hab, K = KINDS[f.kind], dv = len2(f.x - H.px, f.z - H.pz); f.age += dt; this.sun(f, dt); if (dv > 34 && !H.sees(f.x, f.y, f.z, 0.2)) { f.state = 0; return; } if (f.age > f.life || sunny < 0.12) f.leave = true;
    const near = dv < (H.speed > 0.3 ? 1.9 : 0.8) || H.passer(f.x, f.z, 1.1) >= 0;
    if (f.state === 2) { // sitting: wings closed over the back, opened to the sun now and then
      f.wait -= dt; f.t += dt; const u = f.t * 0.42 + f.ph, w = u - Math.floor(u), open = w < 0.5 ? sin(w * TAU) : 0; f.flap += (1.47 - 1.25 * open * open - f.flap) * ease1(dt * 9); f.pitch += (0.18 - f.pitch) * ease1(dt * 8); if (f.wait < 0 || near || f.leave) { f.state = 1; f.t = 0; f.vy = 0.9; f.v = 0.5; f.down = false; this.aim(f, near); } return;
    }
    const dx = f.tx - f.x, dz = f.tz - f.z, d = len2(dx, dz); if (near && f.t > 0.2 && !f.leave) this.aim(f, true); f.t -= dt;
    if (f.t < 0) { f.t = H.between(0.16, 0.5); f.veer = d > 0.7 ? (H.rnd() + H.rnd() - 1) * 1.7 : 0; f.rise = f.down && d < 1 ? 0 : H.between(-0.5, 0.55); f.glide = !f.down && H.rnd() < K.glide; this.feel(f, Math.atan2(dx, dz) + f.veer); }
    const turn = wrap(Math.atan2(dx, dz) + f.veer - f.a); f.a += clamp(turn, -8 * dt, 8 * dt); const v = K.v * (0.45 + 0.55 * Math.max(0, cos(turn))) * (d < 0.8 ? clamp(d / 0.8, 0.14, 1) : 1) * (f.leave ? 1.25 : 1); f.v += (v - f.v) * ease1(dt * 4);
    // every stroke lifts the light body a little, in between it sinks: that is what makes a butterfly dance
    f.ph += dt * K.hz * (f.glide ? 0.12 : f.vy > 0.2 ? 1.12 : 0.92); const beat = f.ph * TAU, want = clamp((f.ty - f.y) * 2.2 + f.rise * (d > 0.6 ? 1 : 0.2), -1.1, 1.3); f.vy += (want - f.vy) * ease1(dt * 5); f.x += sin(f.a) * f.v * dt; f.z += cos(f.a) * f.v * dt; f.y += f.vy * dt; const g = H.height(f.x, f.z) + 0.03; if (g - f.y > 0.25) { /* a bank: back, and another goal */ f.x -= sin(f.a) * f.v * dt; f.z -= cos(f.a) * f.v * dt; f.a = wrap(f.a + 2.4); f.v *= 0.4; f.hx = f.x; f.hz = f.z; f.y = Math.max(f.y, H.height(f.x, f.z) + 0.03); this.aim(f, false); } else if (f.y < g) f.y = g; const aim = f.glide ? 0.30 + 0.06 * sin(beat) : 0.32 + 1.02 * cos(beat); f.flap += (aim - f.flap) * ease1(dt * 60); f.pitch += (0.22 + clamp(f.vy * 0.25, -0.2, 0.3) - f.pitch) * ease1(dt * 6);
    if (f.down && d < 0.10 && f.y - f.ty < 0.05) { f.state = 2; f.wait = H.between(4, 13); f.t = 0; f.ph = H.rnd(); f.y = f.ty; f.v = 0; return; } if (d < 0.35 && !f.down) { if (f.leave) { if (!H.sees(f.x, f.y, f.z, 0.2) || dv > 26) { f.state = 0; return; } } this.aim(f, false); }
  }
  /** A wall ahead: turns round and flies along it, away from it. */
  private feel(f: Fly, dir: number): void {
    const H = this.hab; if (!H.may(3)) return; const far = 0.35 + f.v * 0.5, h = H.ray(f.x, f.y + 0.03, f.z, sin(dir), 0, cos(dir), far); if (!h || Math.abs(h.normal.y) > 0.8) return; let nx = h.normal.x, nz = h.normal.z; const l = len2(nx, nz) || 1, s = (nx * sin(dir) + nz * cos(dir) > 0 ? -1 : 1) / l; nx *= s; nz *= s; const side = nz * sin(dir) - nx * cos(dir) > 0 ? 1 : -1, r = H.between(1.2, 2.2);
    f.veer = 0; f.tx = f.x + nx * r + nz * side * r; f.tz = f.z + nz * r - nx * side * r; f.ty = Math.max(f.y, H.height(f.tx, f.tz) + 0.4); f.down = false; const a = Math.atan2(f.tx - f.x, f.tz - f.z); if (h.distance < 0.35) f.a = wrap(f.a + clamp(wrap(a - f.a), -1.5, 1.5));
  }
  /** Next goal: a place to sit, a turn over the bed, or away from the visitor. */
  private aim(f: Fly, scared: boolean): void {
    const H = this.hab; if (!H.may(3)) return; const a = scared || f.leave ? Math.atan2(f.x - H.px, f.z - H.pz) + H.between(-0.8, 0.8) : H.rnd() * TAU, r = f.leave ? H.between(8, 14) : scared ? H.between(3, 6) : 3.4 * Math.sqrt(H.rnd()), x = scared || f.leave ? f.x + sin(a) * r : f.hx + sin(a) * r, z = scared || f.leave ? f.z + cos(a) * r : f.hz + cos(a) * r, soft = H.soft(x, z), g = H.height(x, z), down = !scared && !f.leave && soft && H.rnd() < 0.42, y = down ? g + (H.ctx.world.surfaceAt(x, z) === 'grass' ? 0.055 : 0.028) : g + (f.leave ? H.between(2.5, 5) : scared ? H.between(1, 2.2) : H.between(0.35, 1.7));
    if (H.trunks.near(x, z, 0.5, NEAR) || H.earth(f.x, f.y + 0.06, f.z, x, y + 0.08, z) || H.hits(f.x, f.y + 0.06, f.z, x, y + 0.08, z)) return; if (scared) { f.hx = x; f.hz = z; } f.tx = x; f.ty = y; f.tz = z; f.down = down;
  }
  /** A bee hangs in front of something, then darts to the next. */
  private buzz(f: Fly, dt: number, sunny: number): void {
    const H = this.hab, dv = len2(f.x - H.px, f.z - H.pz); f.age += dt; this.sun(f, dt); if (dv > 15 && (dv > 22 || !H.sees(f.x, f.y, f.z, 0.1)) || (f.leave && dv > 11)) { f.state = 0; return; } if (f.age > f.life || sunny < 0.12) f.leave = true;
    if ((f.wait -= dt) < 0) { const far = f.leave || H.rnd() < 0.14, a = H.rnd() * TAU, r = far ? H.between(2, 4.5) : H.between(0.12, 0.8), x = (far ? f.x : f.tx) + sin(a) * r, z = (far ? f.z : f.tz) + cos(a) * r, y = H.height(x, z) + (f.leave ? 2.5 : H.between(0.07, 0.42)); if (H.soft(x, z) && !H.trunks.near(x, z, 0.4, NEAR) && !H.earth(f.x, f.y + 0.06, f.z, x, y + 0.06, z) && H.may(4) && !H.hits(f.x, f.y, f.z, x + sin(a) * 0.15, y, z + cos(a) * 0.15) && len2(x - H.px, z - H.pz) > 0.7) { f.tx = x; f.ty = y; f.tz = z; f.wait = H.between(0.5, 3.2); } else f.wait = 0.1; }
    f.t += dt; const j = 0.018, k = 34, c = 9.5, ax = (f.tx + j * sin(f.t * 9 + f.ph * 9) - f.x) * k - f.vx * c, az = (f.tz + j * sin(f.t * 7.7 + f.ph * 5) - f.z) * k - f.vz * c, ay = (f.ty + j * sin(f.t * 8.3) - f.y) * k - f.vy * c, m = Math.min(1, 16 / (Math.sqrt(ax * ax + ay * ay + az * az) + 1e-6)); f.vx += ax * m * dt; f.vy += ay * m * dt; f.vz += az * m * dt; const fast = 3.6 / Math.max(3.6, Math.sqrt(f.vx * f.vx + f.vy * f.vy + f.vz * f.vz)); f.vx *= fast; f.vy *= fast; f.vz *= fast; f.x += f.vx * dt; f.y += f.vy * dt; f.z += f.vz * dt; const sp = len2(f.vx, f.vz); if (sp > 0.12) f.a += wrap(Math.atan2(f.vx, f.vz) - f.a) * ease1(dt * 14); else f.a += 0.7 * sin(f.t * 1.3 + f.ph * 7) * dt; f.pitch += (0.16 - clamp(sp * 0.12, 0, 0.3) - f.pitch) * ease1(dt * 8); const g = H.height(f.x, f.z) + 0.03; if (g - f.y > 0.25) { f.x -= f.vx * dt; f.z -= f.vz * dt; f.vx *= -0.5; f.vz *= -0.5; f.y = Math.max(f.y, H.height(f.x, f.z) + 0.03); f.tx = f.x; f.tz = f.z; f.ty = f.y + 0.3; } else if (f.y < g) f.y = g;
  }
  // ---- laying out the boards: the corner at 0, 0, what one gets for going along each edge, and the light that falls on it -------------------------------
  private board(look: number, x: number, y: number, z: number, ax: number, ay: number, az: number, bx: number, by: number, bz: number, solid: number, sun: number, sky: number, r: number, g: number, b: number): number {
    const B = this.buf, o = this.n * W; if (this.n >= ROOM) return 0; this.n++; B[o] = x; B[o + 1] = y; B[o + 2] = z; B[o + 3] = look; B[o + 4] = ax; B[o + 5] = ay; B[o + 6] = az; B[o + 7] = solid; B[o + 8] = bx; B[o + 9] = by; B[o + 10] = bz; B[o + 11] = sun; B[o + 12] = r; B[o + 13] = g; B[o + 14] = b; B[o + 15] = sky; B[o + 16] = B[o + 17] = -1; B[o + 18] = B[o + 19] = 2; return o;
  }
  private picture(o: number, tile: number, under: boolean): void { const B = this.buf, T = this.tile, t = tile * 4; B[o + 16] = T[t] + (under ? T[t + 2] + 8 / 2048 : 0); B[o + 17] = T[t + 1]; B[o + 18] = T[t + 2]; B[o + 19] = T[t + 3]; }
  /** Two wings and, between them, a body. Thin as they are, wings let a good part of the light through. */
  private drawFly(f: Fly): void {
    const K = KINDS[f.kind], grow = smooth(f.age / 0.7), s = (K.span / 2) * f.size * grow, bob = f.state === 1 && !f.glide ? 0.012 * sin(f.ph * TAU + 0.6) : 0, sy = sin(f.a), cy = cos(f.a), sp = sin(f.pitch), cp = cos(f.pitch), hx = sy * cp, hy = sp, hz = cy * cp, ux = -sp * sy, uy = cp, uz = -sp * cy, sf = sin(f.flap), cf = cos(f.flap), long = this.root[K.tile * 2] * s, at = this.root[K.tile * 2 + 1] * s, y = f.y + bob, L = this.toSun, T = K.tint;
    for (let m = 1; m > -2; m -= 2) {
      const wx = cy * m * cf + ux * sf, wy = uy * sf, wz = -sy * m * cf + uz * sf; let nx = ux * cf - cy * m * sf, ny = uy * cf, nz = uz * cf + sy * m * sf; const under = nx * (this.eyeX - f.x) + ny * (this.eyeY - y) + nz * (this.eyeZ - f.z) < 0; if (under) { nx = -nx; ny = -ny; nz = -nz; }
      const l = nx * L.x + ny * L.y + nz * L.z, o = this.board(WING, f.x - wx * 0.02 * s + hx * at, y - wy * 0.02 * s + hy * at, f.z - wz * 0.02 * s + hz * at, wx * s, wy * s, wz * s, -hx * long, -hy * long, -hz * long, 1, 0.29 * f.lit * Math.max(l, -0.42 * l), 0.39, T[0], T[1], T[2]); this.picture(o, K.tile, under);
    }
    this.body(f, BODY, this.size[BODY] * (K.span / 0.095) * f.size * grow, bob);
  }
  /** Its picture turns about the long axis to face the eye. */
  private body(f: Fly, tile: number, s: number, bob: number): void {
    const cp = cos(f.pitch), hx = sin(f.a) * cp, hy = sin(f.pitch), hz = cos(f.a) * cp, y = f.y + bob, ex = this.eyeX - f.x, ey = this.eyeY - y, ez = this.eyeZ - f.z, L = this.toSun, wide = this.root[tile * 2] * s, at = this.root[tile * 2 + 1] * s; let nx = ey * hz - ez * hy, ny = ez * hx - ex * hz, nz = ex * hy - ey * hx; const l = (ny < 0 ? -1 : 1) / Math.max(len3(nx, ny, nz), 1e-6); nx *= l; ny *= l; nz *= l;
    const o = this.board(BUG, f.x - hx * at + nx * 0.42 * wide, y - hy * at + ny * 0.42 * wide, f.z - hz * at + nz * 0.42 * wide, hx * s, hy * s, hz * s, -nx * wide, -ny * wide, -nz * wide, 1, 0.318 * f.lit * (0.35 + 0.4 * Math.max(nx * L.x + ny * L.y + nz * L.z, 0)), 0.31, 1, 1, 1); this.picture(o, tile, false);
  }
  /** the axes of the last `face`, how far away it is, and how long the direction `u` looks from here */ private rx = 0; private ry = 0; private rz = 0; private tx = 0; private ty = 0; private tz = 0; private far = 1; private len = 0; private vx = 0; private vy = 0; private vz = 0;
  /** A spot at x, y, z faces the eye; u points up in it. */
  private face(x: number, y: number, z: number, ux: number, uy: number, uz: number): void {
    let vx = x - this.eyeX, vy = y - this.eyeY, vz = z - this.eyeZ; const d = (this.far = Math.max(len3(vx, vy, vz), 1e-4)); vx /= d; vy /= d; vz /= d; let rx = vy * uz - vz * uy, ry = vz * ux - vx * uz, rz = vx * uy - vy * ux; const l = (this.len = Math.max(len3(rx, ry, rz), 1e-5)); rx /= l; ry /= l; rz /= l;
    this.rx = rx; this.ry = ry; this.rz = rz; this.tx = ry * vz - rz * vy; this.ty = rz * vx - rx * vz; this.tz = rx * vy - ry * vx; this.vx = vx; this.vy = vy; this.vz = vz;
  }
  private spot(look: number, x: number, y: number, z: number, w: number, h: number, solid: number, sun: number, sky: number, r: number, g: number, b: number): void { const { rx, ry, rz, tx, ty, tz } = this; this.board(look, x - rx * w - tx * h, y - ry * w - ty * h, z - rz * w - tz * h, rx * w * 2, ry * w * 2, rz * w * 2, tx * h * 2, ty * h * 2, tz * h * 2, solid, sun, sky, r, g, b); }

  /** Midges: loops of their own, and the whole dance bobs. Wings and hairs glow when the low sun stands behind them, otherwise they are dark specks. */
  private dance(i: number): void {
    const S = this.swarms[i], D = this.dice, L = this.toSun, t = this.hab.now, sway = 0.16 * sin(t * 0.7);
    for (let j = 0, k = (MOTHS + i * SWARM) * 3; j < SWARM; j++, k += 3) {
      const share = (j + 0.5) / SWARM; if (share > S.w) break; const a = D[k], b = D[k + 1], c = D[k + 2], p = 1.1 + 2.3 * b, q = 1.1 + 2.3 * c, r = 1.1 + 2.3 * a, wide = 0.55 + 0.75 * c;
      const x = S.x + (sin(t * p + a * 40) * 0.42 + sin(t * q * 2.7 + c * 40) * 0.16) * wide, y = S.y + (1.5 * sin(t * q + b * 40) * 0.42 + 1.3 * sin(t * r * 3.3 + a * 40) * 0.16) * wide + sway * sin(t * 2.6 + a * 1.4), z = S.z + (sin(t * r + c * 40) * 0.42 + sin(t * p * 2.9 + b * 40) * 0.16) * wide;
      this.face(x, y, z, 0, 1, 0); const d = this.far, real = 0.0021, w = Math.max(real, this.pix * d * 0.95); let f = Math.max(this.vx * L.x + this.vy * L.y + this.vz * L.z, 0); f *= f; f *= f;
      this.spot(GNAT, x, y, z, w * 1.4, w * 1.4, Math.min(1, 1.25 * Math.min(1, (2.6 * real * real) / (w * w) + 0.12) * smooth((d - 0.5) / 0.7) * smooth((S.w - share + 0.1) / 0.25)), (0.04 + 0.3 * f + 0.75 * f * f * f) * (0.3 + 1.1 * c * c), 0.055, 0, 0, 0);
    }
  }
  private mx = 0; private my = 0; private mz = 0;
  /** A moth about its lamp: loops that never close, in towards the light and out again. */
  private loop(a: number, b: number, c: number, t: number): void { const w = c * c, far = 0.23 + (0.1 + 0.55 * w) * (0.5 + 0.5 * sin(t * (0.5 + 0.7 * a) + a * 43)) + 0.035 * sin(t * 9 + b * 43), h = (a < 0.5 ? 1 : -1) * (t * (2.2 + 1.8 * b) * (1.15 - 0.62 * w) + 0.8 * sin(t * 1.3 + c * 43)) + b * 43; this.mx = sin(h) * far; this.my = (0.1 + 0.32 * b) * sin(t * (1.6 + 1.9 * c) + c * 43) + 0.06 * sin(t * 7.3 + a * 43); this.mz = cos(h) * far; }
  /** Moths: pale spots smeared along their way, bright close to the lamp. */
  private swirl(i: number): void {
    const S = this.lamps[i], D = this.dice, t = this.hab.now, C = G.uEmLampColor.value, lamp = G.uEmNight.value * 0.12;
    for (let j = 0, k = i * SWIRL * 3; j < SWIRL; j++, k += 3) {
      if ((j + 0.5) / SWIRL > S.w) break; const a = D[k], b = D[k + 1], c = D[k + 2]; this.loop(a, b, c, t - 0.012); const ox = this.mx, oy = this.my, oz = this.mz; this.loop(a, b, c, t); const { mx, my, mz } = this, x = S.x + mx, y = S.y + my, z = S.z + mz; this.face(x, y, z, mx - ox, my - oy, mz - oz);
      const d = this.far, s = wrap01(b * 7.3), real = 0.0055 + 0.0065 * s * s, w = Math.max(real, this.pix * d * 1.15), l2 = Math.max(mx * mx + my * my + mz * mz, 1e-4), g = lamp * Math.min(15 / l2, 9) * (0.55 - (0.45 * (mx * this.vx + my * this.vy + mz * this.vz)) / Math.sqrt(l2));
      this.spot(MOTH, x, y, z, w * (0.55 + 0.45 * Math.abs(sin(t * 57 + a * 90))), w + 0.5 * this.len, ((Math.min(1, (1.6 * real * real) / (w * w)) * w) / (w + 0.35 * this.len)) * smooth((d - 0.4) / 0.6), 0, 0.11, C.r * g, C.g * g, C.b * g);   // wings beat too fast to be seen, only their flicker is left
    }
  }
  /** Fireflies: dark for five seconds, then a flash of half a second while they swoop up. Over lawns and beds, not over streets and roofs. */
  private flash(): void {
    const H = this.hab, D = this.dice, P = this.spots, t = H.now, n = Math.min(SPARKS, Math.ceil(this.spark * SPARKS)), h2 = BOX / 2;
    for (let i = 0, k = (MOTHS + SWARMS * SWARM) * 3; i < n; i++, k += 3) {
      const a = D[k], b = D[k + 1], c = D[k + 2], T = 5 + 1.7 * a, q = t / T + b, id = Math.floor(q), u = (q - id) * T; if (u > 0.78) continue;
      // each has a place of its own in a square that repeats, so that wherever the visitor goes some are round him
      const px = wrap01(a * 91.7 + c * 13.3) * BOX + 2 * sin(t * 0.11 + a * 30) - this.eyeX + h2, pz = wrap01(b * 77.3 + c * 31.9) * BOX + 2 * sin(t * 0.09 + c * 30) - this.eyeZ + h2, x = this.eyeX + px - Math.floor(px / BOX) * BOX - h2, z = this.eyeZ + pz - Math.floor(pz / BOX) * BOX - h2; if ((x - this.eyeX) * H.gx + (z - this.eyeZ) * H.gz < -3) continue;
      const o = i * 3; if (Math.abs(P[o] - x) + Math.abs(P[o + 1] - z) > 0.5) { P[o] = x; P[o + 1] = z; P[o + 2] = H.soft(x, z) ? H.height(x, z) : NaN; } const ground = P[o + 2]; if (!(ground > -1e8)) continue;
      const g = smooth(u / 0.14) * smooth((0.78 - u) / 0.36), v = u / 0.78, way = TAU * wrap01(c * 7 + id * 0.38), fx = x + sin(way) * 0.34 * v, fy = ground + 0.45 + 1.1 * c * c + 0.6 * a + 0.42 * v * v - 0.1 * sin(v * Math.PI), fz = z + cos(way) * 0.34 * v; this.face(fx, fy, fz, 0, 1, 0);
      const d = this.far, w = Math.max(0.042, this.pix * d * 5), e = g * 0.75 * Math.min(1, 0.0022 / (w * w) + 0.16); this.spot(SPARK, fx, fy, fz, w, w, g * smooth((d - 1.2) / 1.8), 0, 0, 0.6 * e, e, 0.1 * e);
    }
  }
  dispose(): void { this.geo.dispose(); (this.mesh.material as THREE.Material).dispose(); }
}
const NEAR: number[] = [], wrap01 = (x: number): number => x - Math.floor(x);
