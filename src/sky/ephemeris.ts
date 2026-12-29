/** Where the sun, the moon and the stars really are above Emory. Low-precision series (Meeus), good to about 0.02° for the sun, 0.3° for the moon. */
export const EMORY_LAT = 33.7908, EMORY_LON = -84.3243;
const D = Math.PI / 180;
const wrap = (a: number) => ((a % 360) + 360) % 360;

export interface SkyPos { /** Radians: altitude as seen (refraction included), azimuth clockwise from true north. */ alt: number; az: number; ra: number; dec: number }

/** Day of year (1-based) on which daylight saving begins and ends in the United States. */
export function dstRange(year: number): [number, number] {
  const doy = (m: number, d: number) => Math.round((Date.UTC(year, m, d) - Date.UTC(year, 0, 1)) / 864e5) + 1;
  const firstSunday = (m: number) => 1 + ((7 - new Date(Date.UTC(year, m, 1)).getUTCDay()) % 7);
  return [doy(2, firstSunday(2) + 7), doy(10, firstSunday(10))];
}
/** Eastern clock to Julian date (UTC). */
export function julianDate(year: number, dayOfYear: number, hour: number): number {
  const [a, b] = dstRange(year); const t = dayOfYear + hour / 24;
  const dst = t >= a + 2 / 24 && t < b + 2 / 24;
  return Date.UTC(year, 0, 1) / 864e5 + 2440587.5 + (dayOfYear - 1) + (hour + (dst ? 4 : 5)) / 24;
}
/** Local sidereal angle in degrees. */
export const siderealAngle = (jd: number) => wrap(280.46061837 + 360.98564736629 * (jd - 2451545) + EMORY_LON);

function horizontal(ra: number, dec: number, jd: number, parallax = 0): SkyPos {
  const H = (siderealAngle(jd) - ra) * D, d = dec * D, p = EMORY_LAT * D;
  let alt = Math.asin(Math.sin(p) * Math.sin(d) + Math.cos(p) * Math.cos(d) * Math.cos(H));
  const az = Math.atan2(-Math.cos(d) * Math.sin(H), Math.sin(d) * Math.cos(p) - Math.cos(d) * Math.sin(p) * Math.cos(H));
  alt -= parallax * D * Math.cos(alt);
  // Refraction (Saemundsson); fades out once the body is well below the horizon.
  const h = alt / D; if (h > -2) alt += (1.02 / Math.tan((h + 10.3 / (h + 5.11)) * D) / 60) * D * Math.min(1, (h + 2) / 1);
  return { alt, az, ra, dec };
}
function eclipticToEquatorial(lam: number, beta: number, n: number): [number, number] {
  const e = (23.439 - 4e-7 * n) * D, l = lam * D, b = beta * D;
  const ra = Math.atan2(Math.sin(l) * Math.cos(e) - Math.tan(b) * Math.sin(e), Math.cos(l)); const dec = Math.asin(Math.sin(b) * Math.cos(e) + Math.cos(b) * Math.sin(e) * Math.sin(l));
  return [wrap(ra / D), dec / D];
}
export function sunPosition(jd: number): SkyPos {
  const n = jd - 2451545, g = (357.528 + 0.9856003 * n) * D; const lam = 280.46 + 0.9856474 * n + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g);
  return horizontal(...eclipticToEquatorial(lam, 0, n), jd);
}
/** `phase` is the angle sun–moon–earth in degrees: 0 full, 180 new. */
export function moonPosition(jd: number): SkyPos & { phase: number } {
  const n = jd - 2451545, L = 218.316 + 13.176396 * n, M = (134.963 + 13.064993 * n) * D, F = (93.272 + 13.22935 * n) * D, Dm = (297.85 + 12.190749 * n) * D, Ms = (357.528 + 0.9856003 * n) * D;
  const lam = L + 6.289 * Math.sin(M) - 1.274 * Math.sin(M - 2 * Dm) + 0.658 * Math.sin(2 * Dm) - 0.186 * Math.sin(Ms) + 0.214 * Math.sin(2 * M) - 0.114 * Math.sin(2 * F);
  const beta = 5.128 * Math.sin(F) + 0.281 * Math.sin(M + F) + 0.278 * Math.sin(M - F) - 0.173 * Math.sin(2 * Dm - F);
  const p = horizontal(...eclipticToEquatorial(lam, beta, n), jd, 0.95), s = sunPosition(jd);
  const c = Math.sin(s.dec * D) * Math.sin(p.dec * D) + Math.cos(s.dec * D) * Math.cos(p.dec * D) * Math.cos((s.ra - p.ra) * D);
  return { ...p, phase: 180 - Math.acos(Math.max(-1, Math.min(1, c))) / D };
}
/** Brightness of the moon for the angle `phase`, 1 when it is full. */
export const moonPower = (phase: number): number => 10 ** (-0.4 * 0.65 * (0.026 * phase + 4e-9 * phase ** 4));
/** Of the nights around this day the one whose moon gives most light on the ground in the evening: so many days later. */
export function brightNight(year: number, dayOfYear: number, within = 12): number {
  let best = 0, most = -1; for (let i = -within; i <= within; i++) { let sum = -0.004 * Math.abs(i); for (const h of [20.5, 21.5, 22.5, 23.5]) { const m = moonPosition(julianDate(year, dayOfYear + i, h)); sum += moonPower(m.phase) * Math.max(0, Math.sin(m.alt) - 0.05); } if (sum > most) { most = sum; best = i; } } return best;
}
/** Unit vector in world axes (X east, Y up, Z south). */
export function skyVector(p: { alt: number; az: number }, out: { set(x: number, y: number, z: number): unknown }): void {
  out.set(Math.sin(p.az) * Math.cos(p.alt), Math.sin(p.alt), -Math.cos(p.az) * Math.cos(p.alt));
}
/** Row-major 3×3 matrix (Matrix3.set order) that turns a J2000-like equatorial unit vector (x to RA 0h, y to RA 6h, z to the pole) into world axes. */
export function starMatrix(jd: number, out: { set(...m: [number, number, number, number, number, number, number, number, number]): unknown }): void {
  const t = siderealAngle(jd) * D, p = EMORY_LAT * D, c = Math.cos(t), s = Math.sin(t), sp = Math.sin(p), cp = Math.cos(p);
  // east = -sin(ha)…, up, north expressed in the equatorial frame; world Z is south.
  out.set(-s, c, 0, c * cp, s * cp, sp, c * sp, s * sp, -cp);
}
