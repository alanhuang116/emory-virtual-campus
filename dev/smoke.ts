import * as THREE from 'three';
import { createStage } from './stage.ts';
const s = createStage({ target: [0, 2, 0], dist: 16, az: 35, el: 10 });
const add = (g: THREE.BufferGeometry, c: number, r: number, m: number, x: number, y: number, z: number) => { const o = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m })); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; s.scene.add(o); return o; };
add(new THREE.BoxGeometry(8, 6, 4), 0xdedbd5, 0.6, 0, -3, 3, -4); add(new THREE.SphereGeometry(1, 48, 32), 0xffffff, 0.15, 1, 3, 1, 1); add(new THREE.SphereGeometry(1, 48, 32), 0xaa3322, 0.35, 0, 0.4, 1, 2.2); add(new THREE.SphereGeometry(1, 48, 32), 0x888888, 0.9, 0, -2.4, 1, 2.2);
for (let i = 0; i < 30; i++) add(new THREE.CylinderGeometry(0.15, 0.2, 7), 0x5c4633, 0.9, 0, Math.sin(i * 2.4) * (12 + i * 3), 3.5, Math.cos(i * 2.4) * (12 + i * 3));
s.ready();
