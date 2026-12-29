import * as THREE from 'three';
import type { PropField, PropNode } from '../../../world/props/field.ts';
import type { Trio } from '../../contracts.ts';
import type { Hold } from '../../hands.ts';
import { figures, span } from './figures.ts';

/**
 * The laser hypsometer: a monocular that measures how far away something is and how steeply one looks at it. Put together from the parts of the prop library (tools/props/handheld.py; the numbers here are the ones over there, in metres).
 * Its frame: origin in the palm of the right hand, +Y up, +Z where it aims, +X to the left of whoever holds it. Parts that one holds are stored ten times too large.
 */
const V = (x = 0, y = 0, z = 0): THREE.Vector3 => new THREE.Vector3(x, y, z), MID = V(0.0196, 0.005, 0.006), at = (x: number, y: number, z: number): THREE.Vector3 => V(x, y, z).add(MID), TOP = 0.0344;
/** Where the eye belongs: from there one looks along +Z. */ export const EYE = at(0, 0.015, -0.081);
/** Middle of the display on its left side. */ export const FACE = at(0.02056, 0.003, -0.003);
/** Its middle. */ export const MIDDLE = at(0, 0, 0);
/** A hold with the thumb where the thing wants it: its tip seen from the hand (across, along the fingers, out of the palm), and where it would lie by itself with the fingers closed so far. */
export interface Grip extends Hold { elbow: Trio; tip: Trio; loose: Trio }
/**
 * The right hand lies over the instrument from behind: the index finger on the key, thumb underneath, nothing before the two lenses or the display; with the eyepiece at the eye the wrist stays beside the cheek. The left one carries the front in its hollow, thumb up the left side, the fingers round to the right one, below those of the right hand.
 * Found by a search over the real skin of both bodies (all men have the same hands, and all women) against the shape of the thing, and tried on both with the arms of this game: pads touch it, nothing goes in deeper than soft skin gives way.
 */
export const GRIPS: Readonly<Record<'m' | 'f', { right: Grip; left: Grip }>> = {
  m: {
    right: { at: [-0.0249, 0.0099, -0.015], fingers: [0.352, 0.788, 0.505], palm: [0.382, -0.613, 0.691], curl: [0.159, 0.22, 0.205], elbow: [-0.66, -0.74, -0.08], tip: [0.0685, -0.0366, 0.0249], loose: [0.0673, -0.0167, 0.0075] },
    left: { at: [0.0065, -0.0357, 0.0394], fingers: [-0.868, 0.491, 0.069], palm: [0.326, 0.671, -0.666], curl: [0.563, 0.431, 0.451], elbow: [0.45, -0.85, 0.1], tip: [-0.0475, -0.0323, 0.0064], loose: [-0.0757, -0.0264, 0.0067] },
  },
  f: {
    right: { at: [-0.0258, 0.0076, -0.0179], fingers: [0.424, 0.765, 0.486], palm: [0.298, -0.624, 0.722], curl: [0.201, 0.268, 0.238], elbow: [-0.66, -0.74, -0.08], tip: [0.0709, -0.0251, 0.0241], loose: [0.0658, -0.0095, -0.0026] },
    left: { at: [0.0063, -0.0369, 0.029], fingers: [-0.771, 0.562, 0.3], palm: [0.245, 0.696, -0.675], curl: [0.444, 0.498, 0.527], elbow: [0.45, -0.85, 0.1], tip: [-0.0611, -0.0156, -0.0031], loose: [-0.0703, -0.0147, -0.0014] },
  },
};

const PX = 304, PY = 204, INK = 'rgba(18,24,20,.93)', GHOST = 'rgba(18,24,20,.055)', DOWN = V(0, -1, 0), T = V(), Q = new THREE.Quaternion();

export class Device {
  readonly object = new THREE.Group(); private fire: PropNode; private mode: PropNode; private strap = new THREE.Group(); private way = V(0, -1, 0); private speed = V(); private canvas = document.createElement('canvas'); private pen: CanvasRenderingContext2D; private map: THREE.CanvasTexture; private glass: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshStandardMaterial>; private said = ''; private gone = 0;
  constructor(private field: PropField) {
    const o = this.object, part = (kind: string, to: THREE.Object3D, p?: THREE.Vector3): PropNode => { const n = field.node(kind); n.scale.setScalar(0.1); if (p) n.position.copy(p); to.add(n); return n; };
    o.name = 'hypsometer'; o.matrixAutoUpdate = false; part('hypsometer', o); this.fire = part('hypso_fire', o, at(0, TOP, 0.013)); this.mode = part('hypso_mode', o, at(0, TOP, -0.011)); this.strap.position.copy(at(-0.009, -0.0306, -0.05)); o.add(this.strap); part('hypso_strap', this.strap);
    this.canvas.width = PX; this.canvas.height = PY; this.pen = this.canvas.getContext('2d')!; const m = (this.map = new THREE.CanvasTexture(this.canvas)); m.colorSpace = THREE.SRGBColorSpace; m.anisotropy = 4;
    const g = (this.glass = new THREE.Mesh(new THREE.PlaneGeometry(0.038, 0.0254).rotateY(Math.PI / 2) as THREE.PlaneGeometry, new THREE.MeshStandardMaterial({ transparent: true, map: m, roughness: 0.25, depthWrite: false }))); g.position.copy(FACE); g.renderOrder = 1; o.add(g); this.show('', '', '');
  }
  /** The key goes down by a millimetre: 0 … 1. */
  press(k: number): void { this.fire.position.y = TOP + MID.y - 0.001 * k; }
  /** The strap falls where down is, a little late. */
  hang(dt: number): void { const { way, speed } = this, s = Math.min(dt, 0.05); T.copy(DOWN).applyQuaternion(Q.setFromRotationMatrix(this.object.matrix).invert()); speed.addScaledVector(T.sub(way), 90 * s).multiplyScalar(Math.exp(-5 * s)); way.addScaledVector(speed, s).normalize(); this.strap.quaternion.setFromUnitVectors(DOWN, way); }
  /** What stands on the display: a word above, the number, its unit. Written anew only when it is something else. */
  show(tag: string, value: string, unit: string): void {
    const key = `${tag}|${value}|${unit}`; if (key === this.said) return; this.said = key; const c = this.pen, h = 92; c.clearRect(0, 0, PX, PY); if (tag || value) {
      const w = span('888.8', h), x = 26; c.font = '700 34px "Open Sans", "Segoe UI", Arial, sans-serif'; c.textBaseline = 'alphabetic'; c.textAlign = 'left'; c.fillStyle = INK; c.fillText(tag, 24, 48); figures(c, '888.8', x, 168, h, GHOST); figures(c, ' '.repeat(Math.max(0, 4 - value.replace('.', '').length)) + value, x, 168, h, INK); c.fillText(unit, x + w + 12, 168);
      c.fillRect(PX - 74, 22, 44, 22); c.fillRect(PX - 30, 28, 5, 10); /* the battery is full */
    } this.map.needsUpdate = true;
  }
  /** The matrix of the object is written by whoever holds it. */
  placed(): void { this.object.matrixWorldNeedsUpdate = true; }
  dispose(): void { if (this.gone++) return; this.object.removeFromParent(); this.field.release(this.object); this.map.dispose(); this.glass.geometry.dispose(); this.glass.material.dispose(); void this.mode; }
}
