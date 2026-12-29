import { pages } from '../audio/voices.ts';
import type { Marker } from '../play/contracts.ts';
import type { App, Page } from './app.ts';
import { arrival } from './arrival.ts';
import { called, chinese } from './called.ts';
import { group, groupKey, type Place, type Work } from './content.ts';
import { h, quietly, roving } from './dom.ts';
import type { Building, Spot } from './geo.ts';
import { DOOR, type Path } from './graph.ts';
import { dist, duration, getLang, heading, height, pick, t, WALK_SPEED, type Key } from './i18n.ts';
import { icon, type IconName } from './icons.ts';
import { listen } from './listen.ts';
import { MapView, MARK, type Hit, type Mark, type MarkKind } from './mapview.ts';
import { category, englishName, entry, placeSheet, sourceList } from './sheet.ts';
import { There } from './there.ts';
import { walkList } from './walks.ts';
import { read, write } from './store.ts';

/** Metres climbed and descended along x, z pairs, ignoring wobbles under 40 cm. */
export function climb(app: App, p: Float32Array): [number, number] {
  const w = app.ctx?.world; if (!w || p.length < 4) return [0, 0];
  let up = 0, down = 0, ref = w.groundHeight(p[0], p[1]);
  for (let i = 2; i < p.length; i += 2) {
    const dx = p[i] - p[i - 2], dz = p[i + 1] - p[i - 1], n = Math.max(1, Math.round(Math.hypot(dx, dz) / 5));
    for (let k = 1; k <= n; k++) { const y = w.groundHeight(p[i - 2] + (dx * k) / n, p[i - 1] + (dz * k) / n), d = y - ref; if (Math.abs(d) > 0.4) { if (d > 0) up += d; else down -= d; ref = y; } }
  }
  return [up, down];
}
/** x, z pairs of a route as x, y pairs of the map. */
export function flat(p: Float32Array): number[] { const out: number[] = []; for (let i = 0; i < p.length; i += 2) out.push(p[i], -p[i + 1]); return out; }

type Layer = MarkKind | 'free';
const LAYERS: [Layer, IconName, Key][] = [['bike', 'bike', 'map.bikes'], ['shuttle', 'transport', 'map.shuttles'], ['art', 'art', 'map.art'], ['free', 'wheel', 'map.free']];
interface Found { place?: Place; building?: Building; work?: Work; street?: { name: string; x: number; y: number }; score: number }
/** Text search in both languages at once, over places (with the names they had before), works of art, other named buildings and streets. */
function find(app: App, query: string): Found[] {
  const q = query.trim().toLowerCase(), out: Found[] = []; if (!q) return out;
  const score = (text: string, weight: number) => { const l = text.toLowerCase(), i = l.indexOf(q); return i < 0 ? 0 : weight * (i === 0 ? 3 : /[\s,'’\-(]/.test(l[i - 1]) ? 2.4 : 1.4); };
  for (const p of app.content.places) { const k = Math.max(score(p.name.en, 1.2), score(p.name.zh, 1.2), ...p.former.map((f) => score(f, 1)), score(t(groupKey(group(p.category))), 0.9), score(p.category, 0.8), score(p.summary.en, 0.35), score(p.summary.zh, 0.35)); if (k) out.push({ place: p, score: k + p.weight * 0.15 }); }
  for (const w of app.content.art) { const k = Math.max(score(w.title.en, 1.1), score(w.title.zh, 1.1), score(w.artist, 1)); if (k) out.push({ work: w, score: k }); }
  for (const b of app.atlas?.named ?? []) if (!b.place) { const k = Math.max(score(b.name!, 0.9), score(chinese(b.name!), 0.9)); if (k) out.push({ building: b, score: k }); }
  for (const r of app.atlas?.streets ?? []) { const k = score(r.name, 0.7); if (k) { const a = r.anchors[Math.floor(r.anchors.length / 2)]; out.push({ street: { name: r.name, x: a.x, y: a.y }, score: k }); } }
  return out.sort((a, b) => b.score - a.score).slice(0, 40);
}

/** The campus on one page: search, places by kind, suggested walks, and what else one may want to find. */
export function mapPage(app: App, arg?: string): Page {
  if (!app.atlas || !app.carto) return { el: h('div', { class: 'pg' }, h('p', { class: 'empty' }, t('load.label'))) };
  const atlas = app.atlas, me = app.started ? app.ctx?.player : undefined, works = new Map(app.content.art.map((w) => [w.id, w])); let filter: string | null = null, sheet: HTMLElement | null = null, chosen: Spot | null = null, mode: 'places' | 'walks' = 'places';
  const m = new MapView(atlas, app.carto, t('map.label'), { pick: picked, move: () => there.follow() }), there: There = new There({ where: (x, y) => m.spot(x, y), room: () => m.room, still: () => m.still, shift: (y) => m.shift(y), around: (): HTMLElement[] => ([...stage.children] as HTMLElement[]).filter((e) => e !== m.el && e !== there.el && e.offsetWidth) }), body = h('div', { class: 'side-body' }); m.season = app.ctx?.env.season ?? 'summer'; void app.carto.open(m.season, () => m.refresh()); m.reduced = app.reduced; m.been = app.been; if (me) { m.player = { x: me.position.x, y: -me.position.z, heading: me.heading }; m.view = { x: me.position.x, y: -me.position.z, scale: 1.55 }; }
  const tool = (ic: IconName, k: Key, go: () => void) => h('button', { type: 'button', 'aria-label': t(k), title: t(k), onclick: go }, icon(ic)), layers = h('div', { class: 'map-layers', role: 'group', 'aria-label': t('map.show') }), note = h('p', { class: 'map-note', hidden: true }, t('map.freeNote'));
  const hint = read('teleported', false) ? null : h('p', { class: 'map-tip' }, icon('teleport'), t(app.touch ? 'tele.tap' : 'tele.click')), stage: HTMLElement = h('div', { class: 'map-stage' }, m.el, layers, note, hint, h('div', { class: 'map-tools' }, tool('plus', 'map.in', () => m.zoom(1.6)), tool('minus', 'map.out', () => m.zoom(1 / 1.6)), me ? tool('locate', 'map.me', () => m.flyTo(m.player!.x, m.player!.y, Math.max(1.6, m.view.scale))) : null), h('p', { class: 'map-data' }, h('a', { href: 'https://www.openstreetmap.org/copyright', target: '_blank', rel: 'noopener noreferrer' }, t('map.osm')), h('span', null, t('map.data'))), there.el);

  // ---- what else to show: bicycles, stops, sculptures, ways without steps
  const all: Mark[] = [...(app.host.play?.markers() ?? []).filter((k): k is Marker & { kind: MarkKind } => k.kind !== 'goal' && k.kind !== 'art').map((k) => ({ id: k.id, kind: k.kind, name: k.name ? pick(k.name) : t(k.kind === 'bike' ? 'map.bike' : k.kind === 'shuttle' ? 'map.stop' : 'map.disc'), x: k.at.x, y: -k.at.z })), ...app.content.art.map((w): Mark => ({ id: w.id, kind: 'art', name: pick(w.title), x: w.x, y: w.y }))];
  const on = new Set<Layer>(read<Layer[]>('layers', []).filter((l) => l === 'free' || all.some((k) => k.kind === l)));
  function apply(): void {
    m.marks = all.filter((k) => on.has(k.kind) || k.id === m.selected.mark?.id || k.kind === 'frisbee'); note.hidden = !on.has('free'); if (on.has('free') && !m.network && app.graph) { const n = app.graph.network(), path = (a: number[]) => { const p = new Path2D(); for (let i = 0; i < a.length; i += 4) { p.moveTo(a[i], a[i + 1]); p.lineTo(a[i + 2], a[i + 3]); } return p; }; m.network = { free: path(n.free), steps: path(n.steps) }; m.refresh(); } else if (!on.has('free') && m.network) { m.network = null; m.refresh(); } m.redraw();
  }
  layers.append(...LAYERS.filter(([l]) => (l === 'free' ? app.graph : all.some((k) => k.kind === l))).map(([l, ic, k]) => { const b = h('button', { type: 'button', 'aria-pressed': String(on.has(l)), title: t(k), onclick: () => { if (!on.delete(l)) on.add(l); b.setAttribute('aria-pressed', String(on.has(l))); write('layers', [...on]); app.sound('tick'); apply(); } }, icon(ic), h('span', null, t(k))); if (l !== 'free') b.style.setProperty('--c', MARK[l].color); return b; }));

  // ---- search and kinds of places, most frequent first
  const input = h('input', { type: 'search', placeholder: t('map.search'), 'aria-label': t('map.search'), autocomplete: 'off', spellcheck: 'false' }), clear = h('button', { type: 'button', class: 'x small', 'aria-label': t('map.clear'), hidden: true, onclick: () => { input.value = ''; typed(); input.focus(); } }, icon('close'));
  const size = new Map<string, number>(); for (const p of app.content.places) { const g = group(p.category); size.set(g, (size.get(g) ?? 0) + 1); }
  const FEW = 6, groups = [null, ...[...size.keys()].sort((a, b) => Number(b === 'dining') - Number(a === 'dining') || size.get(b)! - size.get(a)!)], chips = h('div', { class: 'chips', role: 'group' }, groups.map((g, i) => h('button', { type: 'button', class: 'chip', hidden: i >= FEW, 'aria-pressed': String(g === null), 'data-g': g ?? '', onclick: () => choose(g) }, g ? t(groupKey(g)) : t('map.all')))); roving(chips, '.chip', false);
  if (groups.length > FEW + 1 && !app.touch) { const more = h('button', { type: 'button', class: 'chip more', onclick: () => { more.remove(); for (const c of chips.children) (c as HTMLElement).hidden = false; (chips.children[FEW] as HTMLElement).focus(); } }, t('map.more')); chips.append(more); } else for (const c of chips.children) (c as HTMLElement).hidden = false;
  const walks = app.content.walks.length ? walkList(app, m, body) : null, tabs = h('div', { class: 'side-tabs', role: 'tablist' }, (['places', 'walks'] as const).map((k) => h('button', { type: 'button', role: 'tab', 'data-k': k, onclick: () => { app.sound('tick'); turnTo(k); } }, t(k === 'places' ? 'map.tabPlaces' : 'map.tabWalks')))); roving(tabs, 'button');
  const choose = (g: string | null) => { filter = g; for (const c of chips.querySelectorAll('[data-g]')) c.setAttribute('aria-pressed', String((c as HTMLElement).dataset.g === (g ?? ''))); m.filter = g ? (p) => group(p.category) === g : null; app.sound('tick'); list(); };
  const typed = () => { clear.hidden = !input.value; if (mode !== 'places') turnTo('places'); else list(); }; input.addEventListener('input', typed);
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && input.value) { e.stopPropagation(); input.value = ''; typed(); } if (e.key !== 'ArrowDown' && e.key !== 'Enter') return;
    const f = body.querySelector<HTMLElement>('.item'); if (f) { e.preventDefault(); if (e.key === 'Enter') f.click(); else f.focus(); }
  });
  body.addEventListener('keydown', (e) => { const f = [...body.querySelectorAll<HTMLElement>('.item')], i = f.indexOf(document.activeElement as HTMLElement); if (i < 0) return; if (e.key === 'ArrowDown') { e.preventDefault(); f[Math.min(f.length - 1, i + 1)].focus(); } else if (e.key === 'ArrowUp') { e.preventDefault(); (i ? f[i - 1] : input).focus(); } });
  function turnTo(k: 'places' | 'walks'): void { there.close(); mode = k; for (const b of tabs.children) { const on = (b as HTMLElement).dataset.k === k; b.setAttribute('aria-selected', String(on)); (b as HTMLElement).tabIndex = on ? 0 : -1; } chips.hidden = k !== 'places'; chips.parentElement?.classList.toggle('bare', chips.hidden); closeSheet(); chosen = null; m.selected = { place: null, building: null }; if (k === 'places') { walks?.leave(); m.filter = filter ? (p) => group(p.category) === filter : null; list(); } else walks?.list(); }

  // ---- the list
  const sign = (p: Place): IconName => { const g = group(p.category); return (g === 'other' ? 'pin' : g) as IconName; };
  const away = (x: number, y: number) => (me ? dist(Math.hypot(x - me.position.x, y + me.position.z)) : '');
  const item = (ic: IconName, name: string, second: string, meta: string, go: () => void, been = false) => h('button', { type: 'button', class: 'item', onclick: go }, icon(ic), h('span', { class: 'it-t' }, h('b', null, heading(name)), second ? h('small', null, second) : null), h('span', { class: 'it-m' }, been ? h('i', { class: 'been', title: t('map.been') }, icon('check'), h('span', { class: 'sr' }, t('map.been'))) : null, meta));
  const placeItem = (p: Place) => item(sign(p), pick(p.name), getLang() === 'zh' ? p.name.en : t(groupKey(group(p.category))), away(p.x, p.y), () => select(atlas.spot(p), p), app.been.has(p.id));
  const byline = (w: Work) => (w.artist && w.year ? t('map.byArtist', { artist: w.artist, year: w.year }) : w.artist || w.year);
  function list(): void {
    there.close(); chosen = null; m.selected = { place: null, building: null }; m.route = app.guide.active ? app.guide.points : null; apply(); const q = input.value.trim(); let rows: HTMLElement[];
    if (q) {
      rows = find(app, q).filter((x) => !filter || (x.place && group(x.place.category) === filter)).map((x) => (x.place ? placeItem(x.place) : x.work ? item('art', pick(x.work.title), byline(x.work), away(x.work.x, x.work.y), () => show(x.work!.id)) : x.building ? item('admin', pick(called(x.building.name)), '', away(x.building.cx, x.building.cy), () => select(atlas.spotOf(x.building!))) : item('walks', x.street!.name, '', '', () => m.flyTo(x.street!.x, x.street!.y, 2))));
      if (!rows.length) rows = [h('p', { class: 'empty' }, t('map.none', { q }))];
    } else { const ps = atlas.placesByRank().filter((p) => !filter || group(p.category) === filter); rows = [h('p', { class: 'count' }, t('map.places', { n: ps.length })), ...ps.map(placeItem)]; }
    body.replaceChildren(h('div', { class: 'items' }, rows)); body.scrollTop = 0;
  }
  /** Whatever he points at: what is known about it stands in the list, and on the map the question whether he wants to be there. */
  function picked(q: Hit, x: number, y: number): void {
    const l = arrival(app, q, x, y), known = q.place ?? q.mark ?? q.building?.name; to = known && typeof l === 'object' ? [l.x, l.y] : null; if (mode === 'walks' && (q.place ? walks!.pick(q.place.id) : !known)) app.sound(q.place ? 'tick' : 'select');
    else if (q.mark) show(q.mark.id); else if (q.place) select(atlas.spot(q.place), q.place); else if (q.building?.name) select(atlas.spotOf(q.building)); else { if (chosen) { closeSheet(); list(); } app.sound(typeof l === 'object' ? 'select' : 'tick'); } to = null; hint?.remove(); if (typeof l !== 'object') { there.refuse(x, y, t(l === 'roof' ? (known && mode === 'places' ? 'tele.front' : 'tele.roof') : l === 'beyond' ? 'tele.beyond' : 'tele.none')); return; }
    const far = me ? Math.hypot(l.x - me.position.x, l.y + me.position.z) : 0, way = far > 25 ? app.graph?.route(me!.position.x, me!.position.z, l.x, -l.y, app.settings.stepFree) : null, name = q.place ? pick(q.place.name) : q.mark?.name ?? (q.building?.name ? pick(called(q.building.name)) : app.spotName(l.x, l.y));
    there.ask(l.x, l.y, { title: t(me ? 'tele.ask' : 'tele.begin'), name, far: way ? t('tele.foot', { time: duration(way.length / WALK_SPEED) }) : '', go: t(me ? 'tele.go' : 'tele.start') }, () => { write('teleported', true); app.travel(l, q.place?.id); }, () => { there.close(); quietly(m.el); });
  }
  /** Where the pin will stand: the map shows it together with the way. */ let to: [number, number] | null = null;

  /** Distance, time, steps and climb from where the visitor stands. */
  function trip(s: Spot, again: () => void): HTMLElement | null {
    if (!me || !app.graph) { m.route = null; m.flyTo(s.x, s.y, 2); return null; } const p = me.position, graph = app.graph, free = app.settings.stepFree, g = app.goal(s), way = (f: boolean) => graph.route(p.x, p.z, g.x, g.z, f, g.door ? DOOR : 0); let r: Path | null = way(free); const forced = !r && free; if (forced) r = way(false);
    if (!r) { m.route = null; m.flyTo(s.x, s.y, 2); return h('p', { class: 'note' }, t('map.noroute')); } m.route = r.points; m.fit([...flat(r.points), ...(s.building ? s.building.ring.flat() : []), ...(to ?? [])], 90); const [up, down] = climb(app, r.points);
    const box = h('input', { type: 'checkbox', role: 'switch', checked: free, onchange: () => { app.save((q) => { q.stepFree = box.checked; }); app.sound('tick'); again(); } });
    return h('div', { class: 'trip' }, h('p', { class: 'trip-main' }, h('b', null, duration(r.length / WALK_SPEED)), h('span', null, dist(r.length))),
      h('ul', null, h('li', null, icon(r.steps ? 'steps' : 'wheel'), forced ? t('map.nostep') : r.steps ? t('map.steps', { n: r.steps }) : t('map.nosteps')), up + down > 2 ? h('li', null, icon('climb'), t('map.climb', { up: height(up), down: height(down) })) : null),
      r.steps || free ? h('label', { class: 'check' }, box, h('i', { 'aria-hidden': 'true' }), h('span', null, t('map.stepfree'))) : null);
  }
  const btn = (cls: string, ic: IconName, k: Key, go: () => void) => h('button', { type: 'button', class: cls, onclick: go }, icon(ic), h('span', null, t(k)));
  function detail(s: Spot, head: (HTMLElement | null)[], again: () => void, loud: boolean, more: HTMLElement | null = null): void {
    chosen = s; if (loud) { app.sound('select'); there.close(); } const title = h('h2', { tabindex: '-1' }, heading(s.name)); closeSheet(); if (mode === 'walks') { walks?.leave(); mode = 'places'; for (const b of tabs.children) { const on = (b as HTMLElement).dataset.k === 'places'; b.setAttribute('aria-selected', String(on)); (b as HTMLElement).tabIndex = on ? 0 : -1; } chips.hidden = false; chips.parentElement?.classList.remove('bare'); m.filter = null; }
    body.replaceChildren(h('div', { class: 'detail' }, h('div', { class: 'det-top' }, h('button', { type: 'button', class: 'link', onclick: back }, icon('prev'), t('map.list')), head[0]), title, head.slice(1), trip(s, again),
      h('div', { class: 'acts' }, me ? btn('btn main', 'flag', 'map.guide', () => app.guideTo(s)) : null, btn(me ? 'btn' : 'btn main', 'teleport', me ? 'map.go' : 'map.begin', () => app.goTo(s)), me && app.host.autopilot ? btn('btn quiet', 'walk', 'map.walk', () => app.guideTo(s, true)) : null), more));
    body.scrollTop = 0; split.classList.remove('typing'); apply(); if (loud) title.focus({ preventScroll: true });
  }
  function select(s: Spot, p: Place | null = s.building?.place ?? null, loud = true): void {
    m.selected = { place: p, building: s.building }; detail(s, [p ? category(p) : null, p ? englishName(p) : null, h('p', { class: 'det-text' }, p ? pick(p.summary) : t('map.unknown')), p ? h('button', { type: 'button', class: 'link more', onclick: () => read_(p) }, t('map.read'), icon('next')) : null], () => select(s, p, false), loud, p ? entry(p) : null);
  }
  /** A sculpture, a bicycle, a stop. */
  function show(id: string, loud = true): void {
    const k = all.find((q) => q.id === id), w = works.get(id); if (!k) return; m.selected = { place: null, building: null, mark: k }; const s: Spot = { id: k.id, name: w ? w.title : { en: k.name, zh: k.name }, x: k.x, y: k.y, building: null }, kind = h('p', { class: 'cat' }, icon(MARK[k.kind].icon), t(k.kind === 'art' ? 'map.art' : k.kind === 'bike' ? 'map.bikes' : k.kind === 'shuttle' ? 'map.shuttles' : 'map.disc')), ear = w ? listen(app, `art/${w.id}`, (l) => pages(w.about).map((q) => q[l]), 'link') : null;
    detail(s, [kind, w && byline(w) ? h('p', { class: 'alt' }, byline(w)) : null, w && pick(w.material) ? h('p', { class: 'alt' }, pick(w.material)) : null, w ? h('p', { class: 'det-text' }, pick(w.about)) : null, ear && ear.el, w ? sourceList(w.sources) : null], () => show(id, false), loud);
  }
  function closeSheet(): void { if (!sheet) return; sheet.remove(); sheet = null; cover(); }
  function cover(): void { const w = sheet?.offsetWidth ?? 0, px = w < stage.clientWidth * 0.8 ? w : 0; side.inert = w > split.clientWidth - 4; stage.inert = w > 0 && !px; /* nothing to press under the page that lies on it */ m.setCover(px, sheet ? chosen : null); stage.classList.toggle('covered', !!sheet); stage.classList.toggle('under', stage.inert); stage.style.setProperty('--cover', `${px}px`); }
  function read_(p: Place): void { there.close(); closeSheet(); sheet = placeSheet(app, p, true, () => { closeSheet(); body.querySelector<HTMLElement>('h2')?.focus({ preventScroll: true }); }); split.append(sheet); cover(); app.sound('page'); sheet.querySelector<HTMLElement>('h2')?.focus({ preventScroll: true }); }
  function back(): void { closeSheet(); list(); (body.querySelector<HTMLElement>('.item') ?? input).focus({ preventScroll: true }); }

  // With a telephone's keyboard on the screen only half of it is left: the search goes to the top and has it all, until something is chosen.
  const side = h('div', { class: 'side' }), split = h('div', { class: 'pg split' }), turned = new ResizeObserver(() => { if (sheet) cover(); }), seek = () => split.classList.toggle('typing', mode === 'places' && !chosen && (document.activeElement === input || !!input.value)); input.addEventListener('focus', () => { if (chosen) back(); seek(); }); input.addEventListener('blur', () => setTimeout(seek, 180));
  const [kind, id] = arg?.startsWith('walk') ? ['walk', arg.slice(5)] : ['place', arg ?? '']; turnTo(kind === 'walk' && walks ? 'walks' : 'places'); const first = kind === 'place' && id ? app.place(id) : null; if (first) requestAnimationFrame(() => select(atlas.spot(first), first, false)); else if (kind === 'walk' && id && walks) requestAnimationFrame(() => walks.show(id, false)); else if (kind === 'place' && works.has(id)) requestAnimationFrame(() => show(id, false));
  side.append(h('div', { class: 'side-head' }, h('div', { class: 'search' }, icon('search'), input, clear), walks ? tabs : '', chips), body); split.append(side, stage); turned.observe(split);
  return {
    el: split,
    key: (e) => m.key(e), dispose: () => { turned.disconnect(); m.dispose(); app.carto?.close(); }, lift: () => m.lift(), paint: () => m.refresh(), state: () => (mode === 'walks' ? `walk:${walks?.open() ?? ''}` : m.selected.mark?.id ?? m.selected.place?.id),
    back: () => { if (there.open) { there.close(); quietly(m.el); return true; } if (sheet) { closeSheet(); return true; } if (mode === 'walks') return walks!.back(); if (chosen) { back(); return true; } return false; },
  };
}
