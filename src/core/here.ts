import type { Season, WeatherId } from './types.ts';

/**
 * Where somebody was when the page went away. A phone closes or reloads a page in the background, or takes the graphics system from it; whoever comes back to the same tab within half an hour goes on where he was.
 * Nothing of this leaves the tab (sessionStorage). Whether it holds for this visit is decided in the page itself, before any script has arrived (tools/views/plugin.ts), and said by the class `back`.
 */
export interface Here {
  x: number; /** His feet: a bridge has a floor above and one below. */ y?: number; z: number; /** Radians, as the player has them. */ yaw: number; pitch: number;
  hour: number; day: number; season: Season; weather: WeatherId; /** Campus seconds per real second. */ timeScale: number; /** In this visit the campus keeps the time and weather of Atlanta. Left out: as it was noted last. */ live?: boolean;
  /** He had left the start page. */ playing: boolean; /** `Date.now()` */ at: number; /** The address behind the question mark: a new link wins over the old place. */ from: string;
}
const HERE = 'campus.here', SEEN = 'campus.here.seen', LOST = 'campus.lost';
/** What a picture must fit: the same place and about the same direction. */
interface Seen { x: number; z: number; yaw: number; picture: string }
const read = <T>(key: string): T | null => { try { return JSON.parse(sessionStorage.getItem(key) ?? 'null') as T | null; } catch { return null; } }, put = (key: string, v: unknown): void => { try { sessionStorage.setItem(key, JSON.stringify(v)); } catch { /* blocked or full: then he starts at the beginning */ } };

/** Whether this visit keeps the weather of Atlanta: the campus in pictures cannot, but it passes it on. */
let live = false;
/** `picture`: what he sees now (a data URL), null when it could not be taken. Left out, the last one stays as long as it still shows about the same. */
export function keep(h: Omit<Here, 'at' | 'from'>, picture?: string | null): void {
  put(HERE, { ...h, live: (live = h.live ?? live), at: Date.now(), from: location.search }); if (picture) { put(SEEN, { x: h.x, z: h.z, yaw: h.yaw, picture } satisfies Seen); return; }
  const s = read<Seen>(SEEN); if (s && (picture === null || Math.hypot(s.x - h.x, s.z - h.z) > 12 || Math.cos(s.yaw - h.yaw) < 0.7)) sessionStorage.removeItem(SEEN);
}
export function forget(): void { try { for (const k of [HERE, SEEN]) sessionStorage.removeItem(k); } catch { /* there was nothing */ } }
/** Null: this visit begins at the start page. */
export function recall(): Here | null { const h = document.documentElement.classList.contains('back') ? read<Here>(HERE) : null; if (!h || ![h.x, h.z, h.yaw, h.pitch, h.hour, h.day].every(Number.isFinite)) return null; live = h.live === true; return h; }

/** What he saw last, a little soft, in front of everything until the campus stands again. */
export function curtain(): { fade(seconds: number): Promise<void> } {
  const el = document.createElement('div'), i = document.createElement('i'), p = read<Seen>(SEEN)?.picture; el.className = 'vw on'; el.style.cursor = 'default'; el.style.background = '#0C2340';
  if (p) i.style.cssText = `left:-2vmax;top:-2vmax;width:calc(100% + 4vmax);height:calc(100% + 4vmax);background:url(${p}) 50%/cover;filter:blur(.4vmax)`; el.append(i); document.body.append(el);
  return { fade: (s) => { document.documentElement.classList.remove('back'); el.style.pointerEvents = 'none'; el.style.transition = `opacity ${s}s linear`; el.style.opacity = '0'; return new Promise((f) => setTimeout(() => { el.remove(); f(); }, s * 1000 + 80)); } };
}

/** The graphics system has gone. How many times it has within five minutes, this one counted, as long as the page may start again by itself: twice. After that, or where it cannot be noted, 0. */
export function again(): number { const l = (read<number[]>(LOST) ?? []).filter((t) => Date.now() - t < 300e3), n = l.length + 1; if (n > 2) return 0; put(LOST, [...l, Date.now()]); return read<number[]>(LOST)?.length === n ? n : 0; }
