import FILES from 'virtual:assets';
import { h, tx } from './dom.ts';

/** The place prepared for Emory's own logo: put the file at public/assets/ui/logo.svg and it stands in every header. Until then the title is plain text. */
const LOGO = 'ui/logo.svg', own = FILES[LOGO];
export const logo = (): HTMLElement | null => (own ? h('img', { class: 'logo', src: `${import.meta.env.BASE_URL}assets/${LOGO}?${own[1]}`, alt: 'Emory University' }) : null);
export const brand = (): HTMLElement => h('p', { class: 'brand' }, logo(), tx('span', 'title'));
