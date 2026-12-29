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
  depot: { x: 121.2, z: -477.5, yaw: 5 },
  ridge: { x: 744, z: -65, yaw: 335, note: 'The Ridge from North Decatur Road' },
  rollins: { x: 142.8, z: -720.2, yaw: 232, note: 'School of Public Health from Clifton Road' },
  hsrb: { x: 676, z: -419, yaw: 242, note: 'Health Sciences Research Building I from the walk to the clinic' },
  waterhub: { x: -306.8, z: -600.3, yaw: 316 },
  nursing: { x: 30, z: -757, yaw: 10, note: 'School of Nursing over its round lawn' },
  winship: { x: 491, z: -262, yaw: 226 },
};
