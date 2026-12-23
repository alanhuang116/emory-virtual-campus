import type { EnvironmentState } from '../core/types.ts';
import type { Pose } from './paint.ts';
import { fetchPano } from './pano.ts';
import type { Stop } from './tour.ts';
import { View, type Wishes } from './view.ts';

/** Do the pictures show the light that hangs over the campus just now? They were taken on an autumn morning, with the sun out. */
const alike = (e: EnvironmentState): boolean => e.season === 'autumn' && /^(clear|partly)$/.test(e.weather) && e.hour > 9 && e.hour < 12.5 && e.rain < 0.05 && e.snowCover < 0.05;
/** Farther away than this many metres a picture shows another place. For so many milliseconds it may stay dark: most jumps need no picture. */
const NEAR = 30, DARK = 150;

/**
 * After a jump across the campus the ground of the new place has to come first; over a slow line that takes a few seconds. Instead of darkness the visitor then sees the small picture of the nearest place, soft, in the direction in which he looks,
 * and out of it the campus. Where no picture lies near, or in another light, it stays dark: no picture may promise what does not come.
 * It is put on the page without WebGL, which the campus needs for itself.
 */
export class Bridge {
  private view: View | null = null; private quit: AbortController | null = null; /** When the picture appeared. */ private up = 0; /** Frames of the campus since it lies there again; -1: it does not. */ private since = -1;
  constructor(private stops: Stop[], private url: (name: string) => string, private env: EnvironmentState, /** The lens of the living campus. */ private lens: () => Pick<Pose, 'yaw' | 'pitch'>, private wish: Wishes) {}
  /** He has jumped there. The picture is asked for at once, before the ground is, but only seen if that takes long. */
  show(x: number, z: number): void {
    this.drop(); if (!alike(this.env)) return; const far = (s: Stop): number => Math.hypot(s.x - x, s.z - z), at = this.stops.reduce((a, b) => (far(b) < far(a) ? b : a)); if (far(at) > NEAR) return; const { signal } = (this.quit = new AbortController());
    const small = at.sheet ? fetch(this.url(at.sheet), { signal }).then((r) => r.blob()) : new Promise<Blob>((ok, no) => { fetchPano(this.url(at.files.webp!), '', { far() {}, sheet: ok, face() {} }, signal, at.files.head).catch(no); });
    Promise.all([small, new Promise((f) => setTimeout(f, DARK))]).then(async ([b]) => {
      if (signal.aborted) return; const { fov } = this.wish, v = (this.view = new View(document.body, { ...this.lens(), x: at.x, y: at.y, z: at.z, fov }, { calm: true, fov, sensitivity: 1, invertY: false }, true)); // so small a picture shows its grain on a screen: out of focus is better, and a little larger, because its edges become transparent
      v.el.style.cssText = 'pointer-events:none;transition:opacity .25s;filter:blur(.7vmax);transform:scale(1.04)'; v.stand(at); await v.sheet(at, b); if (this.view === v && this.since < 0) { this.up = performance.now(); v.el.classList.add('on'); }
    }).catch(() => undefined); // then it stays dark, as it would have
  }
  /** With every frame of the campus: look where he looks. */
  frame(): void {
    const v = this.view; if (!v) return; const { yaw, pitch } = this.lens(); v.pose.yaw = yaw; v.pose.pitch = pitch; v.refresh();
    if (this.since >= 0 && ++this.since === 8) void v.fade(this.wish.calm ? 0.2 : 0.5).then(() => { if (this.view === v) this.view = null; });
  }
  /** The campus lies there. A picture that is there goes by itself, as soon as something can be seen behind it. True: it covers the campus. */
  leave(): boolean { if (!this.view?.el.classList.contains('on')) { this.drop(); return false; } this.since = 0; return performance.now() - this.up > 220; }
  /** At once: he is somewhere else already. */
  drop(): void { this.quit?.abort(); this.view?.dispose(); this.view = this.quit = null; this.since = -1; }
}
