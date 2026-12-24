import type { QualityTier, Season, WeatherId } from '../core/types.ts';
import type { Play } from '../play/contracts.ts';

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

  /** Put the player on walkable ground near (x, z) in world units, facing `heading` degrees (0 north, 90 east). */
  teleport(x: number, z: number, heading?: number): void;

  /** Hour, season, weather and the speed of time. The SkySystem itself fits. */
  sky: SkyControl;

  /** In the campus in pictures (src/views/pictures.ts) any choice leads to the living one: the page starts again. */
  quality: { readonly tier: QualityTier; set(tier: QualityTier | 'auto'): void };

  /** PNG of the current view without the interface. */
  capture(): Promise<Blob>;

  /** The nearest thing within reach, or null. Asked about ten times a second, so keep it cheap. Signs that open a place are added by the interface. */
  interactable(): Interactable | null;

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

  /** Optional: the AudioSystem. */
  audio?: { play(sound: UiSound): void; setVolume(bus: AudioBus, value: number): void; /** The piece of music one hears just now; the menu names it. */ piece?(): { title: string; author: string; source: string } | null };
}

export interface Text { en: string; zh: string }
export interface AvatarOption { id: string; label: string | Text; /** Image URL (data URLs are fine) or something drawable. Upright, about 3:4. */ portrait: string | HTMLCanvasElement | ImageBitmap }
export interface SkyControl {
  /** Eastern clock, 0–24. */
  setTime(hour: number): void;
  setSeason(season: Season): void;
  /** Change over `seconds`. */
  setWeather(id: WeatherId, seconds: number): void;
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
export type UiSound = 'tick' | 'open' | 'close' | 'page' | 'select' | 'arrive' | 'shutter' | 'start';
export type { Action as UIAction } from '../player/input.ts';
