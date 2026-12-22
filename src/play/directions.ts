import type { Text } from '../ui/host.ts';

/**
 * The way, told as a person would tell it, and the turn hints under the compass. Pure functions: no three.js, no page, no state, nothing looked up.
 *
 *     const marks = landmarks(content.places, atlas.buildings, atlas.areas), streets = named(atlas.paths);  // once
 *     const plan = planRoute(guide.points, marks, { goal: guide.target, streets });                          // whenever guide.version has changed (about a millisecond)
 *     const t = nextTurn(plan, guide.at); if (t && t.in < 60) show(t.way, t.in, t.text);                     // "Left after White Hall", in 40 m
 *
 * Routes are x, z pairs in world metres (x east, z south) as `WalkGraph.route` and `Guide.points` have them; outlines are x east, y north as in world/map.json.
 * Angles are degrees, 0 north, 90 east, turns to the right positive. Landmarks come from the real outlines beside the real route; a turn without one is told without one.
 */

type P2 = readonly [number, number];
export interface Landmark {
  id: string; /** As said in a sentence, article included: "the Carlos Museum". */ name: Text;
  /** What shows from the way, when that differs from the name of the goal: "the clock tower". */ sight: Text;
  ring: readonly P2[] | null; x: number; y: number; kind: 'building' | 'open' | 'thing'; /** 1 everybody knows it … 4 only a name on a wall. */ rank: number; box: readonly [number, number, number, number];
}
export type Way = 'left' | 'right' | 'bear-left' | 'bear-right' | 'sharp-left' | 'sharp-right' | 'arrive';
export type Relation = 'after' | 'corner' | 'at' | 'facing' | 'edge' | 'onto' | '';
export interface Turn {
  /** Metres from the start of the route. */ s: number; way: Way; angle: number; mark: Landmark | null; rel: Relation;
  /** Short, for the screen: "Left after White Hall". */ text: Text;
  /** Metres still to go; written by `nextTurn`. */ in: number;
  /** Where to turn, as part of a spoken sentence: "just after White Hall"; empty when there is nothing to name. */ where: Text;
}
/** A stretch of the route beside a landmark, or across an open place. */
export interface Pass { mark: Landmark; from: number; to: number; near: number; /** Right of the way when positive. */ side: number; inside: number }
export interface Goal { id?: string; name: Text; x: number; z: number; /** Its middle, when x, z is a door. */ cx?: number; cz?: number }
export interface RoutePlan { length: number; minutes: number; steps: number; turns: Turn[]; passes: Pass[]; /** Arrival; `way` is "arrive". */ end: Turn; side: 'left' | 'right' | 'ahead'; goal: Goal | null; /** Smoothed x, y (north) every two metres. */ line: Float32Array; marks: readonly Landmark[]; streets: readonly Street[] }
export interface Street { name: Text; pts: readonly P2[]; box: readonly [number, number, number, number] }

const DEG = 180 / Math.PI, WALK = 1.35, STEP = 2;
const T = (en: string, zh: string): Text => ({ en, zh }), wrap = (a: number): number => ((((a + 180) % 360) + 360) % 360) - 180, cap = (s: string): string => s.charAt(0).toUpperCase() + s.slice(1);
/** Chinese text with Latin names in it needs a space at the seam, but none before a comma or a full stop. */
const glue = (...p: string[]): string => { let o = ''; for (const q of p) { if (!q) continue; if (o && ((/[\u4e00-\u9fff]$/.test(o) && /^[A-Za-z]/.test(q)) || (/[A-Za-z)]$/.test(o) && /^[\u4e00-\u9fff]/.test(q)))) o += ' '; o += q; } return o; };

// ---- names ----------------------------------------------------------------------------------------------------------
/** How people on a walk would shorten the names of the content file. Anything not listed is shortened by rule. */
const SPOKEN: Record<string, [string, string, (string | undefined)?, (string | undefined)?]> = {
  quadrangle: ['the Quad', '中央方庭'], 'woodruff-library': ['Woodruff Library', '伍德拉夫图书馆'], 'carlos-hall': ['Carlos Hall', '卡洛斯楼'], 'callaway-center': ['the Callaway Center', '卡拉韦中心'], 'candler-school-of-theology': ['the School of Theology', '神学院'], 'pitts-theology-library': ['the Pitts Library', '皮茨图书馆'],
  'oxford-road-building': ['the Oxford Road Building', '牛津路大楼'], 'math-and-science-center': ['the Math and Science Center', '数学与科学中心', 'the Math and Science Center', '数理楼'], 'haygood-hopkins-gate': ['the main gate', '校门'], 'glenn-memorial': ['Glenn Memorial', '格伦纪念教堂', 'Glenn Memorial church'], 'gravity-monument': ['the Gravity Monument', '“重力”纪念碑'], 'atwood-chemistry-center': ['the Chemistry Center', '化学中心'], pais: ['the PAIS building', 'PAIS 楼'],
  'goizueta-business-school': ['the Business School', '商学院'], 'rich-memorial-building': ['the Rich Building', '里奇楼'], 'schwartz-center': ['the Schwartz Center', '施瓦茨中心'], 'gambrell-hall': ['the School of Law', '法学院'], 'cox-hall': ['Cox Hall', '考克斯楼', 'the clock tower', '钟楼'], 'dooley-statue': ['the Dooley statue', '杜利雕像'],
  'tower-one': ['the Tower One sculpture', '雕塑《一号塔》'], 'emory-student-center': ['the Student Center', '学生中心'], 'alumni-memorial-university-center': ['the Alumni Memorial building', '校友纪念大学中心'], 'woodruff-pe-center': ['the Woodruff P.E. Center', '伍德拉夫体育中心', 'the gym', '体育馆'], 'alabama-hall': ['Alabama Hall', '亚拉巴马宿舍楼'],
  'clifton-road-halls': ['Harris Hall', '哈里斯楼'], 'wagner-quadrangle': ['the Wagner Quadrangle', '瓦格纳方庭'], 'school-of-medicine': ['the School of Medicine', '医学院'], 'emory-university-hospital': ['the University Hospital', '大学医院', 'the hospital', '医院'], 'rollins-school-of-public-health': ['the School of Public Health', '公共卫生学院'], 'school-of-nursing': ['the School of Nursing', '护理学院'],
  'health-sciences-research-buildings': ['the Health Sciences Research Building', '健康科学研究大楼'], 'woodruff-circle': ['Woodruff Circle', '伍德拉夫环岛'], 'oxford-road-parking-deck': ['the Oxford Road parking deck', '牛津路停车楼'], 'fishburne-parking-deck': ['the Fishburne parking deck', '菲什伯恩停车楼'], 'peavine-parking-lot': ['the Peavine parking lot', '皮瓦恩停车场'],
  'lullwater-entrance': ['the Lullwater entrance', '勒尔沃特入口'], 'former-egleston-hospital': ['the old Egleston hospital site', '原儿童医院旧址'], 'the-ridge': ['the Ridge', '山脊公寓'], 'rose-library': ['the Rose Library', '罗斯图书馆'],
};
/** "Goodrich C. White Hall" → "White Hall", "Schwartz Center for Performing Arts" → "the Schwartz Center": what is left when nobody reads out the plaque. */
export function spoken(p: { id?: string; name: Text }): Text {
  const s = p.id ? SPOKEN[p.id] : undefined; if (s) return T(s[0], s[1]);
  let en = p.name.en.replace(/\s*[(（].*?[)）]/g, '').split(/:|,| by | for (?=[A-Z])| at (?=[A-Z])/)[0].trim(); en = en.replace(/ and (its|the) .*$/, '').replace(/^(?:[A-Z][a-z]+ and )?[A-Z][a-z]+ (?:[A-Z]\. )?(?=[A-Z][a-z'’]+ (?:Hall|Library|Museum|Chapel|Center|Building|Quadrangle|Gate)\b)(?!Emory|Student)/, (m) => (/[A-Z]\. | and /.test(m) ? '' : m)).trim();
  const bare = /^(the|a) /i.test(en) || /\b(Hall|Halls|Library|Chapel|Church|House|Woodland|Village|Row|Circle|Field|Park|Drive|Road|Walk|Bridge|Terrace|Garden)$/.test(en), kind = /\b(Center|Centre|Museum|Building|School|Institute|Hospital|Deck|Lot|Quadrangle|Quad|Statue|Chair|Monument|Gate|Depot|WaterHub|Fountain|Plaza|Pavilion|Entrance|Theater|Theatre|Tower|Connector|Annex|Station|Plant|Clinic)\b/.test(en);
  if (!bare) en = kind ? `the ${en}` : p.id && !/^(way|relation|node)\//.test(p.id) ? en : `the ${en} building`; en = en.replace(/^The /, 'the ');
  let zh = p.name.zh.replace(/\s*[(（].*?[)）]/g, '').split(/：/)[0].replace(/与.*$/, '').trim(); const dot = zh.lastIndexOf('·'); if (dot > 0) zh = zh.slice(dot + 1); return T(en, zh || en);
}
/** Other buildings with a name on the map. Students mix both languages here ("Tarbutton 楼"), and the English part is what stands on the wall. */
const MIXED: Record<string, string> = { Anthropology: '人类学楼', 'Modern Languages': '现代语言楼', 'North Decatur Building': '北迪凯特楼', 'Visual Arts Building': '视觉艺术楼', 'South Parking Deck': '南停车楼', 'East Parking Deck': '东停车楼', "Emory Children's Center": 'Emory 儿童中心', 'Emory Presbyterian Church': '长老会教堂', 'Woodruff Residential Center': '伍德拉夫宿舍中心', 'McDonough Field Stage': '球场边的舞台' };
const mixed = (n: string): string => MIXED[n] ?? n.replace(/^Emory /, '').replace(/ (Hall|Building|House|Research Building|Complex)$/, ' 楼').replace(/ (Parking Deck)$/, ' 停车楼').replace(/ Center$/, ' 中心').replace(/ Church$/, ' 教堂').replace(/ Bridge$/, ' 桥').replace(/ Pavilion$/, ' 凉亭').replace(/ School$/, ' 学校');
const STREET: Record<string, string> = { 'Clifton Road': '克利夫顿路', 'Oxford Road': '牛津路', 'North Decatur Road': '北迪凯特路', 'Haygood Drive': '海古德路', 'Fishburne Drive': '菲什伯恩路', 'Asbury Circle': '阿斯伯里环路', 'Eagle Row': '雄鹰街', 'Woodruff Circle': '伍德拉夫环岛' };

const boxOf = (r: readonly P2[]): [number, number, number, number] => { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const [x, y] of r) { if (x < a) a = x; if (x > c) c = x; if (y < b) b = y; if (y > d) d = y; } return [a, b, c, d]; };
interface PlaceLike { id: string; name: Text; category?: string; x: number; y: number; importance?: number }
interface ShapeLike { id?: string; name?: string | null; ring: readonly P2[]; kind?: string; place?: { id: string } | null }
const THING = /statue|sculpt|chair|monument|gate|tower-one|fountain|entrance/i, OPEN = /quad|field|plaza|park(?!ing)|lawn|woodland|garden/i;
/** Everything one can name on the way: the described places with their outlines, then the other buildings with a name on the map. */
export function landmarks(places: readonly PlaceLike[], buildings: readonly ShapeLike[] = [], areas: readonly ShapeLike[] = []): Landmark[] {
  const out: Landmark[] = [], used = new Set<ShapeLike>(), flat = (s: string): string => s.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(), boxes = new Map<ShapeLike, [number, number, number, number]>(); for (const b of [...buildings, ...areas]) boxes.set(b, boxOf(b.ring));
  const near = (l: readonly ShapeLike[], p: PlaceLike, reach: number, name: RegExp | null): ShapeLike | null => { let best: ShapeLike | null = null, bd = reach; for (const b of l) { if (used.has(b)) continue; const q = boxes.get(b)!; if (p.x < q[0] - 30 || p.x > q[2] + 30 || p.y < q[1] - 30 || p.y > q[3] + 30) continue; if (name && !name.test(b.kind ?? '')) continue; const d = edge(b.ring, p.x, p.y) - (b.name && flat(b.name) === flat(p.name.en) ? 25 : 0); if (d < bd) { bd = d; best = b; } } return best; };
  for (const p of [...places].sort((a, b) => (a.importance ?? 3) - (b.importance ?? 3))) {
    if (/^rose-library$|-lot$|^former|-row$|-village$|-circle$/.test(p.id)) continue; // inside another building, a street, or nothing to see
    const kind: Landmark['kind'] = THING.test(p.id) ? 'thing' : OPEN.test(p.id) ? 'open' : 'building', s = kind === 'thing' ? null : kind === 'open' ? near(areas, p, 6, /grass|pitch|wood|plaza/) : buildings.find((b) => b.place?.id === p.id && !used.has(b)) ?? near(buildings, p, 14, null) ?? near(buildings.filter((b) => b.name && flat(b.name).split(' ')[0] === flat(p.name.en).split(' ')[0]), p, 70, null); if (s) used.add(s);
    if (!s && kind !== 'thing') continue; const name = spoken(p), q = SPOKEN[p.id]; out.push({ id: p.id, name, sight: q?.[2] ? T(q[2], q[3] ?? q[1]) : name, ring: s?.ring ?? null, x: p.x, y: p.y, kind, rank: p.importance ?? 3, box: s ? boxes.get(s)! : [p.x, p.y, p.x, p.y] });
  }
  for (const b of buildings) {
    if (!b.name || used.has(b) || !/^[A-Z][A-Za-z.'’ ]{3,34}$/.test(b.name) || /Campus Services|Facility|Bank|SunTrust|Lodge|Warehouse|Annex|Connector|Recycling|Telecommunications|Fire|Field House|Administration|Energy Plant|Business School|School of Medicine|Hospital|Research Building I|Clinic|Hotel|Graduate Housing|Foundation Building|Memorial Building/.test(b.name)) continue;
    const q = boxes.get(b)!; if ((q[2] - q[0]) * (q[3] - q[1]) < 250) continue; const short = b.name.replace(/^(?:[A-Z][a-z]+ ){3,}(?=[A-Z][a-z]+ Hall$)/, ''), name = spoken({ id: b.id, name: T(short, mixed(short)) }); out.push({ id: b.id ?? b.name, name, sight: name, ring: b.ring, x: (q[0] + q[2]) / 2, y: (q[1] + q[3]) / 2, kind: 'building', rank: 4, box: q });
  }
  return out;
}
/** Streets and walks with a name, for "onto Dowman Drive". */
export function named(paths: readonly { name?: string; kind?: string; pts: readonly P2[] }[]): Street[] {
  const out: Street[] = []; for (const p of paths) { if (!p.name || !/road|service|foot/.test(p.kind ?? 'road') || /Trail|PATH|spur|Parking/.test(p.name)) continue; const n = p.name.split(';')[0].replace(/ (Northeast|NE)$/, ''); out.push({ name: T(n, STREET[n] ?? n), pts: p.pts, box: boxOf(p.pts) }); } return out;
}

// ---- geometry -------------------------------------------------------------------------------------------------------
function within(r: readonly P2[], x: number, y: number): boolean { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; } return c; }
/** Metres to an outline; 0 inside. */
function edge(r: readonly P2[], x: number, y: number): number {
  if (within(r, x, y)) return 0; let d = 1e9; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const ax = r[j][0], ay = r[j][1], dx = r[i][0] - ax, dy = r[i][1] - ay, l = dx * dx + dy * dy, k = l ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l)) : 0, e = Math.hypot(ax + dx * k - x, ay + dy * k - y); if (e < d) d = e; } return d;
}
/** Metres along a ray until it meets the outline, or Infinity. */
function hit(r: readonly P2[], x: number, y: number, dx: number, dy: number): number {
  let best = Infinity; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const ax = r[j][0] - x, ay = r[j][1] - y, bx = r[i][0] - r[j][0], by = r[i][1] - r[j][1], q = dx * by - dy * bx; if (Math.abs(q) < 1e-9) continue; const t = (ax * by - ay * bx) / q, u = (ax * dy - ay * dx) / q; if (t > 0 && u >= 0 && u <= 1 && t < best) best = t; } return best;
}
/** The route as evenly spaced points, y north. */
function even(p: ArrayLike<number>): { line: Float32Array; length: number } {
  const n = p.length >> 1; let len = 0; for (let i = 1; i < n; i++) len += Math.hypot(p[i * 2] - p[i * 2 - 2], p[i * 2 + 1] - p[i * 2 - 1]); const m = Math.max(2, Math.ceil(len / STEP) + 1), o = new Float32Array(m * 2); let i = 1, at = 0, l = n > 1 ? Math.hypot(p[2] - p[0], p[3] - p[1]) : 0;
  for (let k = 0; k < m; k++) { const s = Math.min(len, k * STEP); while (i < n - 1 && at + l < s) { at += l; i++; l = Math.hypot(p[i * 2] - p[i * 2 - 2], p[i * 2 + 1] - p[i * 2 - 1]); } const t = l > 0 ? Math.min(1, (s - at) / l) : 0; o[k * 2] = n > 1 ? p[i * 2 - 2] + (p[i * 2] - p[i * 2 - 2]) * t : p[0]; o[k * 2 + 1] = -(n > 1 ? p[i * 2 - 1] + (p[i * 2 + 1] - p[i * 2 - 1]) * t : p[1]); } return { line: o, length: len };
}
/** Heading of the straight line between two samples. */
const chord = (l: Float32Array, a: number, b: number): number => { const n = l.length / 2 - 1; a = Math.max(0, Math.min(n, a)); b = Math.max(0, Math.min(n, b)); return Math.atan2(l[b * 2] - l[a * 2], l[b * 2 + 1] - l[a * 2 + 1]) * DEG; };

/** Places where the way really changes direction. Paths are drawn with many small kinks; what counts is where ten metres before and ten metres after point different ways. */
function corners(l: Float32Array): { i: number; angle: number }[] {
  const n = l.length / 2, W = 5, a = new Float32Array(n), out: { i: number; angle: number }[] = []; for (let i = 3; i < n - 3; i++) a[i] = wrap(chord(l, i, Math.min(n - 1, i + W)) - chord(l, Math.max(0, i - W), i));
  for (let i = 3; i < n - 3; i++) { const v = Math.abs(a[i]); if (v < 34) continue; let top = true; for (let k = Math.max(0, i - W); k <= Math.min(n - 1, i + W) && top; k++) if (Math.sign(a[k]) === Math.sign(a[i]) && (Math.abs(a[k]) > v || (Math.abs(a[k]) === v && k < i))) top = false; if (!top) continue;
    // The whole change of direction, measured a little away from the corner itself.
    const w = wrap(chord(l, i + 1, Math.min(n - 1, i + 7)) - chord(l, Math.max(0, i - 7), i - 1)); out.push({ i, angle: Math.abs(w) > v * 0.75 ? w : a[i] }); }
  // A sidestep across a street is not two turns.
  for (let k = 0; k + 1 < out.length; k++) if ((out[k + 1].i - out[k].i) * STEP < 18 && Math.sign(out[k].angle) !== Math.sign(out[k + 1].angle) && Math.abs(wrap(chord(l, out[k + 1].i + 1, out[k + 1].i + 8) - chord(l, out[k].i - 8, out[k].i - 1))) < 28) { out.splice(k, 2); k = Math.max(-1, k - 2); }
  // Two bends the same way within a few steps are one.
  for (let k = 0; k + 1 < out.length; k++) if ((out[k + 1].i - out[k].i) * STEP < 13 && Math.sign(out[k].angle) === Math.sign(out[k + 1].angle)) { out[k] = { i: Math.round((out[k].i + out[k + 1].i) / 2), angle: Math.max(-170, Math.min(170, out[k].angle + out[k + 1].angle * 0.6)) }; out.splice(k + 1, 1); }
  return out;
}

/** The same route as somebody remembers it: a few long legs. Going round the corner of a lawn or stepping over to the other pavement does not count. */
function legs(l: Float32Array, tol: number): number[] {
  const n = l.length / 2, keep = [0], split = (a: number, b: number): void => { const ax = l[a * 2], ay = l[a * 2 + 1], dx = l[b * 2] - ax, dy = l[b * 2 + 1] - ay, q = Math.hypot(dx, dy); let bi = -1, bd = tol; for (let i = a + 1; i < b; i++) { const d = q > 1 ? Math.abs((l[i * 2] - ax) * dy - (l[i * 2 + 1] - ay) * dx) / q : Math.hypot(l[i * 2] - ax, l[i * 2 + 1] - ay); if (d > bd) { bd = d; bi = i; } } if (bi > 0) { split(a, bi); split(bi, b); } else keep.push(b); };
  split(0, n - 1); return keep;
}

const REACH = 19;
function passing(l: Float32Array, marks: readonly Landmark[]): Pass[] {
  const n = l.length / 2, open = new Map<Landmark, Pass>(), out: Pass[] = [];
  for (let i = 0; i < n; i++) {
    const x = l[i * 2], y = l[i * 2 + 1], h = chord(l, i - 1, i + 2) / DEG, fx = Math.sin(h), fy = Math.cos(h);
    for (const m of marks) {
      const reach = m.kind === 'thing' ? 15 : REACH, b = m.box; if (x < b[0] - reach || x > b[2] + reach || y < b[1] - reach || y > b[3] + reach) continue; const d = m.ring ? edge(m.ring, x, y) : Math.hypot(m.x - x, m.y - y); if (d > reach || (m.kind === 'open' && d > 5)) continue;
      const s = i * STEP; let p = open.get(m); if (p && s - p.to > 16) { out.push(p); p = undefined; } if (!p) open.set(m, (p = { mark: m, from: s, to: s, near: d, side: 0, inside: 0 })); p.to = s; if (d === 0) p.inside += STEP;
      // Which side it is on: judged by its nearest part, or a building round a corner would seem to change sides.
      let qx = m.x - x, qy = m.y - y; if (m.ring && d > 0) { let e = 1e9; for (const [ax, ay] of m.ring) { const k = Math.hypot(ax - x, ay - y); if (k < e) { e = k; qx = ax - x; qy = ay - y; } } } p.side += (qx * fy - qy * fx) / Math.max(1, d); if (d < p.near) p.near = d;
    }
  }
  for (const p of open.values()) out.push(p); return out.sort((a, b) => a.from - b.from);
}

// ---- the plan -------------------------------------------------------------------------------------------------------
const wayOf = (a: number): Way => { const v = Math.abs(a), r = a > 0; return v < 52 ? (r ? 'bear-right' : 'bear-left') : v > 128 ? (r ? 'sharp-right' : 'sharp-left') : r ? 'right' : 'left'; };
const DIR: Record<Way, [string, string]> = { left: ['left', '左转'], right: ['right', '右转'], 'bear-left': ['bear left', '往左前方走'], 'bear-right': ['bear right', '往右前方走'], 'sharp-left': ['sharp left', '向左后方拐'], 'sharp-right': ['sharp right', '向右后方拐'], arrive: ['', ''] };
const WEIGHT = [1.3, 1.3, 1.15, 1, 0.78];

export function planRoute(points: ArrayLike<number>, marks: readonly Landmark[], o: { goal?: Goal | null; streets?: readonly Street[]; steps?: number } = {}): RoutePlan {
  const { line, length } = even(points), n = line.length / 2, goal = o.goal ?? null, passes = passing(line, marks), turns: Turn[] = [];
  for (const c of corners(line)) { const s = c.i * STEP; if (s < 7 || s > length - 7) continue; const t = describe(line, c.i, c.angle, chord(line, c.i - 6, c.i - 1), passes, marks, o.streets ?? [], goal); if (Math.abs(c.angle) < 50 && !t.where.en) continue; /* a bend in the path, nobody can take it wrongly */ turns.push(t); }
  const ex = line[n * 2 - 2], ey = line[n * 2 - 1], gx = (goal?.cx ?? goal?.x ?? ex) - ex, gy = -(goal?.cz ?? goal?.z ?? -ey) - ey, a = Math.hypot(gx, gy) < 1.5 ? 0 : wrap(Math.atan2(gx, gy) * DEG - chord(line, n - 1 - Math.min(n - 1, 7), n - 1)), side = Math.abs(a) < 38 ? 'ahead' : a > 0 ? 'right' : 'left';
  const g = goal ? spoken(goal) : null, end: Turn = { s: length, way: 'arrive', angle: a, mark: null, rel: '', in: length, where: T('', ''), text: !g ? T('You are there', '到了') : side === 'ahead' ? T(`${cap(g.en)} is right ahead`, glue(g.zh, '就在前面')) : side === 'left' ? T(`${cap(g.en)} is on your left`, glue(g.zh, '在你左边')) : T(`${cap(g.en)} is on your right`, glue(g.zh, '在你右边')) };
  return { length, minutes: length / WALK / 60, steps: o.steps ?? 0, turns, passes, end, side, goal, line, marks, streets: o.streets ?? [] };
}

function describe(l: Float32Array, i: number, angle: number, head: number, passes: readonly Pass[], marks: readonly Landmark[], streets: readonly Street[], goal: Goal | null, not?: Landmark | null): Turn {
  const s = i * STEP, x = l[i * 2], y = l[i * 2 + 1], way = wayOf(angle), right = angle > 0, h = head / DEG, dx = Math.sin(h), dy = Math.cos(h); let best = 0.42, mark: Landmark | null = null, rel: Relation = '';
  const offer = (m: Landmark, r: Relation, v: number): void => { if (m.id === goal?.id || m === not) return; v *= WEIGHT[m.rank] ?? 0.7; if (v > best) { best = v; mark = m; rel = r; } };
  // Straight ahead across the junction: the strongest sign of all, because the eyes are on it already.
  if (Math.abs(angle) > 48) for (const m of marks) { if (m.kind === 'open' || Math.abs((m.box[0] + m.box[2]) / 2 - x) > 120 || Math.abs((m.box[1] + m.box[3]) / 2 - y) > 120) continue; const d = m.ring ? hit(m.ring, x, y, dx, dy) : Math.abs(wrap(Math.atan2(m.x - x, m.y - y) * DEG - h * DEG)) < 18 ? Math.hypot(m.x - x, m.y - y) : Infinity; if (d < 34 && d > 0.5) offer(m, 'facing', 1.02 - d / 70); }
  for (const p of passes) {
    const m = p.mark, same = p.side > 0 === right; if (p.to < s - 24 || p.from > s + 12) continue;
    if (m.kind === 'open') { if (p.inside > 14 && Math.abs(p.to - s) < 12) offer(m, 'edge', 0.72); continue; }
    if (m.kind === 'thing') { if (p.from < s - 10 && p.to < s + 6 && same) offer(m, 'after', 0.95); else if (Math.hypot(m.x - x, m.y - y) < 15) offer(m, 'at', 1); continue; }
    if (p.from < s - 12 && same) offer(m, p.to > s + 10 ? 'corner' : 'after', 1.02 - Math.max(0, s - p.to) / 60 - p.near / 60); else if (p.from <= s + 8 && p.to >= s - 8) offer(m, 'at', 0.86 - p.near / 45);
  }
  if (!mark) { // Then the street one turns into, if it has a name and one was not on it already.
    const k = Math.min(l.length / 2 - 1, i + 8), ax = l[k * 2], ay = l[k * 2 + 1], b = Math.max(0, i - 7), bx = l[b * 2], by = l[b * 2 + 1], out = chord(l, i + 1, i + 9); let on: Street | null = null, d0 = 6.5;
    for (const q of streets) { if (ax < q.box[0] - 8 || ax > q.box[2] + 8 || ay < q.box[1] - 8 || ay > q.box[3] + 8) continue; const r = along(q.pts, ax, ay); if (r.d < d0 && Math.abs(Math.sin((r.h - out) / DEG)) < 0.45) { d0 = r.d; on = q; } } if (on && streets.some((q) => q.name.en === on!.name.en && along(q.pts, bx, by).d < 7)) on = null;
    if (on) return turn(s, way, angle, null, 'onto', T(`onto ${on.name.en}`, ''), T(`onto ${on.name.en}`, glue('进入', on.name.zh)));
  }
  if (!mark) return turn(s, way, angle, null, '', T('', ''), T('', '')); const m = mark as Landmark, e = m.sight.en, z = m.sight.zh; let w: Text, t: Text;
  switch (rel as Relation) {
    case 'after': w = T(`just after ${e}`, glue('过了', z)); t = T(`after ${e}`, glue('过', z)); break; case 'corner': w = T(`at the corner of ${e}`, glue('到', z, '的拐角')); t = T(`at the corner of ${e}`, glue(z, '拐角')); break;
    case 'facing': w = T(`when you reach ${e}`, glue('走到', z, '跟前')); t = T(`in front of ${e}`, glue(z, '前')); break; case 'edge': w = T(`at the end of ${e}`, glue('走出', z)); t = T(`at the end of ${e}`, glue('出', z)); break; default: w = T(`at ${e}`, glue('到', z)); t = T(`at ${e}`, glue('到', z));
  }
  return turn(s, way, angle, m, rel, w, t);
}
function turn(s: number, way: Way, angle: number, mark: Landmark | null, rel: Relation, where: Text, short: Text): Turn { const [en, zh] = DIR[way]; return { s, way, angle, mark, rel, where, in: s, text: T(cap(short.en ? `${en} ${short.en}` : en), rel === 'onto' ? `${zh}，${short.zh}` : glue(short.zh, zh)) }; }
function along(p: readonly P2[], x: number, y: number): { d: number; h: number } { let d = 1e9, h = 0; for (let i = 1; i < p.length; i++) { const ax = p[i - 1][0], ay = p[i - 1][1], dx = p[i][0] - ax, dy = p[i][1] - ay, q = dx * dx + dy * dy, k = q ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / q)) : 0, e = Math.hypot(ax + dx * k - x, ay + dy * k - y); if (e < d) { d = e; h = Math.atan2(dx, dy) * DEG; } } return { d, h }; }

/** The turn that comes next when somebody is `at` metres along the route, or the arrival. `in` is filled in; the object is the plan's own, nothing is allocated. */
export function nextTurn(plan: RoutePlan, at: number): Turn { for (const t of plan.turns) if (t.s > at + 2.5) { t.in = t.s - at; return t; } plan.end.in = Math.max(0, plan.length - at); return plan.end; }

// ---- spoken ---------------------------------------------------------------------------------------------------------
const EN = ['', 'a minute', 'two minutes', 'three minutes', 'four minutes', 'five minutes', 'six minutes', 'seven minutes', 'eight minutes', 'nine minutes', 'ten minutes', 'eleven minutes', 'twelve minutes'], ZH = ['', '一分钟', '两分钟', '三分钟', '四分钟', '五分钟', '六分钟', '七分钟', '八分钟', '九分钟', '十分钟', '十一分钟', '十二分钟'];
const LONG: Record<number, [string, string]> = { 15: ['a quarter of an hour', '一刻钟'], 20: ['twenty minutes', '二十分钟'], 25: ['twenty-five minutes', '二十五分钟'], 30: ['half an hour', '半个小时'] };
/** "About four minutes on foot." Rounded the way people round. */
export function howLong(minutes: number): Text { if (minutes < 0.6) return T('Not even a minute.', '一分钟都不用。'); const m = minutes < 12.5 ? Math.max(1, Math.round(minutes)) : Math.round(minutes / 5) * 5, l = LONG[m]; return T(`About ${EN[m] ?? l?.[0] ?? `${m} minutes`} on foot.`, `走${ZH[m] ?? l?.[1] ?? `${m} 分钟`}左右。`); }
/** Metres up and down along a route. */
export function climbs(points: ArrayLike<number>, height: (x: number, z: number) => number): { up: number; down: number } { const { line } = even(points); let up = 0, down = 0, was = height(line[0], -line[1]); for (let i = 4; i < line.length / 2; i += 4) { const h = height(line[i * 2], -line[i * 2 + 1]), d = h - was; if (Math.abs(d) < 0.25) continue; if (d > 0) up += d; else down -= d; was = h; } return { up, down }; }
/** Where a thing is, seen by somebody looking `facing`: "to your left". */
export function relative(facing: number, to: number): 'ahead' | 'left' | 'right' | 'behind' { const a = wrap(to - facing), v = Math.abs(a); return v < 32 ? 'ahead' : v > 142 ? 'behind' : a > 0 ? 'right' : 'left'; }

export interface Told { /** One or two short lines. */ lines: Text[]; /** Where the speaker points: a stretch down the way, or the goal itself when it is near. */ at: { x: number; z: number }; minutes: number }
/**
 * What somebody says when asked for the way. `facing` is where the visitor looks, straight at the speaker, so "ahead" is behind the speaker's back.
 * `seed` chooses between ways of saying the same thing.
 */
export function tellWay(plan: RoutePlan, o: { facing: number; seed?: number; climb?: { up: number; down: number }; /** Said first instead of the name with a question mark: "Cox Hall has food." */ intro?: Text }): Told {
  const l = plan.line, n = l.length / 2, seed = Math.abs(Math.floor(o.seed ?? 0)), g = plan.goal, name = g ? spoken(g) : T('there', '那边'), near = plan.length < 48, x0 = l[0], y0 = l[1], k = Math.min(n - 1, Math.round(26 / STEP)), at = near && g ? { x: g.cx ?? g.x, z: g.cz ?? g.z } : { x: l[k * 2], z: -l[k * 2 + 1] };
  const dir = relative(o.facing, Math.atan2(at.x - x0, -at.z - y0) * DEG), pick = <V>(...v: V[]): V => v[seed % v.length], G = cap(name.en), z = name.zh, I = o.intro, Q = I ? I.en : `${G}?`, qz = (go = ''): string => (I ? I.zh : glue(go, z, '？'));
  if (near) { const w = { ahead: T('right behind me', '就在我身后'), left: T('to your left', '就在你左手边'), right: T('to your right', '就在你右手边'), behind: T('right behind you', '就在你身后') }[dir]; return { lines: [pick(T(`${Q} It is just there, ${w.en}.`, `${qz()}${w.zh}，几步就到。`), I ? T(`${Q} You are nearly there, it is ${w.en}.`, `${qz()}快到了，${w.zh}。`) : T(`You are nearly there. ${G} is ${w.en}.`, glue('快到了，', z, `${w.zh}。`)))], at, minutes: plan.minutes }; }
  const first = {
    ahead: pick(T(`${Q} That way, straight on past me.`, `${qz()}从我这儿一直往前走。`), T(`${Q} It is the way behind me.`, `${qz('去')}就是我身后这个方向。`)), left: pick(T(`${Q} That way, to your left.`, `${qz()}往那边走，你的左手边。`), T(`${Q} Over there, on your left.`, `${qz('去')}从这儿往左，朝那边走。`)),
    right: pick(T(`${Q} That way, to your right.`, `${qz()}往那边走，你的右手边。`), T(`${Q} Over there, on your right.`, `${qz('去')}从这儿往右，朝那边走。`)), behind: pick(T(`${Q} Turn around, it is back that way.`, `${qz()}得转个身，往那边走。`), T(`${Q} The other way, behind you.`, `${qz('去')}方向反了，在你身后那边。`)),
  }[dir];
  // Told from the long legs, at most two turns: more than that nobody remembers. The guidance on the ground does the rest.
  const bones = legs(l, Math.max(8, Math.min(17, plan.length * 0.055))), big: Turn[] = []; for (let j = 1; j + 1 < bones.length; j++) { const a = chord(l, bones[j - 1], bones[j]), v = wrap(chord(l, bones[j], bones[j + 1]) - a), last = big[big.length - 1]; if (Math.abs(v) > 34 && bones[j] * STEP > 9 && plan.length - bones[j] * STEP > 12) big.push(describe(l, bones[j], v, a, plan.passes, plan.marks, plan.streets, g, last?.mark && last.angle * v < 0 ? last.mark : null)); }
  const t1 = big[0] ?? null, t2 = big[1] ?? null, told = t2 ? 2 : t1 ? 1 : 0, last = t2 ?? t1, rest = plan.length - (last?.s ?? 0), more = big.length > told, here = plan.passes.find((p) => p.from < 3 && p.mark.ring && p.mark.kind === 'building' && p.mark.id !== g?.id && edge(p.mark.ring, x0, y0) < 12)?.mark ?? null;
  const upto = t1 ? t1.s - 4 : plan.length - 14, avoid = new Set([g?.id, t1?.mark?.id, t2?.mark?.id, here?.id]); let see: Pass | null = null; if (!t1?.mark || t1.mark !== here) for (const p of plan.passes) { if (avoid.has(p.mark.id) || p.from > upto || (p.mark.kind === 'thing' && p.from < 3)) continue; if (p.mark.kind === 'open' ? p.inside < 24 && p.to - p.from < 40 : p.to < 12) continue; const v = (q: Pass) => (WEIGHT[q.mark.rank] ?? 0.7) * (q.near < 12 ? 1.1 : 1) + (q.from < 90 ? 0.12 : 0); if (!see || v(p) > v(see)) see = p; }
  const en: string[] = [], zh: string[] = [], on = !t1; // `on`: no turn at all, so the landmark and "straight on" become one sentence
  if (see) {
    const m = see.mark, along = see.to - see.from > 30 && see.from < 10; if (m.kind === 'open') { const across = see.inside > 24; en.push(`${across ? 'cross' : 'walk along'} ${m.name.en}`); zh.push(glue(across ? '先穿过' : '先沿着', m.name.zh, across ? '' : '走')); }
    else if (along) { en.push(`keep ${m.sight.en} on your ${see.side > 0 ? 'right' : 'left'}`); zh.push(glue('沿着', m.sight.zh, on ? '' : '走')); } else { en.push(`go past ${m.sight.en}`); zh.push(glue(on ? '经过' : '先经过', m.sight.zh)); }
    if (on) { en[0] += along ? ' and go straight on' : ' and keep straight on'; zh[0] = glue(zh[0], along ? '一直往前走' : '，一直往前走'); }
  }
  /** How far to a turn that nothing marks, in the way one says it: the second one is told from the first. */
  const wait = (d: number, on: boolean): [string, string] => { const i = d < 14 ? 0 : d < 42 ? 1 : d < 100 ? 2 : d < 170 ? 3 : 4; return on ? ([['right after that', '紧接着'], ['a few steps further on', '再走几步'], ['a minute later', '再走一分钟'], ['after another minute or two', '再走一两分钟'], ['after a longer stretch', '再走上一阵']] as [string, string][])[i] : ([['almost at once', '马上'], ['after a few steps', '走几步'], ['after a minute', '走一分钟'], ['after a minute or two', '走一两分钟'], ['after a while', '走上一阵']] as [string, string][])[i]; };
  const add = (t: Turn, from: number, second: boolean): void => {
    const [e, c] = t.where.en ? ['', ''] : wait(t.s - from, second), [d, dz] = DIR[t.way], verb = /^bear/.test(t.way) || second ? d : `turn ${d}`, again = second && t.mark && t.mark === t1!.mark;
    const w = again ? T('at the next corner', '到下一个拐角') : t.mark && t.mark === here && t.rel !== 'facing' && t.s < 90 ? (t.rel === 'after' ? T('just after this building', '过了这栋楼') : T('at the corner of this building', '到这栋楼的拐角')) : t.where;
    en.push([second ? 'then' : '', verb, w.en || e].filter(Boolean).join(' ')); zh.push(t.rel === 'onto' ? glue(second ? '再' : '', dz, t.text.zh.slice(t.text.zh.indexOf('，'))) : w.zh ? glue(w.zh, second ? '再' : '', dz) : glue(c, /走/.test(c) ? '，' : '', dz));
  };
  if (t1) add(t1, 0, false); if (t2) add(t2, t1!.s, true); if (!en.length) { en.push(pick('just keep straight on', 'just follow the path')); zh.push(pick('一直往前走', '顺着路走')); }
  const side = { left: T('It will be on your left.', '就在你左边'), right: T('It will be on your right.', '就在你右边'), ahead: T('It will be right in front of you.', '就在你面前') }[plan.side], tail = !more ? T(side.en, `到了那儿，${side.zh}。`) : rest < 130 ? T('From there it is not far.', '到那儿就不远了。') : pick(T('Then ask again, or check your map.', '到那儿再问问人，或者看看地图。'), T('From there, keep an eye on the map.', '后面的路看看地图就行。'));
  const lead = cap(en.join(', ')), line = T(`${lead}. ${tail.en}`, `${zh.join('，')}。${tail.zh}`), long = howLong(plan.minutes), c = o.climb, hill = !c ? null : c.up - c.down > 9 ? pick(T('It is uphill, sorry!', '一路上坡，辛苦啦。'), T('Mostly uphill, take your time.', '大多是上坡，慢慢走。')) : c.down - c.up > 9 ? T('And it is all downhill.', '好在是下坡。') : null;
  return { lines: [first, line, T(hill ? `${long.en} ${hill.en}` : long.en, hill ? long.zh + hill.zh : long.zh)], at, minutes: plan.minutes };
}
