import type * as THREE from 'three';
import type { Shoe } from '../player/astride.ts';
import type { Room } from '../ui/glass.ts';
import type { Text } from '../ui/host.ts';
import type { Lens } from '../ui/lens.ts';

/**
 * The contracts between the parts of the game that make the campus answer when somebody touches it.
 * Design and reasons: docs/GAMEPLAY.md. Owner: main. Everybody codes against these types; nobody reaches into another module.
 *
 * World units everywhere: metres, X east, Y up, Z south. Headings in degrees, 0 north, 90 east.
 */

export interface Spot3 { x: number; y: number; z: number }

// ---- what the interface shows ---------------------------------------------------------------------------------------------------

export type MarkerKind = 'goal' | 'bike' | 'shuttle' | 'frisbee' | 'art';
/** Something in the neighbourhood that can be used, for the round map and the big map. The route goal alone also shows in the view. */
export interface Marker {
  id: string; kind: MarkerKind;
  /** The point the label hangs over: a little above a head, the top of a sculpture, two metres over a doorstep. */
  at: Spot3;
  name?: Text;
  /** Metres within which it shows on the round map. Defaults by kind. */
  mapped?: number;
}

/** A conversation on the screen: who speaks, what they say, and what the visitor can answer. */
export interface TalkView {
  /** Changes with every new line, so the interface knows when to redraw. */
  id: number; who: Text; /** "Student, Class of …" is a claim; "Student" is enough. */ role?: Text;
  line: Text;
  /** Empty: any key goes on. One to four answers otherwise; keys 1–4. */
  choices: { text: Text; /** Ends the talk. */ leave?: boolean }[];
  /** Numbers that stand above the line, as at the end of a game; `best`: better than ever before. */ figures?: readonly { label: Text; value: string; best?: boolean }[];
  /** Where the speaker's head is now, for the camera and the label. */
  at?: () => Spot3 | null;
  /** Said in passing: a subtitle that goes on by itself while the visitor keeps walking. No camera, movement keys do not skip it; E, Enter or a click does (`choose(0)`).
   *  Without it this is a conversation: the player is held and any key goes on. */
  aside?: boolean;
}

/** What the visitor rides, flies or plays: the keys for it, and for thumbs the buttons that stand where they otherwise run and jump. */
export interface Activity {
  id: 'bike' | 'frisbee' | 'shuttle' | 'drone' | 'guess' | 'darts' | 'trees' | 'bubbles'; hints: { key: string; /** The same on a controller, where it is not what this key is there otherwise. */ pad?: string; text: Text; /** This is how one stops: it stands out among the others. */ out?: true }[]; /** e.g. passes in a row, next stop */ value?: Text;
  /** From the least to the most important, which comes to lie under the thumb; `button` of the play hears when one is held and let go. */ thumbs?: readonly { id: string; icon: string; /** One or two words: it stands under the sign. */ text: Text; /** It works for as long as the finger is on it. */ hold?: boolean; /** The one that the whole game hangs on: larger, so that a thumb rests on it. */ big?: boolean; /** Now is the moment for it: it lights up. */ go?: true; /** This is how one stops: it stands out among the others. */ out?: true }[];
  board?: Board; /** `plain`: map, compass and names are of no use meanwhile and leave the glass. `blind`: he has to find out where he is with his own eyes, so there is no other way to them either. */ view?: 'plain' | 'blind';
  /** What he has to do at this moment (src/ui/cue.ts). The same object as long as nothing in it changed. */ cue?: Cue;
  /** He goes on walking about: the buttons for running and jumping stay below those of the game. */ afoot?: boolean; /** He stands and does not walk: a finger anywhere on the picture turns the view or aims, and no stick appears. */ still?: boolean;
}

/** A few numbers about what is being played, at the edge of the picture. The same object as long as nothing in it changed. */
export interface Board { /** What it is, or which round. */ title: Text; rows: readonly { label: Text; value: string; /** It has just changed for the better and lights up. */ hot?: boolean }[]; /** One short line: what he can do now. */ note?: Text }
/** The one thing there is to do now, large, in the middle below: a sign for the hand, one short sentence, and small letters for the rest. */
export interface Cue { /** Of the interface's own set. */ sign?: string; text: Text; line?: Text; /** Said where there is room for it. */ more?: Text; /** How it goes on, for whoever has keys; with thumbs there is a button for it. */ next?: { key: string; /** The same on a controller. */ pad?: string; text: Text }; /** Something has succeeded. */ good?: true }
/** The glass over the picture, for a game that draws on it with a `Glass` of its own (src/ui/glass.ts): how points of the world come to lie on it, what of it is free, and where the canvas goes. */
export interface Pane { readonly lens: Lens; readonly room: Room; put(canvas: HTMLElement): void }
/** The big map, on which a place has to be pointed out (src/ui/pinmap.ts). World and engine stand still meanwhile: whatever happens on it happens by its buttons. */
export interface PinMap {
  readonly title: Text; /** What he may do now. */ readonly note?: Text;
  /** Where his pin is: campus metres, x east, y north. The interface writes it; null at the beginning of a round. */ pin: { x: number; y: number } | null;
  /** This is his answer. */ answer(): void; /** Back to the campus, for another look. */ shut(): void;
  /** After his answer: where it was, how good it was, and what comes next. */ readonly result: { x: number; y: number; name: Text; line?: Text; figures: NonNullable<TalkView['figures']>; choices: readonly { text: Text; go(): void }[] } | null;
}
/** One of the things there are to do, for the page on which the visitor chooses. */
export interface Game { id: Activity['id']; /** Of the interface's own set. */ icon: string; name: Text; line: Text; /** What he has reached so far, where that can be counted. */ readonly best?: Text | null }

export interface Gesture { id: 'wave' | 'cheer' | 'clap' | 'point' | 'sit' | 'selfie' | 'drone' | 'games'; name: Text }

/**
 * Implemented by the gameplay module, handed to the interface as `UIHost.play`. Reading is free: nothing here allocates unless `version` moved.
 * There are no tasks and no collections: the campus is there to be explored freely, and nothing ever asks the visitor to do something. Small games wait on a page of their own until he opens it.
 */
export interface Play {
  /** Moves whenever markers' identity, the talk or the activity changed. Positions of markers may change without it. */
  readonly version: number;
  markers(): readonly Marker[];
  talk(): TalkView | null; choose(i: number): void;
  gestures(): readonly Gesture[]; gesture(id: Gesture['id']): void;
  /** What the player is riding or playing, for the key hints at the edge of the screen; null while on foot. */
  activity(): Activity | null;
  /** Names of the places and works in the picture, for the caption of a photo. Called by photo mode after the shutter; `frame` is the part of the view inside the chosen format. */
  photographed(frame?: { w: number; h: number }): { names: Text[] } | null;
  /** One of the buttons of `activity().thumbs`, held or let go. */ button?(id: string, down: boolean): void; /** The visitor has asked for one of the things there are to do. */ start?(id: Activity['id']): void; /** What there is to do. */ games?(): readonly Game[];
  /** Whatever a game draws over the picture itself: a scale, a sight, a circle that closes. Called in every frame; false: there is nothing. */ paint?(p: Pane, dt: number): boolean;
  /** The big map is wanted, so that a place can be pointed out on it. */ pinmap?(): PinMap | null;
  /** The G key: gets off whatever the visitor is riding or playing and returns true. false: nothing was going on, the interface ends its own route. */
  quit(): boolean;
}

// ---- hands that hold and work something ------------------------------------------------------------------------------------------

export type Trio = [number, number, number];
/** Where a hand belongs while it holds, touches or works a thing; written by whoever has planned the movement, read in every frame. */
export interface Grasp {
  /** What the numbers count from. The body: its feet, or the ground under whoever sits on it. Chest and head: that joint, wherever it is now, without its own turns, so that a thing held before the chest does not nod with every breath.
   *  For these left, up and forward, in metres of somebody of ordinary size. The world: east, up and south. */
  from: 'body' | 'chest' | 'head' | 'world';
  /** The middle of the palm, the way the fingers point, and where the palm looks. */ at: Trio; fingers: Trio; palm: Trio;
  /** The way the elbow gives; without it it stays where the movement of the body has it. */ elbow?: Trio;
  /** Thumb, index finger and the other three: 0 stretched … 1 closed. */ curl?: Trio;
  /** The tip of the thumb on a point of the thing: a stick, a button. */ thumb?: Trio;
  /** 0 … 1: how much of the arm this has taken from the movement of the body. */ w?: number;
  /** Radians: the shoulder raised with the collar bone, as every arm does it that goes up. */ girdle?: number;
  /** 0 … 1: so much of what the arm is turned about its own length in the shoulder, and the hand on the forearm, the elbow takes over: skin and sleeve are not wrung there like a cloth. */ spread?: number;
}
/** What a figure does with a thing that is no part of it. One live object: whoever gave it changes the numbers, the body follows in the same frame. It comes in within a quarter of a second and goes again as softly. */
export interface Handling {
  left?: Grasp | null; right?: Grasp | null; /** 0 … 1 of all of it. */ w?: number;
  /** Radians: the back bent forward, turned to the left, leaning to the left. */ lean?: number; twist?: number; side?: number;
  /** The head besides what it looks at: down, to the left, tilted; and the point the eyes are on. */ head?: Trio; gaze?: Spot3 | null;
  /** On his own feet: how the hips are moved (left, up, forward), as in crouching, and each foot from where it stood: left x, z, right x, z. */ shift?: Trio; feet?: [number, number, number, number]; /** How far each foot is lifted on its way, left and right, metres. */ step?: [number, number]; /** Radians its heel has come off the ground, over the ball of the foot. */ heel?: [number, number];
  /** Smile, eyebrows, open mouth, 0 … 1. */ face?: Trio;
}

// ---- people with a part to play -------------------------------------------------------------------------------------------------

export type Move = 'wave' | 'point' | 'nod' | 'shake' | 'shrug' | 'laugh' | 'clap' | 'cheer' | 'throw' | 'catch' | 'selfie';
export interface MoveOptions {
  /** Seconds until the thing arrives at `at`, so that the hands meet it on time (catch; default 0.6). */ in?: number;
  /** Called the instant the disc leaves the hand (throw) or arrives in it (catch); the promise resolves only after the follow-through. */ moment?: () => void;
  /** For a throw: read every frame; while it returns true the arm stays drawn back. */ hold?: () => boolean;
}
export type Role = 'student' | 'faculty' | 'staff' | 'visitor';
/** Somebody who has been given a part: never recycled, never changed for another face (unless the visitor chooses a season for which they have nothing to wear), and found again where they were left. */
export interface Actor {
  readonly id: string; readonly alive: boolean; readonly role?: Role; /** Which of the recorded voices suits them. */ readonly voice?: 'f' | 'm';
  /** Feet; head() is at eye height, also when seated. Both are live objects, not copies. */
  readonly position: THREE.Vector3; head(out: THREE.Vector3): THREE.Vector3; readonly heading: number;
  /** Lips, gestures and glances for as long as the line takes to say. Text and subtitles are the caller's business. */
  speak(seconds: number, /** How loud the voice is that is really heard, 0 … 1: the lips go with it. */ level?: () => number): void;
  /** `at`: what to point or throw at. Resolves when the movement is over; a new move replaces the old one. */
  move(m: Move, at?: Spot3, o?: MoveOptions): Promise<void>;
  /** A hand in world space: origin in the palm where a thing is held, +Y along the fingers, +Z out of the palm. */
  hand(side: 'left' | 'right', out: THREE.Matrix4): THREE.Matrix4;
  /** The hands belong to a thing until this is called with null. */
  use?(h: Handling | null): void;
  /** Along the walkways when it is far, straight when it is near. Resolves true on arrival, false when something else was asked meanwhile. */
  goTo(x: number, z: number, o?: { speed?: number; heading?: number }): Promise<boolean>;
  face(to: 'player' | Spot3 | null): void;
  sit(seat: { x: number; y: number; z: number; heading: number } | 'lawn' | null): void;
  /** On a seat that moves, as in the shuttle: a live object, read every frame. `helm`: the steering wheel in the driver's hands. */
  ride?(seat: { x: number; y: number; z: number; heading: number } | null, helm?: { x: number; y: number; z: number; rim: number; lean: number; turn: number }): void;
  release(): void;
}
export interface CastSpec { id: string; x: number; z: number; heading?: number; role?: Role; /** One of people.json, to give a part always the same face. */ person?: string; pose?: 'stand' | 'sit' | 'lawn'; bag?: boolean; /** Clothes for sport, warm or light as the day is; otherwise what one goes about the campus in. */ wear?: 'sport' }

/** Implemented by the crowd. */
export interface Stage {
  cast(spec: CastSpec): Actor;
  /** What somebody of the crowd is doing and who is with them, themselves first. Ask before `hire`; null when they are gone. */
  about(id: number): { doing: 'walk' | 'run' | 'stand' | 'sit' | 'lawn'; phone: boolean; with: readonly number[]; /** Which of people.json it is. */ who?: string } | null;
  /** Give somebody who is already here a part; null when they are gone. They stay in their group and on their seat, and carry on where they were after `release`. */
  hire(id: number): Actor | null;
  /** The people around react for themselves: look up, wave back, step aside for a bicycle. */
  noticed(what: 'wave' | 'cheer' | 'bell' | 'frisbee' | 'fall', at: Spot3): void;
  /** Nobody of the crowd sits down or stands about within r of this point: a game is on. r = 0 ends it. */
  keepFree?(x: number, z: number, r: number): void;
}

// ---- the player's own body --------------------------------------------------------------------------------------------------------

/** The avatar's extra abilities; optional, because the controller also works with a plain figure. */
export interface AvatarMoves {
  move(m: Move, at?: Spot3, o?: MoveOptions): Promise<void>;
  /**
   * The avatar's object gets the bicycle's own transform, lean included: origin on the ground, facing +Z, its left is +X. All positions are in that frame.
   * `b` is read again on every call, so it may be one live object; `bars` = [left, right] grips as they are now, after steering; `stance` = metres from the middle
   * plane to the centre of a pedal. `now.crank` is the rotation.x of the cranks object: 0 = right pedal straight ahead, growing while riding forward. Call before `update`
   * in the same frame, with PlayerState.mode 'ride' (a foot goes down below 0.4 m/s). null: off the bicycle.
   */
  ride(b: { seat: THREE.Vector3; bars: [THREE.Vector3, THREE.Vector3]; crank: THREE.Vector3; crankLength: number; stance: number } | null, now?: { crank: number; lean: number; steer: number; coasting: boolean; /** Left and right shoe on the ground beside it (src/player/astride.ts). */ feet?: readonly [Shoe, Shoe] }): void;
  /** World transform of a hand, for a disc or a phone; same frame as `Actor.hand`. */
  hand(side: 'left' | 'right', out: THREE.Matrix4): THREE.Matrix4;
  /** The hands belong to a thing until this is called with null. */
  use(h: Handling | null): void;
  /** What a `Grasp` counts from, as it stands in the world after the last `update`: for things that hang on the figure as a whole and not on one hand. */
  frame(of: 'body' | 'chest' | 'head', out: THREE.Matrix4): THREE.Matrix4;
}

/** What the rest of the game may ask of the player. Implemented by PlayerSystem. */
export interface PlayerControl {
  /** Turn the view gently to something and keep it in frame until the visitor looks elsewhere. null: let go. Instant with reduced motion. */
  attend(at: (() => Spot3 | null) | null): void;
  /** Stand still and ignore the movement keys, as in a conversation. Looking stays possible; a firm push on a movement key calls `onLeave`. */
  hold(on: boolean, onLeave?: () => void): void;
  gesture(m: Move, at?: Spot3, o?: MoveOptions): Promise<void>;
  /** Put something into the hand; null takes it away. */
  carry(o: THREE.Object3D | null, side?: 'left' | 'right'): void;
  /** Both hands, the back and the eyes follow a plan of somebody else's until this is called with null. */
  use(h: Handling | null): void;
  /** On a seat, or on the ground where he stands; `heading`: he turns that way first. */
  sit(s: { x: number; y: number; z: number; heading: number } | 'lawn', heading?: number): void; stand(): void;
  teleport(x: number, z: number, heading?: number): void;
}

// ---- things that can be used ------------------------------------------------------------------------------------------------------

/** One thing in reach. Collected by `InteractSystem`; the nearest one in front of the player wins. */
export interface Usable { x: number; y: number; z: number; /** Metres. */ reach: number; /** Subtracted from the score: important things win. */ weight?: number; /** So near it is offered whichever way he looks, metres; 0.6 without it. */ beside?: number; label(): Text | null; use(): void }

/** Positions that the props know and the game needs. `heading` is where the thing faces. */
export interface PropSpots {
  /** Loose bicycles in the racks that may be ridden. `take` hides the parked one and gives it back when it is returned. */
  bikes(): readonly { x: number; y: number; z: number; heading: number; colour: number; take(): void; put(): void }[];
  /** Anything with a story: sculptures, monuments, notice boards, blue-light phones, repair stands. `id` matches data/content. */
  sights(): readonly { id: string; kind: 'art' | 'board' | 'phone' | 'repair' | 'monument' | 'directory' | 'shelter'; x: number; y: number; z: number; heading: number; height: number }[];
  /** A bicycle to ride: frame, wheels, bars, cranks and pedals as separate parts whose origins are their axles. Origin on the ground under the middle, facing +Z, left is +X.
   *  Cranks at rest (rotation.x = 0): right pedal straight ahead, left pedal behind. */
  bicycle(colour: number): Bicycle;
  /** The campus shuttle with a cabin one can look out of. */
  shuttle(): Shuttle;
  disc(): THREE.Object3D;
}
export interface Bicycle { object: THREE.Object3D; wheels: [front: THREE.Object3D, rear: THREE.Object3D]; steering: THREE.Object3D; cranks: THREE.Object3D; pedals: [THREE.Object3D, THREE.Object3D]; wheelRadius: number; wheelbase: number; seat: THREE.Vector3; bars: [THREE.Vector3, THREE.Vector3]; crank: THREE.Vector3; crankLength: number; stance: number }
export interface Shuttle { object: THREE.Object3D; wheels: THREE.Object3D[]; steered: THREE.Object3D[]; wheelRadius: number; /** Along the vehicle: metres from the origin (rear axle) to the front axle. */ wheelbase: number; doors: THREE.Object3D[]; /** 0 closed … 1 open. */ setDoors(open: number): void; /** Eye positions for passengers, own frame, with the heading each seat faces. */ seats: { eye: THREE.Vector3; heading: number }[]; setLights(on: boolean): void }

// ---- content ----------------------------------------------------------------------------------------------------------------------

/** data/content/art.json: outdoor works and monuments. x east, y north in campus metres. */
export interface ArtEntry { id: string; title: Text; artist?: string; year?: string; material?: Text; about: Text; x: number; y: number; sources: { label: string; url: string }[] }
