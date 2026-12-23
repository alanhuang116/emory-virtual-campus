import type * as THREE from 'three';
import { G, packShared, SHARED_SIZE } from './globals.ts';

/**
 * What all programs have in common is set once here. Left to itself three.js does it again for every program, 40 to 80 times in a frame, which cost a slow phone a quarter of its script time.
 *
 * Values: the block `EmShared` (globals.ts) is a buffer at binding point 0. That is where the only block of a program points as long as nobody says otherwise.
 * Textures: those that look the same to every program keep a unit of their own. three.js uses the units from 0 to 15; every device with WebGL 2 has 32 for all stages together.
 */
const KEPT: [name: string, units: number][] = [['directionalShadowMap', 4], ['envMap', 1], ['dfgLUT', 1], ['uEmBounceTex', 1], ['uEmVisTex', 1], ['uEmCloudTex', 1], ['uEmSunMap', 1], ['uEmLampTex', 1], ['uEmMovers', 1]], FIRST = 16;

interface Units { allocateTextureUnit(): number }
interface Uniform { setValue(gl: WebGL2RenderingContext, v: unknown, units: Units): void }
interface Program { isReady(): boolean; getUniforms(): { map: Record<string, Uniform | undefined> } }

/** Gives a texture of a program, or a list of them, its place once and for all. three.js still looks whether the right one is bound there, and nearly always it is. */
function keep(u: Uniform, first: number): void {
  const set = u.setValue; let i = 0; const next = (): number => first + i++;
  u.setValue = function (gl, v, units) { const old = units.allocateTextureUnit; i = 0; units.allocateTextureUnit = next; set.call(this, gl, v, units); units.allocateTextureUnit = old; };
}

/** While this is on, three corners of everything are drawn instead of the whole, see Engine.rehearse. */
export const rehearsal = { on: false };

const flushes: (() => void)[] = [];
/** Whoever changes a value of `G` while a picture is being drawn (between the shadow maps, say) calls this before going on. Before every `renderer.render` it happens by itself. */
export function flushShared(): void { for (const f of flushes) f(); }

interface Many { count?: number; isInstancedMesh?: boolean; _multiDrawCount?: number; _multiDrawStarts?: Int32Array; _multiDrawCounts?: Int32Array }
/** Draws one triangle of one piece, also of what is empty now. */
function three(draw: () => void, g: THREE.InstancedBufferGeometry, o: Many, group: { start: number } | null): void {
  const range = g.drawRange, { start, count } = range, { instanceCount } = g, { count: pieces, _multiDrawCount: many, _multiDrawStarts: S, _multiDrawCounts: C } = o; if (!g.index && !g.attributes.position && count === Infinity) return; // still waits for its data
  const s0 = S?.[0] ?? 0, c0 = C?.[0] ?? 0; if (many !== undefined && !C?.length) return;
  try { range.start = group?.start ?? start; range.count = 3; if (g.isInstancedBufferGeometry) g.instanceCount = 1; if (o.isInstancedMesh) o.count = 1; if (many !== undefined) { o._multiDrawCount = 1; S![0] = 0; C![0] = 3; } draw(); }
  finally { range.start = start; range.count = count; if (g.isInstancedBufferGeometry) g.instanceCount = instanceCount; if (o.isInstancedMesh) o.count = pieces; if (many !== undefined) { o._multiDrawCount = many; S![0] = s0; C![0] = c0; } }
}

/** Call once for every renderer, before the first material is made for it. */
export function share(renderer: THREE.WebGLRenderer): void {
  const gl = renderer.getContext() as WebGL2RenderingContext;
  // WebGL takes a `flat` value from the last corner of a triangle, Direct3D from the first: Chrome and Firefox on Windows bridge that with a geometry shader in every such program, a fifth of the whole frame.
  // All programs here write the same value at every corner, so the rule does not matter.
  const flat = gl.getExtension('WEBGL_provoking_vertex') as { provokingVertexWEBGL(mode: number): void; FIRST_VERTEX_CONVENTION_WEBGL: number } | null; if (flat && !/[?&]lastcorner/.test(location.search)) flat.provokingVertexWEBGL(flat.FIRST_VERTEX_CONVENTION_WEBGL);

  const buffer = gl.createBuffer(), now = new Float32Array(SHARED_SIZE), sent = new Float32Array(SHARED_SIZE).fill(NaN); gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, buffer); gl.bufferData(gl.UNIFORM_BUFFER, now.byteLength, gl.DYNAMIC_DRAW);
  const flush = (): void => { packShared(now); let i = 0; while (i < SHARED_SIZE && now[i] === sent[i]) i++; if (i === SHARED_SIZE) return; sent.set(now); gl.bindBuffer(gl.UNIFORM_BUFFER, buffer); gl.bufferSubData(gl.UNIFORM_BUFFER, 0, now); }; flushes.push(flush);

  const places: [string, number][] = []; let at = FIRST; for (const [name, n] of KEPT) { places.push([name, at]); at += n; }
  const done = new WeakSet<Program>(); let count = -1, last: Program | undefined, waiting = false;
  const adopt = (): void => {
    const l = renderer.info.programs as unknown as Program[]; if (!waiting && l.length === count && l[l.length - 1] === last) return; count = l.length; last = l[l.length - 1]; waiting = false;
    for (const p of l) { if (done.has(p)) continue; if (!p.isReady()) { waiting = true; continue; } done.add(p); const { map } = p.getUniforms(); for (const [name, unit] of places) { const u = map[name]; if (u) keep(u, unit); } }
  };
  // The lens of the picture that is being drawn. Passes over the whole picture have a flat camera of their own that nobody reads here.
  const look = (c: THREE.Camera): void => { if (c.parent === null && c.matrixWorldAutoUpdate) c.updateMatrixWorld(); G.uEmView.value = c.matrixWorldInverse; G.uEmProj.value = c.projectionMatrix; G.uEmEye.value.setFromMatrixPosition(c.matrixWorld); };
  let lens: THREE.Camera | null = null; const draw = renderer.render.bind(renderer);
  renderer.render = (scene, camera) => {
    const outer = lens, mine = (camera as THREE.PerspectiveCamera).isPerspectiveCamera; if (mine) look((lens = camera)); flush(); adopt(); draw(scene, camera);
    if (mine) { lens = outer; if (outer && outer !== camera) { look(outer); flush(); } }
  };
  // Many things are empty in most pictures (nothing of that kind near by). three.js would still switch to their program and set everything up for it.
  const direct = renderer.renderBufferDirect.bind(renderer);
  renderer.renderBufferDirect = (camera, scene, geometry, material, object, group) => {
    if (rehearsal.on) { three(() => direct(camera, scene, geometry, material, object, group), geometry as THREE.InstancedBufferGeometry, object as unknown as Many, group as unknown as { start: number } | null); return; }
    if ((object as unknown as { _multiDrawCount?: number })._multiDrawCount === 0 || (geometry as THREE.InstancedBufferGeometry).instanceCount === 0 || geometry.drawRange.count === 0 || ((object as THREE.InstancedMesh).isInstancedMesh && (object as THREE.InstancedMesh).count === 0)) return; direct(camera, scene, geometry, material, object, group);
  };
}
