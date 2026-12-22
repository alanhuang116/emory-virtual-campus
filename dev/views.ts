/** Named viewpoints for checks. x east, z = −north, yaw in degrees from north, h above ground. */
export interface View { x: number; z: number; yaw: number; h?: number; pitch?: number; fov?: number; note?: string }
export const VIEWS: Record<string, View> = {
  quad: { x: -38, z: -8, yaw: 40, note: 'middle of the Quadrangle toward Candler Library' },
  quadsw: { x: -38, z: -8, yaw: 215 },
  gate: { x: -128, z: 290, yaw: 25, note: 'Haygood-Hopkins Gate from Emory Village' },
  aerial: { x: -260, z: 260, yaw: 40, h: 120, pitch: -22, fov: 50 },
  top: { x: 0, z: 0, yaw: 0, h: 420, pitch: -89.9, fov: 60 },
  cox: { x: 60, z: -190, yaw: 20 },
  clifton: { x: 300, z: -120, yaw: 0 },
  mcdonough: { x: 40, z: -330, yaw: 160 },
};
