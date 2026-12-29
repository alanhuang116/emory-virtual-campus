import type { Text } from '../../../ui/host.ts';
import type { Activity } from '../../contracts.ts';

/** What the game says. It never asks for anything: it tells him how, and afterwards what there was. */
const T = (en: string, zh: string): Text => ({ en, zh });
export const NAME = T('Soap bubbles', '吹泡泡');
export const HINTS: Activity['hints'] = [{ key: 'key.mouse', pad: 'RT', text: T('Tap: a string of small ones. Hold: a big one', '点一下，一串小的；按住，一个大的') }, { key: 'G', text: T('Put it away', '收起来') }];
export const THUMBS: Activity['thumbs'] = [{ id: 'blow', icon: 'bubbles', text: T('Blow', '吹'), hold: true, big: true }];
export const ROWS = { now: T('Aloft', '空中'), most: T('Most', '最多'), size: T('Largest', '最大'), long: T('Longest', '最久') };
/** The same on the card at the end, where there is room. */
export const FIGURES = { most: T('Most at once', '最多同时'), size: T('Largest', '最大的'), long: T('Longest aloft', '飘得最久') };
export const NOTE = {
  first: T('Tap for small ones, hold for a big one.', '点一下吹一串，按住吹一个大的。'),
  broke: T('So close. Let go once it trembles.', '差一点。它一抖，就该松手了。'),
  wind: T('The wind is strong here. Small ones hold better.', '风大，小的更结实。'),
  against: T('Against the wind they come back to you. With it they go far.', '迎风吹，泡泡会飘回来找你。背着风，飘得远。'),
  rain: T('Every raindrop finds one.', '雨点一碰，就破一个。'),
  frost: T('Cold enough: watch them freeze.', '够冷了，看它们慢慢结冰。'),
  damp: T('Damp air: they last longer today.', '空气湿润，今天的泡泡更耐久。'),
};
export const SAYS = {
  riding: T('Get off first, then there are two hands free for bubbles.', '先下车吧，吹泡泡要用两只手。'),
  storm: T('There is thunder about. The bubbles can wait in the bag.', '正在打雷，泡泡水先留在包里吧。'),
  thunder: T('Thunder. Time to put the bubbles away.', '打雷了，先把泡泡水收起来。'),
  failed: T('The bottle cannot be found just now.', '一时找不到那瓶泡泡水。'),
};
/** Said at the end; the first that fits. n: most of them at once, cm: across the largest, s: the longest that one stayed. */
export const LINES: readonly { when(n: number, cm: number, s: number): boolean; text(n: number, cm: number, s: number): Text }[] = [
  { when: (_n, cm) => cm >= 17, text: (_n, cm) => T(`One of them was ${cm.toFixed(0)} cm across. Not many hold together at that size.`, `有一个直径 ${cm.toFixed(0)} 厘米。这么大还不破的，不多见。`) },
  { when: (n) => n >= 45, text: (n) => T(`For a moment there were ${n} of them in the air.`, `有那么一会儿，空中同时飘着 ${n} 个。`) },
  { when: (_n, _c, s) => s >= 26, text: (_n, _c, s) => T(`One of them stayed up for ${s.toFixed(0)} seconds.`, `有一个在空中待了 ${s.toFixed(0)} 秒。`) },
  { when: () => true, text: () => T('They are gone with the wind, and everything is as it was.', '泡泡随风散了，一切还是原来的样子。') },
];
export const AGAIN = T('A few more', '再吹一会儿'), ENOUGH = T('Enough for now', '就到这里');
