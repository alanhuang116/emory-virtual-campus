/**
 * The glasshouse of the WaterHub is the one room of the campus that people walk into under a roof of glass.  Neither the baked sky nor the map of the roofs nor the
 * solids know glass, so its walls and its ridge stand here as numbers: no rain falls in it, no snow lies in it, and nobody needs an umbrella.
 * Middle on the map, its turn (-23.5 degrees), half of its width and of its length, and the height of the ridge, from which the roof falls by one in two.
 * The low link through which one comes to the healing garden of Winship has a real roof, which keeps the rain off by itself; but so much sky looks in at its sides
 * that snow would lie on its floor: its box stands below, middle, turn, halves, and the heights between which it is dry.
 */
const X = -310.75, Y = 615.01, SIN = 0.39875, COS = 0.91706, WIDE = 6.05, LONG = 7.9, RIDGE = 0.35, FLOOR = -7.2;
const LINK = { x: 434.43, y: 196.76, sin: 0.04188, cos: 0.99912, wide: 2.8, long: 8.4, mid: 12.2, half: 1.7 };
const n = (v: number): string => (Number.isInteger(v) ? v.toFixed(1) : String(v)).replace('-', '- ');

/** GLSL: 0 inside, 1 everywhere else. */
export const NO_GLASS = /* glsl */ `
float emNoGlass( vec3 p ) {
  vec2 d = vec2( p.x - ( ${n(X)} ), - p.z - ( ${n(Y)} ) ), q = abs( vec2( ${COS} * d.x - ${SIN} * d.y, ${SIN} * d.x + ${COS} * d.y ) );
  vec2 e = vec2( p.x - ${n(LINK.x)}, - p.z - ${n(LINK.y)} ), r = abs( vec2( ${LINK.cos} * e.x + ${LINK.sin} * e.y, ${LINK.sin} * e.x - ${LINK.cos} * e.y ) );
  return ( 1.0 - step( q.x, ${n(WIDE)} ) * step( q.y, ${n(LONG)} ) * step( p.y, ${n(RIDGE)} - 0.5 * q.x ) ) * ( 1.0 - step( r.x, ${n(LINK.wide)} ) * step( r.y, ${n(LINK.long)} ) * step( abs( p.y - ${n(LINK.mid)} ), ${n(LINK.half)} ) );
}
`;

/** Whether a point of the world lies inside. */
export function underGlass(x: number, y: number, z: number): boolean {
  const a = x - X, b = -z - Y, across = Math.abs(COS * a - SIN * b); return across < WIDE && Math.abs(SIN * a + COS * b) < LONG && y > FLOOR && y < RIDGE - 0.5 * across;
}
