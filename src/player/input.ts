/** Keyboard, mouse (pointer lock), gamepad and touch, reduced to what the player and the camera need. */
export type Action = 'jump' | 'use' | 'map' | 'view' | 'photo' | 'time' | 'help' | 'pause' | 'guide' | 'names' | 'namesOff' | 'range' | 'gesture' | 'bell' | 'one' | 'two' | 'three' | 'four';
const KEYS: Record<string, Action> = { Space: 'jump', KeyE: 'use', KeyM: 'map', KeyV: 'view', KeyP: 'photo', KeyT: 'time', KeyH: 'help', KeyG: 'guide', KeyN: 'names', KeyZ: 'range', KeyQ: 'gesture', KeyB: 'bell', Digit1: 'one', Digit2: 'two', Digit3: 'three', Digit4: 'four' };
/** Standard gamepad: A jumps, X uses, Y changes the view, B rings, the left shoulder shows names while it is held, the cross answers. */
const BUTTONS: readonly (readonly [number, Action])[] = [[0, 'jump'], [1, 'bell'], [2, 'use'], [3, 'view'], [4, 'names'], [5, 'gesture'], [8, 'map'], [9, 'pause'], [12, 'one'], [15, 'two'], [13, 'three'], [14, 'four']];
const DEAD = 0.13;

export class Input {
  /** Strafe and forward, −1…1. */
  moveX = 0; moveY = 0; sprint = false; walk = false; /** E is down: hold to aim a throw. */ useHeld = false; /** 0…1, the left trigger or S. */ brake = 0; /** The right mouse button or the right stick pressed: look closer. */ near = false;
  /** Radians turned since the last read; wheel clicks since the last read. */
  lookX = 0; lookY = 0; zoom = 0;
  sensitivity = 1; invertY = false; enabled = false; locked = false; jumpHeld = false;
  /** What was touched last, and seconds since the visitor turned the view himself: with a pad or a thumb the camera helps, with a mouse it keeps out of the way. */
  device: 'mouse' | 'pad' | 'touch' = 'mouse'; still = 0;
  private down = new Set<string>(); private touch = { x: 0, y: 0, sprint: false, use: false }; private pad = { x: 0, y: 0, sprint: false, hold: false, full: 0, last: [] as boolean[], id: -1 };
  private fns: ((a: Action) => void)[] = []; private walkToggle = false; private lockLost: (() => void)[] = []; private button = false;

  constructor(private el: HTMLElement) {
    addEventListener('keydown', (e) => {
      if (!this.enabled || e.ctrlKey || e.metaKey || e.altKey || typing(e.target)) return;
      if (e.code === 'Space' || e.code.startsWith('Arrow')) e.preventDefault();
      if (e.repeat) return; this.down.add(e.code); this.device = 'mouse'; if (e.code === 'KeyC') this.walkToggle = !this.walkToggle; const a = KEYS[e.code]; if (a) this.fire(a);
    });
    addEventListener('keyup', (e) => { this.down.delete(e.code); if (e.code === 'KeyN') this.fire('namesOff'); }); addEventListener('blur', () => { if (this.down.has('KeyN')) this.fire('namesOff'); this.down.clear(); this.button = false; });
    el.addEventListener('pointerdown', (e) => { if (!this.enabled || e.pointerType !== 'mouse') return; if (e.button === 0 && !this.locked) this.lock(); if (e.button === 2) this.button = true; });
    addEventListener('pointerup', (e) => { if (e.button === 2) this.button = false; }); el.addEventListener('contextmenu', (e) => e.preventDefault());
    document.addEventListener('pointerlockchange', () => { const l = document.pointerLockElement === el; if (this.locked && !l) for (const f of this.lockLost) f(); this.locked = l; if (!l) this.button = false; });
    addEventListener('mousemove', (e) => {
      if (!this.enabled || !this.locked || Math.abs(e.movementX) > 400 || Math.abs(e.movementY) > 400) return; // some drivers report one huge jump after locking
      this.device = 'mouse'; this.turn(e.movementX * 0.0021 * this.sensitivity, e.movementY * 0.0021 * this.sensitivity);
    });
    el.addEventListener('wheel', (e) => { if (this.enabled) { this.zoom += Math.sign(e.deltaY); e.preventDefault(); } }, { passive: false });
  }
  /** `y` is downward, before the visitor's wish to turn it round. */
  private turn(x: number, y: number): void { this.lookX += x; this.lookY += this.invertY ? -y : y; if (x || y) this.still = 0; }
  lock(): void { try { (this.el.requestPointerLock({ unadjustedMovement: true } as PointerLockOptions) as unknown as Promise<void> | undefined)?.catch?.(() => { void this.el.requestPointerLock(); }); } catch { void this.el.requestPointerLock?.(); } }
  unlock(): void { if (document.pointerLockElement) document.exitPointerLock(); }
  onAction(fn: (a: Action) => void): void { this.fns.push(fn); }
  onLockLost(fn: () => void): void { this.lockLost.push(fn); }
  fire(a: Action): void { for (const f of this.fns) f(a); }
  setEnabled(on: boolean): void { this.enabled = on; if (!on) { this.down.clear(); this.moveX = this.moveY = this.brake = 0; this.sprint = this.useHeld = this.near = this.button = this.jumpHeld = false; this.touch.x = this.touch.y = 0; this.touch.use = this.pad.hold = false; } }
  touchMove(x: number, y: number, sprint: boolean): void { this.touch.x = x; this.touch.y = y; this.touch.sprint = sprint; if (x || y) this.device = 'touch'; }
  touchLook(dx: number, dy: number): void { this.device = 'touch'; this.turn(dx * 0.0045 * this.sensitivity, dy * 0.0045 * this.sensitivity); }
  /** The finger is on the prompt: hold to aim. The prompt itself still sends `use` when it is tapped. */
  touchUse(on: boolean): void { this.touch.use = on; if (on) this.device = 'touch'; }
  /** A short buzz in the hands, where there is something to buzz. 0…1. */
  rumble(strong: number, weak = strong, ms = 90): void {
    if (this.device !== 'pad' || this.pad.id < 0) return; const v = (navigator.getGamepads?.()[this.pad.id] as (Gamepad & { vibrationActuator?: { playEffect(k: string, o: object): Promise<unknown> } }) | null)?.vibrationActuator; void v?.playEffect('dual-rumble', { duration: ms, strongMagnitude: Math.min(1, strong), weakMagnitude: Math.min(1, weak) }).catch(() => undefined);
  }

  private held(a: string, b: string): number { return this.down.has(a) || this.down.has(b) ? 1 : 0; }
  private gamepad(): Gamepad | null { const l = navigator.getGamepads?.(); if (l) for (const g of l) if (g && g.connected && g.mapping === 'standard') return g; return null; }
  poll(dt: number): void {
    this.still += dt; const g = this.enabled ? this.gamepad() : null, d = this.pad; d.x = d.y = 0; let trigger = 0;
    if (g) {
      d.id = g.index; const a = g.axes, b = g.buttons, l = Math.hypot(a[0], a[1]), r = Math.hypot(a[2], a[3]);
      if (l > DEAD) { const k = Math.min(1, (l - DEAD) / (0.94 - DEAD)) / l; d.x = a[0] * k; d.y = -a[1] * k; this.device = 'pad'; if (b[10]?.pressed) d.hold = true; } else d.hold = false; // press the stick once and keep running until it is let go
      d.sprint = d.hold || (b[7]?.value ?? 0) > 0.4; trigger = b[6]?.value ?? 0;
      if (r > DEAD) { // slow in the middle, quick at the rim, and quicker still when it is held there
        const m = Math.min(1, (r - DEAD) / (0.95 - DEAD)); d.full = m > 0.95 ? d.full + dt : 0; const v = Math.pow(m, 1.8) * (1 + 0.45 * Math.min(1, Math.max(0, d.full - 0.25) * 3)) * dt * this.sensitivity / r; this.device = 'pad'; this.turn(a[2] * v * 2.9, a[3] * v * 1.9);
      } else d.full = 0;
      for (const [i, act] of BUTTONS) { const v = !!b[i]?.pressed, was = !!d.last[i]; if (v !== was) { d.last[i] = v; if (v) { this.device = 'pad'; this.fire(act); } else if (act === 'names') this.fire('namesOff'); } }
    } else { d.id = -1; d.sprint = false; }
    if (!this.enabled) { this.moveX = this.moveY = this.brake = 0; this.sprint = this.useHeld = this.near = this.jumpHeld = false; return; }
    let x = this.held('KeyD', 'ArrowRight') - this.held('KeyA', 'ArrowLeft') + d.x + this.touch.x, y = this.held('KeyW', 'ArrowUp') - this.held('KeyS', 'ArrowDown') + d.y + this.touch.y;
    const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } this.moveX = x; this.moveY = y; this.sprint = this.held('ShiftLeft', 'ShiftRight') > 0 || this.touch.sprint || d.sprint; this.walk = this.walkToggle;
    this.jumpHeld = this.down.has('Space') || !!g?.buttons[0]?.pressed; this.useHeld = this.down.has('KeyE') || !!g?.buttons[2]?.pressed || this.touch.use; this.brake = Math.max(trigger, Math.max(0, -y)); this.near = this.button || !!g?.buttons[11]?.pressed;
  }
  /** Simulated keys for tests. */
  press(code: string, on: boolean): void { if (on) this.down.add(code); else this.down.delete(code); }
}
function typing(t: EventTarget | null): boolean { const e = t as HTMLElement | null; return !!e && (e.isContentEditable || /^(input|textarea|select)$/i.test(e.tagName ?? '')); }
