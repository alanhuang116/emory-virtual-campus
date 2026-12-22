import type { QualitySettings, QualityTier } from './types.ts';

export const QUALITY: Record<QualityTier, QualitySettings> = {
  low: {
    tier: 'low', minScale: 0.5, maxScale: 0.75, maxDpr: 1, targetFps: 30, msaa: 0,
    shadows: { cascades: 2, mapSize: 1024, taps: 1 }, ao: 'off', bloom: false, clouds: 'flat', groundTexels: 512, anisotropy: 2,
    grass: { radius: 0, density: 0 }, trees: { lod0: 14, lod1: 45 }, crowd: { near: 6, total: 40 }, particles: 0.35, textureScale: 0.5,
  },
  medium: {
    tier: 'medium', minScale: 0.6, maxScale: 1, maxDpr: 1, targetFps: 45, msaa: 0,
    shadows: { cascades: 3, mapSize: 1024, taps: 5 }, ao: 'half', bloom: true, clouds: 'flat', groundTexels: 1024, anisotropy: 4,
    grass: { radius: 22, density: 0.5 }, trees: { lod0: 26, lod1: 75 }, crowd: { near: 12, total: 140 }, particles: 0.65, textureScale: 1,
  },
  high: {
    tier: 'high', minScale: 0.75, maxScale: 1, maxDpr: 1.5, targetFps: 60, msaa: 4,
    shadows: { cascades: 4, mapSize: 2048, taps: 5 }, ao: 'half', bloom: true, clouds: 'volumetric', groundTexels: 1024, anisotropy: 8,
    grass: { radius: 38, density: 1 }, trees: { lod0: 45, lod1: 130 }, crowd: { near: 24, total: 240 }, particles: 1, textureScale: 1,
  },
  ultra: {
    tier: 'ultra', minScale: 1, maxScale: 1, maxDpr: 2, targetFps: 60, msaa: 4,
    shadows: { cascades: 4, mapSize: 4096, taps: 9 }, ao: 'full', bloom: true, clouds: 'volumetric', groundTexels: 2048, anisotropy: 16,
    grass: { radius: 60, density: 1.6 }, trees: { lod0: 80, lod1: 220 }, crowd: { near: 40, total: 320 }, particles: 1.5, textureScale: 1,
  },
};

/** First guess from the GPU name; the engine then corrects it from measured frame time. */
export function guessTier(gpu: string, cores = navigator.hardwareConcurrency || 4): QualityTier {
  const g = gpu.toLowerCase();
  if (/swiftshader|llvmpipe|basic render|softpipe/.test(g)) return 'low';
  if (/rtx (30[6-9]|40[6-9]|50[6-9])0|rx (6[7-9]|7[7-9]|90)\d0|m[1-9] (max|ultra)/.test(g)) return 'ultra';
  if (/rtx|rx (5[5-9]|6|7)\d{2,3}|gtx 1[06][6-8]0|arc\(?t?m?\)? a[57]|m[1-9] pro|apple m[3-9]/.test(g)) return 'high';
  if (/iris|xe graphics|radeon\(?t?m?\)? (graphics|[678]\d0m)|vega (8|9|1\d)|arc|apple|gtx|mx[1-5]\d0|adreno.*(7|8|x1)/.test(g)) return 'medium';
  if (/hd graphics|uhd|mali|adreno|powervr/.test(g)) return 'low';
  return cores >= 8 ? 'medium' : 'low';
}
