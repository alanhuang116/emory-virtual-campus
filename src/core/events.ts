import type { EventBus, GameEvents } from './types.ts';

export class Events implements EventBus {
  private map = new Map<keyof GameEvents, Set<(e: never) => void>>();
  on<K extends keyof GameEvents>(type: K, fn: (e: GameEvents[K]) => void): () => void {
    let s = this.map.get(type); if (!s) this.map.set(type, (s = new Set())); s.add(fn as (e: never) => void); return () => { s.delete(fn as (e: never) => void); };
  }
  emit<K extends keyof GameEvents>(type: K, e: GameEvents[K]): void {
    const s = this.map.get(type); if (s) for (const f of s) { try { (f as (e: GameEvents[K]) => void)(e); } catch (err) { console.error(`event ${type}`, err); } }
  }
}
