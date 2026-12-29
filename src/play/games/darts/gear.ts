import * as THREE from 'three';
import type { GameContext } from '../../../core/types.ts';
import type { PropField, PropNode } from '../../../world/props/field.ts';
import { BOARD } from './board.ts';
import { Slate } from './slate.ts';

/**
 * Board, stand, line and darts, put together from the parts of the prop library (tools/props/handheld.py; the numbers here are the ones over there, in metres).
 * Whatever one holds is stored ten times too large: its node gets the scale 0.1 and hangs in a plain group, and nothing hangs under a node. Stand and line are stored as they are.
 */
const D = Math.PI / 180, V = (x = 0, y = 0, z = 0): THREE.Vector3 => new THREE.Vector3(x, y, z), group = (to?: THREE.Object3D, p?: THREE.Vector3): THREE.Group => { const g = new THREE.Group(); if (p) g.position.copy(p); to?.add(g); return g; };
const node = (f: PropField, kind: string, to: THREE.Object3D, p?: THREE.Vector3, colour?: number, scale = 0.1): PropNode => { const n = f.node(kind, colour); n.scale.setScalar(scale); if (p) n.position.copy(p); to.add(n); return n; };

/** From the middle of gravity of a dart to its tip and to its tail; how deep the tip goes in. */
export const DART = { tip: 0.055, tail: 0.1, deep: 0.006 } as const;
/** The feathers: the visitor's and the student's. */
const COLOURS = [0x1746a2, 0xd8352a];

/** One dart. Whoever knows where it is writes `at`, in the world. */
export class Dart {
  readonly object = group(); readonly at = this.object.matrix; private n: PropNode;
  constructor(private f: PropField, readonly who: 0 | 1, readonly no: number) { this.object.name = 'dart'; this.object.matrixAutoUpdate = false; this.n = node(f, 'dart', this.object, undefined, COLOURS[who]); }
  shown(scene: THREE.Object3D, on: boolean): void { if (on === !!this.object.parent) return; if (on) scene.add(this.object); else this.object.removeFromParent(); }
  moved(): void { this.object.updateMatrixWorld(true); }
  dispose(): void { this.object.removeFromParent(); this.f.release(this.n); }
}

/** Chalk, on a slate or in a hand: one kind of material and so one program for all of it. No light is worked out where there is none. */
const chalky = (map: THREE.Texture, onSlate: boolean): THREE.MeshStandardMaterial => new THREE.MeshStandardMaterial({ map, transparent: true, alphaTest: 0.004, roughness: 0.95, polygonOffset: onSlate, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
const dotted = (): THREE.DataTexture => { const t = new THREE.DataTexture(new Uint8Array([241, 239, 230, 255]), 1, 1); t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; }, masked = (): THREE.MeshBasicMaterial => new THREE.MeshBasicMaterial({ name: 'darts-mask', colorWrite: false });

/**
 * The programs for the graphics card that the stand needs besides those of the props. They are built when the game has come, beside the picture and not in it, and they stay for as long as the game does: with the last material
 * of its kind a program is thrown away, and every new stand would have to wait for it again.
 */
export class Programs {
  private dot = dotted(); private all = [chalky(this.dot, true), masked()];
  async ready({ renderer: r, camera, scene }: GameContext): Promise<void> {
    const was = r.getRenderTarget(), rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }), g = new THREE.PlaneGeometry(), bare = new THREE.BufferGeometry().setAttribute('position', g.attributes.position), both = new THREE.Group(); /* a shape without normals has a program of its own, and the mask is one */ this.all.forEach((m, i) => { const o = new THREE.Mesh(i ? bare : g, m); o.receiveShadow = true; both.add(o); }); r.setRenderTarget(rt); let done: Promise<unknown> = Promise.resolve(); try { done = r.compileAsync(both, camera, scene).catch(() => undefined); } catch (e) { console.warn('darts', e); /* then they come when they are needed */ } r.setRenderTarget(was);
    await Promise.race([done, new Promise((ok) => setTimeout(ok, 2500))]); void done.then(() => { rt.dispose(); g.dispose(); bare.dispose(); });
  }
  dispose(): void { for (const m of this.all) m.dispose(); this.dot.dispose(); }
}

/** A piece of chalk, seen only while somebody writes with it: it comes from the shelf of the door, where others like it lie. Its end is ahead, its middle 3 cm behind that. It is thinner than a dot of any shadow map. */
export class Chalk {
  readonly object = group(); readonly at = this.object.matrix; private m: THREE.Mesh; private dot = dotted();
  constructor() { this.object.name = 'chalk'; this.object.matrixAutoUpdate = false; this.m = new THREE.Mesh(new THREE.CylinderGeometry(0.0048, 0.0052, 0.06, 9), chalky(this.dot, false)); this.m.rotation.x = Math.PI / 2; this.m.receiveShadow = true; this.object.add(this.m); }
  shown(scene: THREE.Object3D, on: boolean): void { if (on === !!this.object.parent) return; if (on) scene.add(this.object); else this.object.removeFromParent(); }
  moved(): void { this.object.updateMatrixWorld(true); }
  dispose(): void { this.object.removeFromParent(); this.m.geometry.dispose(); (this.m.material as THREE.Material).dispose(); this.dot.dispose(); }
}

/** The wooden stand that students have carried out: board, the doors with their slates, the little shelves for the darts, and the line on the ground. */
export class Stand {
  /** Origin on the ground under the face of the board, which looks to -Z; whoever throws stands at z = -2.37, and +X is his left. */ readonly object = group(); /** How darts hang in the shelves, in the frame of the stand: three on the left door from the hinge outward, then three on the right one. */ readonly rests: THREE.Matrix4[] = []; /** On the left door the score, on the right one the best he has done. */ readonly slates: Slate[] = []; readonly doors: THREE.Matrix4[] = []; private meshes: THREE.Mesh[] = [];
  /** The hedge behind is painted before the cabinet that covers it, leaf by leaf. This lies in the middle of its boards, has no colour and is painted before everything else: where it is, no leaf is worked out at all. */ readonly mask: THREE.Mesh;
  constructor(private f: PropField, fine: boolean) {
    const { object, rests, slates, doors } = this, solid: number[] = [], pane = (m: THREE.Matrix4 | null, x0: number, x1: number, y0: number, y1: number, z: number): void => { for (const [x, y] of [[x1, y0], [x0, y0], [x0, y1], [x1, y0], [x0, y1], [x1, y1]]) { const p = V(x, y, z); if (m) p.applyMatrix4(m); solid.push(p.x, p.y, p.z); } };
    object.name = 'darts'; pane(null, -0.394, 0.394, 1.266, 2.174, 0.045); node(f, 'dart_stand', object, undefined, undefined, 1); node(f, 'dart_board', object, V(0, BOARD.height, 0)); node(f, 'dart_line', object, V(0, 0, -BOARD.line), undefined, 1);
    for (const s of [1, -1]) {
      const door = group(object, V(s * 0.397, 0, -0.037)); door.rotation.y = s * 12 * D; door.updateMatrix(); doors.push(door.matrix.clone()); pane(door.matrix, s > 0 ? 0.003 : -0.367, s > 0 ? 0.367 : -0.003, 1.284, 2.176, 0.0112); const slate = new Slate(fine ? 2 : 1, s as 1 | -1), m = new THREE.Mesh(new THREE.PlaneGeometry(0.27, 0.57), chalky(slate.map, true));
      m.position.set(s * 0.185, 1.8425, 0.0068); m.rotation.y = Math.PI; m.receiveShadow = true; door.add(m); slates.push(slate); this.meshes.push(m);
      for (const h of [-0.055, 0, 0.055]) rests.push(new THREE.Matrix4().compose(V(s * (0.185 + h), 1.4418, -0.032), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0.5 + h * 9)), V(1, 1, 1)).premultiply(door.matrix));
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(solid, 3)); this.mask = new THREE.Mesh(g, masked()); this.mask.renderOrder = -100; object.add(this.mask); this.meshes.push(this.mask);
  }
  dispose(): void { this.object.removeFromParent(); this.f.release(this.object); for (const m of this.meshes) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); } for (const s of this.slates) s.map.dispose(); }
}
