import type { Text } from '../../../ui/host.ts';
import { height } from '../../../ui/i18n.ts';
import type { Activity } from '../../contracts.ts';
import { EXIT } from '../../exit.ts';
import type { Why } from './survey.ts';

const T = (en: string, zh: string): Text => ({ en, zh });
/** The visitor counts in feet (his own setting, src/ui/i18n.ts). */
export const feet = (): boolean => /ft|英尺/.test(height(10));
/** A length in words. */
export const metres = (m: number, digits: number, zh?: boolean): string => { const f = feet(), n = (f ? m * 3.28084 : m).toFixed(digits), c = zh ?? /[米尺]/.test(height(10)); return `${n} ${f ? (c ? '英尺' : 'ft') : c ? '米' : 'm'}`; };
/** One after the other. */
export const both = (a: Text, b: Text): Text => T(`${a.en} ${b.en}`, a.zh + b.zh);

export const NAME = T('How tall is this tree?', '测树员');
/** Keys and buttons. The first five stand in the black beside the eyepiece as long as it is before his eye. */
export const MEASURE = T('measure', '测'), REDO = T('start this tree over', '这棵重新测'), LET_GO = T('let go to lower it', '松开就放下'), PRESS = T('press again to lower it', '再按一下就放下'), SPACE = T('Space', '空格'), MOUSE = T('Mouse', '鼠标');
export const KEYS_DOWN: Activity['hints'] = [{ key: 'key.mouse', pad: 'RT', text: T('Hold the button: to your eye', '按住左键，举到眼前') }, EXIT]; /** With the instrument at his eye, where its own picture names the keys, and while the numbers of a tree are on the screen. */ export const KEYS_SHOWN: Activity['hints'] = [EXIT];
const UP = { id: 'up', icon: 'measure', text: T('Raise', '举起') }, DOWN = { id: 'down', icon: 'down', text: T('Lower', '放下') }, FIRE = { id: 'fire', icon: 'locate', text: T('Measure', '测'), hold: true }, AGAIN_ = { id: 'redo', icon: 'undo', text: T('Redo', '重来') };
/** Buttons: walking about; at the eye before the first number, after it, and when all is read. */
export const THUMBS_DOWN: Activity['thumbs'] = [UP], THUMBS_FIRST: Activity['thumbs'] = [DOWN, FIRE], THUMBS_UP: Activity['thumbs'] = [AGAIN_, DOWN, FIRE], THUMBS_DONE: Activity['thumbs'] = [AGAIN_, { ...FIRE, text: T('Top again', '重测树顶') }, { id: 'down', icon: 'check', text: T('Result', '看结果') }];
/** On the board. */
export const TREE = T('Trees', '棵树'), MEAN = T('Off by', '平均误差'), WALK = T('Pick a tree and step well back, until you see all of it.', '挑一棵树，退远些，要看得见整棵树。'), NEXT = T('On to another tree, near or far. Tall ones need more room.', '再挑一棵。树越高，要退得越远。');

/** In the eyepiece: what to aim at now. */
export const AIM: readonly Text[] = [T('Aim at the trunk and measure', '瞄准树干，测一下'), T('Now the foot, where the trunk meets the ground', '再瞄树根，树干进土的地方'), T('Now the very top, the highest twig', '最后瞄树顶，最高的那根枝'), T('Done. Lower it for the result, or take the top again', '好了。放下看结果，也可以再测一次树顶')];
/** The second look, when something stands before the foot. */
export const LOWEST = T('Now the foot: the lowest you see of the trunk', '再瞄树根：树干看得见的最低处');
/** What was read: the word beside the number. */
export const READ: readonly Text[] = [T('distance', '水平距离'), T('foot', '树根'), T('top', '树顶'), T('height', '树高')];
/** From here the crown hides its own top. */
export const BACK = (n: string): Text => T(`Too close: the crown hides its own top. ${n} would be better`, `离得太近，树冠挡住了真正的顶，退到 ${n}更准`);
/** There is no good place to measure it from: too broad for its height. */
export const BROAD = T('A broad, flat crown: from here you see its edge, not its top. The farther back, the better', '树冠又宽又平，从这里看到的是它的边，不是顶，退得越远越准');
/** From here one does not see what has to be aimed at. */
export const HIDES: Readonly<Record<'wall' | 'wood' | 'foot', Text>> = { foot: T('From here its foot is hidden. Walk round a little for a better view', '从这里看不见树根，前面有东西挡着，绕一绕会更准'), wall: T('From here a building hides its top. Try another side', '从这里看，树顶被房子挡住了，换个方向试试'), wood: T('Its top runs into the tree beside it. Another side is easier, or another tree', '它的树顶和旁边的树混在一起了，换个方向，或者换一棵') };
/** Why there is no number. */
export const NONE: Readonly<Record<Why, Text>> = {
  sky: T('Nothing there to send the light back', '前面什么也没有，激光回不来'), wall: T('Not a tree: something else sent the light back', '那不是树，激光被别的东西挡回来了'), ground: T('That was the ground', '打在地面上了'), leaves: T('Those are leaves. Lower, at the trunk', '那是树叶。往下，瞄准树干'), veiled: T('Leaves hang before it. Find a gap, or try from another side', '树叶挡在前面，找个空当，或者换个方向'), post: T('That is a post, not a tree', '那是根杆子，不是树'), person: T('Somebody is in the way. Aim past them, or wait a little', '有人挡在前面，瞄旁边一点，或者等人走开'),
  far: T('Too far for the laser. Walk up a little', '太远了，激光够不着，走近一点'), fog: T('The fog swallows the light. Get closer', '雾太浓，激光走不了那么远，走近一点'), near: T('Too close. Step back', '太近了，往后退退'),
  outside: T('That one stands outside the campus. Choose another', '那棵在校园外面，换一棵近的'), small: T('For one so small a tape will do. Six metres at least', '这么矮，拿尺子量就行，换一棵六米以上的'), young: T('It was not there yet when the aircraft came, so nothing to compare with. Choose another', '2018 年飞机来测的时候还没有它，没法比，换一棵'), again: T('You have done this one. Choose another', '这棵量过了，换一棵'),
  beside: T('That is not the foot of your tree', '那不是这棵树的树根'), above: T('The foot is lower down', '还没到树根，再往下'), over: T('That is the sky. The top is a little lower', '那是天空，树顶在下面一点'), under: T('Higher. The tree goes on', '再往上，树还没到头'), aside: T('Those leaves belong to another tree', '那是旁边那棵树的枝叶'), hidden: T('A building is in the way', '被房子挡住了'),
};
/** In winter most of them have no leaves. */
export const BARE: Readonly<Partial<Record<Why, Text>>> = { leaves: T('Those are twigs. Lower, at the trunk', '那是枝条。往下，瞄准树干'), aside: T('Those twigs belong to another tree', '那是旁边那棵树的枝条') };
export const MOVED = T('You have moved. Begin again with the trunk', '你走动过了，从树干重新开始');

/** The result of one tree. */
/** Beside the rod. */ export const YOU = T('You', '你'), THEN = T('2018', '2018 年');
export const YOURS = T('You', '你量的'), LASER = T('Survey 2018', '2018 年航测'), OFF = T('Off by', '相差'), ON = T('Next tree', '下一棵'), SUM = T('See the total', '看总成绩');
/** Where the difference comes from, when it is a large one. */
export type Cause = 'near' | 'flat' | 'high' | 'beside' | 'short' | 'foot' | 'bank' | 'fine';
export const WHENCE: Readonly<Record<Cause, (near: number, lost: number) => Text>> = {
  near: (m) => T(`The highest twig you saw hangs ${metres(m, 1, false)} nearer to you than the real top, so it looks higher. From farther back the two come together.`, `你看到的最高处，是朝你这边伸的枝条，比真正的树顶近了 ${metres(m, 1, true)}，所以显得更高。退远一点，两者就对上了。`),
  flat: () => T('A broad crown with a flat top is hard for everybody: what you see from below is its edge.', '树冠又宽又平的树谁都难量：从下面看到的是它的边，不是它的顶。'),
  high: () => T('Your aim was a little over the top. At this distance a tenth of a degree counts.', '树顶瞄高了一点。离得远，差十分之一度都算数。'),
  beside: () => T('The twig you aimed at belongs to the next tree: their crowns run into each other. From another side you can tell them apart.', '你瞄的那根枝是旁边那棵树的，两棵的树冠连在一起了。换个方向看，就分得开。'),
  short: () => T('There was a little more tree above your cross.', '十字线上面还有一小截树没算进去。'),
  foot: () => T('The foot went wrong: begin where the trunk meets the ground, not at the grass in front.', '差在树根：要瞄树干进土的地方，不是它前面的草。'),
  bank: (_, m) => T(`From where you stood its foot was hidden: ${metres(m, 1, false)} of the trunk did not count. From another side you see all of it.`, `你站的地方看不见树根，被前面的东西挡住了 ${metres(m, 1, true)}，这一截没算进去。换个方向，就能看全。`),
  fine: () => T('', ''),
};

/** All five. */
export const AVERAGE = T('Off by on average', '平均误差'), BEST = T('Best one', '最准的一棵'), TALLEST = T('Tallest', '最高的一棵'), AGAIN = T('Five more trees', '再量五棵'), ENOUGH = EXIT.text;
/** What is said to all five, up to so many percent. The ten percent: National Core Field Guide 9.5 of the Forest Service, appendix 7, "total length" (data/content/trees.json, source `fia`). */
export const TOTAL: readonly (readonly [number, Text])[] = [
  [2, T('When the Forest Service surveys the woods of the nation, a height within ten percent will pass. You are far inside that.', '美国林务局清查全国的森林，树高误差在 10% 以内就算合格。你可比这准多了。')],
  [4, T('Good work. The rest is wind, twigs and a hand that breathes.', '活儿不错。剩下那点误差，是风、枝条和你的呼吸。')],
];
/** And where most of it came from, when it was more. */
export const MOSTLY: Readonly<Record<Cause, Text>> = {
  near: T('Most of it comes from standing too close: the crown hides its real top, and what you see hangs nearer to you. One and a half to two tree heights away is a good place.', '误差多半来自站得太近：树冠挡住了真正的顶，你看到的是朝你伸过来的枝条。退到树高的一倍半到两倍，就好多了。'),
  flat: T('Broad, flat crowns made it hard: from below one sees their edge, not their top. Foresters know this error, too.', '树冠又宽又平的不好量：从下面看到的是边，不是顶。这种误差，林业上的人也躲不掉。'),
  high: T('Most of it comes from the last look: the cross went a little over the top.', '误差多半出在最后一眼：十字线瞄高了一点。'),
  beside: T('Most of it comes from the neighbors: where crowns run into each other, the highest twig may be the next tree’s. Choose one that stands free, or another side.', '误差多半来自邻居：树冠连成一片，瞄到的顶其实是旁边那棵的。挑一棵站得开的，或者换个方向。'),
  short: T('Most of it comes from the last look: there was more tree above the cross.', '误差多半出在最后一眼：十字线上面还有一截树。'),
  foot: T('Most of it comes from the foot of the trees: aim where the trunk goes into the ground.', '误差多半出在树根：要瞄树干进土的地方。'),
  bank: T('Most of it comes from the foot of the trees: it was hidden behind a bank or a low wall. Look for a place from where you see all of the trunk.', '误差多半出在树根：它藏在坡坎、矮墙后面，看不全。找个看得见整根树干的地方站。'),
  fine: T('A bit here, a bit there. Twigs move, hands breathe.', '这里差一点，那里差一点。枝条会动，手会呼吸。'),
};

/** Why it does not begin, or what to mind. */
export const SAYS = {
  riding: T('Park the bike first: this takes both hands.', '先把车停好，这得用两只手。'), storm: T('Not under trees in a thunderstorm. They will still be this tall afterwards.', '打雷了，别往树底下站。等雨过了再量，树又不会变矮。'), failed: T('The list of trees did not load, so there is nothing to compare with.', '树木的资料没有加载成功，暂时没法量。'),
  rain: T('The instrument does not mind the rain. You will get wet.', '仪器不怕雨，怕湿的是你。'), night: T('It works in the dark, too: against the sky you still see where the crown ends.', '天黑了也能量：树梢衬着天，还看得见一道边。'), thunder: T('Thunder. Enough for now, the trees can wait.', '打雷了，先收工，树又不会跑。'), fog: T('In this fog the light comes back from a few steps only. Not today.', '雾太浓，激光走几步就散了，今天量不了。'), none: T('No tree tall enough round here. Walk to where some stand.', '这附近没有够高的树，先走到有树的地方去。'),
} as const;
