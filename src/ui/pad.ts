import { focusables } from './dom.ts';

export interface PadEvents { /** The page the pad may walk about on, or null. */ root(): HTMLElement | null; back(): void; /** Shoulder buttons: the tab to the left or right. */ tab(d: number): void }

/**
 * A game controller on the pages: while they are open the game's own input sleeps. Cross or left stick move the focus to the next thing in that direction,
 * A presses it, B goes back, the shoulders turn the tabs, the right stick scrolls or moves the map. Costs nothing until a controller is plugged in.
 */
export class PadNav {
  private on = false; private raf = 0; private down: boolean[] = []; private deaf = new Set<number>(); private wait = 0; private last = 0; private dir = '';
  constructor(private ev: PadEvents) { addEventListener('gamepadconnected', () => this.go()); }
  run(on: boolean): void { this.on = on; if (!on) return; const g = pad(); this.deaf.clear(); g?.buttons.forEach((b, i) => { if (b.pressed) this.deaf.add(i); }); this.down = []; this.dir = ''; this.go(); }
  private go(): void { if (this.on && !this.raf && pad()) this.raf = requestAnimationFrame((t) => this.step(t)); }
  private step(now: number): void {
    this.raf = 0; const g = pad(); if (!this.on || !g) return; const dt = Math.min(0.05, (now - this.last) / 1000), root = this.ev.root(); this.last = now; if (root) {
      const b = (i: number) => !!g.buttons[i]?.pressed, let_go = (i: number) => { const v = b(i), was = this.down[i]; this.down[i] = v; if (v || !was) return false; return !this.deaf.delete(i); }, a = g.axes; // things happen when a button is let go, so that the campus does not see it pressed
      if (let_go(0)) (document.activeElement as HTMLElement | null)?.click?.(); if (let_go(1) || let_go(9)) this.ev.back(); if (let_go(4)) this.ev.tab(-1); if (let_go(5)) this.ev.tab(1);
      const d = b(12) || a[1] < -0.55 ? 'up' : b(13) || a[1] > 0.55 ? 'down' : b(14) || a[0] < -0.55 ? 'left' : b(15) || a[0] > 0.55 ? 'right' : ''; if (d !== this.dir) { this.dir = d; this.wait = 0; if (d) { this.move(root, d); this.wait = 0.38; } } else if (d && (this.wait -= dt) <= 0) { this.wait = 0.11; this.move(root, d); }
      const x = Math.abs(a[2]) > 0.2 ? a[2] : 0, y = Math.abs(a[3]) > 0.2 ? a[3] : 0; if (x || y) this.scroll(root, x * dt, y * dt);
    }
    this.go();
  }
  private move(root: HTMLElement, d: string): void {
    root.classList.add('padded'); const at = document.activeElement as HTMLElement | null; if (at instanceof HTMLInputElement && at.type === 'range' && (d === 'left' || d === 'right')) { if (d === 'left') at.stepDown(); else at.stepUp(); at.dispatchEvent(new Event('input', { bubbles: true })); at.dispatchEvent(new Event('change', { bubbles: true })); return; }
    if (at && root.contains(at) && at.matches('[role=slider], [role=application]')) { at.dispatchEvent(new KeyboardEvent('keydown', { key: { up: 'ArrowUp', down: 'ArrowDown', left: 'ArrowLeft', right: 'ArrowRight' }[d]!, bubbles: true })); if (at.matches('[role=slider]') && (d === 'left' || d === 'right')) return; }
    const all = focusables(root, true), from = at && root.contains(at) && at !== root ? at.getBoundingClientRect() : null; if (!from) { all[0]?.focus(); return; }
    const cx = (from.left + from.right) / 2, cy = (from.top + from.bottom) / 2, vert = d === 'up' || d === 'down', s = d === 'up' || d === 'left' ? -1 : 1; let best: HTMLElement | null = null, low = 1e9;
    for (const e of all) { if (e === at) continue; const r = e.getBoundingClientRect(); if (!r.width) continue; const x = Math.max(r.left, Math.min(cx, r.right)), y = Math.max(r.top, Math.min(cy, r.bottom)), ahead = vert ? (s > 0 ? r.top - from.bottom : from.top - r.bottom) : s > 0 ? r.left - from.right : from.left - r.right; if (ahead < -4) continue; const off = vert ? Math.abs(x - cx) : Math.abs(y - cy), v = Math.max(0, ahead) + off * 2.4; if (v < low) { low = v; best = e; } }
    if (best) { best.focus(); best.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
  }
  private scroll(root: HTMLElement, x: number, y: number): void {
    const map = root.querySelector<HTMLElement>('.map-view'); if (map && !root.querySelector('.sheet')) { map.dispatchEvent(new CustomEvent('em:pan', { detail: { x: x * 700, y: y * 700 } })); return; }
    for (let e = document.activeElement as HTMLElement | null; e; e = e.parentElement) if (e.scrollHeight > e.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(e).overflowY)) { e.scrollTop += y * 1100; return; } const s = [...root.querySelectorAll<HTMLElement>('.sh-scroll, .pg.scroll, .topic-scroll, .side-body')].pop(); if (s) s.scrollTop += y * 1100;
  }
}
function pad(): Gamepad | null { const l = navigator.getGamepads?.(); if (l) for (const g of l) if (g && g.connected && g.mapping === 'standard') return g; return null; }
