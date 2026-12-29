import type { Air, WeatherId } from '../core/types.ts';
import type { SkyControl } from './host.ts';
import { clock, t, type Key } from './i18n.ts';

/**
 * The sky over Atlanta as it is now. The airports round the campus report every few minutes what they see, and the US National Weather Service passes it on to everybody who asks, without a key and without a fee
 * (https://www.weather.gov/documentation/services-web-API). The page asks only while the visitor has this switched on, and names nothing but the airport.
 */
export interface Report { weather: WeatherId; /** What the report knows better than the usual weather of its kind. */ air: Air; /** Kilometres an hour, for the reader; null: not told. */ wind: number | null; /** When it was made, in ms, and where. */ at: number; from: Station }
type Station = 'KPDK' | 'KATL' | 'KFTY';
/** DeKalb-Peachtree lies ten kilometres north of the campus, Hartsfield-Jackson twenty to the south, Fulton County twenty to the west. */
const STATIONS: readonly Station[] = ['KPDK', 'KATL', 'KFTY'];
const ASK = 10 * 60e3, AGAIN = 2 * 60e3, OLD = 3 * 3600e3, PATIENCE = 9e3, KNOT = 1.852;

type Cover = 'CLR' | 'FEW' | 'SCT' | 'BKN' | 'OVC';
interface Facts { storm: boolean; /** 0 … 1 */ rain: number; snow: number; fog: boolean; layers: { cover: Cover; /** Metres above the ground. */ base: number | null }[]; /** Metres. */ sight: number | null; degrees: number | null; /** km/h */ wind: number | null; bearing: number | null; gust: number | null }

const LIGHT = 0.3, MEDIUM = 0.6, HEAVY = 0.95, RANK: Cover[] = ['CLR', 'FEW', 'SCT', 'BKN', 'OVC'];
const force = (sign: string | null | undefined): number => (sign === '-' || sign === 'light' ? LIGHT : sign === '+' || sign === 'heavy' ? HEAVY : MEDIUM);
const nothing = (): Facts => ({ storm: false, rain: 0, snow: 0, fog: false, layers: [], sight: null, degrees: null, wind: null, bearing: null, gust: null });

/** The line that every airport in the world sends in the same form, for instance `KPDK 290252Z 31004KT 10SM CLR 04/01 A3002 RMK …`. Null: nothing about the sky in it. */
export function metar(raw: string): Facts | null {
  const f = nothing(), words = raw.split(/\sRMK\b/)[0].trim().split(/\s+/).slice(1); let sky = false, whole = 0;
  for (const w of words) {
    let m: RegExpExecArray | null;
    if ((m = /^(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?KT$/.exec(w))) { f.wind = Number(m[2]) * KNOT; f.bearing = m[1] === 'VRB' || !Number(m[2]) ? null : Number(m[1]) % 360; f.gust = m[3] ? Number(m[3]) * KNOT : null; }
    else if ((m = /^M?(?:(\d{1,2})|(\d)\/(\d{1,2}))SM$/.exec(w))) { f.sight = (whole + (m[1] ? Number(m[1]) : Number(m[2]) / Number(m[3]))) * 1609; whole = 0; }
    else if (/^\d$/.test(w)) whole = Number(w); // "1 1/2SM"
    else if ((m = /^(SKC|CLR|NSC|NCD|CAVOK|FEW|SCT|BKN|OVC|VV)(\d{3}|\/\/\/)?(?:CB|TCU)?$/.exec(w))) { sky = true; f.layers.push({ cover: m[1] === 'VV' ? 'OVC' : RANK.includes(m[1] as Cover) ? (m[1] as Cover) : 'CLR', base: m[2] && m[2] !== '///' ? Number(m[2]) * 30.48 : null }); }
    else if ((m = /^(M?)(\d{2})\/(?:M?\d{2})?$/.exec(w))) f.degrees = Number(m[2]) * (m[1] ? -1 : 1);
    else if ((m = /^([-+]?)(VC)?((?:MI|PR|BC|DR|BL|SH|TS|FZ|DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PY|PO|SQ|FC|SS|DS)+)$/.exec(w)) && !m[2]) falls(f, m[3], m[1]);
  }
  return sky ? f : null;
}
/** What comes down, or hangs in the air: two letters each. */
function falls(f: Facts, what: string, sign: string): void {
  const has = (...k: string[]): boolean => (what.match(/../g) ?? []).some((x) => k.includes(x)); if (has('TS')) f.storm = true;
  if (has('SN', 'SG', 'IC', 'PL', 'GS')) f.snow = Math.max(f.snow, force(sign)); else if (has('RA', 'UP', 'GR')) f.rain = Math.max(f.rain, force(sign)); else if (has('DZ')) f.rain = Math.max(f.rain, 0.18);
  if (has('FG') && !has('MI', 'BC', 'PR')) f.fog = true;
}
const WORDS: Record<string, string> = { rain: 'RA', drizzle: 'DZ', snow: 'SN', snow_grains: 'SG', ice_crystals: 'IC', ice_pellets: 'PL', snow_pellets: 'GS', hail: 'GR', thunderstorms: 'TS', rain_showers: 'RA', snow_showers: 'SN', unknown: 'UP', fog: 'FG' };
interface Observation {
  timestamp: string; rawMessage?: string | null; textDescription?: string | null; temperature?: Value; windSpeed?: Value; windDirection?: Value; windGust?: Value; visibility?: Value;
  presentWeather?: { intensity: string | null; modifier: string | null; weather: string | null; inVicinity?: boolean | null }[] | null; cloudLayers?: { base?: Value; amount: string }[] | null;
}
type Value = { value: number | null } | null;
/** The same from a report that comes without that line, as those between the full hours do. Null: it says nothing about the sky. */
export function plain(p: Observation): Facts | null {
  const f = nothing(), n = (v: Value | undefined): number | null => v?.value ?? null; f.sight = n(p.visibility); f.degrees = n(p.temperature); f.wind = n(p.windSpeed); f.gust = n(p.windGust); f.bearing = f.wind ? n(p.windDirection) : null;
  for (const w of p.presentWeather ?? []) if (w.weather && !w.inVicinity) falls(f, (WORDS[w.weather] ?? '') + (w.modifier === 'patches' || w.modifier === 'shallow' ? 'BC' : ''), w.intensity === 'light' ? '-' : w.intensity === 'heavy' ? '+' : '');
  for (const c of p.cloudLayers ?? []) f.layers.push({ cover: c.amount === 'VV' ? 'OVC' : RANK.includes(c.amount as Cover) ? (c.amount as Cover) : 'CLR', base: n(c.base) });
  if (!f.layers.length) { const s = (p.textDescription ?? '').toLowerCase(), c: Cover | null = /overcast/.test(s) ? 'OVC' : /mostly cloudy|^cloudy/.test(s) ? 'BKN' : /partly/.test(s) ? 'SCT' : /mostly clear|few/.test(s) ? 'FEW' : /clear|fair|sunny/.test(s) ? 'CLR' : null; if (c) f.layers.push({ cover: c, base: null }); }
  return f.layers.length || f.rain || f.snow || f.storm || f.fog ? f : null;
}

const clamp = (x: number, a = 0, b = 1): number => Math.min(b, Math.max(a, x));
/** Which of the seven kinds of weather that is, and what is special about it today. */
export function judge(f: Facts): { weather: WeatherId; air: Air } {
  const air: Air = {}, high = 5000, most = (l: Facts['layers']): Cover => l.reduce<Cover>((a, x) => (RANK.indexOf(x.cover) > RANK.indexOf(a) ? x.cover : a), 'CLR');
  const low = f.layers.filter((l) => l.base === null || l.base < high), ice = most(f.layers.filter((l) => l.base !== null && l.base >= high)), c = most(low), deck = low.find((l) => l.cover === c)?.base ?? null; // thin ice clouds above five kilometres do not hide the sun
  const fog = f.fog || (f.sight !== null && f.sight < 1100 && !f.snow && !f.rain), grey = c === 'OVC' || c === 'BKN';
  const weather: WeatherId = f.storm ? 'storm' : f.snow ? 'snow' : f.rain ? 'rain' : fog ? 'fog' : grey ? 'overcast' : c !== 'CLR' || ice === 'OVC' || ice === 'BKN' ? 'partly' : 'clear';
  if (f.degrees !== null) air.degrees = f.degrees; if (f.wind !== null) { air.wind = f.wind / 3.6; air.gust = clamp(f.gust ? (f.gust - f.wind) / Math.max(f.wind, 10) : 0.12 + f.wind / 90); } if (f.bearing !== null) air.from = f.bearing;
  if (weather === 'rain') air.rain = f.rain; if (weather === 'storm' && f.rain) air.rain = Math.max(MEDIUM, f.rain); if (weather === 'snow') air.snow = clamp(f.snow + 0.1);
  if (weather === 'partly') { air.cover = c === 'SCT' ? 0.42 : c === 'FEW' ? 0.24 : 0.08; } if (weather === 'partly' || weather === 'clear') air.cirrus = { CLR: 0.12, FEW: 0.35, SCT: 0.55, BKN: 0.8, OVC: 1 }[ice];
  if (deck !== null && c !== 'CLR' && weather !== 'fog') air.base = clamp(deck, 450, 1700);
  if (f.sight !== null && f.sight < 9000) air.fog = weather === 'fog' ? clamp(3.9 / f.sight, 0.004, 0.026) : Math.max(3.9 / f.sight, weather === 'rain' ? 0.0004 : 0); // what still can be told apart at that distance
  return { weather, air };
}

/** Day of the year and hour on the clocks of Atlanta. */
export function atlanta(at = Date.now()): { hour: number; day: number } {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric' }).formatToParts(new Date(at)).map((x) => [x.type, Number(x.value)]));
  return { hour: p.hour + p.minute / 60 + p.second / 3600, day: Math.min(365, Math.round((Date.UTC(p.year, p.month - 1, p.day) - Date.UTC(p.year, 0, 1)) / 864e5) + 1) };
}

async function ask(from: Station, now: number): Promise<Report | null> {
  const stop = new AbortController(), late = setTimeout(() => stop.abort(), PATIENCE);
  try {
    const r = await fetch(`https://api.weather.gov/stations/${from}/observations?limit=14`, { signal: stop.signal, credentials: 'omit', referrerPolicy: 'no-referrer', headers: { Accept: 'application/geo+json' } }); if (!r.ok) return null;
    const list = ((await r.json()) as { features?: { properties: Observation }[] }).features?.map((x) => x.properties) ?? [], newest = list[0];
    for (const p of list) { // the newest that says something about the sky; wind and air from the newest of all
      const at = Date.parse(p.timestamp); if (!(now - at < OLD)) break; const f = (p.rawMessage && metar(p.rawMessage)) || plain(p); if (!f) continue;
      if (newest !== p) { const n = (v: Value | undefined, was: number | null): number | null => v?.value ?? was; f.degrees = n(newest.temperature, f.degrees); if (newest.windSpeed?.value != null) { f.wind = newest.windSpeed.value; f.bearing = f.wind ? n(newest.windDirection, null) : null; f.gust = newest.windGust?.value ?? null; } }
      return { ...judge(f), wind: f.wind, at: Date.parse(newest.timestamp), from };
    }
  } catch { /* no line, or no answer in time */ } finally { clearTimeout(late); } return null;
}

const COMPASS: Key[] = ['wind.n', 'wind.ne', 'wind.e', 'wind.se', 'wind.s', 'wind.sw', 'wind.w', 'wind.nw'];

/** Keeps the campus at the hour, on the day and in the weather of Atlanta, as long as it is switched on. */
export class Live {
  report: Report | null = null; /** Everybody has been asked, and nobody answered. */ silent = false; private on = false; private timer = 0; /** Before that nobody is asked again. */ private next = 0; private asking: Promise<void> | null = null; private stands = false; /** Of when the weather is that hangs over the campus. */ private shown = 0;
  constructor(private sky: SkyControl, private env: () => { hour: number; dayOfYear: number } | null) { document.addEventListener('visibilitychange', () => { if (!document.hidden) this.tick(); }); }
  get running(): boolean { return this.on; }

  /** Seconds: how long the weather may take to change. */
  start(seconds = 6): void { if (this.on) return; this.on = true; this.timer = window.setInterval(() => this.tick(), 20e3); if (this.stands) this.set(seconds); if (!this.report) this.next = 0; void this.fetch(); }
  stop(): void { if (!this.on) return; this.on = false; this.shown = 0; clearInterval(this.timer); }
  /** For the first picture of the campus: what it is like now, as far as that is known within `wait` ms. */
  async first(wait: number): Promise<{ hour: number; day: number; weather?: WeatherId; air?: Air; timeScale: number } | null> {
    if (!this.on) return null; await Promise.race([this.fetch(), new Promise((ok) => setTimeout(ok, wait))]); if (!this.on) return null; const { report: r } = this; this.shown = r?.at ?? 0; return { ...atlanta(), timeScale: 1, ...(r ? { weather: r.weather, air: r.air } : {}) };
  }
  /** The campus can be seen from now on. */
  stand(): void { this.stands = true; if (this.on) this.set(4); }

  private tick(): void { if (!this.on || document.hidden) return; void this.fetch(); const e = this.stands ? this.env() : null; if (!e) return; const now = atlanta(), off = Math.abs(e.hour - now.hour); if (e.dayOfYear !== now.day || Math.min(off, 24 - off) > 1 / 30) this.time(now); }
  private fetch(): Promise<void> {
    if (this.asking) return this.asking; if (Date.now() < this.next) return Promise.resolve();
    return (this.asking = (async () => {
      let r: Report | null = null; for (const s of STATIONS) if ((r = await ask(s, Date.now()))) break; this.asking = null; this.silent = !r; this.next = Date.now() + (r ? ASK : AGAIN); if (r) { this.report = r; if (this.on && this.stands && this.shown !== r.at) this.weather(r, this.shown ? 40 : 6); }
    })());
  }
  private set(seconds: number): void { this.time(atlanta()); const r = this.report; if (r && r.at !== this.shown) this.weather(r, seconds); }
  private time(now: { hour: number; day: number }): void { this.sky.setDay(now.day); this.sky.setTime(now.hour); this.sky.timeScale = 1; }
  private weather(r: Report, seconds: number): void { this.shown = r.at; this.sky.setWeather(r.weather, seconds, r.air); }

  /** One line for the settings: what has been reported, by whom and when. */
  line(feet: boolean): string {
    const r = this.report; if (!r) return t(this.silent ? 'live.none' : 'live.asking'); const d = r.air.degrees, deg = d === undefined ? '' : feet ? `${Math.round(d * 1.8 + 32)}\u00a0°F` : `${Math.round(d)}\u00a0°C`;
    const w = r.wind, wind = w === null ? '' : w < 2 ? t('wind.calm') : t(feet ? 'wind.mph' : 'wind.kmh', { from: r.air.from === undefined ? t('wind.any') : t(COMPASS[Math.round(r.air.from / 45) % 8]), n: String(Math.round(feet ? w / 1.609 : w)) });
    return t('live.now', { what: [t(r.weather), deg, wind].filter(Boolean).join(t('list')), where: t(`live.${r.from}`), when: clock(atlanta(r.at).hour) });
  }
  /** Only the degrees, for the round map; empty while they are not known. */
  degrees(feet: boolean): string { const d = this.on ? this.report?.air.degrees : undefined; return d === undefined ? '' : feet ? `${Math.round(d * 1.8 + 32)}°F` : `${Math.round(d)}°C`; }
}
