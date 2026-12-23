import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import type { HtmlTagDescriptor, Plugin } from 'vite';

/** The same choices as in src/views/first.ts: with one of them in the address the page starts somewhere else, and this picture would be the wrong one. */
const OTHER = '[?&]((at|to|place|heading|hour|time|day|date|season|weather)=|view=none)';

/**
 * Whether somebody comes back to where he was a moment ago (src/core/here.ts): the entry of this tab is younger than half an hour, he was out on the campus, and he has not followed a new link to another place.
 * A page that the phone had closed, or that has started again by itself, keeps the place even when its address names one. For tools: `?test` always starts at the beginning, `?test=back` does not.
 */
const BACK = `(q, link, nav) => { let h; try { h = JSON.parse(sessionStorage.getItem('campus.here')); } catch (e) {} return !!h && h.playing === true && Date.now() - h.at < 18e5 && !(link && (h.from !== q || (nav && !document.wasDiscarded))) && !/[?&]test(?!=back)(=|&|$)/.test(q); }`;

/**
 * The page has its first picture before any script has arrived. Its blurred version, a few hundred bytes, is part of the page (tools/views/render.mjs writes it into src/views/start.json); the small sharp one is asked for
 * at once, and so is the part of the program that follows after the first: the browser would find out about it only when it has read the first one.
 * Whoever comes back sees what he saw last instead.
 */
export function firstPicture(): Plugin {
  const file = resolve(__dirname, '../../src/views/start.json');
  return {
    name: 'first-picture',
    transformIndexHtml: {
      order: 'post',
      handler(_html, { filename, bundle, chunk }) {
        if (!filename.replace(/\\/g, '/').endsWith('/index.html') || !existsSync(file)) return; const s = JSON.parse(readFileSync(file, 'utf8')) as { sheet: string; blur: string }, tags: HtmlTagDescriptor[] = [];
        tags.push({ tag: 'style', injectTo: 'head', children: `.soon body::before { content: ''; position: fixed; top: -6vmax; right: -6vmax; bottom: -6vmax; left: -6vmax; background: url(${s.blur}) 50% 52% / cover; filter: blur(1.2vmax); } .back body::before { content: ''; position: fixed; top: -2vmax; right: -2vmax; bottom: -2vmax; left: -2vmax; background: var(--seen) 50% / cover; filter: blur(.4vmax); }` });
        tags.push({ tag: 'script', injectTo: 'head', children: `{ const q = location.search, link = /${OTHER}/.test(q), r = document.documentElement; if ((${BACK})(q, link, (performance.getEntriesByType('navigation')[0] || {}).type === 'navigate')) { r.classList.add('back'); try { r.style.setProperty('--seen', 'url(' + JSON.parse(sessionStorage.getItem('campus.here.seen')).picture + ')'); } catch (e) {} } else if (!link) { r.classList.add('soon'); const l = document.createElement('link'); l.rel = 'preload'; l.as = 'image'; l.href = './views/${s.sheet}'; l.fetchPriority = 'high'; document.head.append(l); } }` });
        const next = new Set<string>(), css = new Set<string>(); for (const f of chunk?.dynamicImports ?? []) { const c = bundle?.[f]; if (c?.type !== 'chunk') continue; next.add(f); for (const i of c.imports) next.add(i); for (const i of c.viteMetadata?.importedCss ?? []) css.add(i); } next.delete(chunk?.fileName ?? '');
        for (const f of next) tags.push({ tag: 'link', attrs: { rel: 'modulepreload', crossorigin: true, href: `./${f}` }, injectTo: 'head' }); for (const f of css) tags.push({ tag: 'link', attrs: { rel: 'preload', as: 'style', crossorigin: true, href: `./${f}` }, injectTo: 'head' });
        return tags;
      },
    },
  };
}
