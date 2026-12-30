import type { QualityTier } from '../core/types.ts';
import type { AudioBus } from './host.ts';
import type { Lang } from './i18n.ts';

/** localStorage that never throws: private windows, blocked cookies and full disks all fall back to memory. */
const mem = new Map<string, string>();
const PREFIX = 'emory-campus.';
export function read<T>(key: string, fallback: T): T {
  let s: string | null = mem.get(key) ?? null;
  try { s = localStorage.getItem(PREFIX + key) ?? s; } catch { /* unavailable */ }
  if (s === null) return fallback;
  try { return JSON.parse(s) as T; } catch { return fallback; }
}
export function write(key: string, value: unknown): void {
  const s = JSON.stringify(value); mem.set(key, s);
  try { localStorage.setItem(PREFIX + key, s); } catch { /* unavailable */ }
}

export interface Settings {
  lang: Lang; quality: QualityTier | 'auto'; fov: number; sensitivity: number; invertY: boolean;
  volume: Record<AudioBus | 'music', number>; /** The quick switch in the menu; the slider keeps its place. */ music: boolean; motion: 'auto' | 'reduced' | 'full'; text: number; /** auto: feet for English readers in the United States, metres for everybody else. */ units: 'auto' | 'm' | 'ft'; /** On-screen help. */ hud: 'full' | 'quiet' | 'off'; names: 'hold' | 'always';
  avatar: string | null; stepFree: boolean; /** The campus keeps the hour, the day and the weather of Atlanta (live.ts). Only for this visit, so it is never stored: whoever opens the site again starts on the usual fine morning. `Here` carries it on when a phone has closed the page. */ live: boolean;
}
const first = (): string => (typeof navigator === 'undefined' ? 'en' : navigator.languages?.[0] ?? navigator.language ?? 'en').toLowerCase();
export const unitsOf = (s: Settings): 'm' | 'ft' => (s.units !== 'auto' ? s.units : s.lang === 'en' && first() === 'en-us' ? 'ft' : 'm');
function defaults(): Settings {
  const zh = /^(zh|yue|cmn)/.test(first());
  return {
    lang: zh ? 'zh' : 'en', quality: 'auto', fov: 62, sensitivity: 1, invertY: false,
    volume: { master: 0.8, music: 0.5, nature: 0.8, people: 0.7, steps: 0.7, ui: 0.6 }, music: true, motion: 'auto', text: 1,
    units: 'auto', hud: 'full', names: 'hold', avatar: null, stepFree: false, live: false,
  };
}
export function loadSettings(): Settings {
  const d = defaults(), s = read<Partial<Settings>>('settings', {}); if (read('v', 1) < 2) { delete s.hud; write('v', 2); } // "Full" is a new mode and the new default
  if ((s.quality as string) === 'pictures') delete s.quality; // until 23 December 2026 one could choose the campus in pictures here
  const ask = typeof location === 'undefined' ? null : /[?&]lang=(en|zh)\b/.exec(location.search)?.[1] as Lang | undefined; // a link to share in one language
  return { ...d, ...s, ...(ask ? { lang: ask } : {}), volume: { ...d.volume, ...s.volume }, live: false }; // until 29 December 2026 `live` was stored as well
}
export const saveSettings = (s: Settings): void => write('settings', { ...s, live: undefined });
