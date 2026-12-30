/** Keyboard, mouse (pointer lock), gamepad and touch, reduced to what the player and the camera need. */
export type Action = 'jump' | 'use' | 'map' | 'view' | 'photo' | 'time' | 'help' | 'pause' | 'guide' | 'names' | 'namesOff' | 'range' | 'gesture' | 'bell' | 'drone' | 'one' | 'two' | 'three' | 'four' | 'up' | 'down' | 'left' | 'right';
const KEYS: Record<string, Action> = { Space: 'jump', KeyE: 'use', KeyM: 'map', KeyV: 'view', KeyP: 'photo', KeyT: 'time', KeyH: 'help', KeyG: 'guide', KeyN: 'names', KeyZ: 'range', KeyQ: 'gesture', KeyB: 'bell', KeyF: 'drone', Digit1: 'one', Digit2: 'two', Digit3: 'three', Digit4: 'four' };
/** Standard gamepad: A jumps, X uses, Y changes the view, B rings, the left shoulder shows names while it is held. The cross moves along answers and gestures; otherwise the interface has a meaning for it. */
const BUTTONS: readonly (readonly [number, Action])[] = [[0, 'jump'], [1, 'bell'], [2, 'use'], [3, 'view'], [4, 'names'], [5, 'gesture'], [8, 'map'], [9, 'pause'], [12, 'up'], [13, 'down'], [14, 'left'], [15, 'right']];
const DEAD = 0.13, /** Shares of a stick's way: up to here it is a walk, from here to the rim a jog and a run. */ WALKS = 0.7, RUNS = 0.86, /** Two taps within so many milliseconds are one wish. */ TWICE = 360, /** A key that is let go sooner was only tapped. */ TAP = 230;
/** The keys of the hints as a controller has them, for whoever plays with one (`device` says so). */
export const PAD_KEYS: Readonly<Record<string, string>> = { 'W A S D': 'L', Shift: 'RT', S: 'LT', Space: 'A', B: 'B', E: 'X', V: 'Y', N: 'LB', Q: 'RB', M: '⧉', Esc: '☰' };
const clamp = (v: number, a: number, b: number): number => (v < a ? a : v > b ? b : v);

/** Keys that carry the visitor. One that is down already when the game begins to listen (the pictures before the campus, a page that closes) goes on counting: nobody should have to let go and press again. */
const LEGS = /^(Key[WASD]|Arrow(Up|Down|Left|Right)|Shift(Left|Right))$/, WAYS = /^(Key[WASD]|Arrow)/;

export class Input {
  /** Strafe and forward, −1…1. */
  moveX = 0; moveY = 0; /** Shift, W tapped twice and kept down, the right trigger, the stick pressed or a thumb beyond its ring: run. On the bicycle it does nothing, whoever pedals there goes fast. */ sprint = false; /** C: he strolls. */ walk = false; /** What the legs are asked for: 0…1 of a walk, and beyond that 0…1 of a run. The first seven tenths of a stick are the walk, its rim is the run; a key is a whole walk. */ pace = 0; run = 0; /** E is down: hold to aim a throw. */ useHeld = false; /** The one thing to do in a game: the left mouse button, E, X or the right trigger of a controller, the large button on the glass. */ mainHeld = false; /** The left mouse button by itself: what flies goes ahead with it, so that the mouse alone is enough. */ push = false; /** Up and down for what flies, −1 … 1: the space bar and C, the triggers of a controller. Where its lens looks up or down it climbs and dives without them. */ climb = 0; /** Something is flown: the triggers and C are for its height. */ flies = false; /** 0…1, the left trigger or S. */ brake = 0; /** The right mouse button or the right stick pressed: look closer. */ near = false;
  /** Radians turned since the last read; wheel clicks since the last read. */
  lookX = 0; lookY = 0; zoom = 0;
  sensitivity = 1; invertY = false; enabled = false; locked = false; jumpHeld = false;
  /** What was touched last, and seconds since the visitor turned the view himself: with a pad or a thumb the camera helps, with a mouse it keeps out of the way. */
  device: 'mouse' | 'pad' | 'touch' = 'mouse'; still = 0; /** Reduced motion: nothing goes on moving after the finger. */ calm = false;
  private down = new Set<string>(); /** What the fingers rest on, also while nobody listens. */ private rests = new Set<string>(); private click = false; private touch = { x: 0, y: 0, sprint: false, use: false, main: false, jump: false, lock: false, fast: false, pinch: 0, at: 0, v: 0, vx: 0, vy: 0, glide: false }; private pad = { x: 0, y: 0, sprint: false, hold: false, full: 0, last: [] as boolean[], id: -1 };
  private fns: ((a: Action) => void)[] = []; private walkToggle = false; /** The key that was tapped twice and keeps him running while it stays down; when each was pressed last. */ private keep = ''; private taps: Record<string, number> = { KeyW: -1e9, ArrowUp: -1e9 }; /** Shift was only tapped while he was going: he runs on until his legs rest or it is tapped again. */ private stays = false; private shift = -1e9; private rested = 0; /** The space bar has been seen going down; and for how long a jump still counts as held that came without that. */ private space = false; private lift = 0; private lockLost: (() => void)[] = []; private button = false; /** The view hangs on the pressed button, where nothing may hold the pointer: a tablet with a trackpad, a page inside another one. */ private drag = false; /** There a button that rests on its place for a moment is the main key as well, and one that moves at once only turns the view: for how long it has been down, and how far it went. */ private hung = 0; private went = 0; private mx = 0; private my = 0; private wheel = 0;

  constructor(private el: HTMLElement) {
    // Chinese, Japanese and Korean writing aids keep Shift and the space bar together for themselves (full and half width), and some keyboards lose one of three keys: of the space bar then only the release arrives. Whoever runs must be able to jump all the same.
    addEventListener('keydown', (e) => { if (e.code === 'Space') this.space = true; }, true);
    addEventListener('keyup', (e) => { if (e.code !== 'Space') return; const seen = this.space; this.space = false; if (!seen && this.enabled && !typing(e.target)) { this.device = 'mouse'; this.lift = 0.25; this.fire('jump'); } }, true);
    addEventListener('keydown', (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || typing(e.target)) return; const leg = LEGS.test(e.code); if (leg) { this.rests.add(e.code); if (e.shiftKey) this.rests.add('ShiftLeft'); if (!e.repeat && e.code in this.taps) { if (e.timeStamp - this.taps[e.code] < TWICE) this.keep = e.code; this.taps[e.code] = e.timeStamp; } if (!e.repeat && e.code.startsWith('Shift')) this.shift = e.timeStamp; } if (!this.enabled) return;
      if (e.code === 'Space' || e.code.startsWith('Arrow')) e.preventDefault();
      if (e.repeat) { if (leg && !this.down.has(e.code)) for (const c of this.rests) this.down.add(c); return; } this.down.add(e.code); this.device = 'mouse'; if (e.code === 'KeyC' && !this.flies) this.walkToggle = !this.walkToggle; const a = KEYS[e.code]; if (a) this.fire(a);
    });
    addEventListener('keyup', (e) => { const s = e.code.startsWith('Shift'); for (const l of [this.down, this.rests]) { l.delete(e.code); if (s) { l.delete('ShiftLeft'); l.delete('ShiftRight'); } /* of two pressed together Windows reports only one */ if (e.key === 'Meta') l.clear(); /* and a Mac none that was let go beside Cmd */ } if (s) this.stays = this.enabled && !this.stays && e.timeStamp - this.shift < TAP && [...this.down].some((c) => WAYS.test(c)); if (e.code === this.keep || e.key === 'Meta') this.keep = ''; if (e.code === 'KeyN') this.fire('namesOff'); }); addEventListener('blur', () => { if (this.down.has('KeyN')) this.fire('namesOff'); this.down.clear(); this.rests.clear(); this.keep = ''; this.stays = this.space = this.button = this.click = this.drag = false; });
    el.addEventListener('pointerdown', (e) => { if (!this.enabled || e.pointerType !== 'mouse') return; if (e.button === 0 && !this.locked) { this.lock(); this.drag = true; this.hung = this.went = 0; this.mx = e.clientX; this.my = e.clientY; } else if (e.button === 0) this.click = true; if (e.button === 2) this.button = true; });
    addEventListener('pointerup', (e) => { if (e.button === 2) this.button = false; if (e.pointerType === 'mouse' && e.button === 0) this.drag = this.click = false; }); addEventListener('pointercancel', () => { this.drag = this.click = false; }); addEventListener('pointermove', (e) => { if (!this.drag || e.pointerType !== 'mouse') return; const x = e.clientX - this.mx, y = e.clientY - this.my; this.mx = e.clientX; this.my = e.clientY; this.went += Math.abs(x) + Math.abs(y); if (!this.enabled || this.locked) return; this.device = 'mouse'; this.turn(x * 0.0042 * this.sensitivity, y * 0.0034 * this.sensitivity); }); el.addEventListener('contextmenu', (e) => e.preventDefault());
    document.addEventListener('pointerlockchange', () => { const l = document.pointerLockElement === el; if (this.locked && !l) for (const f of this.lockLost) f(); this.locked = l; if (l) { if (this.drag && this.flies) this.click = true; /* the press that took the pointer already counts */ this.drag = false; } else this.button = this.click = false; });
    addEventListener('mousemove', (e) => {
      if (!this.enabled || !this.locked || Math.abs(e.movementX) > 400 || Math.abs(e.movementY) > 400) return; // some drivers report one huge jump after locking
      this.device = 'mouse'; this.turn(e.movementX * 0.0021 * this.sensitivity, e.movementY * 0.0021 * this.sensitivity);
    });
    addEventListener('gamepadconnected', () => { this.seek = 0; });
    el.addEventListener('wheel', (e) => { // a click of a wheel is 100 to 120 pixels or three lines; two fingers on a trackpad send dozens of small ones, and a pinch comes as a wheel with Ctrl
      if (!this.enabled) return; e.preventDefault(); const n = clamp(e.deltaY * (e.deltaMode === 1 ? 1 / 3 : e.deltaMode === 2 ? 1 : e.ctrlKey ? 0.04 : 0.01), -1.2, 1.2); if (n * this.wheel < 0) this.wheel = 0; this.wheel += n; if (Math.abs(this.wheel) > 0.3) { this.zoom += this.wheel; this.wheel = 0; }
    }, { passive: false });
  }
  /** `y` is downward, before the visitor's wish to turn it round. */
  private turn(x: number, y: number): void { this.lookX += x; this.lookY += this.invertY ? -y : y; if (x || y) this.still = 0; }
  lock(): void { try { (this.el.requestPointerLock({ unadjustedMovement: true } as PointerLockOptions) as unknown as Promise<void> | undefined)?.catch?.(() => { (this.el.requestPointerLock() as unknown as Promise<void> | undefined)?.catch?.(() => undefined); /* nobody has clicked yet */ }); } catch { void this.el.requestPointerLock?.(); } }
  unlock(): void { if (document.pointerLockElement) document.exitPointerLock(); }
  onAction(fn: (a: Action) => void): void { this.fns.push(fn); }
  onLockLost(fn: () => void): void { this.lockLost.push(fn); }
  fire(a: Action): void { for (const f of this.fns) f(a); }
  setEnabled(on: boolean): void { if (on && !this.enabled) for (const c of this.rests) this.down.add(c); this.enabled = on; this.seek = 0; if (!on) { this.down.clear(); this.keep = ''; this.stays = false; this.lift = 0; this.moveX = this.moveY = this.brake = this.pace = this.run = 0; this.climb = 0; this.sprint = this.useHeld = this.mainHeld = this.push = this.near = this.button = this.click = this.drag = this.jumpHeld = false; const t = this.touch; t.x = t.y = 0; t.use = t.main = t.jump = t.lock = t.glide = this.pad.hold = false; } }
  // ---- thumbs: called by the controls on the glass ----
  touchMove(x: number, y: number, sprint: boolean): void { const t = this.touch; t.x = x; t.y = y; t.sprint = sprint; if (x || y) { this.device = 'touch'; t.lock = false; } }
  /** The stick was let go in its lock: he goes on ahead by himself, steered by the view alone, until the stick is touched again. One thumb is enough then. */
  touchLock(on: boolean, sprint = false): void { this.touch.lock = on; this.touch.fast = sprint; if (on) this.device = 'touch'; }
  /** Whether he goes by himself: the lock also ends when he sits down, opens a page or is taken along by something. */
  get going(): boolean { return this.touch.lock; }
  /** Pixels a finger slid over the picture, also when it began on a button. A slow finger points, a quick one turns round: a thumb has only three centimetres. */
  touchLook(dx: number, dy: number): void {
    const t = this.touch, now = performance.now(), dt = clamp(now - t.at, 4, 60) / 1000, k = 1 - Math.exp(-dt / 0.04); t.at = now; t.glide = false; this.device = 'touch'; t.v += (Math.hypot(dx, dy) / dt - t.v) * k;
    const q = clamp((t.v - 150) / 950, 0, 1), g = (0.004 + 0.0052 * q * q * (3 - 2 * q)) * this.sensitivity, x = dx * g, y = dy * g * 0.8; t.vx += (x / dt - t.vx) * k; t.vy += (y / dt - t.vy) * k; this.turn(x, y);
  }
  /** That finger left the glass: a view that was still moving comes to rest softly. */
  touchLookEnd(): void { const t = this.touch, v = Math.hypot(t.vx, t.vy); t.glide = !this.calm && performance.now() - t.at < 60 && v > 0.4; if (v > 5) { t.vx *= 5 / v; t.vy *= 5 / v; } t.v = 0; if (!t.glide) t.vx = t.vy = 0; }
  /** The game turns the view now: what was still moving after the last swipe comes to rest at once. */
  settle(): void { const t = this.touch; t.glide = false; t.vx = t.vy = t.v = 0; }
  /** Two fingers on the picture: how far apart they are, divided by how far apart they were the last time. Apart is nearer, at last out of his own eyes. */
  touchPinch(k: number): void { if (!(k > 0)) return; const t = this.touch; this.device = 'touch'; t.pinch -= Math.log(k) * 6.7; if (Math.abs(t.pinch) > 0.34) { this.zoom += t.pinch; t.pinch = 0; } }
  /** The finger is on the button: he jumps at once, and higher while it stays there. */
  touchJump(on: boolean): void { this.touch.jump = on; if (on) { this.device = 'touch'; this.fire('jump'); } }
  /** The finger is on the prompt: hold to aim. The prompt itself still sends `use` when it is tapped. */
  touchUse(on: boolean): void { this.touch.use = on; if (on) this.device = 'touch'; }
  /** The large button of a game. */
  touchMain(on: boolean): void { this.touch.main = on; if (on) this.device = 'touch'; }
  /** A short buzz in the hands, where there is something to buzz. 0…1. */
  rumble(strong: number, weak = strong, ms = 90): void {
    if (this.device !== 'pad' || this.pad.id < 0) return; const v = (navigator.getGamepads?.()[this.pad.id] as (Gamepad & { vibrationActuator?: { playEffect(k: string, o: object): Promise<unknown> } }) | null)?.vibrationActuator; void v?.playEffect('dual-rumble', { duration: ms, strongMagnitude: Math.min(1, strong), weakMagnitude: Math.min(1, weak) }).catch(() => undefined);
  }

  private held(a: string, b: string): number { return this.down.has(a) || this.down.has(b) ? 1 : 0; }
  private seek = 0;
  /** For every question the browser builds a list of objects, a tenth of a millisecond on a weak phone: without a controller it is asked twice a second, and at once when one reports itself. */
  private gamepad(dt: number): Gamepad | null { if (this.pad.id < 0 && (this.seek -= dt) > 0) return null; this.seek = 0.5; const l = navigator.getGamepads?.(); if (l) for (const g of l) if (g && g.connected && g.mapping === 'standard') return g; return null; }
  poll(dt: number): void {
    this.still += dt; const t = this.touch; if (t.glide) { const q = Math.exp(-dt / 0.055), k = 0.055 * (1 - q); this.turn(t.vx * k, t.vy * k); t.vx *= q; t.vy *= q; if (Math.hypot(t.vx, t.vy) < 0.04) t.glide = false; }
    const g = this.enabled ? this.gamepad(dt) : null, d = this.pad; d.x = d.y = 0; let trigger = 0, lift = 0;
    if (g) {
      d.id = g.index; const a = g.axes, b = g.buttons, l = Math.hypot(a[0], a[1]), r = Math.hypot(a[2], a[3]);
      if (l > DEAD) { const k = Math.min(1, (l - DEAD) / (0.94 - DEAD)) / l; d.x = a[0] * k; d.y = -a[1] * k; this.device = 'pad'; if (b[10]?.pressed) d.hold = true; } else d.hold = false; // press the stick once and keep running until it is let go
      lift = b[7]?.value ?? 0; d.sprint = d.hold || (lift > 0.4 && !this.flies); trigger = b[6]?.value ?? 0; if (lift > 0.4 || trigger > 0.4) this.device = 'pad'; // whoever only pulls a trigger plays with a controller too
      if (r > DEAD) { // slow in the middle, quick at the rim, and quicker still when it is held there
        const m = Math.min(1, (r - DEAD) / (0.95 - DEAD)); d.full = m > 0.95 ? d.full + dt : 0; const v = Math.pow(m, 1.8) * (1 + 0.45 * Math.min(1, Math.max(0, d.full - 0.25) * 3)) * dt * this.sensitivity / r; this.device = 'pad'; this.turn(a[2] * v * 2.9, a[3] * v * 1.9);
      } else d.full = 0;
      for (const [i, act] of BUTTONS) { const v = !!b[i]?.pressed, was = !!d.last[i]; if (v !== was) { d.last[i] = v; if (v) { this.device = 'pad'; this.fire(act); } else if (act === 'names') this.fire('namesOff'); } }
    } else { d.id = -1; d.sprint = false; }
    if (!this.enabled) { this.moveX = this.moveY = this.brake = this.pace = this.run = this.climb = 0; this.sprint = this.useHeld = this.mainHeld = this.push = this.near = this.jumpHeld = false; return; }
    const kx = this.held('KeyD', 'ArrowRight') - this.held('KeyA', 'ArrowLeft'), ky = this.held('KeyW', 'ArrowUp') - this.held('KeyS', 'ArrowDown'); let x = kx + d.x + t.x, y = ky + d.y + t.y; if (t.lock) { if (x || y) t.lock = false; else y = 1; }
    if (kx || ky) this.rested = 0; else if ((this.rested += dt) > 0.3) this.stays = false; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } this.moveX = x; this.moveY = y; this.sprint = this.held('ShiftLeft', 'ShiftRight') > 0 || this.keep !== '' || this.stays || t.sprint || d.sprint || (t.lock && t.fast); this.walk = this.walkToggle;
    this.pace = kx || ky || t.lock ? 1 : clamp(l / WALKS, 0, 1); this.run = this.sprint ? 1 : kx || ky ? 0 : clamp((Math.hypot(d.x, d.y) - RUNS) / (1 - RUNS), 0, 1);
    this.lift -= dt; this.jumpHeld = this.down.has('Space') || !!g?.buttons[0]?.pressed || t.jump || this.lift > 0; this.useHeld = this.down.has('KeyE') || !!g?.buttons[2]?.pressed || t.use; if (this.drag && !this.locked && !this.click && (this.hung += dt) > 0.25 && this.went < 8) this.click = true; this.push = this.click; this.mainHeld = this.useHeld || this.click || t.main || lift > 0.4; this.climb = clamp(Math.max(this.jumpHeld ? 1 : 0, this.flies ? lift : 0) - (this.flies ? Math.max(this.down.has('KeyC') ? 1 : 0, trigger) : 0), -1, 1); this.brake = Math.max(trigger, Math.max(0, -y)); this.near = this.button || !!g?.buttons[11]?.pressed;
  }
  /** Simulated keys for tests. */
  press(code: string, on: boolean): void { if (on) this.down.add(code); else this.down.delete(code); }
}
function typing(t: EventTarget | null): boolean { const e = t as HTMLElement | null; return !!e && (e.isContentEditable || /^(input|textarea|select)$/i.test(e.tagName ?? '')); }
