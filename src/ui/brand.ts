import FILES from 'virtual:assets';
import { h, tx } from './dom.ts';

/** The logo of the department that presents the campus, as the department supplied it: white on dark grounds, in its own ink on light ones, never redrawn, recoloured or cut (docs/STYLE.md). */
export const logo = (ink = false): HTMLElement => { const f = `ui/logo-${ink ? 'ink' : 'white'}.png`; return h('img', { class: 'logo', src: `${import.meta.env.BASE_URL}assets/${f}?${FILES[f]?.[1] ?? ''}`, width: '780', height: '122', alt: 'Emory University, Department of Environmental Sciences, Emory College of Arts and Sciences', lang: 'en', decoding: 'async' }); };
export const brand = (): HTMLElement => h('p', { class: 'brand' }, tx('span', 'title'));
