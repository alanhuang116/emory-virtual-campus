import type { EnvironmentState } from '../core/types.ts';
import type { PersonInfo } from './data.ts';
import type { Wear } from './npc.ts';

/**
 * What one wears today.  Every set of clothes is made for a certain air (`wear` in tools/characters/cast.json): warm: bare arms or legs; mild: a shirt with long trousers;
 * cool: a jacket or a jumper; cold: a thick coat.  Some of it is only for the rain, some only for those who play or practise something.
 */
type Air = NonNullable<PersonInfo['wear']>[number];
/** Degrees Celsius from which to which it is just right, and over how many degrees below and above that it is worn more and more seldom. */
const RIGHT: Record<Air, readonly [number, number, number, number]> = { warm: [22, 60, 7, 1], mild: [15, 22, 4, 4], cool: [9, 13, 6, 4], cold: [-60, 7, 1, 4] };
/** A day in the middle of each season, roughly as it is in Atlanta; how much cooler the night is, and the rain; and a day with snow. */
const DAY = { spring: 18, summer: 28, autumn: 17, winter: 5 } as const, NIGHT = 6, RAIN = 3, SNOW = -1;
/** What people do for which they dress. */
const PLAY: ReadonlySet<string | undefined> = new Set<Wear>(['soccer', 'sport', 'yoga', 'dance', 'run']);

/** The weather as far as clothes are concerned: degrees now, at noon and at night.  What is left of the snow melts away within a minute when another season comes: they dress for the season. */
export interface Weather { now: number; day: number; night: number; wet: boolean; snow: boolean }

export function weather(e: EnvironmentState): Weather {
  const snow = e.weather === 'snow' || (e.season === 'winter' && e.snowCover > 0.2), wet = !snow && (e.weather === 'rain' || e.weather === 'storm' || e.rain > 0.12), day = e.degrees != null ? e.degrees + NIGHT * e.night /* the real weather: it is what it is */ : snow ? SNOW : DAY[e.season] - (wet ? RAIN : 0); return { now: day - NIGHT * e.night, day, night: day - NIGHT, wet, snow };
}
/** 0 … 1: how well something for this air does at `t` degrees. */
const does = (a: Air, t: number): number => { const [lo, hi, below, above] = RIGHT[a]; return t < lo ? Math.max(0, 1 - (lo - t) / below) : t > hi ? Math.max(0, 1 - (t - hi) / above) : 1; };

/**
 * How likely somebody wears this at `t` degrees; 0: nobody would.  Without `as`, or as a visitor, a teacher and so on: what one goes about the campus in; whoever runs is dressed for running.
 * For a game, for yoga, for a dance or a run with friends: only what one can do that in.
 */
export function suits(p: PersonInfo, t: number, w: Weather, as?: Wear): number {
  if (p.only === 'rain' && !w.wet) return 0; if (PLAY.has(as) ? !p.sport?.includes(as!) : p.only === 'sport' && !(p.runner && as === undefined && !w.wet)) return 0;
  let s = 0; for (const a of p.wear ?? ['mild']) s = Math.max(s, does(a, t)); return w.wet && p.rain ? s * 2 : s;
}
/** The same at any hour of this weather: whoever wears a T-shirt at noon need not be sent for again every morning. */
export const useful = (p: PersonInfo, w: Weather, as?: Wear): number => Math.max(suits(p, w.now, w, as), suits(p, w.day, w, as), suits(p, w.night, w, as));

/** The same person as the weather asks for: in winter and in snow in a warm coat, in the rain in a rain jacket, if they have one. */
export function dressed(p: PersonInfo, people: readonly PersonInfo[], w: Weather): PersonInfo {
  const cold = w.day < 8 || w.now < 7; if (!cold && !w.wet) return p; return people.find((q) => q.of === p.id && !q.runner && (cold ? !q.only && !q.sport && q.wear?.includes('cold') : q.only === 'rain')) ?? p;
}
