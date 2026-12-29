import * as THREE from 'three';
import { daylight } from '../../../render/post.ts';
import { brush } from '../../../ui/dom.ts';
import type { Atlas, P2 } from '../../../ui/geo.ts';
import type { Trio } from '../../contracts.ts';
import type { Hold } from '../../hands.ts';

/**
 * His telephone: a slab of glass and metal of the usual size, with the campus on its screen. One mesh and one material. Its frame: origin in the middle, +X to the right of whoever looks at the screen, +Y up, +Z out of the screen.
 * The map that covers everything afterwards grows out of this screen, so the two look alike: the same paper, the same roofs, the blue head with the yellow rule.
 */

/** Half its width and height, half its thickness, the round of its corners: metres. */
export const HALF = { w: 0.0358, h: 0.0734, t: 0.0039 } as const;
const ROUND = 0.0108, STEPS = 6;
/** The picture on the glass: it covers the whole front, with the black rim all round. */
const PX = 256, PY = Math.round((PX * HALF.h) / HALF.w), RIM = 9;

/** A hold, and where the tip of the thumb lies then: from the palm, to the side of the thumb, along the fingers, out of the palm. */
export interface Grip extends Hold { tip: Trio }
/**
 * In the hand of somebody who reads from it: it lies on the fingers, whose ends come round its left edge, and the thumb rests on the right one. Found by trying it with the skin of a woman's and of a man's hand, until nothing went more than a millimetre into it, everything that should touch it did,
 * and the arm was at ease, before the chest as well as before his own eyes.
 */
export const READ: Readonly<Record<'f' | 'm', Grip>> = {
  f: { at: [0.0246, -0.0493, -0.0099], fingers: [-0.854, 0.512, -0.091], palm: [-0.373, -0.481, 0.793], curl: [0.59, 0.06, 0.19], tip: [0.0611, -0.0004, -0.0309] },
  m: { at: [0.0144, -0.0582, -0.0106], fingers: [-0.813, 0.534, -0.232], palm: [-0.342, -0.116, 0.932], curl: [0.54, 0.14, 0.21], tip: [0.0688, -0.0095, -0.0126] },
};
/** And as it is pulled out of a pocket: the hand lies flat on its back. It stands on its head in there, so that it comes out the right way up. */
export const GRIP: Readonly<Record<'f' | 'm', Hold>> = {
  f: { at: [-0.0019, -0.0418, -0.0076], fingers: [-0.19, 0.982, -0.014], palm: [-0.144, -0.014, 0.989], curl: [0, 0.08, 0.04] }, m: { at: [0.0023, -0.0421, -0.009], fingers: [-0.26, 0.964, -0.056], palm: [-0.12, 0.025, 0.992], curl: [0, 0.05, 0.02] },
};

type Ring = readonly [inset: number, z: number, /** Which way it looks: 1 the front, 0 the side, −1 the back. */ tilt: number, colour: THREE.Color];
const GLASS = new THREE.Color(0.012, 0.013, 0.015), METAL = new THREE.Color(0.36, 0.37, 0.39), BACK = new THREE.Color(0.055, 0.075, 0.12), LENS = new THREE.Color(0.008, 0.009, 0.012);

/** Adds a slab with round corners to the lists: rings from the front to the back, and lids where the first and the last of them close it. `u`: the front shows the picture. */
function slab(v: number[], n: number[], c: number[], t: number[], f: number[], cx: number, cy: number, w: number, h: number, r: number, rings: readonly Ring[], picture: boolean): void {
  const N = 4 * (STEPS + 1), ring = ([inset, z, tilt, col]: Ring): number => {
    const at = v.length / 3; for (let q = 0; q < 4; q++) for (let i = 0; i <= STEPS; i++) {
      const a = (q + i / STEPS) * Math.PI / 2, ca = Math.cos(a), sa = Math.sin(a), sx = q === 0 || q === 3 ? 1 : -1, sy = q < 2 ? 1 : -1, k = Math.sqrt(1 - tilt * tilt), x = sx * (w - r) + ca * (r - inset), y = sy * (h - r) + sa * (r - inset);
      v.push(cx + x, cy + y, z); n.push(ca * k, sa * k, tilt); c.push(col.r, col.g, col.b); if (picture && tilt === 1) t.push(0.5 + x / (2 * w), 0.5 + y / (2 * h)); else t.push(0.001, 0.001);
    }
    return at;
  };
  const at = rings.map(ring); for (let i = 0; i + 1 < rings.length; i++) { const a = at[i], b = at[i + 1]; for (let j = 0; j < N; j++) { const k = (j + 1) % N; f.push(a + j, b + j, b + k, a + j, b + k, a + k); } }
  const lid = (a: number, back: boolean): void => { for (let j = 1; j + 1 < N; j++) if (back) f.push(a, a + j + 1, a + j); else f.push(a, a + j, a + j + 1); }; if (rings[0][2] === 1) lid(at[0], false); if (rings[rings.length - 1][2] === -1) lid(at[rings.length - 1], true);
}
function shape(): THREE.BufferGeometry {
  const v: number[] = [], n: number[] = [], c: number[] = [], t: number[] = [], f: number[] = [], { w, h, t: d } = HALF, disc = (x: number, y: number, r: number, z: number, col: THREE.Color): void => slab(v, n, c, t, f, x, y, r, r, r, [[0, z + 0.0012, 0, METAL], [0, z, 0, METAL], [0.0004, z, -1, col]], false);
  slab(v, n, c, t, f, 0, 0, w, h, ROUND, [[0.0011, d, 1, GLASS], [0.0011, d, 0.85, METAL], [0.0003, d - 0.0005, 0.5, METAL], [0, d - 0.0014, 0, METAL], [0, 0.0014 - d, 0, METAL], [0.0003, 0.0005 - d, -0.5, METAL], [0.0011, -d, -0.85, METAL], [0.0011, -d, -1, BACK]], true);
  const x = w - 0.0186, y = h - 0.0186; slab(v, n, c, t, f, x, y, 0.0152, 0.0152, 0.005, [[0, -d, 0, BACK], [0, -d - 0.0011, 0, BACK], [0.0006, -d - 0.0015, -0.6, BACK], [0.0009, -d - 0.0016, -1, BACK]], false); for (const [a, b] of [[0.0066, 0.0066], [0.0066, -0.0066], [-0.0066, 0]]) disc(x + a, y + b, 0.0056, -d - 0.0026, LENS);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(t, 2)); g.setIndex(f); return g;
}

/** The campus as a telephone shows it: woods, water, ways and roofs, under the head of the page. Drawn once. */
function screen(atlas: Atlas): HTMLCanvasElement {
  const [cv, g] = brush(PX, PY), k = 0.27, round = (x: number, y: number, w: number, h: number, r: number): void => { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); };
  g.fillStyle = '#000'; g.fillRect(0, 0, PX, PY); g.save(); round(RIM, RIM, PX - 2 * RIM, PY - 2 * RIM, 28); g.clip(); g.fillStyle = '#dfe1d9'; g.fillRect(0, 0, PX, PY);
  g.save(); g.translate(PX / 2, PY / 2 + 20); g.scale(k, -k); g.translate(-70, -210); const ring = (r: readonly P2[]): void => { g.moveTo(r[0][0], r[0][1]); for (let i = 1; i < r.length; i++) g.lineTo(r[i][0], r[i][1]); g.closePath(); };
  for (const [kind, colour] of [['wood', '#bccfa9'], ['grass', '#cbdbba'], ['pitch', '#b9d3a4'], ['parking', '#d3d5d5'], ['water', '#9cc3de']] as const) { g.fillStyle = colour; g.beginPath(); for (const a of atlas.areas) if (a.kind === kind && a.ring.length > 2) ring(a.ring); g.fill(); }
  g.lineJoin = 'round'; g.strokeStyle = '#fff'; for (const [kinds, w] of [['foot steps', 4.5], ['service', 6], ['road', 11]] as const) { g.lineWidth = w; g.beginPath(); for (const p of atlas.paths) if (!p.tunnel && kinds.includes(p.kind)) { g.moveTo(p.pts[0][0], p.pts[0][1]); for (let i = 1; i < p.pts.length; i++) g.lineTo(p.pts[i][0], p.pts[i][1]); } g.stroke(); }
  for (const known of [false, true]) { g.fillStyle = known ? '#8ea8d0' : '#c9cfdb'; g.beginPath(); for (const b of atlas.buildings) if (!!b.place === known && b.area > 120) ring(b.ring); g.fill(); } g.restore();
  g.fillStyle = '#002f6c'; g.fillRect(0, 0, PX, 74); g.fillStyle = '#f2a900'; g.fillRect(0, 74, PX, 5); g.fillStyle = 'rgba(255,255,255,.92)'; round(28, 45, 96, 9, 4.5); g.fill(); round(PX - 62, 24, 18, 8, 3); g.fill(); g.restore(); round(PX / 2 - 25, RIM + 9, 50, 15, 7.5); g.fillStyle = '#000'; g.fill(); return cv;
}

export class Phone {
  readonly object: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>; private picture: THREE.CanvasTexture;
  constructor(atlas: Atlas) {
    const p = (this.picture = new THREE.CanvasTexture(screen(atlas))); p.colorSpace = THREE.SRGBColorSpace; p.anisotropy = 4; p.generateMipmaps = true; p.minFilter = THREE.LinearMipmapLinearFilter;
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.22, metalness: 0.1, emissive: 0xffffff, emissiveMap: p, emissiveIntensity: 0 }), o = (this.object = new THREE.Mesh(shape(), m)); o.name = 'telephone'; o.matrixAutoUpdate = false; o.castShadow = o.receiveShadow = true; o.visible = false; o.frustumCulled = false;
  }
  /** As bright as its surroundings ask for, 0 … 1: the exposure of the picture is taken out again. */
  glow(on: number): void { this.object.material.emissiveIntensity = on * 0.6 * (1 - 0.35 * daylight.night) / (daylight.exposure || 0.6); }
  dispose(): void { const o = this.object; o.removeFromParent(); o.geometry.dispose(); o.material.dispose(); this.picture.dispose(); }
}
