import { titled } from '../audio/voices.ts';
import type { App } from './app.ts';
import type { Walk } from './content.ts';
import { h } from './dom.ts';
import { DOOR } from './graph.ts';
import { dist, duration, getLang, pick, t, WALK_SPEED } from './i18n.ts';
import { icon } from './icons.ts';
import { listen } from './listen.ts';
import { flat } from './mappage.ts';
import type { MapView } from './mapview.ts';
import { prose } from './sheet.ts';

export interface Legs { points: Float32Array; length: number; steps: number }
const cache = new Map<string, Legs>();
/** The whole walk along real walkways, stop after stop. */
export function legs(app: App, w: Walk): Legs {
  const key = `${w.id}|${app.settings.stepFree}`; let l = cache.get(key); if (l || !app.graph) return l ?? { points: new Float32Array(0), length: 0, steps: 0 };
  const pts: number[] = [], { graph, atlas } = app, a = app.place(w.stops[0].placeId)!, b = app.place(w.stops[1].placeId)!, start = app.goal(atlas!.spot(a), { x: b.x, z: -b.y }); /* the walk begins before the door of the first stop that is nearest to the second */ let length = 0, steps = 0, from: { x: number; z: number } = start, within = !start.door;
  for (let i = 1; i < w.stops.length; i++) {
    const g = app.goal(atlas!.spot(app.place(w.stops[i].placeId)!), from), way = (free: boolean) => graph.route(from.x, from.z, g.x, g.z, free, g.door ? DOOR : 0), r = way(app.settings.stepFree) ?? way(false); if (!r) continue;
    // A leg that begins at the middle of a house, because no door is known, starts on the walkway outside.
    const q = r.points; length += r.length - (within ? Math.hypot(q[2] - q[0], q[3] - q[1]) : 0); steps += r.steps; pts.push(...(within ? q.subarray(2) : q)); from = g; within = !g.door;
  }
  l = { points: Float32Array.from(pts), length, steps }; cache.set(key, l); return l;
}
function facts(app: App, w: Walk): HTMLElement { const l = legs(app, w); return h('p', { class: 'walk-meta' }, h('span', null, t('walks.stops', { n: w.stops.length })), l.length ? h('span', null, dist(l.length)) : null, l.length ? h('span', null, duration(l.length / WALK_SPEED)) : null); }

/** Suggested walks on the map page: a list, then one walk with its numbered stops. Looking at one draws it; leaving it costs nothing. */
export function walkList(app: App, m: MapView, body: HTMLElement): { list(): void; show(id: string, loud?: boolean): void; leave(): void; back(): boolean; pick(place: string): boolean; open(): string | null } {
  const walks = app.content.walks; let open: Walk | null = null; const row = (w: Walk) => h('button', { type: 'button', class: 'walk', onclick: () => show(w.id) }, h('b', null, pick(w.title)), w.summary ? h('span', { class: 'walk-sum' }, pick(w.summary)) : null, facts(app, w));
  function leave(): void { open = null; m.stops = []; m.route = null; m.filter = null; m.selected = { place: null, building: null }; m.redraw(); }
  function list(): void { leave(); body.replaceChildren(h('div', { class: 'walks' }, h('p', { class: 'count' }, t('walks.lead')), walks.map(row))); body.scrollTop = 0; }
  function show(id: string, loud = true): void {
    const w = walks.find((q) => q.id === id); if (!w) return; open = w; const l = legs(app, w), ids = new Set(w.stops.map((s) => s.placeId)); if (loud) app.sound('select');
    m.filter = (p) => ids.has(p.id); m.route = l.points; m.stops = w.stops.map((s, i) => { const [x, y] = app.atlas!.middle(app.place(s.placeId)!); return { x, y, n: i + 1 }; }); m.fit([...flat(l.points), ...m.stops.flatMap((s) => [s.x, s.y])], 90); m.redraw();
    const title = h('h2', { tabindex: '-1' }, pick(w.title)), here = app.started;
    body.replaceChildren(h('div', { class: 'detail' }, h('button', { type: 'button', class: 'link', onclick: () => { list(); body.querySelector<HTMLElement>('.walk')?.focus(); } }, icon('prev'), t('walks.all')), title, w.summary ? h('p', { class: 'det-text' }, pick(w.summary)) : null, facts(app, w), l.steps ? h('p', { class: 'note' }, icon('steps'), t('map.steps', { n: l.steps })) : null,
      h('div', { class: 'acts' }, here ? h('button', { type: 'button', class: 'btn main', onclick: () => app.startWalk(w.id, false) }, icon('flag'), h('span', null, t('map.guide'))) : null, h('button', { type: 'button', class: here ? 'btn' : 'btn main', onclick: () => app.startWalk(w.id, true) }, icon('teleport'), h('span', null, t('walks.start')))),
      h('ol', { class: 'stops' }, w.stops.map((s, i) => { const p = app.place(s.placeId)!, ear = listen(app, `walk/${w.id}/${i + 1}`, (l) => [titled(p.name, s.narration, l)], 'link'); return h('li', { 'data-i': i }, h('button', { type: 'button', class: 'stop', 'aria-expanded': 'false', onclick: () => stop(i) }, h('i', { class: 'num' }, i + 1), h('span', null, h('b', null, pick(p.name)), getLang() === 'zh' && p.name.en !== p.name.zh ? h('small', { lang: 'en' }, p.name.en) : null)), h('div', { class: 'stop-text prose', hidden: true }, prose(pick(s.narration)), ear?.el)); }))));
    body.scrollTop = 0; if (loud) title.focus({ preventScroll: true });
  }
  function stop(i: number): void {
    for (const li of body.querySelectorAll<HTMLElement>('.stops > li')) { const on = Number(li.dataset.i) === i && li.querySelector('.stop')!.getAttribute('aria-expanded') !== 'true'; li.querySelector('.stop')!.setAttribute('aria-expanded', String(on)); li.querySelector<HTMLElement>('.stop-text')!.hidden = !on; if (on) li.scrollIntoView({ block: 'nearest' }); }
    const p = app.place(open!.stops[i].placeId)!, [x, y] = app.atlas!.middle(p); m.selected = { place: p, building: app.atlas!.outline.get(p.id) ?? null }; m.flyTo(x, y, Math.max(1.8, m.view.scale)); app.sound('tick');
  }
  return { list, show, leave, back: () => { if (!open) return false; list(); return true; }, pick: (id) => { const i = open?.stops.findIndex((s) => s.placeId === id) ?? -1; if (i >= 0) stop(i); return i >= 0; }, open: () => open?.id ?? null };
}
