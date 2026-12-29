import * as THREE from 'three';

/**
 * The colours of a film of soapy water. Light comes back from both of its faces; the two parts strengthen or cancel each other, depending on the wavelength, on how thick the film is and on how steeply one looks at it.
 * Nothing here is painted: for every thickness and angle the share that comes back is worked out over the visible spectrum and seen through the eye of the standard observer (CIE 1931, after the fits of Wyman, Sloan and Shirley).
 */

/** Nanometres at the right edge of the table; a film straight from the wand is about as thick. Beyond that the colours are so mixed that hardly any is left. */
export const THICKEST = 1600;
const WIDE = 256, HIGH = 20, WATER = 1.333;
const lobe = (l: number, m: number, a: number, b: number): number => { const t = (l - m) / (l < m ? a : b); return Math.exp(-0.5 * t * t); };

/** Share of light of the wavelength `l` that a film of `d` nanometres sends back, half of it polarised one way and half the other. `c`: cosine of the angle in the air. */
export function returned(l: number, d: number, c: number): number {
  const t = Math.sqrt(1 - (1 - c * c) / (WATER * WATER)), s = (c - WATER * t) / (c + WATER * t), p = (WATER * c - t) / (WATER * c + t), w = Math.sin((2 * Math.PI * WATER * d * t) / l) ** 2, a = s * s, b = p * p; return (2 * a * w) / Math.max(1e-9, (1 - a) * (1 - a) + 4 * a * w) + (2 * b * w) / Math.max(1e-9, (1 - b) * (1 - b) + 4 * b * w);
}

/** Red, green and blue (linear) by thickness (across) and by the cosine of the angle (up), as shares of white light. Worked out in slices of a few milliseconds, so that nobody's walk stumbles over it. */
export async function filmColours(): Promise<THREE.DataTexture> {
  const L: [number, number, number, number][] = []; let xn = 0, yn = 0, zn = 0, from = performance.now();
  for (let l = 385; l <= 725; l += 10) { const x = 1.056 * lobe(l, 599.8, 37.9, 31) + 0.362 * lobe(l, 442, 16, 26.7) - 0.065 * lobe(l, 501.1, 20.4, 26.2), y = 0.821 * lobe(l, 568.8, 46.9, 40.5) + 0.286 * lobe(l, 530.9, 16.3, 31.1), z = 1.217 * lobe(l, 437, 11.8, 36) + 0.681 * lobe(l, 459, 26, 13.8); L.push([l, x, y, z]); xn += x; yn += y; zn += z; }
  const out = new Uint16Array(WIDE * HIGH * 4), half = THREE.DataUtils.toHalfFloat;
  for (let j = 0, o = 0; j < HIGH; j++) for (let i = 0; i < WIDE; i++, o += 4) {
    if (i % 32 === 0 && performance.now() - from > 3) { await new Promise((f) => setTimeout(f, 4)); from = performance.now(); }
    const d = ((i + 0.5) / WIDE) * THICKEST, c = Math.max(0.004, (j + 0.5) / HIGH); let x = 0, y = 0, z = 0; for (const [l, a, b, e] of L) { const r = returned(l, d, c); x += r * a; y += r * b; z += r * e; }
    x *= 0.95047 / xn; y /= yn; z *= 1.08883 / zn; const r = 3.2406 * x - 1.5372 * y - 0.4986 * z, g = -0.9689 * x + 1.8758 * y + 0.0415 * z, b = 0.0557 * x - 0.204 * y + 1.057 * z, low = Math.min(r, g, b), k = low < 0 ? y / Math.max(1e-9, y - low) : 1; // what no screen can show moves towards grey just as far as it has to
    out[o] = half(Math.max(0, y + (r - y) * k)); out[o + 1] = half(Math.max(0, y + (g - y) * k)); out[o + 2] = half(Math.max(0, y + (b - y) * k)); out[o + 3] = half(1);
  }
  const t = new THREE.DataTexture(out, WIDE, HIGH, THREE.RGBAFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.generateMipmaps = false; t.needsUpdate = true; return t;
}
