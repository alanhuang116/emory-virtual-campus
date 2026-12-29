import type { Text } from '../../../ui/host.ts';

/** One sentence that is written somewhere: `from` names the places (`sources` in the file). */
export interface Saying extends Text { from: string[] }
export interface Kind { name: Text; latin: string; facts: Saying[]; campus: Saying[] }
/** data/content/trees.json: what is known about the kinds of trees here, and which trees the survey of 2018 did not see. */
export interface Lore { kinds: Record<string, Kind>; campus: Saying[]; /** Their places, one number each. */ young: ReadonlySet<number> }

let got: Promise<Lore> | null = null;
export const spot = (x: number, z: number): number => Math.round(x * 20) * 1e6 + Math.round(z * 20);
export function lore(): Promise<Lore> {
  return (got ??= (async () => { const files = import.meta.glob('../../../../data/content/trees.json', { import: 'default' }), raw = (await Object.values(files)[0]()) as { kinds: Record<string, Kind>; campus: Saying[]; after2018: Record<'photo' | 'hand', number[]> }, young = new Set<number>(); for (const l of Object.values(raw.after2018)) for (let i = 0; i + 1 < l.length; i += 2) young.add(l[i] * 1e6 + l[i + 1]); return { kinds: raw.kinds, campus: raw.campus, young }; })().catch((e: unknown) => { got = null; throw e; }));
}

/** What he has been told in this visit; and between visits the campus remembers it for him (`Save`). */
const said = new Set<string>();
interface Memory { knew(id: string): boolean; hear(id: string): void }
/** Whether he has been told this, today or on an earlier visit; and that he is being told it now. */
export const heard = (id: string, m: Memory | undefined): boolean => said.has(id) || !!m?.knew(id), hears = (id: string, m: Memory | undefined): void => { said.add(id); m?.hear(id); };
/** Something about this kind of tree that he has not heard yet, or else what he heard longest ago. */
export function sentence(list: readonly Saying[], id: string, m: Memory | undefined): Saying | null {
  if (!list.length) return null; const name = (i: number): string => `tree.${id}.${i}`, l = list.map((_, i) => i), fresh = l.filter((i) => !said.has(name(i)) && !m?.knew(name(i))), rest = l.filter((i) => !said.has(name(i))), pick = fresh.length ? fresh : rest.length ? rest : (l.forEach((i) => said.delete(name(i))), l), i = pick[Math.floor(Math.random() * pick.length)]; said.add(name(i)); m?.hear(name(i)); return list[i];
}

/** Nobody has been to every tree to see what it is. */
export const PROBABLY = (n: Text): Text => ({ en: `Probably ${/^[AEIO]/.test(n.en) ? 'an' : 'a'} ${/^(American|Eastern|Southern|Yoshino)/.test(n.en) ? n.en : n.en.charAt(0).toLowerCase() + n.en.slice(1)}`, zh: `大概是${n.zh}` });
/** Whence the numbers and the kinds come; said once. */
export const GUESSED: Text = { en: 'Its height is from a laser survey by aircraft in the winter of 2018. Its kind is an estimate: from its shape, its place, and what often grows on campus.', zh: '高度来自 2018 年冬天的航空激光测绘。树种是推测的：看它的树形、位置，再看校园里常见哪些树。' };
