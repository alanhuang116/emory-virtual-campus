import type { Spot3 } from '../contracts.ts';

/** What the interface reads of the drone, in every frame. Live: nothing here is a copy. It is written so that whoever reads it needs no three.js. */
export interface Sight {
  readonly phase: 'off' | 'look' | 'walk' | 'seat' | 'launch' | 'fly' | 'home' | 'land'; /** The picture is the one from its lens. */ readonly lens: boolean; /** The iris closes, or is closed. */ readonly shut: boolean; /** Seconds since the picture came for the first time; −1 before. */ readonly boot: number;
  /** The visitor flies it, it does not fly by itself. */ readonly free: boolean; /** He looks at himself, and at the drone from there. */ readonly outside: boolean; /** Metres the ring of the laser has come, −1 when nothing is scanned; and from where. */ readonly scan: number; readonly origin: Spot3;
  readonly flight: { readonly pos: Spot3; readonly vel: Spot3; /** Radians: 0 north, positive to the right; up. */ readonly yaw: number; readonly pitch: number; readonly lean: { x: number; y: number }; readonly height: number; readonly zoom: number; readonly signal: number; readonly time: number; /** Metres to what stands round it: from ahead to the right in eight steps, above, below. */ readonly near: ArrayLike<number> };
  /** Where it is let go and comes back to; metres to there; metres per second of wind. */ readonly home: Spot3; readonly distance: number; readonly wind: number; /** No other house between the lens and this point of a house, which reaches `r` metres round it. */ sees(x: number, y: number, z: number, r: number): boolean; /** On the way home time runs so many times faster. */ readonly haste: number;
}
