import * as THREE from 'three';
import type { PropField, PropNode } from '../../world/props/field.ts';
import { daylight } from '../../render/post.ts';
import type { Hold } from '../hands.ts';
import type { Craft, Remote } from './model.ts';

/**
 * The drone and its controller, put together from the parts of the prop library (tools/props/handheld.py; the numbers here are the ones over there, in metres).
 * The parts are stored ten times too large: every node gets the scale 0.1, and whatever moves hangs on a plain group, never under a node.
 */
const D = Math.PI / 180, TAU = Math.PI * 2, V = (x: number, y: number, z: number): THREE.Vector3 => new THREE.Vector3(x, y, z), smooth = (a: number, b: number, x: number): number => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const SIDES = [1, -1] as const;
type Part = (kind: string, to: THREE.Object3D, p?: THREE.Vector3) => PropNode;
const parts = (f: PropField): Part => (kind, to, p) => { const n = f.node(kind); n.scale.setScalar(0.1); if (p) n.position.copy(p); to.add(n); return n; };
const frame = (to: THREE.Object3D, p?: THREE.Vector3): THREE.Group => { const g = new THREE.Group(); if (p) g.position.copy(p); to.add(g); return g; };
/** Brightness of a lamp, 0 … 1 (more is allowed). Dark ones are taken out: the dark cover of the body stands behind them. */
const shine = (n: PropNode, k: number): void => { n.visible = k > 0.01; n.tint.setScalar(k); };

/** Hinges of the left arms (the right ones mirrored), length to the motor, where an arm points when it is out and when it is folded: degrees from ahead to the left. A rear arm turns over by half a turn about a level axle. */
const FRONT = { at: V(0.0355, 0.005, 0.055), length: 0.095, out: 65, shut: 174 }, REAR = { at: V(0.035, -0.008, -0.062), length: 0.09, out: 112, axle: 59.5 };
/** Blades above the axis of the arm; their pins from the axis of the motor. Folded: the hub about its axis, then either blade about its pin; for a rotor that turns to the left. */
const ROTOR = 0.0154, PIN = 0.0075, HUB = { f: 146, r: 132 }, FOLD = [40, -140];
const YAW = V(0, -0.001, 0.052), ROLL = V(0, -0.0145, 0.0525), PITCH = V(0, -0.0145, 0.0675);
/** Radians a second at full power; below this share of it the blades swing in, and the rotors come to rest where the blades lie along the arms. */
const FAST = 170, LOOSE = 0.25;

export interface RealCraft extends Craft { /** The cover over the camera; hidden. */ cap: PropNode; /** Goes in by 0.001 along -Y. */ power: PropNode; /** Four lamps of the battery, from the right to the left. */ battery(level: number): void; /** The folded drone taken from its right side, fingers under it. */ side: Hold }
export function realCraft(f: PropField): RealCraft {
  const object = new THREE.Group(), put = parts(f); object.name = 'drone'; put('uav_body', object); const cap = put('uav_cap', object); cap.visible = false;
  const front: [THREE.Group, 1 | -1][] = [], rear: [THREE.Group, 1 | -1][] = [], ends: PropNode[] = [], rotors: { hub: THREE.Group; pins: THREE.Group[]; blades: PropNode[]; blur: PropNode; turn: 1 | -1; rest: number }[] = [];
  for (const back of [false, true]) for (const side of SIDES) {
    const a = back ? REAR : FRONT, hinge = frame(object, V(side * a.at.x, a.at.y, a.at.z)); put(back ? (side > 0 ? 'uav_arm_rl' : 'uav_arm_rr') : 'uav_arm_f', hinge); (back ? rear : front).push([hinge, side]);
    const end = frame(hinge, V(0, 0, a.length)), hub = frame(end), turn = (back ? -side : side) as 1 | -1, blades: PropNode[] = []; ends.push(put(back ? 'uav_lamp_r' : 'uav_lamp_f', end)); put('uav_hub', hub);
    const pins = [PIN, -PIN].map((z) => { const g = frame(hub, V(0, ROTOR, z)); blades.push(put(turn > 0 ? 'uav_blade_l' : 'uav_blade_r', g)); return g; }), blur = put('uav_blur', end, V(0, ROTOR, 0)); blur.visible = false;
    rotors.push({ hub, pins, blades, blur, turn, rest: (back ? HUB.r : HUB.f) * turn * D });
  }
  const yaw = frame(object, YAW), roll = frame(yaw, ROLL.clone().sub(YAW)), pitch = frame(roll, PITCH.clone().sub(ROLL)); put('uav_gim_yaw', yaw); put('uav_gim_roll', roll); put('uav_gimbal', pitch);
  const dot = put('uav_dot', pitch, V(-0.0083, 0.0066, 0.009)), power = put('uav_power', object, V(0, 0.02434, -0.036)), leds = [-3, -1, 1, 3].map((k) => put('uav_led', object, V(0.0035 * k, 0.0244, -0.019)));
  const strips = SIDES.map((s) => { const n = put('uav_strip', object, V(s * 0.0284, -0.0012, -0.003)); if (s < 0) n.rotation.y = Math.PI; return n; });
  const Q = new THREE.Quaternion(), UP = V(0, 1, 0), axles = SIDES.map((s) => V(Math.sin(s * REAR.axle * D), 0, Math.cos(REAR.axle * D)));
  let angle = 0, was = 0, stop: { at: number; way: number; from: number } | null = null;
  const pose = (out: number): void => { for (const r of rotors) { r.hub.rotation.y = r.rest + r.turn * angle; for (let i = 0; i < 2; i++) r.pins[i].rotation.y = i * Math.PI + FOLD[i] * r.turn * D * (1 - out); } };
  const craft: RealCraft = {
    object, cap, power,
    arms(a, b) {
      for (const [h, s] of front) h.rotation.y = s * (FRONT.shut + (FRONT.out - FRONT.shut) * a) * D;
      for (const [i, [h, s]] of rear.entries()) h.quaternion.setFromAxisAngle(UP, s * REAR.out * D).premultiply(Q.setFromAxisAngle(axles[i], s * Math.PI * (1 - b)));
    },
    spin(dt, p) {
      if (p <= 0) { angle = 0; stop = null; } else if (p < was && p < LOOSE) { stop ??= { at: angle, way: TAU - ((angle + 2.2) % TAU) + 2.2, from: p }; angle = stop.at + stop.way * (1 - Math.min(1, p / stop.from)); } else { stop = null; angle = (angle + p * FAST * dt) % TAU; }
      was = p; pose(smooth(0, LOOSE, p)); for (const r of rotors) { r.blur.visible = p > 0.3; r.blades[0].visible = r.blades[1].visible = p < 0.5; if (p > 0.3) r.blur.rotation.y = (r.blur.rotation.y + r.turn * 7 * dt) % TAU; }
    },
    look(p, y, r) { yaw.rotation.y = y; roll.rotation.z = -r; pitch.rotation.x = -p; },
    lamps(strip, end, status) { for (const n of strips) shine(n, strip); for (const n of ends) shine(n, end); shine(dot, status); },
    battery(level) { for (const [i, n] of leds.entries()) shine(n, Math.min(1, Math.max(0, level * 4 - i))); },
    lens: V(0, -0.0145, 0.0808), palm: { at: [0.006, -0.0245, -0.012], fingers: [0, 0, 1], palm: [-0.06, 1, 0], curl: [0, 0, 0.02] }, side: { at: [-0.047, 0.004, -0.008], fingers: [0.12, -1, 0.12], palm: [1, 0.12, 0], curl: [0.35, 0.62, 0.62] },
    dispose() { object.removeFromParent(); f.release(object); },
  };
  craft.arms(0, 0); craft.spin(0, 0); craft.lamps(0, 0, 0); craft.battery(0); return craft;
}

export interface RealRemote extends Remote {
  /** The glass with the picture: give its material an `emissiveMap`. */ screen: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>; /** 0 folded … 1 out. */ aerials(out: number): void; /** Left, right; turned about Y. */ dials: THREE.Object3D[];
  /** REC and picture: go in by 0.001 along their own -Z. */ releases: PropNode[]; /** H and ON/OFF: go down by 0.001. */ buttons: PropNode[]; battery(level: number): void;
}
export function realRemote(f: PropField): RealRemote {
  const object = new THREE.Group(), put = parts(f); object.name = 'remote'; put('uav_remote', object);
  const sticks = SIDES.map((s) => { const g = frame(object, V(s * 0.075, 0, 0.015)); put('uav_stick', g); return g; }), dials = SIDES.map((s) => { const g = frame(object, V(s * 0.066, 0.0024, 0.0442)); put('uav_dial', g); return g; });
  const releases = SIDES.map((s) => { const g = frame(object, V(s * 0.08135, 0.0024, 0.04605)); g.rotation.y = s * 40 * D; return put(s > 0 ? 'uav_rec' : 'uav_photo', g); }), buttons = SIDES.map((s) => put(s > 0 ? 'uav_home' : 'uav_onoff', object, V(s * 0.075, 0.011, -0.013)));
  const rods = SIDES.map((s) => { const g = frame(object, V(s * 0.0445, 0.0026, 0.0454)); put('uav_antenna', g); return g; }), leds = [3, 1, -1, -3].map((k) => put('uav_led', object, V(-0.0736 + k * 0.0027, 0.0109, -0.027)));
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.114, 0.0641).rotateX(-Math.PI / 2).rotateY(Math.PI) as THREE.BufferGeometry, new THREE.MeshStandardMaterial({ color: 0x050607, roughness: 0.08, emissive: 0xffffff, emissiveIntensity: 0 })); screen.position.set(0, 0.01078, -0.008); screen.receiveShadow = true; object.add(screen);
  const thumbs = [V(0, 0, 0), V(0, 0, 0)] as const, tips = (): void => { for (let i = 0; i < 2; i++) thumbs[i].set(0, 0.0186, 0).applyEuler(sticks[i].rotation).add(sticks[i].position); };
  const hold = (s: number): Hold => ({ at: [s * 0.084, -0.018, 0.003], fingers: [-s * 0.46, -0.36, 0.81], palm: [-s * 0.62, 0.78, 0], curl: [0.35, 0.33, 0.4], elbow: [s * 0.55, -1, -0.15] });
  const remote: RealRemote = {
    object, thumbs, left: hold(1), right: hold(-1), screen, dials, releases, buttons,
    sticks(lx, ly, rx, ry) { sticks[0].rotation.set(ly * 20 * D, 0, lx * 20 * D); sticks[1].rotation.set(ry * 20 * D, 0, rx * 20 * D); tips(); },
    aerials(out) { for (const [i, s] of SIDES.entries()) rods[i].rotation.y = s * (-90 + 108 * out) * D; },
    battery(level) { for (const [i, n] of leds.entries()) shine(n, Math.min(1, Math.max(0, level * 4 - i))); },
    /** Like a real one it is as bright as its surroundings ask for: the exposure of the picture is taken out again. */
    glow(on) { screen.material.emissiveIntensity = on * 0.55 * (1 - 0.35 * daylight.night) / (daylight.exposure || 0.6); remote.battery(on > 0.02 ? 1 : 0); },
    dispose() { object.removeFromParent(); f.release(object); screen.geometry.dispose(); screen.material.dispose(); },
  };
  remote.sticks(0, 0, 0, 0); remote.aerials(0); remote.glow(0); return remote;
}
