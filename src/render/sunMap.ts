import * as THREE from 'three';
import type { QualityTier } from '../core/types.ts';
import { colorTarget, depthOnly, easeBlend, passMaterial } from '../sky/pass.ts';
import { COMMON, PAD } from '../world/vegetation/shaders.ts';
import { CAST, EM_PARS, G, LAYER_SHADOW_PROXY } from './globals.ts';
import { rehearsal } from './share.ts';

/**
 * Sun and shade of the whole campus in one picture, computed on the graphics card whenever the sun has moved on.
 *
 * The campus is drawn from straight above, once: buildings and ground as a picture of heights, crowns as top, bottom and thickness. From every texel (0.7 to 1.4 m)
 * a ray then walks over these pictures towards the sun. The map is made of 16 x 16 fields; a few of them are computed in a frame, the nearest first, and none while the
 * sun stands still. A new field is computed beside the map and passes into it softly, so that nobody sees the shade jump. Nothing has to be downloaded, and the shade
 * always fits the models, whatever hour, season or tree the visitor sees.
 *
 *   r  share of the sun that arrives on the ground, buildings and crowns together
 *   g  height above the ground up to which something solid hides the sun: (h + 4) / 64
 *   b  share that the crowns let through 7 m above the ground
 *   a  the same at 16 m
 *
 * emSunFar() in globals.ts reads it, for everything that lies beyond the shadow maps around the visitor.
 */
const LEVELS = [0.4, 7, 16] as const, FIELDS = 16, BATCH = 8, /** rows of the picture where new fields wait, eight fields each, and how many frames they take to pass into the map */ ROWS = 4, FADE = 20;
const TEXELS: Record<QualityTier, number> = { mini: 1024, low: 1536, medium: 1536, high: 2048, ultra: 2048 }, /** the picture of the crowns */ CROWNS: Record<QualityTier, number> = { mini: 768, low: 1024, medium: 1024, high: 1024, ultra: 1024 };
/** Longest walk of a ray, in steps: about 300 m. */
const STEPS: Record<QualityTier, number> = { mini: 100, low: 116, medium: 132, high: 132, ultra: 132 };
/** Fields computed in a frame while the sun moves on, and after a jump in time. */
const PACE: Record<QualityTier, [number, number]> = { mini: [2, 4], low: [3, 8], medium: [4, 8], high: [8, 16], ultra: [8, 16] };
/** Heights in the picture of the solid things: the highest that is seen, and the range below it. */
const TOP = 140, DEPTH = 190;
/** A field is computed again when the sun has moved so far that the shadow of a tree 15 m high has moved by about a metre, half a degree at most. As 1 - cosine of the angle. */
const stale = (y: number): number => { const a = Math.min(0.0087, Math.max(0.001, 0.066 * y * y)); return a * a * 0.5; }, JUMP = 1 - Math.cos((3 * Math.PI) / 180);

/** What the map needs to know about the trees. PlantField has all of it. */
export interface CrownSource { count: number; table: THREE.DataTexture; shared: Record<string, THREE.IUniform>; /** `version` counts up with every new set of tree pictures. */ impostors: { pending: boolean; uA: THREE.IUniform; version?: number }; /** Numbers of the trees in a box. */ within?(x0: number, z0: number, x1: number, z1: number): Uint32Array; kit: { models: { kind: string; H: number; R: number; groups: number[] }[] } }
type Draw = (lights: THREE.Light[], scene: THREE.Object3D, camera: THREE.Camera) => void;

const TILE = 32, COLS = 8, f = (x: number): string => x.toFixed(1);
/** Top and 1 - bottom of the crowns of all tree models, both relative to 1.15 H, put together from their groups of leaves. A little wider than the leaves really are, so that there is a height wherever there is a leaf. */
const SHAPE_VERT = /* glsl */ `precision highp float; in vec4 aGroup, aModel; uniform vec2 uAtlas; out vec2 vQ; flat out vec4 vGroup, vModel;
void main() {
	vec2 q = vec2( gl_VertexID & 1, ( gl_VertexID >> 1 ) & 1 ) * 2.0 - 1.0, at = clamp( ( aGroup.xz + q * aGroup.w * 1.3 ) / ( 1.2 * aModel.y ), - 0.97, 0.97 );
	vQ = ( at * 1.2 * aModel.y - aGroup.xz ) / ( aGroup.w * 1.3 ); vGroup = aGroup; vModel = aModel; vec2 p = ( vec2( mod( aModel.x, ${f(COLS)} ), floor( aModel.x / ${f(COLS)} ) ) + at * 0.5 + 0.5 ) * ${f(TILE)} / uAtlas; gl_Position = vec4( p * 2.0 - 1.0, 0.0, 1.0 );
}`;
const SHAPE_FRAG = /* glsl */ `in vec2 vQ; flat in vec4 vGroup, vModel;
void main() { float c = 1.0 - dot( vQ, vQ ); if ( c <= 0.0 ) discard; c = sqrt( c ) * vGroup.w * 0.75; float k = 1.0 / ( 1.15 * vModel.z ); outColor = vec4( ( vGroup.y + c ) * k, 1.0 - max( vGroup.y - c, 0.0 ) * k, 1.0, 1.0 ); }`;

/**
 * Every tree of the campus from above, in its size and turned as it stands: heights of top and bottom in steps of half a metre, in blue the share of a texel's width that the trunk fills, and in alpha how much the crown takes from a ray that falls straight down.
 * That comes from the picture of the tree that the distance is drawn with (impostor.ts), with the leaves and the gaps of this season: a share g of gaps lets g of the light through.
 */
const CROWN_VERT = /* glsl */ `
#define EM_CORE
#include <common>
${EM_PARS} ${COMMON} in uint aTree; uniform vec2 uAtlas; uniform float uWidth; out vec2 vUv, vPic; out vec3 vStem; flat out vec4 vFoot, vLift, vCell;
void main() {
	loadPlant( int( aTree ) ); vec2 q = vec2( gl_VertexID & 1, ( gl_VertexID >> 1 ) & 1 ) * 2.0 - 1.0, p = q * ( 0.94 * 1.2 * P.m0.w ); float cell = float( P.model ); vec4 at = texelFetch( tModel, ivec2( 2, P.model ), 0 ), box = texelFetch( tModel, ivec2( 3, P.model ), 0 );
	vUv = ( vec2( mod( cell, ${f(COLS)} ), floor( cell / ${f(COLS)} ) ) + q * 0.47 + 0.5 ) * ${f(TILE)} / uAtlas; vPic = 0.5 + vec2( p.x, - p.y ) / ( 2.0 * at.z * ${PAD.toFixed(3)} ); vCell = vec4( at.x + 4.0 * box.x, at.y, box.xw );
	vFoot = vec4( P.pos.y, P.sc.y, P.m0.z, 0.0 ); vLift = vec4( P.yb, P.yt, min( P.k0, 1.0 ), P.k1 ); vec3 w = P.pos + turn( vec3( p.x, 0.0, p.y ) * P.sc.x );
	vec2 size = uEmBounceBox.zw * uWidth; vStem = vec3( ( w.xz - P.pos.xz ) * size, P.m1.w * sqrt( P.sc.x * P.sc.y ) * 1.1 * size.x ); gl_Position = vec4( ( w.xz - uEmBounceBox.xy ) * uEmBounceBox.zw * 2.0 - 1.0, 0.0, 1.0 );
}`;
const CROWN_FRAG = /* glsl */ `uniform sampler2D tShape, tImpA; in vec2 vUv, vPic; in vec3 vStem; flat in vec4 vFoot, vLift, vCell; out vec4 outColor;
float height( float y ) { y *= 1.15 * vFoot.z; return vFoot.x + vFoot.y * ( vLift.y + ( y - vLift.x ) * ( y < vLift.x ? vLift.z : vLift.w ) ); }
void main() {
	vec4 s = textureLod( tShape, vUv, 0.0 ); if ( s.b < 0.5 ) discard; vec2 dx = dFdx( vPic ) * 0.25, dy = dFdy( vPic ) * 0.25; float leaf = 0.0;
	for ( int i = 0; i < 16; i ++ ) { vec2 q = vPic + dx * ( float( i & 3 ) - 1.5 ) + dy * ( float( i >> 2 ) - 1.5 ), e = abs( q - 0.5 ); if ( max( e.x, e.y ) < 0.49 ) leaf += textureLod( tImpA, vCell.xy + q * vCell.zw, 1.0 ).a; }
	outColor = vec4( vec2( height( s.r / s.b ) + 30.0, 98.0 - height( 1.0 - s.g / s.b ) ) / 128.0, min( vStem.z, 0.9 ) * max( 1.0 - abs( vStem.x ), 0.0 ) * max( 1.0 - abs( vStem.y ), 0.0 ), - log( 1.0 - 0.98 * leaf / 16.0 ) / 4.0 );
}`;

/** One square per field. uField: its place in the map and in the picture where new fields wait; uEase 1: from there into the map, 0: into the waiting picture. */
const MARCH_VERT = /* glsl */ `precision highp float; uniform vec4 uField[ ${BATCH} ]; uniform float uTexels, uEase; flat out vec2 vShift;
void main() {
	vec2 q = vec2( gl_VertexID & 1, ( gl_VertexID >> 1 ) & 1 ); vec4 a = uField[ gl_InstanceID ]; vShift = ( a.xy - a.zw ) * ( uTexels / ${f(FIELDS)} ); if ( uEase > 0.5 ) vShift = - vShift;
	gl_Position = vec4( ( uEase > 0.5 ? ( a.xy + q ) / ${f(FIELDS)} : ( a.zw + q ) / vec2( ${f(BATCH)}, ${f(ROWS)} ) ) * 2.0 - 1.0, 0.0, 1.0 );
}`;
const EASE_FRAG = /* glsl */ `uniform sampler2D tFresh; flat in vec2 vShift; void main() { outColor = texelFetch( tFresh, ivec2( gl_FragCoord.xy + vShift ), 0 ); }`;
/** The walk towards the sun. */
const MARCH_FRAG = /* glsl */ `
uniform sampler2D tSolid, tCrown, tGround; uniform vec3 uL; uniform vec4 uMap, uLand; uniform int uSteps; flat in vec2 vShift;
// uMap: texels, metres per texel, 1 if there are crowns, texels of the crown picture per texel; uLand: ground offset and scale as in uEmVisGround, height above which nothing stands
float solid( ivec2 p ) { int n = int( uMap.x ); return p.x < 0 || p.y < 0 || p.x >= n || p.y >= n ? - 1e3 : ${f(TOP)} - ${f(DEPTH)} * texelFetch( tSolid, ivec2( p.x, n - 1 - p.y ), 0 ).r; }
void main() {
	vec2 at = gl_FragCoord.xy + vShift; float land = textureLod( tGround, at / uMap.x, 0.0 ).a * uLand.y + uLand.x, own = solid( ivec2( at ) ), run = max( length( uL.xz ), 1e-3 ), rise = max( uL.y / run, 0.02 );
	vec2 dir = uL.xz / run; float along = max( abs( dir.x ), abs( dir.y ) ); vec2 go = dir / along; bool east = abs( dir.x ) >= abs( dir.y ); ivec2 side = east ? ivec2( 0, 1 ) : ivec2( 1, 0 );
	float unit = uMap.y / along, slant = sqrt( 1.0 + rise * rise ) * unit, spread = 0.0093 * ( 1.0 + rise * rise ), lit = 1.0, high = - 1e3, k = 0.0; bool away = own < land + 1.5; // away: the ray has left the building over which it starts
	float foot = away ? max( land, own + 0.35 ) : land; vec3 from = vec3( foot + ${f(LEVELS[0])}, land + ${f(LEVELS[1])}, land + ${f(LEVELS[2])} ), od = vec3( 0.0 );
	for ( int i = 0; i < 160; i ++ ) {
		float w = max( 1.0, floor( k * 0.03 ) ); k += w; float t = k * unit, y = t * rise; vec2 p = at + go * k; if ( i >= uSteps || foot + y > uLand.z || p.x < 0.0 || p.y < 0.0 || p.x > uMap.x || p.y > uMap.x ) break;
		// two texels side by side, compared one by one and then mixed: edges stay straight and soft
		vec2 m = east ? vec2( p.x, p.y - 0.5 ) : vec2( p.x - 0.5, p.y ); ivec2 a = ivec2( floor( m ) ); float f = east ? fract( m.y ) : fract( m.x ); vec2 h = vec2( solid( a ), solid( a + side ) );
		if ( ! away ) { // its own walls do not count on the sunny side, where the ray gets out at once: the foot of a sunny wall is bright
			if ( max( h.x, h.y ) < own - 1.5 ) away = true; else { if ( k > 3.0 ) lit = 0.0; vec2 more = mix( vec2( - 1e3 ), h - y, step( own + 0.75, h ) ); high = max( high, mix( more.x, more.y, f ) ); }
		}
		if ( away ) { vec2 l = clamp( ( from.x + y - h ) / ( 0.5 + spread * t ) + 0.5, 0.0, 1.0 ); lit = min( lit, mix( l.x, l.y, f ) ); high = max( high, mix( h.x, h.y, f ) - y ); }
		if ( uMap.z > 0.5 ) {
			vec4 c = textureLod( tCrown, p / uMap.x, max( 0.0, log2( w * uMap.w ) ) );
			if ( c.a > 0.004 ) {
				float top = c.r * 128.0 - 30.0, low = 98.0 - c.g * 128.0; vec3 r = from + y; if ( c.b > 0.01 ) od -= 0.25 * log( 1.0 - c.b ) * w * uMap.w * clamp( ( low - r ) * 0.6 + 0.5, 0.0, 1.0 );
				od += c.a / max( top - low, 1.5 ) * w * slant * clamp( ( top - r ) * 0.6 + 0.5, 0.0, 1.0 ) * clamp( ( r - low ) * 0.6 + 0.5, 0.0, 1.0 );
			}
		}
	}
	vec3 T = exp( - 4.0 * od ); vec2 e = min( at, uMap.x - at ) - 0.5; // sunny along the rim: beyond the map its last texel counts
	outColor = mix( vec4( 1.0, 0.0, 1.0, 1.0 ), clamp( vec4( lit * T.x, ( high - land + 4.0 ) / 64.0, T.y, T.z ), 0.0, 1.0 ), smoothstep( 0.0, 0.02, min( e.x, e.y ) / uMap.x ) );
}`;

export class SunMap {
  /** Set by the vegetation as soon as the trees are known; without it only buildings and hills cast shadows. */
  static plants: CrownSource | null = null;
  /** The heights of buildings, bridges and ground once they are drawn, and where a point lies in them: z beyond the value found means that something is at least a metre above it. */
  static readonly roofs = { tex: null as THREE.Texture | null, mat: new THREE.Matrix4() };
  /** Fields computed in the last frame, for the measuring tools. */ work = 0; /** Fields that show an older sun. */ left = 0;

  private n = 0; private steps = 100; private map: THREE.WebGLRenderTarget | null = null; private solid: THREE.WebGLRenderTarget | null = null; private crown: THREE.WebGLRenderTarget | null = null; private shape: THREE.WebGLRenderTarget | null = null; private fresh: THREE.WebGLRenderTarget | null = null; private field = new Float32Array(BATCH * 4);
  private march: THREE.Mesh<THREE.InstancedBufferGeometry, THREE.RawShaderMaterial>; private ease: THREE.Mesh<THREE.InstancedBufferGeometry, THREE.RawShaderMaterial>; private pace: [number, number] = [8, 8]; private light = new THREE.DirectionalLight(); private root = new THREE.Object3D(); private stage = new THREE.Scene(); private flat = new THREE.Camera(); private col = new THREE.Color();
  private trees: THREE.Mesh<THREE.InstancedBufferGeometry> | null = null; /** The shapes of the crowns, until they have been drawn. */ private forms: THREE.Mesh | null = null; private known: CrownSource | null = null; private count = 0; private pictures = 0; private found: THREE.Object3D[] = []; private solids: THREE.Object3D[] = []; private season = new THREE.Vector4(-9); private age = 0; /** For every field the direction of the sun that it shows. */ private done = new Float64Array(FIELDS * FIELDS * 3); private seen = new THREE.Vector3(9, 9, 9);
  /** The waiting rows: their fields, how many, and how far each has passed into the map (-1: free). */ private rows = Array.from({ length: ROWS }, () => ({ fields: new Uint8Array(BATCH), n: 0, step: -1 })); private busy = new Uint8Array(FIELDS * FIELDS);
  private wants = { solid: true, crown: true }; private width = { value: 0 };

  constructor(private renderer: THREE.WebGLRenderer, private scene: THREE.Scene, tier: QualityTier) {
    this.march = new THREE.Mesh(SunMap.quad(), passMaterial('sun-march', MARCH_FRAG, { tSolid: { value: null }, tCrown: { value: null }, tGround: G.uEmBounceTex, uField: { value: this.field }, uTexels: { value: 0 }, uEase: { value: 0 }, uL: { value: new THREE.Vector3() }, uMap: { value: new THREE.Vector4() }, uLand: { value: new THREE.Vector4() }, uSteps: { value: 0 } }, { vertexShader: MARCH_VERT, side: THREE.DoubleSide }));
    this.ease = new THREE.Mesh(SunMap.quad(), passMaterial('sun-map-ease', EASE_FRAG, { tFresh: { value: null }, uField: { value: this.field }, uTexels: { value: 0 }, uEase: { value: 1 } }, { vertexShader: MARCH_VERT, side: THREE.DoubleSide })); easeBlend(this.ease.material);
    this.march.frustumCulled = this.ease.frustumCulled = false; this.stage.matrixWorldAutoUpdate = false; const l = this.light, s = l.shadow, cam = s.camera; l.castShadow = true; l.name = 'sun-map-above'; s.autoUpdate = false; cam.up.set(0, 0, -1); cam.near = 1; cam.far = DEPTH + 1; cam.layers.set(LAYER_SHADOW_PROXY); this.setQuality(tier);
  }
  private static quad(): THREE.InstancedBufferGeometry { const g = new THREE.InstancedBufferGeometry(); g.setIndex([0, 1, 2, 2, 1, 3]); return g; }
  setQuality(tier: QualityTier): void {
    this.steps = STEPS[tier]; this.pace = PACE[tier]; const n = TEXELS[tier]; if (this.crown?.width !== CROWNS[tier]) { this.crown?.dispose(); this.crown = colorTarget(CROWNS[tier], CROWNS[tier], { type: THREE.UnsignedByteType, minFilter: THREE.LinearMipmapNearestFilter, generateMipmaps: true }); this.width.value = CROWNS[tier]; this.wants.crown = true; } if (n === this.n) return; this.n = n; for (const t of [this.map, this.solid, this.fresh]) { t?.depthTexture?.dispose(); t?.dispose(); }
    this.map = colorTarget(n, n, { type: THREE.UnsignedByteType }); this.fresh = colorTarget((n / FIELDS) * BATCH, (n / FIELDS) * ROWS, { type: THREE.UnsignedByteType }); this.drop();
    SunMap.roofs.tex = null; this.solid = new THREE.WebGLRenderTarget(n, n, { format: THREE.RedFormat, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }); const z = (this.solid.depthTexture = new THREE.DepthTexture(n, n, THREE.UnsignedShortType)); z.minFilter = z.magFilter = THREE.NearestFilter; z.compareFunction = null; depthOnly(this.renderer, this.solid);
    this.light.shadow.mapSize.set(n, n); this.light.shadow.map = this.solid; this.wants.solid = this.wants.crown = true; G.uEmSunMap.value = this.map.texture; G.uEmSunMapOn.value.x = 0; this.show(null, this.map, 0xff00ff, 1); // sunny everywhere until it is known better
  }
  /** Starts all programs of the map, so that nobody waits for them when it is drawn for the first time. */
  compile(): void {
    this.meet(); const r = this.renderer, was = r.getRenderTarget(), l = this.stage.children; l.length = 0; l.push(this.march, this.ease); if (this.trees) l.push(this.trees); if (this.forms) l.push(this.forms); r.setRenderTarget(this.map); r.compile(this.stage, this.flat); r.setRenderTarget(was);
  }
  /** Draws one corner with every program of the map into a picture of the same kind, so that none is finished only when the trees arrive, see GameSystem.rehearse. */
  rehearse(): void {
    this.meet(); const t = colorTarget(4, 4, { type: THREE.UnsignedByteType }), on = rehearsal.on; rehearsal.on = true;
    try { for (const o of [this.march, this.ease, this.forms, this.trees]) if (o) this.show(o, t); } finally { rehearsal.on = on; t.dispose(); }
  }
  /** The trees may have arrived, or have become others. */
  private meet(): void {
    const p = SunMap.plants, old = this.trees; if (p === this.known && (!p || p.count === this.count)) return; const more = p === this.known; this.known = p; this.count = p?.count ?? 0; const ids = p ? this.among(p) : null;
    if (more && ids!.length === (old?.geometry.instanceCount ?? 0)) return; // plants come in several steps while the campus loads; these were shrubs
    if (more && old) { old.geometry.dispose(); old.geometry = SunMap.squares(ids!); } else { old?.geometry.dispose(); (old?.material as THREE.Material | undefined)?.dispose(); this.trees = p && ids!.length ? this.plant(p, ids!) : null; } this.wants.crown = true;
  }
  /** One square for each of these trees. */
  private static squares(ids: Uint32Array): THREE.InstancedBufferGeometry { const g = SunMap.quad(); g.setAttribute('aTree', new THREE.InstancedBufferAttribute(ids, 1)); g.instanceCount = ids.length; return g; }
  /** Numbers of the trees that stand on the map. */
  private among(p: CrownSource): Uint32Array {
    const b = G.uEmBounceBox.value, x1 = b.x + 1 / b.z, z1 = b.y + 1 / b.w; if (p.within) return p.within(b.x - 12, b.y - 12, x1 + 12, z1 + 12); const M = p.kit.models, t = p.table.image.data as unknown as Float32Array, l: number[] = [];
    for (let i = 0, o = 0; i < p.count; i++, o += 8) { const x = t[o], z = t[o + 2]; if (x > b.x - 12 && x < x1 + 12 && z > b.y - 12 && z < z1 + 12 && M[Math.floor(t[o + 3])].kind === 'tree') l.push(i); } return Uint32Array.from(l);
  }
  /** Buildings, ground or trees have changed. */
  invalidate(): void { this.wants.solid = this.wants.crown = true; }
  /** The map does not answer for these any more: every field is computed anew. */
  private forget(): void { this.done.fill(0); this.seen.set(9, 9, 9); }
  private drop(): void { this.busy.fill(0); for (const r of this.rows) { r.n = 0; r.step = -1; } }

  private show(o: THREE.Mesh | null, to: THREE.WebGLRenderTarget, clear = -1, alpha = 0): void {
    const r = this.renderer, was = r.getRenderTarget(), face = r.getActiveCubeFace(), mip = r.getActiveMipmapLevel(), auto = r.autoClear, a = r.getClearAlpha(); r.getClearColor(this.col); r.autoClear = false; r.setRenderTarget(to);
    if (clear >= 0) { r.setClearColor(new THREE.Color().setHex(clear, THREE.LinearSRGBColorSpace), alpha); r.clear(true, false, false); r.setClearColor(this.col, a); } if (o) { this.stage.children.length = 0; this.stage.children.push(o); r.render(this.stage, this.flat); } r.setRenderTarget(was, face, mip); r.autoClear = auto;
  }
  /** What stands on the campus: found by the layer of the shadow proxies. The trees come from their own table, small things are left out. */
  private look(): void {
    const l = this.found; l.length = 0; this.scene.traverse((o) => { if (o.castShadow && o.layers.isEnabled(LAYER_SHADOW_PROXY) && !/^(plant|props)/.test(o.name)) l.push(o); }); if (l.length !== this.solids.length || l.some((o, i) => o !== this.solids[i])) { this.solids = l.slice(); this.wants.solid = true; }
    this.meet(); const v = this.known?.impostors.version ?? 0; if (v !== this.pictures) { this.pictures = v; this.wants.crown = true; }
    const s = G.uEmSeason.value, o = this.season; if (Math.abs(s.x - o.x) + Math.abs(s.y - o.y) + Math.abs(s.z - o.z) + Math.abs(s.w - o.w) > 0.03) { o.copy(s); this.wants.crown = true; } if (this.wants.crown) CAST.still++;
  }
  /** Buildings and ground from straight above. Called by the shadow renderer (sunShadows.ts), so that the proxies of every module work as they are. */
  drawSolid(draw: Draw, camera: THREE.Camera): void {
    if (!this.wants.solid || !this.solids.length || G.uEmVisGround.value.w < 0.5) return; const b = G.uEmBounceBox.value, w = 0.5 / b.z, d = 0.5 / b.w, l = this.light, cam = l.shadow.camera; cam.left = -w; cam.right = w; cam.top = d; cam.bottom = -d; cam.updateProjectionMatrix();
    l.position.set(b.x + w, TOP + 1, b.y + d); l.target.position.set(b.x + w, 0, b.y + d); l.updateMatrixWorld(); l.target.updateMatrixWorld(); l.shadow.needsUpdate = true; const r = this.root as { children: THREE.Object3D[] }; r.children = this.solids; draw([l], this.root, camera); r.children = []; this.wants.solid = false; this.forget();
    SunMap.roofs.tex = this.solid!.depthTexture; SunMap.roofs.mat.set(b.z, 0, 0, -b.x * b.z, 0, 0, -b.w, 1 + b.y * b.w, 0, -1 / DEPTH, 0, (TOP - 1) / DEPTH, 0, 0, 0, 1);
  }
  private drawCrowns(): void { this.wants.crown = false; if (this.forms) { this.show(this.forms, this.shape!, 0, 0); this.forms.geometry.dispose(); (this.forms.material as THREE.Material).dispose(); this.forms = null; } this.show(this.trees, this.crown!, 0, 0); this.forget(); }
  /** The shapes of the crowns, and one square for every tree that stands on the map. */
  private plant(p: CrownSource, ids: Uint32Array): THREE.Mesh<THREE.InstancedBufferGeometry> {
    const M = p.kit.models, atlas = new THREE.Vector2(COLS * TILE, Math.ceil(M.length / COLS) * TILE), group: number[] = [], model: number[] = [];
    M.forEach((m, i) => { if (m.kind === 'tree') for (let k = 0; k < m.groups.length; k += 4) { group.push(m.groups[k], m.groups[k + 1], m.groups[k + 2], m.groups[k + 3]); model.push(i, m.R, m.H, 0); } });
    const max = { blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquationAlpha: THREE.AddEquation, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor, transparent: true, side: THREE.DoubleSide, depthTest: false, depthWrite: false } as const;
    const g = SunMap.quad(); g.setAttribute('aGroup', new THREE.InstancedBufferAttribute(new Float32Array(group), 4)); g.setAttribute('aModel', new THREE.InstancedBufferAttribute(new Float32Array(model), 4)); g.instanceCount = group.length / 4;
    const s = new THREE.Mesh(g, passMaterial('sun-map-shapes', SHAPE_FRAG, { uAtlas: { value: atlas } }, { vertexShader: SHAPE_VERT, ...max })); s.frustumCulled = false; this.shape?.dispose(); this.shape = colorTarget(atlas.x, atlas.y, { type: THREE.UnsignedByteType }); this.forms = s;
    const m = new THREE.Mesh(SunMap.squares(ids), new THREE.ShaderMaterial({ name: 'sun-map-crowns', glslVersion: THREE.GLSL3, vertexShader: CROWN_VERT, fragmentShader: CROWN_FRAG, uniforms: { ...G, ...p.shared, tImpA: p.impostors.uA, tShape: { value: this.shape.texture }, uAtlas: { value: atlas }, uWidth: this.width, uEye: { value: new THREE.Vector4() }, uLod: { value: new THREE.Vector4(1, 0.5, 1e9, 1) }, uStep: { value: 0 }, uMotion: { value: 0 }, uWide: { value: 1 } }, ...max })); m.frustumCulled = false; return m;
  }

  /** Called every frame. The fields around (x, z) come first. */
  update(dir: THREE.Vector3, x: number, z: number): void {
    this.work = 0; const on = G.uEmSunMapOn.value; if (G.uEmVisGround.value.w < 0.5) { on.x = 0; return; } if (this.age++ % 40 === 0) this.look(); if (!this.solids.length || this.wants.solid) return; if (this.wants.crown && !this.known?.impostors.pending) this.drawCrowns();
    this.rows.forEach((r, i) => { if (r.step >= 0) this.pass(i, 1 / (FADE - r.step++)); }); const lim = stale(dir.y), first = on.x === 0; if (this.left === 0 && 1 - this.seen.dot(dir) < lim * 0.05 && this.seen.x < 2) return; this.seen.copy(dir);
    const A = this.done, b = G.uEmBounceBox.value, fx = (x - b.x) * b.z * FIELDS - 0.5, fz = (z - b.y) * b.w * FIELDS - 0.5; let n = 0, jump = first; for (let i = 0, o = 0; o < A.length; i++, o += 3) { const c = 1 - A[o] * dir.x - A[o + 1] * dir.y - A[o + 2] * dir.z; if (c > JUMP) { n++; jump = true; } else if (c > lim && !this.busy[i]) n++; } this.left = n; if (!n) return;
    if (jump) { // another hour, or the first time: at once
      this.drop(); for (let k = first ? 4 : Math.ceil(this.pace[1] / BATCH); k > 0 && this.pick(0, first ? BATCH : Math.min(BATCH, this.pace[1]), dir, lim, fx, fz); k--) { this.compute(0, 0, dir); this.pass(0, 1); } on.x = 1; return;
    }
    let row = this.rows.findIndex((r) => r.step < 0 && r.n > 0); if (row < 0) row = this.rows.findIndex((r) => r.step < 0); if (row < 0) return; const r = this.rows[row], from = r.n; // the row that is being filled, or a free one
    if (this.pick(row, Math.min(this.pace[0], BATCH - from), dir, lim, fx, fz)) this.compute(row, from, dir); if (r.n === BATCH || (r.n && !this.left)) r.step = 0;
  }
  /** Puts up to `want` fields into a row: near ones first, but no field falls far behind the sun. */
  private pick(row: number, want: number, dir: THREE.Vector3, lim: number, fx: number, fz: number): number {
    const r = this.rows[row], A = this.done; let k = 0;
    for (; k < want; k++) {
      let best = -1, score = 1e9; for (let i = 0, o = 0; o < A.length; i++, o += 3) { if (this.busy[i]) continue; const c = 1 - A[o] * dir.x - A[o + 1] * dir.y - A[o + 2] * dir.z; if (c <= lim) continue; const dx = (i % FIELDS) - fx, dz = ((i / FIELDS) | 0) - fz, s = Math.sqrt(dx * dx + dz * dz) - 3 * Math.min(8, Math.sqrt(c / lim)); if (s < score) { score = s; best = i; } }
      if (best < 0) break; r.fields[r.n++] = best; this.busy[best] = 1; A[best * 3] = dir.x; A[best * 3 + 1] = dir.y; A[best * 3 + 2] = dir.z; this.left--;
    }
    return k;
  }
  /** Places of the fields of a row, from the given one on, for the shaders. Returns how many. */
  private place(row: number, from = 0): number { const r = this.rows[row]; for (let i = from, o = 0; i < r.n; i++) { this.field[o++] = r.fields[i] % FIELDS; this.field[o++] = (r.fields[i] / FIELDS) | 0; this.field[o++] = i; this.field[o++] = row; } return r.n - from; }
  /** The walk towards the sun, into the waiting picture. */
  private compute(row: number, from: number, dir: THREE.Vector3): void {
    const u = this.march.material.uniforms, g = G.uEmVisGround.value, m = 1 / (G.uEmBounceBox.value.z * this.n), n = this.place(row, from); u.tSolid.value = this.solid!.depthTexture; u.tCrown.value = this.crown!.texture; (u.uL.value as THREE.Vector3).copy(dir); (u.uMap.value as THREE.Vector4).set(this.n, m, this.trees ? 1 : 0, this.crown!.width / this.n); (u.uLand.value as THREE.Vector4).set(g.x, g.y, 95, 0); u.uSteps.value = this.steps; u.uTexels.value = this.n;
    this.march.geometry.instanceCount = n; this.show(this.march, this.fresh!); this.work += n; G.uEmSunMapOn.value.y = m * 1.1;
  }
  /** Mixes a row into the map; with 1 it has arrived, and the row is free again. */
  private pass(row: number, k: number): void {
    const u = this.ease.material.uniforms, r = this.rows[row]; u.tFresh.value = this.fresh!.texture; u.uTexels.value = this.n; this.ease.material.blendAlpha = k; this.ease.geometry.instanceCount = this.place(row); this.show(this.ease, this.map!); if (k === 1) { for (let i = 0; i < r.n; i++) this.busy[r.fields[i]] = 0; r.n = 0; r.step = -1; }
  }
}
