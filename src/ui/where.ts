import { named, spoken } from '../play/directions.ts';
import { called } from './called.ts';
import type { Place } from './content.ts';
import type { Atlas, P2 } from './geo.ts';
import { distanceTo, inside } from './geo.ts';
import type { Text } from './host.ts';
import { getLang, pick, t } from './i18n.ts';

export interface NamesFile { streets: { n: string; w: number; p: number[] }[]; areas: { n: string; zh?: string; k: string; r: number; p: number[] }[] }
interface Area { name: Text; ring: P2[]; box: [number, number, number, number] }
interface House { name: Text; own: boolean; ring: P2[]; box: [number, number, number, number] }
interface Line { name: Text; reach: number; p: number[]; box: [number, number, number, number] }

/** Open places as they are called in the texts; the map only knows most of them in English. */
const ZH: Record<string, string> = {
  'Cox Hall Garden': '考克斯楼花园', 'Cannon Chapel Mandala Garden': '坎农礼拜堂曼陀罗花园', 'Theology Garden': '神学院花园', 'Tom Aliberti Park': 'Tom Aliberti 公园', 'Dooley Statue Park': '杜利雕像公园', 'Church School Amphitheatre': '教堂露天剧场', 'WHSCAB Lot': 'WHSCAB 停车场', 'McDonough Plaza': '麦克多诺广场',
  'Oxford Road Parking Deck': '牛津路停车楼', 'James Wagner Quadrangle': '瓦格纳方庭', 'Burbanck Park': 'Burbanck 公园', 'McDonough Field': '麦克多诺球场', 'Woodruff Soccer Field': '伍德拉夫足球场', 'Emory Quadrangle': '中央方庭', 'Chappell Park': 'Chappell 公园', 'Baker Woodland': '贝克林地', 'Lullwater Preserve': '勒尔沃特自然保护区',
};
/** The name of a lawn, a garden or a wood in both languages. */
export const areaName = (en: string, zh?: string): Text => ({ en, zh: ZH[en] ?? zh ?? en });
const boxOf = (p: number[]): [number, number, number, number] => { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (let i = 0; i < p.length; i += 2) { a = Math.min(a, p[i]); c = Math.max(c, p[i]); b = Math.min(b, p[i + 1]); d = Math.max(d, p[i + 1]); } return [a, b, c, d]; };
/** Places in the open that have one house of another name. */
const OPEN = new Set(['eagle-row', 'mcdonough-field']);
/** A house's name as short as one line needs it. */
const brief = (n: Text): Text => ({ en: n.en.replace(/ - .*$/, '').replace(/^Emory University (?=Center)/, '').replace(/ and Emergency .*$/, ''), zh: n.zh });
const pairs = (p: number[]): P2[] => { const r: P2[] = []; for (let i = 0; i < p.length; i += 2) r.push([p[i], p[i + 1]]); return r; };

/** "Where am I?" in one line: the lawn or garden one stands on, else the building at one's side, else the street, else a house that has only a name, else whatever is nearest. Who flies hears first which house lies below. */
export class Where {
  private areas: Area[]; private lines: Line[]; private houses: House[];
  constructor(f: NamesFile, private atlas: Atlas) {
    this.areas = f.areas.map((a) => ({ name: areaName(a.n, a.zh), ring: pairs(a.p), box: boxOf(a.p) }));
    /* a quadrangle with six halls, a school in three houses: there each has its own name */ const several = (p: Place): boolean => OPEN.has(p.id) || new Set((atlas.parts.get(p.id) ?? []).filter((b) => b.place === p).map((b) => b.name)).size > 1;
    this.houses = atlas.buildings.filter((b) => b.place || b.name).map((b) => ({ name: b.name && (!b.place || several(b.place)) ? brief(called(b.name)) : short(b.place!), own: !b.place, ring: b.ring, box: b.box }));
    this.lines = f.streets.map((s) => ({ name: named([{ name: s.n, pts: pairs(s.p) }])[0]?.name ?? { en: s.n, zh: s.n }, reach: s.w / 2 + 8, p: s.p, box: boxOf(s.p) }));
  }
  /** Campus metres. A lookup costs a few microseconds; ask when the player has moved a metre or two. */
  at(x: number, y: number, near: Place | null = null, /** Who sees that far from above: metres beyond which nothing counts as near. */ far = Infinity): string {
    if (far < Infinity) for (const b of this.houses) if (x >= b.box[0] && x <= b.box[2] && y >= b.box[1] && y <= b.box[3] && inside(b.ring, x, y)) return t('where.over', { name: pick(b.name) });
    for (const a of this.areas) if (x >= a.box[0] && x <= a.box[2] && y >= a.box[1] && y <= a.box[3] && inside(a.ring, x, y)) return pick(a.name);
    let place: Text | null = null, d = 12; if (near && this.atlas.parts.has(near.id) && this.atlas.distance(near, x, y) < d) return t('where.at', { name: pick(short(near)) }); for (const p of this.atlas.ranked) { if (!this.atlas.parts.has(p.id) || Math.abs(p.x - x) > 160 || Math.abs(p.y - y) > 160) continue; const e = this.atlas.distance(p, x, y); if (e < d) { d = e; place = short(p); } } if (place) return t('where.at', { name: pick(place) });
    let street: Text | null = null; d = 1e9; for (const l of this.lines) { if (x < l.box[0] - l.reach || x > l.box[2] + l.reach || y < l.box[1] - l.reach || y > l.box[3] + l.reach) continue; const e = toLine(l.p, x, y); if (e < l.reach && e < d) { d = e; street = l.name; } } if (street) return pick(street);
    let house: Text | null = null, by = 40; for (const b of this.houses) { if (!b.own || x < b.box[0] - by || x > b.box[2] + by || y < b.box[1] - by || y > b.box[3] + by) continue; const e = distanceTo(b.ring, x, y); if (e < by) { by = e; house = b.name; } } if (house && by < 12) return t('where.at', { name: pick(house) });
    d = 1e9; for (const p of this.atlas.ranked) { const e = Math.hypot(p.x - x, p.y - y); if (e < d) { d = e; place = short(p); } } if (house && by < d) return t('where.near', { name: pick(house) }); if (d > far) return t('where.off'); return place ? t('where.near', { name: pick(place) }) : getLang() === 'zh' ? '埃默里大学' : 'Emory University';
  }
}
function toLine(p: number[], x: number, y: number): number { let d = 1e9; for (let i = 2; i < p.length; i += 2) { const ax = p[i - 2], ay = p[i - 1], dx = p[i] - ax, dy = p[i + 1] - ay, q = dx * dx + dy * dy, k = q ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / q)) : 0; d = Math.min(d, Math.hypot(ax + dx * k - x, ay + dy * k - y)); } return d; }

/** A spoken name without its article, as a sign would have it. */
export function plain(n: Text): Text { const en = n.en.replace(/^the /, ''); return { en: en.charAt(0).toUpperCase() + en.slice(1), zh: n.zh }; }
const SHORT = new Map<string, Text>();
/** A name as people say it, for signs and lists where room is short: "Carlos Museum", not the plaque. */
export function short(p: { id: string; name: Text }): Text { let s = SHORT.get(p.id); if (!s) SHORT.set(p.id, (s = plain(spoken(p)))); return s; }
