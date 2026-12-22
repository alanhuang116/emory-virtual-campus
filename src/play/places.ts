import type { Shot } from './flight.ts';

/** Where a visitor first stands: the south-west end of the Quadrangle, looking up its length. World units, heading in degrees. */
export const SPAWN = { x: -60, z: 30, heading: 40 };

/** Behind the start screen: places a short walk apart, so that what one shot loads serves the next. Heights are metres above the ground under each point. */
export const SHOTS: Shot[] = [
  { from: [-70, 2.2, 46], to: [-46, 2.6, 18], look: [40, 7, -60], seconds: 14, fov: 46 },
  { from: [11, 1.9, -4], to: [20, 2.6, -13], look: [54, 6, -50], seconds: 13, fov: 46 },
  { from: [115, 1.9, -42], to: [107, 2.6, -36], look: [106, 6.5, 4], seconds: 13, fov: 52 },
  { from: [-150, 46, 120], to: [-110, 40, 90], look: [10, 6, -30], seconds: 14, fov: 42 },
  { from: [-12, 1.8, -94], to: [-24, 2.6, -88], look: [-70, 5, -68], seconds: 13, fov: 50 },
];
