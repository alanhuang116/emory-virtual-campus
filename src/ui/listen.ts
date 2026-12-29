import './listen.css';
import { voices, type Lang, type Telling } from '../audio/voices.ts';
import type { App } from './app.ts';
import { h, s } from './dom.ts';
import type { Text } from './host.ts';
import { getLang, pick } from './i18n.ts';
import { press } from './press.ts';

type Mood = 'still' | 'off' | Telling['state'];
/** What the button says; behind the bar, what a screen reader says besides. */
const SAYS: Record<Mood, Text> = { still: { en: 'Listen', zh: '听讲解' }, comes: { en: 'One moment', zh: '马上就来' }, speaks: { en: 'Playing|, press to stop', zh: '正在播放|，再按一下停止' }, none: { en: 'No sound just now', zh: '现在没有声音' }, off: { en: 'Sound is turned off', zh: '声音是关着的' } };
/** Headphones; the square that ends it; a loudspeaker that says nothing. On the grid of icons.ts. */
const EARS = 'M4.500 15v-3a7.500 7.500 0 0 1 15 0v3M4.500 14.200h3v5.600H6a1.500 1.500 0 0 1-1.500-1.500ZM19.500 14.200h-3v5.600H18a1.500 1.500 0 0 0 1.500-1.500Z', END = 'M7 7h10v10H7Z', MUTE = 'M4 9.500v5h3.500l4.500 4v-13l-4.500 4ZM15.500 9.500l5 5M20.500 9.500l-5 5', SIGN: Record<Mood, string> = { still: EARS, comes: EARS, speaks: END, none: MUTE, off: MUTE };

/** The button beside a text that the guide can read aloud. `wish`: what the visitor's finger or key does. */
export interface Ear { readonly el: HTMLButtonElement; /** He is reading this text, or about to. */ readonly busy: boolean; wish(): void; /** Begins, or puts an end to it. A page may not speak up by itself: only when the visitor has asked for it before. */ press(): void }

/** The one that is being heard; there is never more than one voice. */
let now: { el: HTMLElement; id: string; lang: Lang; show(m: Mood): void } | null = null, timer = 0, beat = 0;
function look(): void {
  const t = voices.telling; if (!now) return; if (t?.id === now.id) { now.show(t.state); return; } clearInterval(timer); const was = now; now = null; was.show('still');
}
/** Whoever puts the text away does not want to hear it either. Asking for its place costs the page some work, so not every time. */
function gone(): void { const e = now?.el; if (e && (!e.isConnected || (++beat % 4 === 0 && (!e.getClientRects().length || getComputedStyle(e).visibility !== 'visible')))) voices.stop(); else look(); }
voices.on.add(look);

/** `words`: paragraph by paragraph, exactly as they were recorded (tools/voice/lines.mjs). `asked`: the visitor wants to hear it, or no more of it. Null where nothing can ever be heard. */
export function listen(app: App, id: string, words: (lang: Lang) => readonly string[], cls: string, asked?: (on: boolean) => void, ...more: HTMLElement[]): Ear | null {
  if (voices.deaf) return null; let mood: Mood | null = null, later = 0; const lang = getLang(), sign = s('path'), word = h('span'), extra = h('span', { class: 'sr' }), line = h('i'), el = h('button', { type: 'button', class: `${cls} listen`, 'aria-live': 'off' }, s('svg', { class: 'ico', viewBox: '0 0 24 24', 'aria-hidden': 'true', focusable: 'false' }, sign), word, extra, more, line);
  const show = (m: Mood): void => { line.style.transform = `scaleX(${m === 'speaks' ? voices.done.toFixed(3) : 0})`; if (m === mood) return; mood = m; const [a, b = ''] = pick(SAYS[m]).split('|'); word.textContent = a; extra.textContent = b; sign.setAttribute('d', SIGN[m]); el.dataset.mood = m; };
  const me: Ear = {
    el, get busy() { return now?.el === el && mood !== 'none'; }, wish() { const on = !me.busy; asked?.(on); me.press(); },
    press() {
      clearTimeout(later); if (me.busy) { voices.stop(); return; } const v = app.settings.volume, loud = ((v.master / 0.8) * (v.people / 0.7)) ** 2; // as audio.ts measures it
      if (!loud) { show('off'); later = window.setTimeout(() => show('still'), 2600); return; } voices.stop(); now = { el, id, lang, show }; clearInterval(timer); timer = window.setInterval(gone, 250); void voices.tell(id, words(lang), lang, loud);
    },
  };
  // The page was only drawn anew under his voice.
  const t = voices.telling; if (now && now.id === id && now.lang === lang && t?.id === id) { now = { el, id, lang, show }; show(t.state); } else show('still');
  press(el, { tap: () => me.wish() }); el.addEventListener('touchend', () => voices.wake()); return me; // older iPhones let a page speak only from this event
}
