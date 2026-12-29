/** What stays between two visits: what keeps people from repeating themselves, and the best result of each game. Nothing about the visitor, and nothing leaves his browser. */
export interface Memory { v: 2; /** Ids of the lines heard so far, the oldest first. */ heard: string[]; /** By game. */ best?: Record<string, number> }

const blank = (): Memory => ({ v: 2, heard: [] }), MOST = 400;
/** Takes over what makes sense and drops the rest: the entry may come from an older version, or somebody edited it. */
function clean(raw: unknown): Memory { const o = raw as Partial<Memory> | null; return o && typeof o === 'object' && o.v === 2 && Array.isArray(o.heard) ? { v: 2, heard: o.heard.filter((x) => typeof x === 'string').slice(-MOST), best: Object.fromEntries(Object.entries(o.best && typeof o.best === 'object' ? o.best : {}).filter(([, v]) => Number.isFinite(v))) } : blank(); }

/** One versioned entry in localStorage, written at most every two seconds and when the page goes away. Without storage (private windows) it lasts as long as the page does. */
export class Save {
  data: Memory; /** Lines from earlier visits. */ private known: Set<string>; private dirty = false; private wait = 0; private last = () => this.flush();
  constructor(private key = 'campus.play') { this.data = this.read(); this.known = new Set(this.data.heard); addEventListener('pagehide', this.last); document.addEventListener('visibilitychange', this.last); }
  private read(): Memory { try { const s = localStorage.getItem(this.key); return s ? clean(JSON.parse(s)) : blank(); } catch { return blank(); } }
  knew(id: string): boolean { return this.known.has(id); }
  hear(id: string): void { const l = this.data.heard, i = l.indexOf(id); if (i >= 0) l.splice(i, 1); l.push(id); if (l.length > MOST) l.shift(); this.dirty = true; }
  /** The best result so far; null before the first one. */
  best(game: string): number | null { return this.data.best?.[game] ?? null; }
  /** Remembers a result if it is the best so far, and says whether it is. `less`: the smaller number is the better one. */
  beat(game: string, value: number, less = false): boolean { const was = this.best(game); if (!Number.isFinite(value) || (was !== null && (less ? value >= was : value <= was))) return false; (this.data.best ??= {})[game] = value; this.dirty = true; return true; }
  update(dt: number): void { this.wait -= dt; if (this.dirty && this.wait <= 0) this.flush(); }
  flush(): void { if (!this.dirty) return; this.dirty = false; this.wait = 2; try { localStorage.setItem(this.key, JSON.stringify(this.data)); } catch { /* blocked or full: the visit goes on without it */ } }
  dispose(): void { this.flush(); removeEventListener('pagehide', this.last); document.removeEventListener('visibilitychange', this.last); }
}
