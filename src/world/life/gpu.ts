import * as THREE from 'three';
import { EM_LENS_VERTEX, EM_PARS, EM_SHARED, G } from '../../render/globals.ts';
import { blanks, CLUSTER, RANGE, type LifeData } from './data.ts';

const W = 256;
/** Reads geometry, instance records and bone matrices from textures. Every instance is one cluster of triangles of one animal. */
const VERT = /* glsl */ `
uniform highp usampler2D uLVert; uniform highp usampler2D uLTri; uniform highp sampler2D uLState; uniform int uLList;
vec3 lPos, lNor; vec2 lUv; vec4 lCol; vec4 lRec; float lMat, lWet;
vec4 lState( int i ) { return texelFetch( uLState, ivec2( i & ${W - 1}, i >> 8 ), 0 ); }
vec4 lBytes( uint v ) { return vec4( v & 255u, ( v >> 8 ) & 255u, ( v >> 16 ) & 255u, v >> 24 ) / 255.0; }
void lifeVertex() {
	int rec = uLList + gl_InstanceID * 2; vec4 I = lState( rec ); lRec = lState( rec + 1 );
	int tri = int( I.x ) * ${CLUSTER} + gl_VertexID / 3, vi = int( texelFetch( uLTri, ivec2( tri & ${W - 1}, tri >> 8 ), 0 )[ gl_VertexID % 3 ] ) * 2, base = int( I.y );
	uvec4 a = texelFetch( uLVert, ivec2( vi & ${W - 1}, vi >> 8 ), 0 ), b = texelFetch( uLVert, ivec2( ( vi + 1 ) & ${W - 1}, vi >> 8 ), 0 );
	vec4 p = vec4( vec3( a.x & 65535u, a.x >> 16, a.y & 65535u ) * ${((2 * RANGE) / 65535).toExponential(8)} - ${RANGE.toFixed(3)}, 1.0 );
	lUv = vec2( a.y >> 16, a.z & 65535u ) / 65535.0; vec2 o = vec2( ( a.z >> 16 ) & 255u, a.z >> 24 ) / 127.5 - 1.0; vec3 n = vec3( o, 1.0 - abs( o.x ) - abs( o.y ) ); float t = max( - n.z, 0.0 ); n.xy += mix( vec2( t ), vec2( - t ), step( 0.0, n.xy ) );
	vec4 c = lBytes( a.w ); lCol = vec4( c.rgb * c.rgb * 2.0, c.a ); lMat = float( b.z & 255u ); lWet = I.z;
	vec4 r0, r1, r2, w = lBytes( b.y );
	ivec4 k = base + ivec4( ( uvec4( b.x ) >> uvec4( 0u, 8u, 16u, 24u ) ) & 255u ) * 3; // written out: a loop with a way out of it takes the compiler half as long again
	r0 = mat4( lState( k.x ), lState( k.y ), lState( k.z ), lState( k.w ) ) * w; r1 = mat4( lState( k.x + 1 ), lState( k.y + 1 ), lState( k.z + 1 ), lState( k.w + 1 ) ) * w; r2 = mat4( lState( k.x + 2 ), lState( k.y + 2 ), lState( k.z + 2 ), lState( k.w + 2 ) ) * w;
	lPos = vec3( dot( r0, p ), dot( r1, p ), dot( r2, p ) ); lNor = normalize( vec3( dot( r0.xyz, n ), dot( r1.xyz, n ), dot( r2.xyz, n ) ) + 1e-7 );
}`;

const VARY = /* glsl */ `
vary vec4 vLUv;   // place in the picture, wetness, share of what the haze lets through
vary vec4 vLCol;  // tint, share of the sky that is open
vary vec3 vLNor;
vary vec4 vLAt;   // from the eye to here; share of the sun that arrives by the map of the whole campus
vary vec3 vLAmb;  // light from the sky, the ground and lamps / PI
vary vec3 vLHigh; // what polished things mirror: the sky …
vary vec3 vLLow;  // … and the ground
vary vec4 vLHaze; // its light, shadow of the clouds
flat vary vec4 vLRec; flat vary float vLMat;
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	vary highp vec3 vLSh0; // places in the shadow maps
	#if NUM_DIR_LIGHT_SHADOWS > 1
		vary highp vec3 vLSh1;
	#endif
	#ifdef EM_MOVERS
		vary highp vec3 vLMv;
	#endif
#endif`;

/**
 * The light of the campus on something as small as a squirrel: whatever changes little from one corner of a triangle to the next is worked out there, with the formulas of the core.
 * The full lit program of three.js took three times as long to be built, and the visitor waits for that.
 */
const LIT_VERT = /* glsl */ `
#define EM_CORE
${EM_SHARED}${EM_LENS_VERTEX}precision highp sampler3D;
${EM_PARS}
${VERT}
${VARY.replace(/\bvary\b/g, 'out')}
void main() {
	lifeVertex(); vec3 p = lPos, n = lNor, sun = uEmSunDir; float thin = lMat == 4.0 || lMat == 9.0 ? 0.42 : lMat == 1.0 ? 0.21 : lMat == 6.0 ? 0.245 : 0.0;
	vec4 vis = emVisCoeffs( p + n * 0.6 ); float cloud = emCloudShadow( p );
	// as emAmbientIrradiance() has it; what shines through thin hair and feathers from behind makes the light that comes from all sides more even
	vec3 low = emBounceRadiance( p, vis ), m = n * ( ( 1.0 - thin ) / ( 1.0 + thin ) ); float v = emVis( vis, m );
	vLAmb = ( ( emSkyIrradiance( m ) * min( v / max( 0.5 + 0.5 * m.y, 0.08 ), 1.15 ) + low * ( 3.14159 * ( 1.0 - v ) ) ) * ( 1.0 + thin ) + emLampIrradiance( p ) * ( 0.6 + 0.4 * n.y ) ) * 0.31831;
	vLHigh = mix( low, uEmGroundSky, smoothstep( 0.05, 0.75, vis.x * 1.25 + vis.z ) ); vLLow = low; vLAt = vec4( p - cameraPosition, emSunFar( p, n ) );
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		vLSh0 = ( uEmCascade[ 0 ] * vec4( p + n * uEmCascadeFit[ 0 ].y, 1.0 ) ).xyz; vLSh0.z += uEmCascadeFit[ 0 ].x;
		#if NUM_DIR_LIGHT_SHADOWS > 1
			vLSh1 = ( uEmCascade[ 1 ] * vec4( p + n * uEmCascadeFit[ 1 ].y, 1.0 ) ).xyz; vLSh1.z += uEmCascadeFit[ 1 ].x;
		#endif
		#ifdef EM_MOVERS
			vLMv = ( uEmMoversXf * vec4( p + n * 0.04, 1.0 ) ).xyz; vLMv.z -= 0.00013;
		#endif
	#endif
	vec3 V = p - cameraPosition; float d = length( V ), x = V.y * uEmHaze.y, t = exp( uEmHaze.x * d * exp( x ) * ( 1.0 + 0.1667 * x * x ) ), g = max( dot( V, sun ) / max( d, 1e-4 ), 0.0 ); g *= g; g *= g; // emAtmosphere()
	vLHaze = vec4( ( uEmFogColor + uEmFogSun * ( g * 0.35 + g * g * g * 0.65 ) ) * ( 1.0 - t ), cloud );
	vLUv = vec4( lUv, uEmWeather.x * 0.7 * mix( 0.45, 1.0, smoothstep( - 0.1, 0.7, n.y ) ) * mix( 0.35, 1.0, emOpen( vis ) ), t ); vLCol = lCol; vLNor = n; vLRec = lRec; vLMat = lMat; gl_Position = projectionMatrix * ( viewMatrix * vec4( p, 1.0 ) );
}`;

const LIT_FRAG = /* glsl */ `
${EM_SHARED}uniform sampler2D uLAtlas; uniform sampler2D uLNormal; uniform float uLPhase; out vec4 o;
${VARY.replace(/\bvary\b/g, 'in')}
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	uniform highp sampler2DShadow directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS ];
	#ifdef EM_MOVERS
		uniform highp sampler2DShadow uEmMovers;
	#endif
	/** 0 well inside a shadow map round the visitor … 1 where the next one has taken over, see emRim(). */
	float lRim( vec2 c, vec2 at ) { vec2 d = abs( c - at ), o = abs( c - 0.5 ); return clamp( max( max( d.x, d.y ) * uEmRimAt.x + uEmRimAt.y, max( o.x, o.y ) * 400.0 - 194.0 ), 0.0, 1.0 ); }
#endif
/** Share of the sun: the maps round the visitor, each passes softly into the next, then the map of the whole campus; on small devices the shadows of moving things besides. All of them are read every time: an animal is small, and branches make the program long. */
float lifeSun() {
	float lit = vLAt.w;
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		#if NUM_DIR_LIGHT_SHADOWS > 1
			lit = mix( textureLod( directionalShadowMap[ 1 ], vLSh1, 0.0 ), lit, lRim( vLSh1.xy, uEmNear.zw ) );
		#endif
		lit = mix( textureLod( directionalShadowMap[ 0 ], vLSh0, 0.0 ), lit, lRim( vLSh0.xy, uEmNear.xy ) );
		#ifdef EM_MOVERS
			vec2 d = abs( vLMv.xy - 0.5 ); lit *= mix( textureLod( uEmMovers, vLMv, 0.0 ), 1.0, clamp( max( d.x, d.y ) * 11.1 - 4.44, 0.0, 1.0 ) );
		#endif
	#endif
	return lit * vLHaze.w;
}
float lDither() { return fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) + uLPhase ); }
void main() {
	int lm = int( vLMat + 0.5 ); bool lLock = lm == 9, lTail = lLock || lm == 4, lCard = lTail || lm == 1 || lm == 6, lRuns = vLRec.x < 0.95; float lFace = gl_FrontFacing ? 1.0 : - 1.0, lN = lDither(); vec2 uv = vLUv.xy;
	// another plumage lies beside the first, the lower side of a wing 64 px below the upper; the black and white hairs of a tail would flicker
	vec4 lTex = texture( uLAtlas, uv + vec2( lm == 5 || lm == 6 ? vLRec.w : 0.0, lm == 6 && ! gl_FrontFacing ? 0.0625 : 0.0 ), lm == 4 ? ( lRuns ? 1.8 : 0.7 ) : lLock ? ( lRuns ? 0.4 : 0.6 ) : lm == 1 && lRuns ? 1.6 : 0.0 );
	vec2 px = uv * vec2( textureSize( uLAtlas, 0 ) ), gx = dFdx( px ), gy = dFdy( px ); float lv = 0.5 * log2( max( max( dot( gx, gx ), dot( gy, gy ) ), 1e-6 ) ), k = mix( 1.0, 3.5, clamp( - lv * 0.5, 0.0, 1.0 ) );
	if ( lCard && ( lTex.a - 0.42 ) * k + 0.42 <= ( lRuns ? ( lTail ? 0.40 : 0.36 + lN * 0.22 ) : 0.04 + lN * 0.9 ) ) discard; // no grain on what moves: the temporal filter cannot average it
	if ( vLRec.y > 0.0 && lN < vLRec.y || vLRec.y < 0.0 && lN >= - vLRec.y ) discard;
	vec3 c = lTex.rgb * vLCol.rgb * ( lm == 2 || lm == 3 ? 1.0 : vLRec.z ), V = - normalize( vLAt.xyz ), N = normalize( vLNor + 1e-5 ), T0 = dFdx( vLAt.xyz ), T1 = dFdy( vLAt.xyz ); float ao = vLCol.a;
	if ( lTail ) { // what points at the eye shows only its grizzled outside; brown root, black band and pale tip are seen along the outline of the tail
		float at = lLock ? clamp( ( ao - 0.3 ) / 0.7, 0.0, 1.0 ) : 0.6, mid = lLock ? smoothstep( 0.18, 0.72, abs( dot( N, V ) ) ) : 1.0 - 0.62 * smoothstep( 0.30, 0.80, abs( dot( normalize( cross( T0, T1 ) ), V ) ) ); mid *= lRuns ? 0.84 : 0.72; float hair = clamp( dot( lTex.rgb, vec3( 2.0 ) ), 0.45, 1.5 );
		c = mix( c, vec3( 0.150, 0.118, 0.084 ) * ( lRuns ? 0.88 + 0.16 * at : 0.72 + 0.45 * at ) * mix( 1.0, hair, 0.4 ) * vLRec.z, mid ); ao = mix( ao, 0.88, mid );
	}
	if ( lm == 6 ) N *= lFace; if ( lLock ) N = normalize( N * ( dot( N, V ) < 0.0 ? - 0.6 : 0.6 ) + V * 0.55 + vec3( 0.0, 0.12, 0.0 ) ); // a plume scatters the light: its locks do not shade one by one
	float flat_ = N.y; vec2 nt = texture( uLNormal, uv ).ga * 2.0 - 1.0;
	if ( ! lCard && lm != 2 ) {
		vec2 s0 = dFdx( uv ), s1 = dFdy( uv ); vec3 c1 = cross( T1, N ), c0 = cross( N, T0 ), T = c1 * s0.x + c0 * s1.x, B = c1 * s0.y + c0 * s1.y; float d = max( dot( T, T ), dot( B, B ) );
		N = normalize( ( T * nt.x + B * nt.y ) * ( d == 0.0 ? 0.0 : inversesqrt( d ) ) * lFace + N * sqrt( max( 1.0 - dot( nt, nt ), 0.05 ) ) );
	}
	// barbs and hairs are not a closed surface: they swallow about half of what a smooth skin would reflect
	float rough = lm == 2 ? 0.05 : lm == 3 ? 0.44 : lm == 7 ? 0.45 : lm == 8 ? 0.46 : lm == 5 || lm == 6 ? 0.66 : 0.82, gloss = lm == 2 || lm == 3 || lm == 7 ? 1.0 : lm == 8 ? 0.42 : 0.55, thin = lTail ? 0.6 : lm == 1 ? 0.3 : lm == 6 ? 0.35 : 0.0;
	c *= 1.0 - 0.48 * vLUv.z * smoothstep( 0.35, 0.9, rough ); rough = mix( rough, mix( 0.22, 0.42, rough ), vLUv.z );
	vec3 L = uEmSunDir, H = normalize( L + V + 1e-4 ), sun = uEmSunColor * ( lifeSun() * mix( 1.0, ao, 0.5 ) ); float nl = dot( N, L ), on = max( nl, 0.0 ), nv = max( dot( N, V ), 0.001 ), nh = max( dot( N, H ), 0.0 ), a = rough * rough, q = nh * nh * ( a * a - 1.0 ) + 1.0;
	vec2 g = 1.0 - vec2( max( dot( L, H ), 0.0 ), nv ), f = g * g; f = f * f * g; float back = max( - nl, 0.0 ) * 0.7, through = max( - dot( V, L ), 0.0 ), R = 2.0 * dot( N, V ) * N.y - V.y; through *= through; back += 0.3 * through * through;
	vec3 lit = c * ( vLAmb * ( ao * ( 1.0 + 0.3 * ( N.y - flat_ ) ) ) + sun * ( 0.31831 * ( vec3( on ) + vec3( 1.08, 1.0, 0.86 ) * ( back * thin ) ) ) )
		+ sun * ( gloss * ( 0.04 + 0.96 * f.x ) * on * a * a / ( 12.566 * q * q * mix( 2.0 * on * nv, on + nv, a ) + 1e-4 ) )
		+ mix( vLLow, vLHigh, smoothstep( - 0.06 - rough, 0.06 + rough, R ) ) * ( gloss * ao * ( 0.04 + max( 0.96 - rough, 0.0 ) * f.y ) );
	o = vec4( min( max( lit * vLUv.w + vLHaze.rgb, 0.0 ), 40.0 ), vLRec.x );
}`;

export interface Drawn { model: number; lod: number; base: number }
/** Instance records of one pass: which cluster of which animal. */
class List { first: number; n = 0; max: number; constructor(first: number, max: number) { this.first = first; this.max = max; } }

/**
 * All animals of all kinds as one instanced draw without vertex attributes, plus one for their shadows.
 * The state texture holds, per bone, a 3 × 4 matrix in world space and, behind the bones, the two instance lists.
 * It exists before the animals are downloaded: until `fill` it draws one point without extent, so that the programs are built and used once behind the start page.
 */
export class Herd {
  readonly group = new THREE.Group(); readonly mesh: THREE.Mesh; readonly shadow: THREE.Mesh; readonly material: THREE.ShaderMaterial;
  /** World matrices, 12 floats per bone; write at `slot * 12`. */
  bones = new Float32Array(W * 4); private state!: THREE.DataTexture; private lists = { main: new List(0, 0), shadow: new List(0, 0) }; private data: Omit<LifeData, 'meta'> = blanks(); private used = 0; maxBones = 0; private first = { main: { value: 0 }, shadow: { value: 0 } };
  private uniforms; private geo: THREE.InstancedBufferGeometry; private shGeo: THREE.InstancedBufferGeometry;
  /** Triangles sent in the last frame, for the budget. */
  triangles = 0; shadowTriangles = 0;

  constructor() {
    this.makeState(1); const data = this.data; this.uniforms = { uLVert: { value: data.vert }, uLTri: { value: data.tri }, uLState: { value: this.state }, uLAtlas: { value: data.atlas }, uLNormal: { value: data.normal }, uLPhase: { value: 0 } };
    const geometry = (): THREE.InstancedBufferGeometry => { const g = new THREE.InstancedBufferGeometry(); g.setDrawRange(0, CLUSTER * 3); g.instanceCount = 1; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9); /* never read, but without it three.js falls back to flat shading */ g.setAttribute('normal', new THREE.InstancedBufferAttribute(new Float32Array(3), 3, false, 1e6)); return g; }; this.geo = geometry(); this.shGeo = geometry();
    const u = this.uniforms, first = this.first, m = (this.material = new THREE.ShaderMaterial({ name: 'life', glslVersion: THREE.GLSL3, lights: true, side: THREE.DoubleSide, vertexShader: LIT_VERT, fragmentShader: LIT_FRAG, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...G, ...u, uLList: first.main } }));
    m.onBeforeCompile = (s) => { if (G.uEmMovers.value) { s.vertexShader = `#define EM_MOVERS\n${s.vertexShader}`; s.fragmentShader = `#define EM_MOVERS\n${s.fragmentShader}`; } }; // small devices: moving things have a shadow map of their own
    const depth = new THREE.ShaderMaterial({ name: 'life-depth', glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { ...G, ...u, uLList: first.shadow }, vertexShader: `${VERT}\nout vec2 vUv; flat out float vM; void main() { lifeVertex(); vUv = lUv; vM = lMat; gl_Position = projectionMatrix * viewMatrix * vec4( lPos, 1.0 ); }`,
      fragmentShader: 'uniform sampler2D uLAtlas; in vec2 vUv; flat in float vM; out vec4 o; void main() { if ( ( vM == 1.0 || vM == 4.0 || vM == 6.0 || vM == 9.0 ) && texture( uLAtlas, vUv ).a < 0.4 ) discard; o = vec4( 1.0 ); }' });
    this.mesh = new THREE.Mesh(this.geo, m); this.mesh.name = 'life'; this.mesh.receiveShadow = true; this.shadow = new THREE.Mesh(this.shGeo, new THREE.MeshBasicMaterial({ name: 'life-shadow', colorWrite: false, depthWrite: false })); this.shadow.name = 'life-shadow'; this.shadow.castShadow = true; this.shadow.customDepthMaterial = depth;
    this.shadow.onBeforeRender = () => { this.shGeo.instanceCount = 0; }; this.shadow.onBeforeShadow = () => { this.shGeo.instanceCount = this.maxBones ? this.lists.shadow.n : 1; };
    for (const o of [this.mesh, this.shadow]) { o.frustumCulled = false; o.matrixAutoUpdate = false; o.raycast = () => {}; this.group.add(o); } this.group.name = 'life';
  }
  private makeState(h: number): void {
    this.bones = new Float32Array(W * h * 4); const t = (this.state = new THREE.DataTexture(this.bones as Float32Array<ArrayBuffer>, W, h, THREE.RGBAFormat, THREE.FloatType)); t.internalFormat = 'RGBA32F'; t.minFilter = t.magFilter = THREE.NearestFilter; t.generateMipmaps = false; t.needsUpdate = true;
  }
  /** The animals are there: their textures take the place of the stand-ins. */
  fill(data: LifeData, maxBones: number, maxClusters = 420, maxShadow = 160): void {
    for (const t of [this.state, this.data.vert, this.data.tri, this.data.atlas, this.data.normal]) t.dispose(); this.data = data; this.maxBones = maxBones; this.makeState(Math.ceil((maxBones * 3 + (maxClusters + maxShadow) * 2) / W)); this.lists = { main: new List(maxBones * 3, maxClusters), shadow: new List(maxBones * 3 + maxClusters * 2, maxShadow) };
    const u = this.uniforms; u.uLVert.value = data.vert; u.uLTri.value = data.tri; u.uLState.value = this.state; u.uLAtlas.value = data.atlas; u.uLNormal.value = data.normal; this.first.main.value = this.lists.main.first; this.first.shadow.value = this.lists.shadow.first; this.geo.instanceCount = 0; this.mesh.visible = false; this.shadow.visible = true;
  }
  /** Behind the start page the stand-in has done its work. */
  rest(): void { this.mesh.visible = this.shadow.visible = false; }
  /** Reserves a run of bones for one animal; returns its first bone. */
  reserve(n: number): number { const at = this.used; this.used += n; if (this.used > this.maxBones) throw new Error('life: too many bones'); return at; }
  /** Moves an animal without a new pose. */
  shift(slot: number, n: number, x: number, y: number, z: number): void { const S = this.bones; for (let o = slot * 12, e = o + n * 12; o < e; o += 12) { S[o + 3] += x; S[o + 7] += y; S[o + 11] += z; } }
  begin(frame: number): void { this.lists.main.n = this.lists.shadow.n = 0; this.triangles = this.shadowTriangles = 0; this.uniforms.uLPhase.value = (frame * 0.618034) % 1; }
  /** Queues one model. taa: 1 lets the temporal filter average, 0.93 makes it trust this frame (moving animals). fade: 0 solid, + dissolves in, − dissolves out. tone: brightness of the coat. coat: where another plumage lies in the picture, as a share of its width. */
  add(lods: [number, number, number][], lod: number, base: number, taa: number, wet: number, tone: number, fade = 0, shadow = false, coat = 0): void {
    const l = shadow ? this.lists.shadow : this.lists.main, [c, n, t] = lods[lod], S = this.bones; if (l.n + n > l.max) return; let o = (l.first + l.n * 2) * 4;
    for (let i = 0; i < n; i++, o += 8) { S[o] = c + i; S[o + 1] = base * 3; S[o + 2] = wet; S[o + 3] = 0; S[o + 4] = taa; S[o + 5] = fade; S[o + 6] = tone; S[o + 7] = coat; } l.n += n; if (shadow) this.shadowTriangles += t; else this.triangles += t;
  }
  end(): void { this.geo.instanceCount = this.lists.main.n; this.mesh.visible = this.lists.main.n > 0; this.state.needsUpdate = true; }
  dispose(): void { this.geo.dispose(); this.shGeo.dispose(); this.material.dispose(); (this.shadow.material as THREE.Material).dispose(); this.shadow.customDepthMaterial?.dispose(); for (const t of [this.state, this.data.vert, this.data.tri, this.data.atlas, this.data.normal]) t.dispose(); }
}
