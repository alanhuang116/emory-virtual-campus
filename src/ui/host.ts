import type { Air, QualityTier, Season, WeatherId } from '../core/types.ts';
import type { Play } from '../play/contracts.ts';
import type { Sight } from '../play/drone/sight.ts';

/**
 * What the interface needs from the rest of the game. Main implements this once and passes it to `new UISystem(host)`.
 *
 * Mounting:
 * ```ts
 * const ui = new UISystem(host); ui.mount(document.body);            // the start page appears at once, before any system exists
 * assets.onProgress((done, total) => ui.setProgress(done, total));
 * await ui.init(engine.ctx);                                          // host.play = …; engine.add(ui)
 * // … init the other systems, build the world, start the slow camera flight …
 * ui.ready();                                                         // the living campus is behind the page, and whoever is inside its picture already goes on walking there
 * input.onAction((a) => ui.action(a)); input.onLockLost(() => ui.lockLost());
 * events.on('ui:mode', ({ mode }) => { input.setEnabled(mode === 'play'); if (mode === 'play') input.lock(); else input.unlock(); });
 * ```
 * Modes: `menu` start and pause pages; `map` an opaque full-screen page (nothing of the 3D view is visible, `setPaused(true)` is called);
 * `panel` the view stays visible and running beside a sheet; `photo` free camera; `play` everything belongs to the player.
 */
export interface UIHost {
  /** Avatars for the start screen. May be asynchronous; called once the interface is ready. */
  avatars(): AvatarOption[] | Promise<AvatarOption[]>;
  setAvatar(id: string): void;

  /** Put the player on walkable ground near (x, z) in world units, facing `heading` degrees (0 north, 90 east); `y`: on the floor at about this height, where there are several. */
  teleport(x: number, z: number, heading?: number, y?: number): void;
  /** Optional: the place where somebody comes to stand who has pointed at the map; null: there is none, undefined: nobody knows yet. */
  land?(w: Landing): Landed | null | undefined;
  /**
   * Optional: like `teleport`, but he comes down there from high above. `look` is asked in every frame what the map shows at that moment, and the lens looks straight down on just that until `down` is called: so a map that lies over
   * the campus can fade away in the meantime. `roof`: how high the house reaches that stands over a spot (world units), −Infinity where none does: the lens goes round it. Null: not now.
   */
  fly?(x: number, z: number, heading: number | undefined, y: number | undefined, look: () => Above, roof: (x: number, z: number) => number): Flight | null;
  /** Optional: where the walkable campus ends, x and z from, x and z to. */
  readonly bounds?: readonly [number, number, number, number];

  /** Hour, season, weather and the speed of time. The SkySystem itself fits. */
  sky: SkyControl;

  /** In the campus in pictures (src/views/pictures.ts) any choice leads to the living one: the page starts again. */
  quality: { readonly tier: QualityTier; set(tier: QualityTier | 'auto'): void };

  /** PNG of the current view without the interface. */
  capture(): Promise<Blob>;

  /** The nearest thing within reach, or null. Asked about ten times a second, so keep it cheap. Signs that open a place are added by the interface. */
  interactable(): Interactable | null;
  /** The key for all this belongs to a game now, and neither a sign nor the house ahead answers to it. */
  readonly taken?: boolean;

  /** Stop simulation and rendering while an opaque page covers the view. */
  setPaused(on: boolean): void;

  /** Player preferences, written when settings change, and the touch pad. `Input` plus a field-of-view setter fits. */
  controls: {
    sensitivity: number; invertY: boolean; fov: number;
    /** −1…1 each; `sprint` when the stick is pushed past its rim. */
    touchMove(x: number, y: number, sprint: boolean): void;
    /** Pixels moved. */
    touchLook(dx: number, dy: number): void;
    jump(): void;
    /** Optional: the bell of the bicycle, a button on touch screens. */
    bell?(): void;
    /** Optional: from the first person to the third and back, a button on touch screens. */
    view?(): void;
    /** Optional: the finger is on the prompt (hold to aim a throw). A tap still sends `use`. */
    touchUse?(on: boolean): void;
    /** Optional, for thumbs: button held or let go; the finger that turned the view has left; factor between two fingers; keep walking (or running) without a finger. */
    touchJump?(on: boolean): void; touchLookEnd?(): void; touchPinch?(k: number): void; touchLock?(on: boolean, sprint?: boolean): void; readonly going?: boolean;
    /** Optional: the mouse belongs to the view again, after a press on a button that stands in it. */
    lock?(): void;
    /** Optional: a short buzz in the hands, 0…1 each, for so many ms. */
    rumble?(strong: number, weak: number, ms: number): void;
    /** What was touched last. */
    readonly device?: 'mouse' | 'pad' | 'touch';
    /** Shares of the picture's height that the panel of a conversation covers from above and from below (0…1): the face stands clear between them. 0, 0 when it closes. */
    frame?(above: number, below: number): void;
  };

  /** Photo mode: a free camera that starts where the player looks. `fov` in degrees. */
  photo: { enter(): void; exit(): void; fov: number };

  /** Optional: walk the player along [x, z, x, z, …]; null stops. Without it the "Walk me there" button is not shown. */
  autopilot?(path: Float32Array | null): void;

  /** Optional: markers, conversations, gestures, activities (docs/GAMEPLAY.md). The interface is complete without it. */
  play?: Play;

  /** Optional: the drone, live. Without it nothing is shown of it. */
  readonly drone?: Sight | undefined;

  /** Optional: the AudioSystem. */
  audio?: { play(sound: UiSound): void; setVolume(bus: AudioBus, value: number): void; /** The piece of music one hears just now; the menu names it. */ piece?(): { title: string; author: string; source: string } | null };
}

/** What a map shows of the campus: the middle of the window (world units), metres from its upper to its lower edge, and what is up there (radians, 0 north, positive to the right). */
export interface Above { x: number; z: number; metres: number; yaw: number }
export interface Flight {
  /** What of the campus the window shows in this frame. `steep` 1: from straight above, as a map does; 0: no longer so. */ readonly lens: Readonly<Above> & { readonly steep: number };
  /** The place lies there and has been drawn: from now on it can be seen. */ readonly ready: boolean; /** He has landed, or something else has come in between. */ readonly over: boolean;
  /** He has pressed something meanwhile, and does not want to wait. */ readonly hasty: boolean;
  /** The lens comes down by itself. */ down(): void; /** Faster. */ hurry(): void; /** At once: he stands there. */ end(): void;
}
/** What is asked of a place where somebody is set down. World units. */
export interface Landing {
  x: number; z: number; /** On the floor at about this height, where there are several. */ y?: number; /** Metres that it may lie away from there. */ reach: number; /** What the map knows of it: not on a street, not in a house. */ fits?: (x: number, z: number) => boolean;
  /** Points of the walkways round there, x and z: he has to get to one of them. */ ways: ArrayLike<number>; /** What there is to see from there: radians (0 north, positive to the right), and how much it is worth. */ sights: readonly (readonly [number, number])[]; /** What he is to look at, if that is certain: x and z. */ at?: readonly [number, number]; /** It is a small thing: he stands a little turned, or he would hide it. */ beside?: boolean;
}
export interface Landed { x: number; y: number; z: number; /** Degrees. */ heading: number; /** How good a place it is, 0 to 1. */ good: number }
export interface Text { en: string; zh: string }
export interface AvatarOption { id: string; label: string | Text; /** Image URL (data URLs are fine) or something drawable. Upright, about 3:4. */ portrait: string | HTMLCanvasElement | ImageBitmap }
export interface SkyControl {
  /** Eastern clock, 0–24. */
  setTime(hour: number): void;
  setSeason(season: Season): void;
  /** Day of the year, 1–365. */
  setDay(day: number): void;
  /** Change over `seconds`. `air`: how it really is today. */
  setWeather(id: WeatherId, seconds: number, air?: Air): void;
  /** Campus seconds per real second: 0 stands still, 1 is real time, 60 is an hour a minute. */
  timeScale: number;
}
export interface Interactable {
  /** Chooses the wording: Sit, Stand up, Say hello, Read about … Anything else needs a `label`. */
  kind: 'sit' | 'stand' | 'talk' | 'read' | 'use';
  /** With `read`. */
  placeId?: string;
  label?: Text;
  use(): void;
}
export type AudioBus = 'master' | 'nature' | 'people' | 'steps' | 'ui' | 'music';
export type UiSound = 'tick' | 'open' | 'close' | 'page' | 'select' | 'arrive' | 'shutter' | 'start' | 'dive';
export type { Action as UIAction } from '../player/input.ts';
