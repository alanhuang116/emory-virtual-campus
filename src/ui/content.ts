import type { Text } from './host.ts';
import type { Key } from './i18n.ts';

/** `by`: who published it. */
export interface Link { label: Text; url: string; by?: string }
export interface Place {
  id: string; name: Text; /** Names it had before; found by the search. */ former: string[]; category: string; /** Outlines on the map that belong to it. */ osm: string[]; /** Campus metres, y north. */ x: number; y: number;
  summary: Text; about: Text; facts: { label: Text; value: Text }[]; visitorTip?: Text; link?: string; sources: Link[];
  /** What is behind the door, and who may open it. */ door?: { open: 'public' | 'guest' | 'card' | 'home'; text: Text }; /** Where one gets in without steps. Missing means that nobody knows, never that there is no such way. */ access?: Text;
  /** As in the file: 1 everybody should see it … 3. */ importance: number; /** The same the other way round, for sums where more is better: 3 … 1. */ weight: number;
}
export interface VisitTopic { id: string; title: Text; body: Text; links: Link[]; checkedOn: string; sources: Link[] }
export interface Walk { id: string; title: Text; summary?: Text; stops: { placeId: string; narration: Text }[] }
/** An outdoor work of art. */
export interface Work { id: string; title: Text; artist: string; year: string; material?: Text; about: Text; x: number; y: number; sources: Link[] }
export interface Content { places: Place[]; visit: VisitTopic[]; walks: Walk[]; art: Work[] }
export const NOTHING: Content = { places: [], visit: [], walks: [], art: [] };

type Raw = Record<string, unknown>;
const text = (v: unknown): Text => { if (typeof v === 'string') return { en: v, zh: v }; const o = (v ?? {}) as Partial<Text>; return { en: String(o.en ?? o.zh ?? ''), zh: String(o.zh ?? o.en ?? '') }; };
const list = (v: unknown): Raw[] => (Array.isArray(v) ? (v as Raw[]) : v && typeof v === 'object' ? (Object.values(v as Raw).find(Array.isArray) as Raw[] | undefined) ?? [] : []);
const strings = (v: unknown): string[] => (Array.isArray(v) ? v.map((x) => (typeof x === 'string' ? x : text(x).en)).filter(Boolean) : []);
function host(url: string): string { try { return new URL(url).hostname.replace(/^www\./, ''); } catch { return url; } }

export function normalise(raw: { places?: unknown; visit?: unknown; routes?: unknown; sources?: unknown; art?: unknown }): Content {
  const known = new Map(list(raw.sources).map((s) => [String(s.id), s]));
  /** An id of sources.json, an address, or an object with a label. An id that is not in the list is left out: a number means nothing to a reader. */
  const link = (v: unknown): Link | null => {
    if (typeof v === 'string') { const s = known.get(v); if (s) return { label: text(s.title), url: String(s.url ?? ''), ...(s.publisher ? { by: String(s.publisher) } : {}) }; return /^https?:/.test(v) ? { label: { en: host(v), zh: host(v) }, url: v } : null; }
    const o = (v ?? {}) as Raw, url = String(o.url ?? ''), l = o.label ?? o.title; if (!url && !l) return null; return { label: l ? text(l) : { en: host(url), zh: host(url) }, url };
  };
  const links = (v: unknown): Link[] => (Array.isArray(v) ? v.map(link).filter((x): x is Link => !!x) : []);
  const places = list(raw.places).filter((p) => p.id && Number.isFinite(Number(p.x)) && Number.isFinite(Number(p.y))).map((p): Place => { const rank = Math.min(3, Math.max(1, Number(p.importance ?? 3))); return {
    id: String(p.id), name: text(p.name), former: strings(p.formerNames), category: String(p.category ?? 'other'), osm: strings(p.osmIds), x: Number(p.x), y: Number(p.y), summary: text(p.summary), about: text(p.about),
    facts: list(p.facts).map((f) => ({ label: text(f.label), value: text(f.value) })), ...(p.visitorTip ? { visitorTip: text(p.visitorTip) } : {}), ...(p.door ? { door: { open: String((p.door as Raw).open) as 'public', text: text((p.door as Raw).text) } } : {}), ...(p.access ? { access: text(p.access) } : {}), ...(p.link ? { link: String((p.link as Raw).url ?? p.link) } : {}), sources: links(p.sources), importance: rank, weight: 4 - rank,
  }; });
  const here = new Set(places.map((p) => p.id));
  return {
    places,
    visit: list(raw.visit).map((v) => ({ id: String(v.id), title: text(v.title), body: text(v.body), links: links(v.links), checkedOn: String(v.checkedOn ?? ''), sources: links(v.sources) })),
    walks: list(raw.routes).map((r) => ({ id: String(r.id), title: text(r.title), ...(r.summary ? { summary: text(r.summary) } : {}), stops: list(r.stops).filter((q) => here.has(String(q.placeId))).map((q) => ({ placeId: String(q.placeId), narration: text(q.narration) })) })).filter((r) => r.stops.length > 0),
    art: list(raw.art).filter((a) => a.id && Number.isFinite(Number(a.x))).map((a) => ({ id: String(a.id), title: text(a.title), artist: String(a.artist ?? ''), year: String(a.year ?? ''), ...(a.material ? { material: text(a.material) } : {}), about: text(a.about), x: Number(a.x), y: Number(a.y), sources: links(a.sources) })),
  };
}

/** The JSON files are written by another team; the interface works, with less to say, when one is missing. */
export async function loadContent(): Promise<Content> {
  const files = import.meta.glob('../../data/content/*.json', { import: 'default' }); const get = async (n: string) => { const k = Object.keys(files).find((f) => f.endsWith(`/${n}.json`)); try { return k ? await files[k]() : undefined; } catch (e) { console.warn(`content ${n}`, e); return undefined; } };
  const [places, visit, routes, sources, art] = await Promise.all(['places', 'visit', 'routes', 'sources', 'art'].map(get)); return normalise({ places, visit, routes, sources, art });
}

/** Categories come from the content files; related words share one name, icon and filter. */
const GROUP: [RegExp, string][] = [
  [/librar/, 'library'], [/museum|galler/, 'museum'], [/art|perform|theat|music/, 'arts'], [/din|food|caf|eat|restaurant/, 'dining'], [/hous|resid|dorm/, 'housing'], [/athlet|sport|recreat|fitness/, 'athletics'], [/worship|relig|chapel|church|spirit/, 'worship'],
  [/park(ing)?$|parking|transit|transport|shuttle|bus|getting/, 'transport'], [/natur|wood|garden|trail|lake|forest|green/, 'nature'], [/health|hospital|medic|clinic/, 'health'], [/visit|admission|welcome/, 'visitor'], [/student|union|life/, 'student'], [/outdoor|quad|plaza|lawn|open/, 'outdoor'],
  [/research|lab/, 'research'], [/admin/, 'admin'], [/landmark|histor|monument|sculpt/, 'landmark'], [/academ|school|class|college|teach|educat/, 'academic'],
];
export function group(category: string): string { const c = category.toLowerCase(); for (const [re, g] of GROUP) if (re.test(c)) return g; return 'other'; }
export const groupKey = (g: string): Key => `cat.${g}` as Key;
