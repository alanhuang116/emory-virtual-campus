import type { GameContext } from '../core/types.ts';
import { clamp, h, lerp, turn } from './dom.ts';
import type { Play } from '../play/contracts.ts';
import type { Guide } from './guide.ts';
import { dist, pick } from './i18n.ts';
import { icon } from './icons.ts';
import type { Lens, Seen } from './lens.ts';

const flag = (el: Element, c: string, on: boolean) => { if (el.classList.contains(c) !== on) el.classList.toggle(c, on); };
const smooth = (a: number, b: number, v: number) => { const k = clamp((v - a) / (b - a), 0, 1); return k * k * (3 - 2 * k); };

/**
 * One small sign on a thin stem over the goal of the route, and nothing else in the view. Out of sight it waits at the edge of the screen,
 * lower the farther behind the visitor the goal lies. One transform a frame, one ray in eight frames.
 */
export class GoalSign {
  readonly el: HTMLElement; /** Pixels at the left that the round map needs. */ leftLow = 500; private name = h('b'); private far = h('small'); private arrow = icon('next', 'ico sg-arrow'); private o: Seen = { x: 0, y: 0, depth: 0 }; private at = { x: 0, y: 0, z: 0 }; private id = ''; private slow = 0; private on = false; private edge = 0; private n = 0;
  constructor(private ctx: GameContext, private guide: Guide, private lens: Lens, private play: () => Play | undefined) { this.el = h('div', { class: 'sign', 'aria-hidden': 'true' }, h('div', { class: 'sg-in' }, h('i', { class: 'sg-ico' }, icon('flag')), h('span', { class: 'sg-t' }, this.name, this.far)), h('i', { class: 'sg-stem' }), this.arrow); }
  update(dt: number, rem: number, hush: boolean): void {
    const g = this.guide.target, p = this.ctx.player.position, d = g ? Math.hypot(g.x - p.x, g.z - p.z) : 0, show = !!g && !hush && d > 6; if (show !== this.on) { this.on = show; flag(this.el, 'on', show); } if (!g || !show) { if (!g) this.id = ''; return; }
    if (g.id !== this.id) { this.id = g.id; this.at.x = g.x; this.at.z = g.z; this.at.y = this.ctx.world.groundHeight(g.x, g.z) + 2.6; this.slow = 0; } this.slow -= dt; if (this.slow <= 0) { this.slow = 0.12; const m = this.play()?.markers().find((q) => q.kind === 'goal'); if (m && Math.hypot(m.at.x - g.x, m.at.z - g.z) < 60) { this.at.x = m.at.x; this.at.y = m.at.y; this.at.z = m.at.z; } const a = pick(g.name), b = dist(d); if (this.name.textContent !== a) this.name.textContent = a; if (this.far.textContent !== b) this.far.textContent = b; }
    const L = this.lens, W = L.w, H = L.h, mx = 5.6 * rem, top = 9 * rem, low = H - 9 * rem, o = this.o, front = L.at(this.at.x, this.at.y, this.at.z, o); let X = o.x, Y = clamp(o.y, top, low), edge = 0;
    if (!front || X < mx || X > W - mx) {
      const a = turn((Math.atan2(this.at.x - L.x, L.z - this.at.z) * 180) / Math.PI - L.heading), v = Math.abs(a), tilt = Math.round(smooth(L.half + 10, 175, v) * 62); edge = a < 0 ? -1 : 1; X = edge < 0 ? mx : W - mx;
      Y = clamp(lerp(lerp(front ? Y : H * 0.46, H * 0.46, smooth(L.half - 4, L.half + 14, v)), H * 0.7, smooth(L.half + 14, 165, v)), top, edge < 0 ? Math.min(low, this.leftLow) : low); this.arrow.style.transform = `rotate(${edge > 0 ? tilt : 180 - tilt}deg)`;
    }
    if (edge !== this.edge) { this.edge = edge; flag(this.el, 'left', edge < 0); flag(this.el, 'right', edge > 0); } flag(this.el, 'tight', edge !== 0 || X < 10 * rem || X > W - 10 * rem); this.el.style.transform = `translate3d(${X.toFixed(1)}px,${Y.toFixed(1)}px,0)`;
    if (++this.n % 8 || edge) return; const c = this.ctx.camera.position, from = c.clone(), v = c.clone().set(this.at.x - c.x, this.at.y - c.y, this.at.z - c.z), l = v.length(); flag(this.el, 'dim', l > 3 && !!this.ctx.world.raycast(from, v.multiplyScalar(1 / l), l - 2));
  }
}
