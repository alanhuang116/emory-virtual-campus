// Viewer for the files the building kit writes (.cache/buildings/<slug>.npz), on the real terrain, in the light of the game.
//
//   dev/building.html?slug=candler-library            free look: az, el, dist (as in dev/stage.ts), tx/ty/tz = target in metres from the centre of the building
//     &lod=0|1|2                                      level of detail; lod=all puts the three next to each other
//     &cam=x,y,h&head=..&pitch=..&roll=..&fov=..      photo viewpoint: campus metres east, north, height as world Y; degrees; fov is vertical; cx, cy: principal point off centre
//                                                     (tools/buildings/photo.py finds these numbers from a photograph)
//     &photo=.cache/ref/a.jpg&mix=.5                  lay the photograph over the render
//     &show=ao|nrm|uv|mat|seed   &wire=1   &col=1 (collision)   &shd=1 (shadow proxy)
//     &mat=simple                                     do not use src/world/buildings/material.ts even if it exists
//     &ground=plain                                   one green instead of the paths, lawns and streets of the surface map
//     &near=1                                         also draw the other finished buildings, and grey blocks for the unfinished ones
//     &hour, &day, &weather=clear|partly|overcast..., &quality   sun, sky and exposure of the game (src/sky); default: a clear afternoon in April
//     &sky=plain                                      the simple sky of dev/stage.ts instead
import * as THREE from 'three';
import { Assets } from '../src/core/assets.ts';
import { LAYER_SHADOW_PROXY } from '../src/render/globals.ts';
import { injectCore } from '../src/render/shaderCore.ts';
import { attachToStage } from '../src/sky/sky.ts';
import { addSteps, CutCells, type CutInfo } from '../src/world/terrain/cut.ts';
import { loadTerrain, type TerrainData } from '../src/world/terrainData.ts';
import { createStage, num, params } from './stage.ts';

type Arr = Float32Array | Uint8Array | Uint32Array;
interface Npz { [k: string]: { data: Arr | string; shape: number[] } }
export interface BuildingMeta { slug: string; name: string; bbox: number[]; tris: number[]; verts: number[]; doors: { x: number; y: number; z: number; heading: number }[]; lights: { x: number; y: number; z: number; kind: string }[]; pits?: Pit[]; paving?: [number, number][][] }

/** Reads a numpy .npz (a zip of .npy files). */
async function loadNpz(url: string): Promise<Npz> {
  const r = await fetch(url); if (!r.ok) throw new Error(`${url}: HTTP ${r.status}. Build it first: python tools/buildings/landmarks/<zone>_<slug>.py`);
  const buf = await r.arrayBuffer(), dv = new DataView(buf), out: Npz = {}; let e = buf.byteLength - 22; while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) throw new Error(`${url} is not an npz file`);
  const n = dv.getUint16(e + 10, true); let p = dv.getUint32(e + 16, true);
  for (let i = 0; i < n; i++) {
    const method = dv.getUint16(p + 10, true), size = dv.getUint32(p + 20, true), nl = dv.getUint16(p + 28, true), xl = dv.getUint16(p + 30, true), cl = dv.getUint16(p + 32, true), at = dv.getUint32(p + 42, true);
    const name = new TextDecoder().decode(new Uint8Array(buf, p + 46, nl)).replace(/\.npy$/, ''); p += 46 + nl + xl + cl;
    const s = at + 30 + dv.getUint16(at + 26, true) + dv.getUint16(at + 28, true); let raw: ArrayBuffer = buf.slice(s, s + size);
    if (method === 8) raw = await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer();
    const h = new DataView(raw), v1 = h.getUint8(6) === 1, hl = v1 ? h.getUint16(8, true) : h.getUint32(8, true), o = (v1 ? 10 : 12) + hl, head = new TextDecoder().decode(new Uint8Array(raw, v1 ? 10 : 12, hl));
    const descr = /'descr': '([^']+)'/.exec(head)![1], shape = (/'shape': \(([^)]*)\)/.exec(head)![1].match(/\d+/g) ?? []).map(Number), body = raw.slice(o);
    const data = descr === '<f4' ? new Float32Array(body) : descr === '|u1' ? new Uint8Array(body) : descr === '<u4' ? new Uint32Array(body) : descr.startsWith('<U') ? String.fromCodePoint(...new Uint32Array(body)).replace(/\0+$/, '') : null;
    if (data === null) throw new Error(`${name}: type ${descr} not supported`); out[name] = { data, shape };
  }
  return out;
}

// Plain stand-in colours (sRGB) until the facade materials exist: colour, roughness, metalness.
const SIMPLE: Record<string, [number, number, number?]> = {
  marble_slab: [0xb4b2ae, .55], marble_white: [0xc2c1be, .5], marble_grey: [0xa9abac, .5], marble_pink: [0xcfa595, .5], marble_calico: [0xc9bdb2, .55], limestone: [0xbdb39d, .8], granite: [0x9a9a96, .85], granite_ashlar: [0x9c9b95, .9], rubble_stone: [0x8f8a80, .9],
  stucco_cream: [0xd8ccb0, .9], stucco_white: [0xdedbd2, .9], stucco_tan: [0xc4ae93, .92], stucco_grey: [0xa9a7a1, .9], concrete_cast: [0xa8a49b, .85], concrete_smooth: [0xb5b1a8, .8], concrete_white: [0xd3d0c8, .8], precast_panel: [0xc9c2b3, .85],
  brick_red: [0x8c4a38, .9], brick_brown: [0x6e4a3a, .9], brick_buff: [0xb89a72, .9], brick_white: [0xd6d2c8, .85], metal_panel_light: [0xb9bdc0, .4, .5], metal_panel_dark: [0x3f4346, .45, .5], siding_white: [0xdcdad4, .7], siding_grey: [0x9aa0a2, .7],
  paint_white: [0xcfcdc8, .45], paint_cream: [0xddd2b6, .5], paint_black: [0x1c1c1d, .5], bronze_dark: [0x4a3b2c, .45, .5], aluminium: [0xa9adb0, .35, .8], wood_door: [0x6f4a2a, .5], wood_soffit: [0x4d4238, .8], terracotta_cream: [0xcfc09a, .7], copper_brown: [0x5b4032, .55, .3], zinc_panel: [0x8a9094, .5, .5],
  roof_tile: [0xa8523a, .85], roof_slate: [0x5d6166, .75], roof_shingle_grey: [0x6c6a68, .95], roof_shingle_brown: [0x5f4c3e, .95], roof_membrane: [0xd5d5d1, .8], roof_gravel: [0x9d978b, .95], roof_metal: [0x8c9296, .4, .6], roof_copper: [0x6f9a85, .7], solar_panel: [0x151a28, .2], hvac: [0xa7abac, .5, .4],
  glass_window: [0x1a2023, .05], glass_curtain: [0x24313a, .04], glass_dark: [0x0f1214, .08], glass_frosted: [0xb9c6c8, .5], stained_glass: [0x3a2436, .2], louver: [0x7d7f80, .6], step_stone: [0xbfbdb8, .7], step_concrete: [0xaaa69d, .85], paver_brick: [0x8f5140, .9], sign_dark: [0x26282a, .6], lamp_glow: [0xf2e6c4, .4], shadow_void: [0x0b0a09, 1], plaster_ceiling: [0xd9d4c8, .9],
};

function simpleMaterial(name: string, show: string | null): THREE.Material {
  const [c, r, m] = SIMPLE[name] ?? [0xff00ff, .8]; const mat = new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m ?? 0 }); const tile = name === 'roof_tile' ? 1 : 0; mat.userData.em = {};
  mat.onBeforeCompile = (s) => {
    injectCore(s, mat);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 em; varying vec4 vEm; varying vec2 vMet; varying vec3 vTu;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvEm = em; vMet = uv; vTu = normalize( normalMatrix * vec3( - normal.z, 0.0, normal.x ) );');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vEm; varying vec2 vMet; varying vec3 vTu;')
      .replace('#include <color_fragment>', `#include <color_fragment>\n${name.startsWith('glass') ? '' : 'diffuseColor.rgb *= 0.8 + 0.4 * vEm.y;'}\n${tile ? 'float tp = fract( vMet.x / 0.24 ) * 6.28318; float tc = fract( vMet.y / 0.342857 ); float tf = 1.0 - smoothstep( 0.1, 0.35, fwidth( vMet.x ) / 0.28 ); diffuseColor.rgb *= mix( 0.9, 0.72 + 0.28 * ( 0.5 - 0.5 * cos( tp ) ), tf ) * mix( 1.0, 1.0 - 0.35 * smoothstep( 0.88, 0.98, tc ), tf );' : ''}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${tile ? 'normal = normalize( normal - normalize( vTu ) * sin( tp ) * 0.75 * tf );' : ''}`)
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.indirectDiffuse *= vEm.w; reflectedLight.indirectSpecular *= smoothstep( 0.1, 0.7, vEm.w );')
      .replace('#include <opaque_fragment>', `#include <opaque_fragment>\n${show === 'ao' ? 'gl_FragColor.rgb = vec3( vEm.w * vEm.w );' : show === 'nrm' ? 'gl_FragColor.rgb = normalize( normal * mat3( viewMatrix ) ) * 0.5 + 0.5;' : show === 'uv' ? 'vec2 g = step( 0.5, fract( vMet ) ); gl_FragColor.rgb = mix( vec3( 0.15, 0.4, 0.8 ), vec3( 0.9, 0.7, 0.3 ), abs( g.x - g.y ) );' : show === 'mat' ? 'vec3 h = fract( vec3( 0.37, 0.61, 0.83 ) * ( vEm.x * 255.0 + 1.0 ) * 1.618 ); gl_FragColor.rgb = h;' : show === 'seed' ? 'gl_FragColor.rgb = fract( vec3( 0.37, 0.61, 0.83 ) * ( vEm.z * 255.0 + 1.0 ) * 1.618 );' : ''}`);
  };
  mat.customProgramCacheKey = () => `bv-${name}-${show}`; return mat;
}

/** The facade materials of the game, if they are there. Expected: `createBuildingMaterials(assets)` or a default export with the same shape: id or name -> Material. */
const real = import.meta.glob('../src/world/buildings/material.ts');
async function materialSource(assets: Assets): Promise<((id: number, name: string) => THREE.Material) | null> {
  const f = Object.values(real)[0]; if (!f || params.get('mat') === 'simple' || params.has('show')) return null;
  try {
    const m = (await f()) as Record<string, unknown>; const make = (m.createBuildingMaterials ?? m.createViewerMaterials ?? m.default) as ((a: Assets) => unknown) | undefined; if (typeof make !== 'function') return null;
    const got = (await make(assets)) as unknown; if (typeof got === 'function') return got as (id: number, name: string) => THREE.Material;
    const o = got as { get?: (id: number, name?: string) => THREE.Material } & Record<string, THREE.Material>; return (id, name) => (typeof o.get === 'function' ? o.get(id, name) : (o[id] ?? o[name])) as THREE.Material;
  } catch (e) { console.warn('material.ts present but not usable in the viewer, using plain colours:', (e as Error).message); return null; }
}

const names: { id: number; name: string }[] = await (await fetch(new URL('../tools/buildings/materials.json', import.meta.url))).json(); const nameOf = new Map(names.map((m) => [m.id, m.name]));

/** Farther stages of ordinary buildings carry no texture coordinates (u = -16384, v = -32): metres along and across the face, like the game's shader. */
function ownUv(uv: Float32Array, p: Float32Array, n: Float32Array): Float32Array {
  for (let i = 0; i < uv.length / 2; i++) {
    if (uv[i * 2] > -16383) continue; const [x, y, w] = [n[i * 3], n[i * 3 + 1], n[i * 3 + 2]], l = Math.hypot(x, w), t = Math.abs(y) > 0.985 || l < 1e-6 ? [1, 0, 0] : [w / l, 0, -x / l], b = [y * t[2] - w * t[1], w * t[0] - x * t[2], x * t[1] - y * t[0]];
    uv[i * 2] = p[i * 3] * t[0] + p[i * 3 + 1] * t[1] + p[i * 3 + 2] * t[2]; uv[i * 2 + 1] = p[i * 3] * b[0] + p[i * 3 + 1] * b[1] + p[i * 3 + 2] * b[2];
  }
  return uv;
}
function toMesh(z: Npz, l: number, mats: (id: number, name: string) => THREE.Material): THREE.Mesh {
  const name = `lod${l}`; if (!z[`pos${l}`]) l = 2; // buildings with a single farther stage
  const g = new THREE.BufferGeometry(), idx = z[`idx${l}`].data as Uint32Array, em = z[`em${l}`].data as Uint8Array;
  g.setAttribute('position', new THREE.BufferAttribute(z[`pos${l}`].data as Float32Array, 3)); g.setAttribute('normal', new THREE.BufferAttribute(z[`nrm${l}`].data as Float32Array, 3)); g.setAttribute('uv', new THREE.BufferAttribute(ownUv(z[`uv${l}`].data as Float32Array, z[`pos${l}`].data as Float32Array, z[`nrm${l}`].data as Float32Array), 2)); g.setAttribute('em', new THREE.BufferAttribute(em, 4, true));
  const by = new Map<number, number[]>(); for (let i = 0; i < idx.length; i += 3) { const m = em[idx[i] * 4]; let a = by.get(m); if (!a) by.set(m, (a = [])); a.push(idx[i], idx[i + 1], idx[i + 2]); }
  const all: number[] = [], list: THREE.Material[] = []; for (const [m, a] of by) { g.addGroup(all.length, a.length, list.length); list.push(mats(m, nameOf.get(m) ?? '?')); for (const v of a) all.push(v); }
  g.setIndex(all); const o = new THREE.Mesh(g, list); o.castShadow = o.receiveShadow = true; o.layers.enable(LAYER_SHADOW_PROXY); o.name = name; return o;
}

// Flat colours of the ground classes in public/assets/world/world.json (lawn, concrete walk, brick, asphalt, mulch, leaf litter, gravel, stone, deck, turf, track, water, metal, garden, golf, sports, clay, sand, court, kerb, meadow, creek).
const GROUND = [0x66753f, 0xb3aea3, 0x99604f, 0x55565a, 0x6b4c39, 0x7a6850, 0x9f988b, 0xaaa79f, 0x86705a, 0x4f7a3f, 0x8c4a3e, 0x40565e, 0x8f9396, 0x6c7a44, 0x6f8a45, 0x68813f, 0xa9785a, 0xc9b98e, 0x5c6b74, 0xa3a099, 0x7f8050, 0x837a6c];
let surface: Promise<{ d: Uint8Array; cols: number; rows: number; x0: number; y1: number; res: number }> | null = null;
/** walks: outlines (campus metres) that the building asks tools/ground to pave with the next build of the ground. */
async function groundMap(cx: number, cz: number, half: number, walks: [number, number][][] = []): Promise<THREE.DataTexture> {
  surface ??= (async () => { const root = `${import.meta.env.BASE_URL}assets/`, w = (await (await fetch(`${root}world/world.json`)).json()).surface as { file: string; cols: number; rows: number; x0: number; y1: number; res: number }; const r = await fetch(root + w.file), b = new Uint8Array(await r.arrayBuffer()); return { ...w, d: b[0] === 0x1f ? new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()) : b }; })();
  const s = await surface, n = Math.round((half * 2) / s.res), px = new Uint8Array(n * n * 4);
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) { const col = Math.floor((cx - half + (c + .5) * s.res - s.x0) / s.res), row = Math.floor((s.y1 - (-(cz + half) + (r + .5) * s.res)) / s.res), k = col >= 0 && row >= 0 && col < s.cols && row < s.rows ? s.d[row * s.cols + col] : 0, h = GROUND[k] ?? 0xff00ff; px.set([h >> 16, (h >> 8) & 255, h & 255, 255], (r * n + c) * 4); }
  for (const q of walks) {
    const c0 = Math.min(...q.map((p) => p[0])), c1 = Math.max(...q.map((p) => p[0])), r0 = Math.min(...q.map((p) => p[1])), r1 = Math.max(...q.map((p) => p[1])), u = (x: number) => (x - cx + half) / s.res, v = (y: number) => (y + cz + half) / s.res;
    for (let r = Math.max(0, Math.floor(v(r0))); r < Math.min(n, v(r1)); r++) for (let c = Math.max(0, Math.floor(u(c0))); c < Math.min(n, u(c1)); c++) if (within(q, cx - half + (c + .5) * s.res, -(cz + half) + (r + .5) * s.res)) px.set([179, 174, 163], (r * n + c) * 4);
  }
  const t = new THREE.DataTexture(px, n, n); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
}

interface Pit { ring: [number, number][]; z: number; open?: boolean }
const within = (r: [number, number][], x: number, y: number): boolean => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if (r[i][1] > y !== r[j][1] > y && x < ((r[j][0] - r[i][0]) * (y - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c; return c; };

/** pits: places under a building (campus outline) where the ground has to lie lower than the drawn terrain, for example the lowest floor of a parking deck; open ones (stairs to a basement) are cut out, the model draws what is in them. */
function terrainPatch(t: TerrainData, cx: number, cz: number, half: number, map: THREE.Texture | null, pits: Pit[] = []): THREE.Mesh {
  // The triangles of the game: 1 m cells split from north-west to south-east, small meshes of their own where a wall or a stair crosses a cell, and the upright faces of those steps.
  const n = half * 2, x0 = Math.round(cx) - half, z0 = Math.round(cz) - half, { x0: gx, y1: gy, cols, rows } = t.core.info, w = n + 3, H = new Float32Array(w * w), P: number[] = [], N: number[] = [], S: number[] = [];
  const low = (x: number, y: number, z: number): number => { for (const q of pits) if (!q.open && y > q.z && within(q.ring, x, -z)) y = q.z; return y; };
  for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) { const x = x0 + i - 1, z = z0 + j - 1, c = x - gx, r = gy + z; H[j * w + i] = low(x, c >= 0 && r >= 0 && c < cols && r < rows ? t.core.info.offset + t.core.info.scale * t.core.data[r * cols + c] : t.height(x, z), z); }
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const x = x0 + i, z = z0 + j, k = steps?.find(x - gx, gy + z) ?? -1;
    if (k < 0) { for (const [a, b] of [[0, 0], [1, 1], [1, 0], [0, 0], [0, 1], [1, 1]]) { const m = (j + 1 + b) * w + i + 1 + a; P.push(x + a, H[m], z + b); N.push((H[m - 1] - H[m + 1]) / 2, 1, (H[m - w] - H[m + w]) / 2); } continue; }
    const s = steps!, seen = new Map<string, [number, number, number]>(), at = (m: number): [number, number, number] => [x + s.u[m], low(x + s.u[m], s.h[m], z + s.v[m]), z + s.v[m]], a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
    for (let q = s.tfirst[k]; q < s.tfirst[k + 1]; q++) {
      const v = [0, 1, 2].map((m) => s.tri[q * 3 + m]); a.set(...at(v[0])); b.set(...at(v[1])).sub(a); c.set(...at(v[2])).sub(a); b.cross(c); if (b.y < 0) { v.reverse(); b.negate(); } b.normalize(); for (const m of v) { P.push(...at(m)); N.push(b.x, b.y, b.z); }
      for (let m = 0; m < 3; m++) {
        const e = [v[m], v[(m + 1) % 3]].sort((f, h) => s.u[f] - s.u[h] || s.v[f] - s.v[h]), key = e.map((f) => `${s.u[f]},${s.v[f]}`).join(), o = seen.get(key);
        if (!o) seen.set(key, [s.face[q], e[0], e[1]]); else if (o[0] !== s.face[q]) for (const f of [o[1], o[2], e[1], o[1], e[1], e[0]]) S.push(...at(f));
      }
    }
  }
  const g = new THREE.BufferGeometry(), top = P.length / 3, all = new Float32Array(P.length + S.length), nr = new Float32Array(all.length), uv = new Float32Array((all.length / 3) * 2); all.set(P); all.set(S, P.length); nr.set(N); for (let i = 0; i < top; i++) { uv[i * 2] = (P[i * 3] - x0) / n; uv[i * 2 + 1] = 1 - (P[i * 3 + 2] - z0) / n; }
  for (let i = P.length; i < all.length; i += 9) { const a = new THREE.Vector3(...all.subarray(i, i + 3)), b = new THREE.Vector3(...all.subarray(i + 3, i + 6)).sub(a), c = new THREE.Vector3(...all.subarray(i + 6, i + 9)).sub(a); b.cross(c).normalize(); for (let m = 0; m < 9; m += 3) nr.set([b.x, b.y, b.z], i + m); }
  g.setAttribute('position', new THREE.BufferAttribute(all, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nr, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.addGroup(0, top, 0); g.addGroup(top, all.length / 3 - top, 1);
  const mat = new THREE.MeshStandardMaterial({ color: map ? 0xffffff : 0x66753f, map, roughness: 1 }), cut = pits.filter((q) => q.open).flatMap((q) => q.ring.map((a, i) => new THREE.Vector4(...a, ...q.ring[(i + 1) % q.ring.length])));
  if (cut.length) {
    mat.customProgramCacheKey = () => `pits${cut.length}`;
    mat.onBeforeCompile = (s) => {
      s.uniforms.uPit = { value: cut }; s.vertexShader = `varying vec2 vCampus;\n${s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vCampus = vec2( position.x, - position.z );')}`;
      s.fragmentShader = `uniform vec4 uPit[${cut.length}]; varying vec2 vCampus;\n${s.fragmentShader.replace('void main() {', `void main() { bool hole = false; for ( int i = 0; i < ${cut.length}; i ++ ) { vec4 e = uPit[ i ]; if ( ( e.y > vCampus.y ) != ( e.w > vCampus.y ) && vCampus.x < ( e.z - e.x ) * ( vCampus.y - e.y ) / ( e.w - e.y ) + e.x ) hole = ! hole; } if ( hole ) discard;`)}`;
    };
  }
  const m = new THREE.Mesh(g, [mat, new THREE.MeshStandardMaterial({ color: 0x9a9488, roughness: 1, side: THREE.DoubleSide })]); m.receiveShadow = true; m.name = 'ground'; return m;
}
let steps: CutCells | null = null;

const stage = createStage({ ground: false }); const { scene, camera, controls } = stage; const info = document.getElementById('info')!;

/** Photo viewpoint: campus metres x east, y north, h world height; degrees; fov vertical; cx, cy: principal point off the middle, as a fraction of the picture; asp: vertical stretch of the picture. */
interface Cam { x: number; y: number; h: number; head: number; pitch: number; roll?: number; fov: number; cx?: number; cy?: number; asp?: number }
let fixed: { pos: THREE.Vector3; q: THREE.Quaternion; ahead: THREE.Vector3 } | null = null;
function setCam(o: Cam): void {
  const hd = THREE.MathUtils.degToRad(o.head), pt = THREE.MathUtils.degToRad(o.pitch), pos = new THREE.Vector3(o.x, o.h, -o.y), dir = new THREE.Vector3(Math.sin(hd) * Math.cos(pt), Math.sin(pt), -Math.cos(hd) * Math.cos(pt));
  camera.clearViewOffset(); camera.aspect = innerWidth / innerHeight; camera.fov = o.fov; const cx = o.cx ?? 0, cy = o.cy ?? 0;
  if (cx || cy) { const w = innerWidth, h = innerHeight, W = w * (1 + 2 * Math.abs(cx)), H = h * (1 + 2 * Math.abs(cy)); camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(o.fov) / 2) * H / h)); camera.aspect = W / H; camera.setViewOffset(W, H, cx < 0 ? 2 * w * -cx : 0, cy < 0 ? 2 * h * -cy : 0, w, h); }
  camera.updateProjectionMatrix(); if (o.asp && o.asp !== 1) { camera.projectionMatrix.elements[5] *= o.asp; camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert(); }
  const m = new THREE.Matrix4().lookAt(pos, pos.clone().add(dir), new THREE.Vector3(0, 1, 0)); const q = new THREE.Quaternion().setFromRotationMatrix(m).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), THREE.MathUtils.degToRad(-(o.roll ?? 0))));
  controls.target.copy(pos).addScaledVector(dir, 0.5); camera.position.copy(pos); fixed = { pos, q, ahead: pos.clone().addScaledVector(dir, 40) };   // the stage lays the shadow maps round the target: as in the game, round the visitor
}
addEventListener('pointerdown', () => { if (fixed) controls.target.copy(fixed.ahead); fixed = null; }); stage.onFrame(() => { if (fixed) { camera.position.copy(fixed.pos); camera.quaternion.copy(fixed.q); camera.updateMatrixWorld(); } });

try {
  const slug = params.get('slug') ?? '_example-cottage', assets = new Assets(stage.renderer), show = params.get('show'), src = await materialSource(assets), cache = new Map<number, THREE.Material>();
  const mats = (id: number, name: string): THREE.Material => { let m = cache.get(id); if (!m) cache.set(id, (m = src?.(id, name) ?? simpleMaterial(name, show))); return m; };
  const url = (s: string) => `${import.meta.env.BASE_URL}.cache/buildings/${s}.npz`, z = await loadNpz(url(slug)), meta = JSON.parse(z.meta.data as string) as BuildingMeta, b = meta.bbox, c = new THREE.Vector3((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2);
  const lod = params.get('lod') ?? '0', terrain = await loadTerrain(assets), cut = (terrain.core.info as { cut?: CutInfo }).cut, half = num('patch', 140), ground = async (x: number, zz: number, m: BuildingMeta): Promise<THREE.Mesh> => terrainPatch(terrain, x, zz, half, params.get('ground') === 'plain' ? null : await groundMap(Math.round(x), Math.round(zz), half, m.paving), m.pits); if (cut) addSteps(terrain.core, (steps = new CutCells({ data: await assets.bytes(cut.file), offset: terrain.core.info.offset, scale: terrain.core.info.scale }))); scene.add(await ground(c.x, c.z, meta));
  const levels = lod === 'all' ? [0, 1, 2] : [Number(lod)], w = Math.hypot(b[3] - b[0], b[5] - b[2]) * .95;
  for (const l of levels) { const o = toMesh(z, l, mats); if (levels.length > 1) o.position.x = (l - 1) * w; scene.add(o); if (params.get('wire')) { const k = new THREE.Mesh(o.geometry, new THREE.MeshBasicMaterial({ color: 0x000000, wireframe: true, transparent: true, opacity: .35 })); k.position.copy(o.position); scene.add(k); } }
  const extra = (key: string, colour: number) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(z[`${key}_pos`].data as Float32Array, 3)); g.setIndex(new THREE.BufferAttribute(z[`${key}_idx`].data as Uint32Array, 1)); g.computeVertexNormals(); scene.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: colour, roughness: 1, flatShading: true })), new THREE.LineSegments(new THREE.EdgesGeometry(g, 10), new THREE.LineBasicMaterial({ color: 0x000000 }))); };
  if (params.get('col')) { scene.getObjectByName('lod0')?.removeFromParent(); extra('col', 0x4f9dd0); }
  if (params.get('shd')) { scene.getObjectByName('lod0')?.removeFromParent(); extra('shadow', 0xd09a4f); }
  if (params.get('near')) await neighbours(slug, c, url, mats, terrain);
  if (params.get('sky') !== 'plain') (await attachToStage(stage, { hour: 14.5, day: 110, weather: 'clear' })).snap();
  if (params.has('cam')) { const [x, y, h] = params.get('cam')!.split(',').map(Number); setCam({ x, y, h, head: num('head', 0), pitch: num('pitch', 0), roll: num('roll', 0), fov: num('fov', 50), cx: num('cx', 0), cy: num('cy', 0), asp: num('asp', 1) });
  } else stage.look({ target: [c.x + num('tx', 0), c.y + num('ty', 0), c.z + num('tz', 0)], dist: num('dist', Math.max(b[3] - b[0], b[5] - b[2]) * 1.3), az: num('az', 215), el: num('el', 14), fov: num('fov', 40) });
  if (params.get('photo')) { const i = new Image(); i.id = 'photo'; i.src = import.meta.env.BASE_URL + params.get('photo')!; i.style.opacity = String(num('mix', .5)); document.body.append(i); await i.decode(); }
  if (!params.get('quiet')) info.textContent = `${meta.name}  LOD ${lod}  ${levels.map((l) => `${meta.tris[l]} triangles`).join(' / ')}`;
  /** Another building instead of this one, without loading the page again: for contact sheets (tools/buildings/camera.py). */
  const swap = async (name: string, l = levels[0]): Promise<void> => {
    const q = await loadNpz(url(name)), m = JSON.parse(q.meta.data as string) as BuildingMeta, k = m.bbox, old = scene.children.filter((o) => /^(lod\d|ground)$/.test(o.name)) as THREE.Mesh[]; const add = [toMesh(q, l, mats), await ground((k[0] + k[3]) / 2, (k[2] + k[5]) / 2, m)];
    for (const o of old) { o.removeFromParent(); o.geometry.dispose(); if (o.name === 'ground') for (const mt of [o.material].flat() as THREE.MeshStandardMaterial[]) { mt.map?.dispose(); mt.dispose(); } } scene.add(...add); stage.shadows.invalidate();
  };
  Object.assign(window, { __building: { meta, npz: z, cam: setCam, swap } }); stage.shadows.invalidate(); stage.ready();
} catch (e) { info.textContent = String((e as Error).message); console.error(e); (window as unknown as { __ready: string }).__ready = `error: ${(e as Error).message}`; }

async function neighbours(self: string, c: THREE.Vector3, url: (s: string) => string, mats: (id: number, name: string) => THREE.Material, terrain: TerrainData): Promise<void> {
  const list = (await (await fetch(`${import.meta.env.BASE_URL}data/geo/buildings.json`)).json()) as { id: string; name: string | null; footprint: [number, number][]; ground: { min: number }; roof: { p50?: number; p90?: number } }[];
  const done: { slug: string; osm: string[]; bbox?: number[] }[] = await fetch(`${import.meta.env.BASE_URL}.cache/buildings/index.json`).then((r) => (r.ok ? r.json() : [])).catch(() => []); const have = new Set<string>(); const own = JSON.parse((await loadNpz(url(self))).meta.data as string).osmIds as string[]; own.forEach((i) => have.add(i));
  const close = done.filter((d) => d.slug !== self && `_dev-${d.slug}` !== self && !d.osm.some((i) => have.has(i)) && (!d.bbox || Math.hypot((d.bbox[0] + d.bbox[3]) / 2 - c.x, (d.bbox[2] + d.bbox[5]) / 2 - c.z) < 260));
  await Promise.all(close.map(async (d) => { const z = await loadNpz(url(d.slug)).catch(() => null); if (!z) return; d.osm.forEach((i) => have.add(i)); scene.add(toMesh(z, 1, mats)); }));
  const grey = new THREE.MeshStandardMaterial({ color: 0xb8b4ac, roughness: 1 });
  for (const o of list) { const f = o.footprint, x = f.reduce((a, p) => a + p[0], 0) / f.length, y = f.reduce((a, p) => a + p[1], 0) / f.length; if (have.has(o.id) || !o.roof.p50 || Math.hypot(x - c.x, -y - c.z) > 220) continue; const s = new THREE.Shape(f.map((p) => new THREE.Vector2(p[0], p[1]))), lo = Math.min(o.ground.min, terrain.height(x, -y)) - 1; const g = new THREE.ExtrudeGeometry(s, { depth: Math.max(o.roof.p50 - lo, 2), bevelEnabled: false }).rotateX(-Math.PI / 2).translate(0, lo, 0); const m = new THREE.Mesh(g, grey); m.castShadow = m.receiveShadow = true; scene.add(m); }
}
