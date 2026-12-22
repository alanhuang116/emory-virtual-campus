import type { EnvironmentState } from '../core/types.ts';
import type { Place } from './place.ts';

/** Loudness of every layer, as a factor on loops that are mastered at −26 dBFS, and how bright the leaves sound. */
export interface Mix { leaves: number; leavesTone: number; air: number; rainLeaves: number; rainHard: number; crickets: number; chorus: number; cicadas: number; traffic: number; trafficTone: number; murmur: number; brook: number; /** Birds wanted at the same time, 0–5. */ birds: number }

export const clamp = (v: number, a = 0, b = 1): number => Math.max(a, Math.min(b, v));
export const ease = (v: number, a: number, b: number): number => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
/** Rises from a to b, falls from c to d. */
export const span = (v: number, a: number, b: number, c: number, d: number): number => ease(v, a, b) * (1 - ease(v, c, d));

/** Leaves on the deciduous trees of Atlanta through the year: out in early April, brown and thinning in November, gone by December. */
export const foliage = (day: number): number => Math.max(0.05, span(day, 78, 112, 305, 338));
/** Share of the day's people outdoors: classes from half past eight, a crowd at noon, a trickle after nine in the evening. */
export const bustle = (h: number): number => 0.04 + 0.5 * span(h, 7.2, 9, 17.2, 19.5) + 0.42 * span(h, 11.2, 12.1, 13, 14) + 0.16 * span(h, 17, 18.2, 20.2, 22.5);
/** Classes change in the ten minutes before each full hour from 9 to 17: the same hours as in the crowd (src/characters/town.ts). */
const change = (h: number): number => { const full = Math.ceil(h - 0.05), m = (h - full) * 60; return full < 9 || full > 17 ? 0 : span(m, -12, -8.5, -0.5, 3); };
const rush = (h: number): number => 0.16 + 0.6 * span(h, 5.8, 8, 18.6, 23) + 0.24 * (span(h, 7, 8, 8.8, 9.8) + span(h, 16, 17, 18.2, 19.2));

/** What should be heard here and now. `up` is the listener's height above the ground (the opening flight), `speed` the player's. */
export function mix(e: EnvironmentState, p: Place, up: number, speed: number, people: number | null): Mix {
  const wind = Math.hypot(e.wind.x, e.wind.z), day = e.dayOfYear, h = e.hour, sun = e.sunElevation, leafy = p.leaf * foliage(day), green = p.needle, dry = span(day, 280, 305, 335, 350), low = 1 / (1 + (Math.max(0, up - 6) / 45) ** 2), calm = 1 - ease(wind, 5, 12);
  const canopy = clamp(0.1 + 0.95 * Math.max(leafy, 0.5 * green) + 0.3 * p.wide * Math.max(foliage(day), 0.35)), gust = (wind / 11) ** 1.45, wetDay = clamp(e.rain * 1.5 + e.snowfall * 1.3);
  const dark = ease(-sun, -0.03, 0.12), night = ease(-sun, 0.05, 0.17), warm = span(day, 172, 192, 258, 284), late = h > 12 ? 1 : 1 - 0.75 * ease(h, 0.5, 5), rain = e.rain > 0.01 ? e.rain ** 0.6 : 0, quiet = 1 - 0.55 * e.snowCover;
  // Birds: loud at first light in spring, few at noon, none in the dark or in a downpour.
  const morning = h < 12, first = morning ? span(sun, -0.13, 0.0, 0.32, 0.75) : 0, evening = morning ? 0 : span(sun, -0.1, 0.02, 0.3, 0.6), season = 0.32 + 0.68 * span(day, 45, 85, 180, 232), lit = ease(sun, -0.12, -0.01);
  const birds = 5 * lit * season * clamp(0.36 + 0.9 * first + 0.3 * evening) * (1 - 0.85 * clamp(e.rain * 1.6)) * (1 - 0.6 * e.snowfall) * (1 - 0.6 * ease(wind, 6, 12)) * low * (0.45 + 0.55 * p.wide);
  // Wind and rain together: the ear gets used to a storm, so the sum grows more slowly than the weather.
  const leaves = gust * canopy * (0.9 + 0.35 * dry) * 1.45 * low * quiet, air = (wind / 11) ** 1.7 * (0.95 - 0.3 * canopy), rainLeaves = rain * (0.28 + 0.8 * clamp(Math.max(leafy, green * 0.8))) * 1.15 * low, rainHard = rain * (0.95 - 0.5 * clamp(leafy)) * low, sum = leaves + air + rainLeaves + rainHard, k = sum > 1.3 ? (1.3 + 0.45 * (sum - 1.3)) / sum : 1;
  return {
    leaves: leaves * k, leavesTone: 2200 + 5200 * clamp(leafy * 1.3) + 2600 * dry * leafy + 300 * wind,
    air: air * k + 0.1 * ease(speed, 3, 8.5) * (speed / 6) + 0.12 * ease(up, 10, 60),
    rainLeaves: rainLeaves * k, rainHard: rainHard * k,
    crickets: dark * (1 - 0.8 * clamp(e.rain * 2)) * (0.42 * span(day, 125, 175, 268, 300) + 0.09 * span(day, 268, 300, 322, 338)) * (0.55 + 0.45 * calm) * low, chorus: night * late * warm * (1 - clamp(e.rain * 1.8)) * (0.25 + 0.9 * p.wide) * 0.95 * low,
    cicadas: span(day, 176, 196, 242, 268) * span(h, 9.8, 12, 18.6, 20.4) * (1 - clamp(e.rain * 3)) * (1 - 0.55 * e.cloudCover) * (0.15 + 0.95 * p.wide) * 0.62 * low,
    traffic: rush(h) * p.road * (1 + 0.3 * e.wetness) * quiet * (0.55 + 0.45 * low) * 0.34, trafficTone: 420 + 2100 * Math.exp(-p.roadFar / 60) + 500 * Math.exp(-p.roadFar / 260),
    murmur: (people ?? clamp(bustle(h) * (1 + 0.7 * change(h))) * p.people * (day > 135 && day < 232 ? 0.45 : 1) * (e.season === 'winter' ? 0.7 : 1)) * (1 - 0.8 * wetDay) * 0.5 * low, brook: p.creek * 0.75 * low * (1 + 0.6 * rain), birds,
  };
}
