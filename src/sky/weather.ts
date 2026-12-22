import type { Season, WeatherId } from '../core/types.ts';

/** One row per weather. Everything is a plain number so that any two states can be blended. */
export interface WeatherState {
  cover: number; stratus: number; base: number; thickness: number; density: number; ragged: number; gloom: number;
  /** High ice cloud 0–1. */
  cirrus: number;
  /** Extra haze optical depth on top of the season's. */
  haze: number;
  /** Fog extinction at the ground (1/m) and how fast it thins out with height (1/m). */
  fog: number; fogFall: number;
  rain: number; snow: number;
  /** m/s and gustiness 0–1. */
  wind: number; gust: number;
  /** Lightning strokes per minute. */
  strokes: number;
  /** Exposure relative to what the light meter says: dark weather should look dark. */
  mood: number;
}

export const WEATHER: Record<WeatherId, WeatherState> = {
  clear:    { cover: 0.00, stratus: 0.0, base: 1450, thickness: 500,  density: 0.045, ragged: 0.6, gloom: 0, cirrus: 0.20, haze: 0.00, fog: 0,       fogFall: 0.0006, rain: 0,    snow: 0,   wind: 2.2, gust: 0.25, strokes: 0, mood: 1 },
  partly:   { cover: 0.42, stratus: 0.0, base: 1250, thickness: 950,  density: 0.050, ragged: 0.5, gloom: 0, cirrus: 0.42, haze: 0.02, fog: 0,       fogFall: 0.0006, rain: 0,    snow: 0,   wind: 4.0, gust: 0.40, strokes: 0, mood: 1 },
  overcast: { cover: 1.00, stratus: 1.0, base: 900,  thickness: 800,  density: 0.030, ragged: 0.6, gloom: 0, cirrus: 0,    haze: 0.05, fog: 0.00005, fogFall: 0.0010, rain: 0,    snow: 0,   wind: 4.5, gust: 0.45, strokes: 0, mood: 0.86 },
  rain:     { cover: 1.00, stratus: 1.0, base: 620,  thickness: 1500, density: 0.032, ragged: 0.8, gloom: 0.25, cirrus: 0,    haze: 0.05, fog: 0.0004,  fogFall: 0.0034, rain: 0.6,  snow: 0,   wind: 5.0, gust: 0.55, strokes: 0, mood: 0.74 },
  storm:    { cover: 1.00, stratus: 1.0, base: 700,  thickness: 2600, density: 0.040, ragged: 0.9, gloom: 1, cirrus: 0,    haze: 0.05, fog: 0.00065, fogFall: 0.0050, rain: 1,    snow: 0,   wind: 11,  gust: 1.00, strokes: 7, mood: 0.44 },
  fog:      { cover: 0.00, stratus: 1.0, base: 900,  thickness: 400,  density: 0.020, ragged: 0.5, gloom: 0, cirrus: 0.2,  haze: 0.05, fog: 0.0200,  fogFall: 0.0140, rain: 0,    snow: 0,   wind: 0.8, gust: 0.10, strokes: 0, mood: 1.05 },
  snow:     { cover: 1.00, stratus: 1.0, base: 650,  thickness: 1100, density: 0.024, ragged: 0.7, gloom: 0, cirrus: 0,    haze: 0.03, fog: 0.0024,  fogFall: 0.0028, rain: 0,    snow: 0.7, wind: 2.4, gust: 0.35, strokes: 0, mood: 1.02 },
};

export const copyWeather = (o: WeatherState, a: WeatherState): void => { for (const k in a) (o as unknown as Record<string, number>)[k] = (a as unknown as Record<string, number>)[k]; };
/** Fog blends geometrically, so that visibility changes evenly to the eye. Rain, snow and lightning wait until the clouds have closed, and stop before they open. */
export function mixWeather(o: WeatherState, a: WeatherState, b: WeatherState, t: number): void {
  const O = o as unknown as Record<string, number>, A = a as unknown as Record<string, number>, B = b as unknown as Record<string, number>;
  for (const k in A) O[k] = A[k] + (B[k] - A[k]) * t;
  for (const k of ['rain', 'snow', 'strokes']) O[k] = A[k] + (B[k] - A[k]) * Math.min(1, Math.max(0, B[k] > A[k] ? t * 2.2 - 1.2 : t * 2.2));
  const f = (x: number) => Math.log(Math.max(x, 1e-5)); const v = Math.exp(f(a.fog) + (f(b.fog) - f(a.fog)) * t); o.fog = v < 1.2e-5 ? 0 : v;
}

/** Middle of each season on campus: spring bloom, high summer, peak leaf colour in Atlanta, deep winter. */
export const SEASON_DAY: Record<Season, number> = { spring: 98, summer: 190, autumn: 312, winter: 20 };
/** Season weights (spring, summer, autumn, winter) from the day of the year, after Atlanta's usual leaf calendar. */
export function seasonWeights(day: number, out: [number, number, number, number]): void {
  const s = (a: number, b: number) => { const t = Math.min(1, Math.max(0, (day - a) / (b - a))); return t * t * (3 - 2 * t); };
  const spring = s(55, 82) * (1 - s(122, 150)), summer = s(122, 150) * (1 - s(268, 300)), autumn = s(268, 300) * (1 - s(328, 346)); out[0] = spring; out[1] = summer; out[2] = autumn; out[3] = Math.max(0, 1 - spring - summer - autumn);
}
/** Mean aerosol optical depth at 550 nm for Atlanta: hazy summers, clear winters. */
export const seasonHaze = (day: number): number => 0.135 - 0.075 * Math.cos(((day - 200 + 182.6) / 365.25) * 2 * Math.PI);
