/** So many seconds a full battery lasts at an even pace. A real one of this size flies some times as long: this one is for a look from above now and then, and not the way one gets about the campus. */
export const LASTS = 240;
/** So many metres from where it came down, as the crow flies, it is full again. */ export const AWAY = 150;
/** Seconds before it turns home by itself: when that is said for the first time, and from when on they are counted. */ export const SOON = 45, LAST = 10;
/** With less than this nobody lets it go; what the way home takes at least, in seconds; how fast it comes home, sideways and down. */ const READY = 0.3, SPARE = 12, ALONG = 22, SINKS = 12;

/**
 * The battery of the drone.  In the air it runs down, faster the harder the motors work.  A mark on its scale says what the way home will take, and moves up the further away one is; where the two meet, the drone turns home by itself.
 * In the bag it is charged on the way: whoever goes on to another part of the campus has a full one there, whoever stays has not.
 */
export class Battery {
  /** How full it is, 0 … 1; how much of that the way home takes. */ level = 1; need = SPARE / LASTS; /** Seconds until it turns home by itself. */ left = LASTS; /** 0: nothing to say; 1: soon; 2: the last seconds. */ stage: 0 | 1 | 2 = 0; /** It has turned home by itself. */ forced = false; /** It has to be charged before it flies again. */ spent = false;
  private from: { x: number; z: number } | null = null; private base = 1; private far = 0; private told = 0;
  /** It leaves the hand. */
  begins(): void { this.from = null; this.forced = false; this.stage = 0; this.told = 0; }
  /** A moment in the air: `speed` in metres per second, `rise` upwards, `scans` while the laser goes round; metres from home, and above it. Says what there is to be heard now: once that it is getting low, then every one of the last seconds, then that it is over. */
  flies(dt: number, speed: number, rise: number, scans: boolean, metres: number, up: number): 'low' | 'count' | 'empty' | null {
    this.level = Math.max(0, this.level - ((0.88 + 0.12 * Math.min(1, speed / 12) + 0.028 * Math.max(0, speed - 12) + 0.03 * Math.max(0, rise) + (scans ? 0.08 : 0)) * dt) / LASTS); this.need = (metres / ALONG + Math.max(0, up) / SINKS + SPARE) / LASTS; const l = (this.left = Math.max(0, (this.level - this.need) * LASTS)), was = this.stage;
    // Whoever flies back towards himself wins some seconds; the words do not come and go for that.
    this.stage = l < LAST || (was === 2 && l < LAST + 3) ? 2 : l < SOON || (was > 0 && l < SOON + 10) ? 1 : 0; if (l <= 0) return 'empty'; if (this.stage === 2) { const n = Math.ceil(l); if (was < 2) this.told = LAST + 1; if (n < this.told) { this.told = n; return 'count'; } return null; } return this.stage && !was ? 'low' : null;
  }
  /** On the way home, `dt` by the clock of the drone. */
  returns(dt: number): void { this.level = Math.max(0.01, this.level - dt / LASTS); this.need = Math.min(this.need, this.level); }
  /** It is down and put away, here. */
  lands(x: number, z: number): void { this.from = { x, z }; this.base = this.level; this.far = 0; this.spent = this.forced || this.level < READY; this.stage = 0; }
  /** In the bag, now and then: where its owner is. True when it has just been filled that had been empty. */
  charges(x: number, z: number): boolean { const f = this.from; if (!f) return false; this.far = Math.max(this.far, Math.hypot(x - f.x, z - f.z)); const k = Math.min(1, this.far / AWAY), was = this.spent; this.level = this.base + (1 - this.base) * k; if (k < 1) return false; this.from = null; this.spent = false; return was; }
  /** Metres to go until it is full. */ get togo(): number { return this.from ? Math.max(1, AWAY - this.far) : 0; }
}
