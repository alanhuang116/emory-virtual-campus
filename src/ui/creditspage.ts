import type { Page } from './app.ts';
import { logo } from './brand.ts';
import { h } from './dom.ts';
import { getLang, t, type Key } from './i18n.ts';
import { outLink, soft } from './sheet.ts';

const LINK = /\[([^\]]+)\]\((https?:[^)\s]+)\)|<(https?:[^>\s]+)>|(https?:\/\/[^\s)|,;]*[^\s)|,;.:])|\*\*([^*]+)\*\*|`([^`]+)`/;
const short = (url: string) => decodeURIComponent(url.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, ''));
/** Just enough Markdown for the credit files: headings, lists, tables, links, bold and code. Builds elements, never HTML strings. */
function inline(text: string): (Node | string)[] {
  const out: (Node | string)[] = []; let rest = text;
  for (let m = LINK.exec(rest); m; m = LINK.exec(rest)) {
    if (m.index) out.push(rest.slice(0, m.index)); const url = m[2] ?? m[3] ?? m[4], file = m[6];
    if (url) out.push(outLink(m[1] ?? short(url), url, 'plain'));
    else if (file && /^public\/.*\.txt$/.test(file)) out.push(h('a', { class: 'plain', href: import.meta.env.BASE_URL + file.slice(7), target: '_blank', rel: 'noopener' }, h('code', null, soft(file)))); // a licence that lies beside the shipped files
    else out.push(m[5] ? h('b', null, m[5]) : h('code', null, soft(file))); rest = rest.slice(m.index + m[0].length);
  }
  if (rest) out.push(rest);
  return out.map((x, i) => (typeof x !== 'string' ? x : (i && /^[;,.)，。；）、]/.test(x) ? '\u2060' : '') + x.replace(i ? /(^|[a-z0-9])（/gi : /([a-z0-9])（/gi, '$1\u200b（'))); // no comma at the beginning of a line; before a Chinese bracket it may end, which Firefox does not know after a Latin word
}
const cells = (l: string) => l.replace(/^\s*\||\|\s*$/g, '').split('|').map((c) => c.trim());
/** On a narrow page the rows of a table turn into blocks, so every cell carries the name of its column. */
function table(lines: string[]): HTMLElement {
  const [head, ...rows] = lines.map(cells).filter((r) => !r.every((c) => /^:?-+:?$/.test(c)));
  return h('table', { class: `c${head.length}` }, h('thead', null, h('tr', null, head.map((c) => h('th', { scope: 'col' }, inline(c))))), h('tbody', null, rows.map((r) => h('tr', null, r.map((c, i) => h('td', { 'data-h': head[i] ?? '' }, c ? h('span', null, inline(c)) : null))))));
}
export function markdown(src: string): { title: string; body: HTMLElement[] } {
  const body: HTMLElement[] = [], lines = src.replace(/\r/g, '').split('\n'), item = /^\s*([-*]|\d+\.)\s/, row = /^\s*\|/; let i = 0, title = '';
  while (i < lines.length) {
    const l = lines[i], head = /^(#{1,4})\s+(.*)/.exec(l);
    if (!l.trim()) i++;
    else if (head) { if (head[1].length === 1 && !title) title = head[2]; else body.push(h('h4', null, inline(head[2]))); i++; }
    else if (row.test(l)) { const rows: string[] = []; while (i < lines.length && row.test(lines[i])) rows.push(lines[i++]); body.push(table(rows)); }
    else if (item.test(l)) { const items: HTMLElement[] = []; while (i < lines.length && (item.test(lines[i]) || /^\s{2,}\S/.test(lines[i]))) { const q = lines[i++]; if (item.test(q)) items.push(h('li', null, inline(q.replace(/^\s*([-*]|\d+\.)\s+/, '')))); else items[items.length - 1]?.append(' ', ...inline(q.trim())); } body.push(h('ul', null, items)); }
    else { const p: string[] = []; while (i < lines.length && lines[i].trim() && !item.test(lines[i]) && !row.test(lines[i]) && !lines[i].startsWith('#')) p.push(lines[i++].trim()); body.push(h('p', null, inline(p.join(' ')))); }
  }
  return { title, body };
}

const ORDER = ['geo', 'data', 'content', 'buildings', 'ground', 'vegetation', 'wildlife', 'props', 'characters', 'life', 'play', 'sky', 'interface', 'audio', 'voices', 'music'], SHORT = ['map', 'text', 'land', 'surface', 'weather', 'people', 'sound', 'voice', 'type', 'code'] as const;
interface Piece { title: string; author: string; licence: string; licenceUrl: string; source: string }
/** First what everybody should know, in the visitor's language. Below it every file, straight from docs/credits, so the page cannot fall behind the folder. */
export function creditsPage(): Page {
  const files = import.meta.glob('../../docs/credits/*.md', { query: '?raw', import: 'default' }) as Record<string, () => Promise<string>>, name = (f: string) => f.replace(/^.*\/|\.md$/g, ''), rank = (f: string) => { const k = ORDER.indexOf(name(f)); return k < 0 ? 99 : k; };
  const box = h('div', { class: 'cr-files', lang: 'en' }), list = h('dl', { class: 'cr-short' }), line = (k: Key, text: string) => h('div', null, h('dt', null, t(k)), h('dd', null, inline(text))); list.append(...SHORT.map((k) => line(`cr.${k}`, t(`cr.${k}.by`))));
  void Promise.all(Object.keys(files).sort((a, b) => rank(a) - rank(b) || a.localeCompare(b)).map((f) => files[f]().catch(() => ''))).then((texts) => box.replaceChildren(...texts.filter(Boolean).map((x) => { const { title, body } = markdown(x); return h('details', null, h('summary', null, title), body); })));
  void import('../audio/music.json').then((m) => { // titles and author of the music belong in plain sight, its licence asks for that
    const by = new Map<string, Piece[]>(); for (const p of (m.default.pieces as Piece[])) by.set(p.author, [...(by.get(p.author) ?? []), p]); const zh = getLang() === 'zh';
    const text = [...by].map(([author, q]) => `${author}${zh ? '：' : ': '}${q.map((p) => (zh ? `《[${p.title}](${p.source})》` : `[${p.title}](${p.source})`)).join(zh ? '' : ', ')}${zh ? '，' : ', '}[${q[0].licence}](${q[0].licenceUrl})`).join(zh ? '；' : '; ');
    if (text) list.insertBefore(line('set.music', text), list.children[SHORT.indexOf('sound') + 1]);
  }).catch(() => {});
  return { el: h('div', { class: 'pg scroll' }, h('div', { class: 'sheet-wide credits' }, h('header', { class: 'intro' }, h('h2', { tabindex: '-1' }, t('credits')), h('p', null, t('independent')), logo(true)), list, h('h3', null, t('cr.files')), h('p', { class: 'cr-note' }, t('cr.note')), box)) };
}
