import type { Shot } from './flight.ts';

/** Where a visitor first stands: the south-west end of the Quadrangle, looking up its length. World units, heading in degrees. */
export const SPAWN = { x: -60, z: 30, heading: 40 };

/** Behind the start screen. Heights are metres above the ground under each point. */
export const SHOTS: Shot[] = [
  { from: [-70, 2.2, 46], to: [-46, 2.6, 18], look: [40, 7, -60], seconds: 14, fov: 46 },
  { from: [-150, 46, 120], to: [-110, 40, 90], look: [10, 6, -30], seconds: 14, fov: 42 },
];
