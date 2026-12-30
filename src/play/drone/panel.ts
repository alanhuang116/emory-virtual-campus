import * as THREE from 'three';
import type { Flight } from './flight.ts';

const W = 256, H = 144;
/** The picture on the controller, as far as one can make anything out on so small a glass: sky and ground as the drone tips, a cross in the middle, how high and how far away it is. */
export class Panel {
  readonly map: THREE.CanvasTexture; private c: CanvasRenderingContext2D; private wait = 0;
  constructor() { const e = document.createElement('canvas'); e.width = W; e.height = H; this.c = e.getContext('2d')!; this.map = new THREE.CanvasTexture(e); this.map.colorSpace = THREE.SRGBColorSpace; this.map.generateMipmaps = false; this.map.minFilter = THREE.LinearFilter; this.draw(null, 0, 0); }
  /** Eight times a second is as often as anybody can see it. `f`: null while there is no picture yet. */
  update(dt: number, f: Flight | null, far: number, night: number, full: number): void { this.wait -= dt; if (this.wait > 0) return; this.wait = 0.125; this.draw(f, far, night, full); }
  private draw(f: Flight | null, far: number, night: number, full = 1): void {
    const { c } = this, k = 1 - 0.8 * night, rgb = (r: number, g: number, b: number): string => `rgb(${Math.round(r * k)},${Math.round(g * k)},${Math.round(b * k)})`; c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = '#04101f'; c.fillRect(0, 0, W, H);
    if (f) {
      const y = f.pitch * (H / 0.95), sky = c.createLinearGradient(0, -H, 0, 0), land = c.createLinearGradient(0, 0, 0, H * 1.4); sky.addColorStop(0, rgb(74, 126, 190)); sky.addColorStop(1, rgb(196, 214, 228)); land.addColorStop(0, rgb(104, 122, 108)); land.addColorStop(0.35, rgb(70, 92, 52)); land.addColorStop(1, rgb(52, 70, 38));
      c.translate(W / 2, H / 2 + y); c.rotate(-f.lean.y * 0.3); c.fillStyle = sky; c.fillRect(-W, -H * 3, 2 * W, H * 3); c.fillStyle = land; c.fillRect(-W, 0, 2 * W, H * 4);
      // Woods and roofs along the horizon, always the same ones in the same direction.
      const turn = ((f.yaw / (Math.PI * 2)) % 1) * 1440; for (let i = -6; i <= 30; i++) { const q = i + Math.floor(turn / 40), x = q * 40 - turn - W / 2, s = Math.sin(q * 12.9898) * 43758.5453, r = s - Math.floor(s), h = (5 + 11 * r) * Math.max(0.25, 1 - f.height / 90); c.fillStyle = r > 0.62 ? rgb(196, 184, 168) : rgb(48 + 30 * r, 70 + 22 * r, 40); c.fillRect(x, -h, r > 0.62 ? 26 : 44, h + 2); }
      c.setTransform(1, 0, 0, 1, 0, 0);
    }
    c.strokeStyle = 'rgba(255,255,255,.85)'; c.lineWidth = 1.5; c.strokeRect(W / 2 - 15, H / 2 - 10, 30, 20); c.fillStyle = 'rgba(5,16,34,.6)'; c.fillRect(0, 0, W, 17); c.fillRect(0, H - 19, W, 19); c.fillStyle = '#fff'; c.font = '600 12px "Open Sans", sans-serif'; c.textBaseline = 'middle'; c.textAlign = 'left'; c.fillText(`H ${(f?.height ?? 0).toFixed(1)} m`, 8, H - 9); c.textAlign = 'right'; c.fillText(`D ${Math.round(far)} m`, W - 8, H - 9); c.lineWidth = 1; c.strokeRect(7.5, 4.5, 29, 8); c.fillStyle = full < 0.25 ? '#ff8640' : '#f2a900'; c.fillRect(9, 6, 26 * full, 5); this.map.needsUpdate = true;
  }
  dispose(): void { this.map.dispose(); }
}
