import type { Place } from '../../../ui/content.ts';
import { distanceTo, inside, type Atlas, type P2 } from '../../../ui/geo.ts';
import type { Text } from '../../../ui/host.ts';
import { dist } from '../../../ui/i18n.ts';
import { areaName, short, type NamesFile } from '../../../ui/where.ts';
import { spoken } from '../../directions.ts';
import type { Core } from '../../play.ts';

const T = (en: string, zh: string): Text => ({ en, zh });
/** The place that tells something about a lawn, a wood or a garden with a name of its own; for all others the nearest one does. */
const OF: Readonly<Record<string, string>> = {
  'Emory Quadrangle': 'quadrangle', 'McDonough Field': 'mcdonough-field', 'McDonough Plaza': 'emory-student-center', 'Baker Woodland': 'baker-woodland', 'Lullwater Preserve': 'lullwater-entrance', 'James Wagner Quadrangle': 'wagner-quadrangle', 'Dooley Statue Park': 'dooley-statue', 'Cox Hall Garden': 'cox-hall',
  'Cannon Chapel Mandala Garden': 'cannon-chapel', 'Theology Garden': 'candler-school-of-theology', 'Church School Amphitheatre': 'glenn-memorial',
};
/** Of these the place is the very lawn or wood he stands on. For the others it is a house beside them or a gate, and then the sentence has to say which. */
const SELF = /Quadrangle|Field|Woodland/;
/** From the north clockwise. */
const SIDES: readonly Text[] = [T('north', '北'), T('north-east', '东北'), T('east', '东'), T('south-east', '东南'), T('south', '南'), T('south-west', '西南'), T('west', '西'), T('north-west', '西北')];
/** Metres: beside a house; still near it. */
const BESIDE = 13, NEAR = 42;
/** Between a Latin word and a Chinese one there is a space. */
const join = (a: string, b: string): string => (/[A-Za-z0-9)]$/.test(a) && /^[㐀-鿿]/.test(b) ? `${a} ${b}` : a + b);
/** What a spot is called, and what there is to be told about it, after the game has shown where it was. In both languages at once: he may change his mind about them while the map is open. */
export class Namer {
  private areas: { en: string; name: Text; ring: P2[] }[] = [];
  constructor(private core: Core, private atlas: Atlas) {}
  /** The names of lawns and gardens; without them the nearest house has to do. */
  async load(): Promise<void> { try { const f = await this.core.ctx.assets.json<NamesFile>('world/names.json'); this.areas = f.areas.filter((a) => !/Parking|Lot$/.test(a.n)).map((a) => { const ring: P2[] = []; for (let i = 0; i < a.p.length; i += 2) ring.push([a.p[i], a.p[i + 1]]); return { en: a.n, name: areaName(a.n, a.zh), ring }; }); } catch { /* it goes without */ } }

  /** Campus metres, x east and y north. */
  at(x: number, y: number): { name: Text; line: Text } {
    const { atlas, core } = this, area = this.areas.find((a) => inside(a.ring, x, y)), all = atlas.ranked.map((p) => [atlas.distance(p, x, y) + (atlas.parts.has(p.id) ? 0 : 4), p] as const).sort((a, b) => a[0] - b[0]), near = all.length ? all[0][1] : null, d = near ? all[0][0] : 1e9;
    const own = area && OF[area.en] ? core.places.get(OF[area.en]) ?? null : null, about = own ?? near; if (!about) return { name: area?.name ?? T('Emory University', '埃默里大学'), line: T('', '') };
    const line = own && SELF.test(area!.en) ? own.summary : this.line(about, own ? 0 : d); if (area) return { name: area.name, line };
    if (d < BESIDE) { const n = spoken(about); return { name: T(`Beside ${n.en}`, join(n.zh, '旁边')), line: about.summary }; }
    let house: Text | null = null, e = NEAR; for (const m of core.marks) if (m.kind === 'building' && m.ring && m.rank > 3) { const k = distanceTo(m.ring as P2[], x, y); if (k < e) { e = k; house = m.name; } } if (house && e < BESIDE) return { name: T(`Beside ${house.en}`, join(house.zh, '旁边')), line };
    let street: Text | null = null, s = 15; for (const l of core.streets) { if (x < l.box[0] - 15 || x > l.box[2] + 15 || y < l.box[1] - 15 || y > l.box[3] + 15) continue; const k = along(l.pts, x, y); if (k < s) { s = k; street = l.name; } }
    const n = spoken(about); if (street) { const at = street, o = all.find((q) => !spoken(q[1]).en.includes(at.en)) /* a street may be a place of its own */, m = o && o[0] < 60 ? spoken(o[1]) : null; return { name: m ? T(`${at.en}, near ${m.en}`, `${at.zh}，${join(m.zh, '附近')}`) : at, line }; } if (d < NEAR) return { name: T(`Near ${n.en}`, join(n.zh, '附近')), line }; if (house) return { name: T(`Near ${house.en}`, join(house.zh, '附近')), line };
    const [u, v] = atlas.middle(about), side = SIDES[Math.round(((Math.atan2(x - u, y - v) * 4) / Math.PI + 8) % 8) % 8]; /* in metres or in feet, as he likes it at the moment he reads it */ return { name: { get en() { return `About ${dist(d)} ${side.en} of ${n.en}`; }, get zh() { return `${join(n.zh, side.zh.length > 1 ? `${side.zh}方` : `以${side.zh}`)}约 ${dist(d)}`; } }, line };
  }
  private line(p: Place, d: number): Text { if (d < NEAR) { const s = short(p); return T(`${s.en}: ${p.summary.en}`, `${s.zh}：${p.summary.zh}`); } const n = spoken(p); return T(`The nearest known place is ${n.en}. ${p.summary.en}`, `离得最近的是${/^[A-Za-z]/.test(n.zh) ? ' ' : ''}${n.zh}。${p.summary.zh}`); }
}
function along(p: readonly (readonly [number, number])[], x: number, y: number): number { let d = 1e9; for (let i = 1; i < p.length; i++) { const [ax, ay] = p[i - 1], dx = p[i][0] - ax, dy = p[i][1] - ay, l = dx * dx + dy * dy, k = l ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l)) : 0; d = Math.min(d, Math.hypot(ax + dx * k - x, ay + dy * k - y)); } return d; }
