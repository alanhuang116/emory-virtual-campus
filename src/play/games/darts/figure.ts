import * as THREE from 'three';
import type { Trio } from '../../contracts.ts';
import type { Hold } from '../../hands.ts';

/**
 * What one has to know of a body to plan its movements beforehand: joints, lengths, and where the finger tips are. Rest pose of the two builds (src/characters), metres of somebody of ordinary size:
 * x to the left, y up, z ahead, from the ground between the feet.
 */
export interface Build { pelvis: Trio; spine: [Trio, Trio, Trio]; /** The right one; the left one is its mirror image. */ shoulder: Trio; upper: number; fore: number; /** From the wrist to the middle of the palm, along the fingers and out of the palm. */ palm: [number, number]; eye: Trio; ankle: Trio; /** From the ankle to the tip of the shoe. */ shoe: number; /** Root, joint and tip of the right thumb in the frame of the hand. */ thumb: [Trio, Trio, Trio]; /** What the back of somebody who stands at ease adds to the rest pose at the shoulder. */ ease: Trio; /** How a dart lies between thumb, index and middle finger when it is thrown, and where the tip of the thumb touches it. */ pinch: Hold; touch: Trio; /** The same for a dart that is drawn out of the board or laid into the other hand: held like a pen, its tip ahead along the fingers and its tail over the web beside the thumb, so that wrist and forearm stay straight behind it. */ draw: Hold; grab: Trio }
export const BUILDS: Record<'m' | 'f', Build> = {
  m: { pelvis: [0, 0.8952, 0], spine: [[0, 1.0154, -0.0016], [0, 1.1685, -0.0086], [0, 1.3212, -0.0197]], shoulder: [-0.2104, 1.4281, -0.0254], upper: 0.2859, fore: 0.271, palm: [0.0808, 0.028], eye: [-0.0319, 1.686, 0.094], ankle: [-0.117, 0.1016, -0.0145], shoe: 0.218, thumb: [[0.0326, -0.0543, -0.0213], [0.0481, -0.0343, -0.0085], [0.065, -0.0124, 0.0056]], ease: [0, 0, 0], pinch: { at: [-0.0245, 0.0048, -0.0033], fingers: [-0.085, 0.957, 0.276], palm: [0.766, -0.114, 0.632], curl: [0.401, 0.79, 0.668] }, touch: [0.0136, -0.002, 0.0008], draw: { at: [-0.0259, -0.016, 0.0205], fingers: [0, 0.784, 0.62], palm: [0.965, -0.164, 0.207], curl: [0.284, 0.626, 0.52] }, grab: [0.0002, -0.0125, -0.0032] },
  f: { pelvis: [0, 0.9233, 0], spine: [[0, 1.0436, -0.0016], [0, 1.1676, -0.0044], [0, 1.2888, -0.0176]], shoulder: [-0.1721, 1.38, -0.0605], upper: 0.2527, fore: 0.2399, palm: [0.0797, 0.028], eye: [-0.03, 1.6121, 0.0294], ankle: [-0.1184, 0.0997, -0.0625], shoe: 0.222, thumb: [[0.0317, -0.05, -0.0273], [0.0465, -0.0297, -0.0174], [0.0635, -0.0064, -0.0061]], ease: [0, 0, 0], pinch: { at: [-0.0253, 0.0019, -0.0006], fingers: [-0.143, 0.909, 0.392], palm: [0.757, -0.154, 0.634], curl: [0.313, 0.842, 0.682] }, touch: [0.015, -0.0038, 0.0025], draw: { at: [-0.0298, -0.0137, 0.0124], fingers: [0, 0.776, 0.63], palm: [0.945, -0.206, 0.253], curl: [0.175, 0.702, 0.545] }, grab: [-0.0047, -0.0116, -0.0113] },
};

const A = new THREE.Vector3(), B = new THREE.Vector3(), W = new THREE.Vector3(), Q = new THREE.Quaternion(), R = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YXZ');
/** Where a shoulder is when the back is bent forward, turned to the left and leans to the left like this, radians, and the hips are moved: as src/characters/moves.ts does it to somebody who stands. */
export function shoulder(b: Build, right: boolean, lean: number, twist: number, side: number, shift: ArrayLike<number>, at: number, out: THREE.Vector3): THREE.Vector3 {
  const s = right ? 1 : -1, bone = (from: Trio, to: Trio): void => { out.add(A.set(to[0] - from[0], to[1] - from[1], to[2] - from[2]).applyQuaternion(Q)); }; Q.setFromEuler(E.set(lean * 0.35, twist * 0.35, 0)); R.setFromEuler(E.set((lean * 0.65) / 3, (twist * 0.65) / 3, -side / 3));
  out.set(b.pelvis[0] + shift[at], b.pelvis[1] + shift[at + 1], b.pelvis[2] + shift[at + 2]); bone(b.pelvis, b.spine[0]); Q.multiply(R); bone(b.spine[0], b.spine[1]); Q.multiply(R); bone(b.spine[1], b.spine[2]); Q.multiply(R); const j = b.spine[2], e = b.ease; A.set(s * (b.shoulder[0] + e[0]) - j[0], b.shoulder[1] + e[1] - j[1], b.shoulder[2] + e[2] - j[2]).applyQuaternion(Q); return out.add(A);
}
/** The tip of the right thumb in the frame of its hand when it is bent so far and touches nothing (src/characters/limbs.ts, `grip`). */
export function thumbTip(b: Build, curl: number, out: THREE.Vector3): THREE.Vector3 {
  const [a, j, t] = b.thumb; W.set(0.756, 0.655, 0); A.set(j[0] - a[0], j[1] - a[1], j[2] - a[2]); B.set(t[0] - j[0], t[1] - j[1], t[2] - j[2]).applyAxisAngle(W, curl * 0.8).add(A).applyAxisAngle(W, curl * 0.7); return out.set(a[0] + B.x, a[1] + B.y, a[2] + B.z);
}
