import type { GameContext } from '../core/types.ts';
import type { Activity } from '../play/contracts.ts';
import type { Arrival } from './arrival.ts';
import type { Cartographer } from './cartography.ts';
import type { Content, Place } from './content.ts';
import type { Atlas, Spot } from './geo.ts';
import type { WalkGraph } from './graph.ts';
import type { Lifted } from './dive.ts';
import type { Guide, Target } from './guide.ts';
import type { UIHost, UiSound } from './host.ts';
import type { Live } from './live.ts';
import type { Settings } from './store.ts';

export type PageId = 'map' | 'visit' | 'games' | 'settings' | 'help' | 'credits';

/** What the pages may ask of the interface as a whole. Implemented by UISystem. */
export interface App {
  readonly host: UIHost; readonly ctx: GameContext | null; readonly content: Content;
  readonly atlas: Atlas | null; readonly carto: Cartographer | null; readonly graph: WalkGraph | null; readonly guide: Guide;
  /** The hour and the weather of Atlanta. */ readonly live: Live; /** Has him follow them, or not any more. */ follow(on: boolean): void;
  readonly settings: Settings; readonly reduced: boolean; readonly touch: boolean; /** The campus in pictures, not the living one (src/views/pictures.ts); `living`: there would be one as well. */ readonly pictures: boolean; readonly living: boolean; /** Nothing to be heard: the pictures over a slow line. */ readonly silent: boolean;
  /** True once the visitor has walked; before that there is no "here". */
  readonly started: boolean;
  /** Places the visitor has been to, for a small tick on the map. */
  readonly been: ReadonlySet<string>;
  place(id: string): Place | null;
  save(change: (s: Settings) => void): void;
  /** `arg`: a place or work of art, or `walk:` and the id of a walk. */
  openPage(id: PageId, arg?: string): void; openPlace(id: string): void; close(): void;
  /** Where the way to a place ends: two steps before the door that is nearest on foot from `from` (default: from the visitor), or the place's own point when no door is known. */
  goal(to: Spot, from?: { x: number; z: number }): Target;
  /** Show the way to a place and return to the campus; `walk` also moves the player. */
  guideTo(to: Spot, walk?: boolean): void;
  /** Set the player down in front of it. */
  goTo(to: Spot): void;
  /** Set him down at this very spot (arrival.ts). */
  travel(to: Arrival, id?: string): void;
  /** Back to the campus, and there he begins with one of the things there are to do. */
  play(id: Activity['id']): void;
  /** Out of the one that is going on, and back to the campus. */
  quits(): void;
  /** The game has changed what the big map is wanted for (pinmap.ts), or does not want it any more. */
  pinned(): void;
  /** What people call the ground at this spot; campus metres. */
  spotName(x: number, y: number): string;
  /** Show the way from stop to stop; `there` begins at the first one instead of from here. */
  startWalk(id: string, there: boolean): void;
  sound(s: UiSound): void; toast(text: string): void;
}

/** One page of the guidebook. Built when opened, thrown away when closed. */
export interface Page {
  el: HTMLElement; dispose?: () => void;
  /** Keys pressed while nothing on the page has the focus. */
  key?: (e: KeyboardEvent) => void;
  /** Return true when Escape was used up inside the page. */
  back?: () => boolean;
  /** Draw again, because the map has become richer (relief, trees). */
  paint?: () => void;
  /** The painted map, for the way down to a place; the page goes afterwards. */
  lift?: () => Lifted | null;
  /** Argument that would reopen the page as it is now (used when the language changes). */
  state?: () => string | undefined;
}
