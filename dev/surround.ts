// The campus in all directions from one point. tools/views/render.mjs opens this page and asks for one place after another; the results are "the campus in pictures" (src/views).
//   ?people=1  with people, animals and moving cars      &hour=&day=&weather=  another light than the first visitor's
// Six square pictures of 90 degrees without anything that belongs to a screen: no bloom, no dark corners, no sharpening, so that they join without a seam.
// The eyes adapt to what one looks at. Here the exposure is a smooth function of the direction instead: wherever one looks, the middle of the picture is as bright as the living campus would be.
// Each is the mean of many pictures that are shifted by a fraction of a pixel. Whole pixels are added to the shift, so that patterns which stand still on the screen (dither, noise of shadows) average out as well.
import * as THREE from 'three';
import { QUALITY } from '../src/core/quality.ts';
import type { GameSystem, WeatherId } from '../src/core/types.ts';
import { createCampus, loadCollision, loadModules } from '../src/play/boot.ts';
import { SPAWN } from '../src/play/places.ts';
import { daylight, PostChain } from '../src/render/post.ts';
import { colorTarget, passMaterial, Passes } from '../src/sky/pass.ts';
import { crosses, inside, type P2 } from '../src/ui/geo.ts';

const q = new URLSearchParams(location.search), people = q.get('people') === '1', DEG = Math.PI / 180;
/** Pixels of a face, and the rim around it: ambient occlusion and the shifts need neighbours. A face shows a little more than its quarter (EDGE, the same number as in src/views/pano.ts), so that filtering has pixels on both sides of an edge. */
const N = 2048, RIM = 128, S = N + 2 * RIM, D = 64, EDGE = 1 + 1 / 256;

// Finer than any computer could show while one walks. Nobody waits for these pictures.
Object.assign(QUALITY.ultra, { grass: { radius: 85, density: 2 }, trees: { lod0: 170, lod1: 420 }, crowd: { near: 80, total: 320 } });

const host = document.getElementById('app')!; host.style.width = host.style.height = `${S}px`;
const c = await createCampus(host, 'ultra'), { engine } = c, { ctx, camera: cam, renderer: gl } = engine; engine.frozenScale = 1; engine.capped = false; engine.auto = false;
await loadModules(c, new Set(people ? [] : ['crowd', 'life'])); await loadCollision(c); c.player.teleport(SPAWN.x, SPAWN.z, SPAWN.heading);
const sky = c.systems.sky as unknown as { timeScale: number; setTime(h: number): void; setDay(d: number): void; setWeather(w: WeatherId, s: number): void; snap(sunny?: boolean): void };
if (q.has('day')) sky.setDay(Number(q.get('day'))); if (q.has('hour')) sky.setTime(Number(q.get('hour'))); if (q.has('weather')) sky.setWeather(q.get('weather') as WeatherId, 0); if (['day', 'hour', 'weather'].some((k) => q.has(k))) sky.snap(true); sky.timeScale = 0;

/** This page looks inside the picture chain, which nobody else does: hence the names in brackets, which the compiler checks all the same. The places of the numbers in `n` are explained at the head of each shader there. */
const post = engine.post, passes = new Passes(gl), JITTER = [[0.5, 0.333], [0.25, 0.667], [0.75, 0.111], [0.125, 0.444], [0.625, 0.778], [0.375, 0.222], [0.875, 0.556], [0.0625, 0.889]]; // the same as in post.ts, taken out again below
// Shadows for all directions: the near maps lie around the visitor, not ahead of him, or their edges would cut through the seams.
const shadows = engine.shadows, move = shadows.update.bind(shadows), nowhere = { getWorldDirection: (v: THREE.Vector3) => v.set(0, 0, 0) } as unknown as THREE.Camera; shadows.update = (_c, focus, dir) => { if (!dark) move(nowhere, focus, dir); };
/** Time passes, but nothing is drawn: people walk to their places, plants and houses arrive. That takes a tenth of the time. */
let dark = false; const paint = post.render.bind(post); post.render = (dt) => { if (!dark) paint(dt); };

let clock = 1000; const step = (engine as unknown as { frame(t: number): void }).frame.bind(engine);
/** One frame of the campus, so many milliseconds later. */
const tick = (ms = 16): void => { clock += ms; step(clock); };
/** The same without a picture. */
const pass = (ms = 16): void => { dark = true; try { tick(ms); } finally { dark = false; } };
const breath = (ms = 0): Promise<void> => new Promise((f) => setTimeout(f, ms));

// Leaves that hang in the air for ever look like dirt on the picture.
const litter = (c.systems.vegetation as unknown as { litter?: { reach: { fall: number } | null } } | undefined)?.litter; if (litter?.reach) litter.reach.fall = -1000;

// ---- the eye ------------------------------------------------------------------------------------------------------------------
const lens = new THREE.PerspectiveCamera(62, 16 / 9, cam.near, cam.far); lens.layers.enable(1); const meter = new PostChain(gl, engine.scene, lens, ctx.quality); meter.setSize(480, 270); await meter.ready;
/** How far the eyes open when one looks this way in the living campus (1: not at all). */
function adapted(yaw: number, pitch: number, fov = 62): number {
  rest(yaw, pitch, 0, 1); pass(1); lens.position.copy(cam.position); lens.quaternion.copy(cam.quaternion); lens.fov = fov; lens.updateProjectionMatrix(); lens.updateMatrixWorld(); meter.reset(); for (let i = 0; i < 4; i++) meter.render(0.016);
  const b = new Uint16Array(4); gl.readRenderTargetPixels(meter['eyes'][meter['eye']], 0, 0, 1, 1, b); return THREE.DataUtils.fromHalfFloat(b[0]);
}
/** Nine smooth functions of a direction. */
const smooth9 = (v: THREE.Vector3): number[] => [1, v.x, v.y, v.z, v.x * v.y, v.y * v.z, v.x * v.z, v.x * v.x - v.z * v.z, 3 * v.y * v.y - 1];
/** The exposure in every direction, as the nine weights of its logarithm: least squares through what the eyes do in twenty directions. `also`: one that has to fit exactly. */
function exposures(also?: [number, number, number]): number[] {
  const rows: { f: number[]; y: number; w: number }[] = [], put = (yaw: number, pitch: number, w: number, a = adapted(yaw, pitch)): void => { const h = yaw * DEG; rows.push({ f: smooth9(new THREE.Vector3(Math.sin(h) * Math.cos(pitch), Math.sin(pitch), -Math.cos(h) * Math.cos(pitch))), y: Math.log2(a), w }); };
  for (let i = 0; i < 10; i++) put(i * 36, -0.05, 1); for (let i = 0; i < 5; i++) { put(i * 72 + 18, 0.75, 0.7); put(i * 72 + 18, -0.7, 0.7); } if (also) put(also[0], also[1], 60, also[2]);
  const A = Array.from({ length: 9 }, () => new Float64Array(10)); for (const { f, y, w } of rows) for (let i = 0; i < 9; i++) { for (let j = 0; j < 9; j++) A[i][j] += w * f[i] * f[j]; A[i][9] += w * f[i] * y; } for (let i = 0; i < 9; i++) A[i][i] += 0.02;
  for (let i = 0; i < 9; i++) { let m = i; for (let k = i + 1; k < 9; k++) if (Math.abs(A[k][i]) > Math.abs(A[m][i])) m = k; [A[i], A[m]] = [A[m], A[i]]; for (let k = 0; k < 9; k++) if (k !== i) { const q = A[k][i] / A[i][i]; for (let j = i; j < 10; j++) A[k][j] -= q * A[i][j]; } } return A.map((a, i) => a[9] / a[i]);
}
const mEye = passMaterial('still-eye', 'uniform float uA; void main() { outColor = vec4( uA, uA, 0.0, 1.0 ); }', { uA: { value: 1 } });

// ---- the six faces ------------------------------------------------------------------------------------------------------------
const lit = colorTarget(S, S, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), graded = colorTarget(S, S, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), sum = colorTarget(N, N, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), far = colorTarget(D, D, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); gl.getContext().getExtension('EXT_float_blend');
/** From the one exposure of the picture chain (uA) to that of this direction, white balance included (FINAL_VERT in post.ts). */
const mLight = passMaterial('still-light', `uniform sampler2D tColor; uniform vec3 uX, uY, uZ, uBalance, uShade; uniform float uW[9]; uniform float uA; vec3 gain( float a ) { return mix( uBalance, uShade, 0.65 * clamp( log2( a ) / 0.9, 0.0, 1.0 ) ) * a; }
void main() { vec2 p = ( gl_FragCoord.xy / ${S}.0 * 2.0 - 1.0 ) * ${(EDGE * S) / N}; vec3 v = normalize( uX * p.x + uY * p.y + uZ ); float e = uW[0] + uW[1] * v.x + uW[2] * v.y + uW[3] * v.z + uW[4] * v.x * v.y + uW[5] * v.y * v.z + uW[6] * v.x * v.z + uW[7] * ( v.x * v.x - v.z * v.z ) + uW[8] * ( 3.0 * v.y * v.y - 1.0 ); outColor = vec4( texelFetch( tColor, ivec2( gl_FragCoord.xy ), 0 ).rgb * gain( clamp( exp2( e ), 0.3, 6.0 ) ) / gain( uA ), 1.0 ); }`,
  { tColor: { value: null as THREE.Texture | null }, uX: { value: new THREE.Vector3() }, uY: { value: new THREE.Vector3() }, uZ: { value: new THREE.Vector3() }, uW: { value: new Array(9).fill(0) }, uA: { value: 1 }, uBalance: { value: daylight.balance }, uShade: { value: daylight.shade } });
const mAdd = passMaterial('still-add', `uniform sampler2D tColor; uniform ivec2 uShift; void main() { vec3 c = clamp( texelFetch( tColor, ivec2( gl_FragCoord.xy ) + ${RIM} - uShift, 0 ).rgb, 0.0, 1.0 ); outColor = vec4( mix( c / 12.92, pow( ( c + 0.055 ) / 1.055, vec3( 2.4 ) ), step( vec3( 0.04045 ), c ) ), 1.0 ); }`, { tColor: { value: graded.texture }, uShift: { value: new THREE.Vector2() } }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true });
// Top row first. A little noise, half a step wide, so that skies have no steps; it is gone after compression.
const mOut = passMaterial('still-out', `uniform sampler2D tSum; uniform int uK; void main() { ivec2 q = ivec2( gl_FragCoord.xy ); q.y = ${N} / uK - 1 - q.y; vec4 s = vec4( 0.0 ); for ( int y = 0; y < uK; y ++ ) for ( int x = 0; x < uK; x ++ ) s += texelFetch( tSum, q * uK + ivec2( x, y ), 0 ); vec3 c = s.rgb / s.a; c = mix( c * 12.92, 1.055 * pow( c, vec3( 1.0 / 2.4 ) ) - 0.055, step( vec3( 0.0031308 ), c ) ); float r = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ); outColor = vec4( c + ( r - 0.5 ) / 255.0, 1.0 ); }`, { tSum: { value: sum.texture }, uK: { value: 1 } });
// The mean of 1 / distance: what a picture is moved by when one takes a step.
const mFar = passMaterial('still-far', `uniform sampler2D tDepth; uniform vec2 uZ; void main() { vec2 cell = vec2( ${N}.0 / ${D}.0 ); vec2 q = floor( gl_FragCoord.xy ); q.y = ${D}.0 - 1.0 - q.y; float s = 0.0; for ( int y = 0; y < 12; y ++ ) for ( int x = 0; x < 12; x ++ ) s += texelFetch( tDepth, ivec2( ( q + ( vec2( x, y ) + 0.5 ) / 12.0 ) * cell ) + ${RIM}, 0 ).r * uZ.x + uZ.y; outColor = vec4( s / 144.0, 0.0, 0.0, 1.0 ); }`, { tDepth: { value: null as THREE.Texture | null }, uZ: { value: new THREE.Vector2() } });
const measure = (): void => { mFar.uniforms.tDepth.value = post['sceneRT'].depthTexture; (mFar.uniforms.uZ.value as THREE.Vector2).set(post['n'].V[8], post['n'].V[9]); passes.draw(mFar, far); };
/** The last pass of the chain without what belongs to a screen: bloom, sharpening, light shafts, dark corners. */
const plain = (): void => { const { F } = post['n'], { final } = post['m']; F[7] = 1; F[12] = F[14] = F[16] = F[17] = F[18] = F[19] = 0; final.uniforms.tColor.value = lit.texture; passes.draw(final, graded); };
const outs = new Map<number, THREE.WebGLRenderTarget>(), out = (n: number): THREE.WebGLRenderTarget => { let t = outs.get(n); if (!t) outs.set(n, (t = colorTarget(n, n, { type: THREE.UnsignedByteType }))); return t; };

const paper = new THREE.Color(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), M = new THREE.Matrix4();
/** Front, right, back, left, up, down of a cube that is turned by `yaw` (degrees, 0 north, 90 east). `pitch` only for looking about. */
function look(yaw: number, pitch: number, face: number): void {
  const a = yaw * DEG, f = new THREE.Vector3(Math.sin(a), 0, -Math.cos(a)), r = new THREE.Vector3(Math.cos(a), 0, Math.sin(a)), u = new THREE.Vector3(0, 1, 0);
  if (face === 0) { X.copy(r); Z.copy(f).multiplyScalar(Math.cos(pitch)).addScaledVector(u, Math.sin(pitch)); Y.crossVectors(X, Z); } else if (face === 1) { X.copy(f).negate(); Y.copy(u); Z.copy(r); } else if (face === 2) { X.copy(r).negate(); Y.copy(u); Z.copy(f).negate(); } else if (face === 3) { X.copy(f); Y.copy(u); Z.copy(r).negate(); } else if (face === 4) { X.copy(r); Y.copy(f).negate(); Z.copy(u); } else { X.copy(r); Y.copy(f); Z.copy(u).negate(); }
  cam.quaternion.setFromRotationMatrix(M.makeBasis(X, Y, Z.negate())); cam.fov = (2 * Math.atan((EDGE * S) / N)) / DEG; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
}
/** Looks there and comes to rest in the very frame that is drawn. The lists of what is in the picture go to the graphics card only with a drawn frame, and some systems tell it no more than what has changed since the last one, drawn or not: a car then stood there without its body. */
function rest(yaw: number, pitch: number, face: number, frames = 5): void { look(yaw, pitch, face); cam.rotateY(0.025); cam.fov *= 1.02; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); for (let i = 0; i < frames; i++) pass(1); look(yaw, pitch, face); }
const ground = c.systems.terrain as unknown as { rush: number; near?: { settled(): Promise<void> }; whole: Promise<void> } | undefined, plants = c.systems.vegetation as unknown as { late: Promise<void> } | undefined, houses = c.systems.buildings as unknown as { busy: number; arrived: unknown[] } | undefined;

/** Stand there and wait until everything around has arrived. */
async function stand(x: number, y: number, z: number, quick = false): Promise<void> {
  c.player.cameraEnabled = false; ctx.player.position.set(x, ctx.world.groundHeight(x, z), z); engine.focus.copy(ctx.player.position); cam.position.set(x, y, z); shadows.invalidate(); if (ground) ground.rush = 90;
  const end = performance.now() + (quick ? 300 : 15000); let quiet = 0; for (let i = 0; performance.now() < end && quiet < (quick ? 1 : 3); i++) { let ok = !ground?.near; void ground?.near?.settled().then(() => { ok = true; }); for (let f = 0; f < 6; f++) { look(0, 0, f); pass(); pass(); pass(); } await breath(4); quiet = ok && !houses?.busy && !houses?.arrived.length ? quiet + 1 : 0; }
  if (!quick) { shadows.invalidate(); for (let i = 0; i < 2; i++) for (let f = 0; f < 6; f++) { look(0, 0, f); tick(1); } } // whatever is seen here for the first time goes to the graphics card now
}

// ---- where somebody can stand -----------------------------------------------------------------------------------------------------
/** Metres from the soles to the eyes. */
const EYES = 1.72, DOWN = new THREE.Vector3(0, -1, 0);
/** Free spots around a point, the nearest first: on the ground, an arm's length from trunks, walls, benches and lamps. `from`: at least so many metres away. `top`: so high lies the way on a bridge, and nobody leaves it. */
function* spots(x: number, z: number, from = 0, top?: number, room = 0.85): Generator<THREE.Vector3> {
  const w = ctx.world, p = new THREE.Vector3(), eye = new THREE.Vector3(); for (let r = from; r <= from + 6; r += 0.5) for (let i = 0, n = Math.max(1, Math.round(r * 4)); i < n; i++) {
    const a = (i / n) * Math.PI * 2, px = x + Math.sin(a) * r, pz = z - Math.cos(a) * r, g = w.groundHeight(px, pz), y = Math.max(g, w.floorHeight(px, pz, top === undefined ? g + 3 : top + 1)); if ((w.surfaceAt(px, pz) === 'water' && y - g < 0.3) || (top !== undefined && Math.abs(y - top) > 1)) continue;
    p.set(px, y, pz); w.resolveCapsule(p, room, 2); if (Math.hypot(p.x - px, p.z - pz) > 0.02 || w.raycast(eye.set(px, y + 1, pz), DOWN, 0.92)) continue; yield new THREE.Vector3(px, y + EYES, pz);
  }
}
/** What share of the view between a little above and a little below the horizon is taken by something close to the eyes: a twig, a hedge, a pole one would look past. */
function covered(yaw: number): number {
  let n = 0; const one = new Float32Array(D * D * 4); for (let f = 0; f < 4; f++) { look(yaw, 0, f); pass(1); post.render(0); measure(); gl.readRenderTargetPixels(far, 0, 0, D, D, one); for (let j = 10; j < 50; j++) for (let i = 0; i < D; i++) { const v = one[(j * D + i) * 4]; n += v > 1 / 1.3 ? 1 : v > 1 / 2.8 ? 0.7 : 0; } } return n / (4 * 40 * D);
}
/** So many metres around the lens nobody stands: a shoulder right before the eyes hides the campus, and glides past like a wall. */
const NEAR = 3.4, crowd = people ? (c.systems.crowd as unknown as { sim: { agents: { alive: boolean; rising: boolean; x: number; z: number; part: unknown; group: { members: unknown[] } | null }[] }; release(a: unknown): void; keepFree(x: number, z: number, r: number): void } | undefined) : undefined; let kept: { x: number; z: number } | null = null;
function alone(x: number, z: number): void { if (crowd) for (const a of crowd.sim.agents) if (a.alive && !a.part && Math.hypot(a.x - x, a.z - z) < NEAR) crowd.release(a); }
/** Goes to the best spot near a point of the net and waits until everybody is on his way there. `walls`: outlines of the houses around, x and -z. */
async function visit(x: number, z: number, yaw: number, enough = 0.012, walls: P2[][] = [], top?: number): Promise<{ x: number; y: number; z: number; covered: number }> {
  let best = { x, y: height(x, z, top) + EYES, z, covered: 9 };
  // Walls are drawn from outside only: in a house nothing seems to stand in the way, and that spot would win. Nobody is set down in one, nor behind anything he could not look over from the walkway.
  const eye = new THREE.Vector3(x, best.y, z), way = new THREE.Vector3(), round = walls.filter((r) => !inside(r, x, -z)); function* open(l: Iterable<THREE.Vector3>): Generator<THREE.Vector3> { for (const p of l) { const d = way.copy(p).sub(eye).length(); if (!round.some((r) => crosses(r, x, -z, p.x, -p.z)) && (d < 0.1 || !ctx.world.raycast(eye, way.multiplyScalar(1 / d), d))) yield p; } }
  const near = open(spots(x, z, 0, top)), other = [2.5, 5].map((r) => open(spots(x, z, r, top)));
  for (let k = 0; k < 9; k++) { const p = (k === 0 ? near : other[k < 6 ? 0 : 1]).next().value as THREE.Vector3 | undefined; if (!p) continue; if (!k) c.player.teleport(p.x, p.z, yaw, top); await stand(p.x, p.y, p.z, k > 0); alone(p.x, p.z); /* passers-by do not count, only what stays */ const s = covered(yaw); if (s < best.covered) best = { x: p.x, y: p.y, z: p.z, covered: s }; if (s < enough) break; if (k) for (let i = 0; i < 7; i++) other[k < 6 ? 0 : 1].next(); }
  if (crowd && kept) crowd.keepFree(kept.x, kept.z, 0); kept = best; crowd?.keepFree(best.x, best.z, NEAR); await stand(best.x, best.y, best.z); if (crowd) for (let i = 0; i < 150; i++) { look(yaw, 0, i % 4); pass(33); if (i % 8 === 0) await breath(1); }
  // Whoever is getting up may finish: half way, a still picture shows somebody who sits on nothing.
  if (crowd) for (let i = 0; i < 150 && crowd.sim.agents.some((a) => a.alive && a.rising && Math.hypot(a.x - best.x, a.z - best.z) < 28); i++) { look(yaw, 0, i % 4); pass(33); }
  alone(best.x, best.z); return best;
}

/** Shifts that fill a pixel evenly, plus whole pixels in no order. */
const shift = (i: number): [number, number] => { const a = (i * 0.7548776662 + 0.5) % 1, b = (i * 0.5698402909 + 0.5) % 1; return [a - 0.5 + ((i * 37) % 33) - 16, b - 0.5 + ((i * 53) % 29) - 14]; };
interface Shoot { /** Outlines of the houses around. */ walls?: P2[][]; /** How high the way lies on a bridge. */ top?: number; /** What share of the view things close to the eyes may take, before another spot is looked for. */ enough?: number; x: number; /** Left out: at the best spot near x and z. */ y?: number; z: number; yaw: number; /** A direction and how far the eyes open there, to be met exactly: yaw, pitch, exposure. */ like?: [number, number, number]; sizes: number[]; samples: number; /** Where the pixels go: POST, one face per request. */ to: string }
/** Pixels leave from a thread of their own: only to ask for it takes a quarter of a second for 16 MB, and there are six of them at a place. */
const post16 = new Worker(URL.createObjectURL(new Blob(["onmessage = async ({ data: { n, url, body } }) => { try { await fetch(url, { method: 'POST', body }); } catch (e) { console.error(String(e)); } postMessage(n); };"], { type: 'text/javascript' }))), waits = new Map<number, () => void>(); let letters = 0; post16.onmessage = (e) => { waits.get(e.data as number)?.(); waits.delete(e.data as number); };
const mail = (url: string, body: Uint8Array | Float32Array): Promise<void> => new Promise((ok) => { waits.set(++letters, ok); post16.postMessage({ n: letters, url: new URL(url, location.href).href, body }, [body.buffer as ArrayBuffer]); });
/** The pixels of the last place, which may still be on their way while the next one is looked for. */
let sent: Promise<unknown> = Promise.resolve();
async function shoot(o: Shoot): Promise<{ x: number; y: number; z: number; covered: number; on: string; eyes: number[]; ms: number[] }> {
  const t0 = performance.now(), spot = o.y === undefined ? await visit(o.x, o.z, o.yaw, o.enough, o.walls, o.top) : { x: o.x, y: o.y, z: o.z, covered: 0 }; if (o.y !== undefined) await stand(o.x, o.y, o.z); const t1 = performance.now(), eyes = exposures(o.like), eye = 2 ** eyes[0], due = sent, lamp = mLight.uniforms; await due; const t2 = performance.now(); lamp.uW.value = eyes; lamp.uA.value = eye;
  const send: Promise<unknown>[] = [], put = (what: string, body: Uint8Array | Float32Array): void => { send.push(mail(`${o.to}&what=${what}`, body)); }, deep = new Float32Array(D * D * 6), one = new Float32Array(D * D * 4);
  for (let f = 0; f < 6; f++) {
    rest(o.yaw, 0, f); lamp.uX.value.copy(X); lamp.uY.value.copy(Y); lamp.uZ.value.copy(Z).negate(); /* look() leaves Z pointing back */ tick(1); tick(1); mEye.uniforms.uA.value = eye; for (const e of post['eyes']) passes.draw(mEye, e);
    gl.getClearColor(paper); const alpha = gl.getClearAlpha(); gl.setClearColor(0, 0); gl.setRenderTarget(sum); gl.clear(true, false, false); gl.setRenderTarget(null); gl.setClearColor(paper, alpha);
    for (let i = 0; i < o.samples; i++) {
      const [sx, sy] = shift(i), j = JITTER[(post['frame'] + 1) % 8]; cam.updateProjectionMatrix(); const P = cam.projectionMatrix.elements; P[8] += ((sx - (j[0] - 0.5)) * 2) / S; P[9] += ((sy - (j[1] - 0.5)) * 2) / S; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
      post['valid'] = false; post['cut'] = 0; post.render(0); lamp.tColor.value = post['resolved'][post['hist']].texture; passes.draw(mLight, lit); plain(); (mAdd.uniforms.uShift.value as THREE.Vector2).set(Math.round(sx), Math.round(sy)); passes.draw(mAdd, sum);
    }
    cam.updateProjectionMatrix(); post['valid'] = false; post.render(0); measure(); gl.readRenderTargetPixels(far, 0, 0, D, D, one); for (let i = 0; i < D * D; i++) deep[f * D * D + i] = one[i * 4];
    for (const n of o.sizes) { const t = out(n), b = new Uint8Array(n * n * 4); mOut.uniforms.uK.value = N / n; passes.draw(mOut, t); gl.readRenderTargetPixels(t, 0, 0, n, n, b); put(`${n}-${f}`, b); }
    await breath();
  }
  put('far', deep); sent = Promise.all(send); /* whoever has asked for them waits for them himself */ return { ...spot, on: ctx.world.surfaceAt(spot.x, spot.z), eyes: eyes.map((v) => +v.toFixed(3)), ms: [t1 - t0, t2 - t1, performance.now() - t2].map(Math.round) };
}

/** Where the lens hangs in the first moment of the living campus, and what it sees. */
function start(): { x: number; y: number; z: number; heading: number; pitch: number; fov: number; eye: number } {
  cam.aspect = 16 / 9; /* the lens stands further to the side on a wide screen */ c.player.cameraEnabled = true; c.player.teleport(SPAWN.x, SPAWN.z, SPAWN.heading); for (let i = 0; i < 90; i++) tick(); const p = cam.position.clone(), o = { x: p.x, y: p.y, z: p.z, heading: c.player.yaw / DEG, pitch: c.player.pitch, fov: cam.fov, eye: 1 };
  c.player.cameraEnabled = false; cam.aspect = 1; cam.position.copy(p); o.eye = adapted(o.heading, o.pitch, o.fov); return o;
}

/** Heights of the ground on a wide grid, for the signs and the map of whoever never loads the ground itself. */
const heights = (x0: number, z0: number, step: number, cols: number, rows: number): number[] => Array.from({ length: cols * rows }, (_, i) => +ctx.world.groundHeight(x0 + (i % cols) * step, z0 + Math.floor(i / cols) * step).toFixed(2));
/** Eye height over what one stands on. */
const height = (x: number, z: number, from?: number): number => { const g = ctx.world.groundHeight(x, z); return Math.max(g, ctx.world.floorHeight(x, z, (from ?? g) + 1)); };

look(0, 0, 0); cam.position.set(SPAWN.x, height(SPAWN.x, SPAWN.z) + 1.7, SPAWN.z); for (let i = 0; i < 60; i++) { tick(); await breath(4); }
await Promise.race([Promise.all([ground?.whole, plants?.late]), breath(60000)]); for (let i = 0; i < 200; i++) { tick(); if (i % 4 === 0) await breath(1); } // the finest textures of things follow after three seconds of the campus' own time
await breath(1500);
Object.assign(window, { __campus: c, __start: start, __shoot: shoot, __height: height, __heights: heights, __adapted: adapted, __systems: engine.systems.map((s: GameSystem) => s.name), __failed: c.failed, THREE, __ready: true });
