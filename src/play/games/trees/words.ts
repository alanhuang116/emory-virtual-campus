import type { Text } from '../../../ui/host.ts';
import { height } from '../../../ui/i18n.ts';
import type { Activity, Cue } from '../../contracts.ts';
import { EXIT } from '../../exit.ts';

const T = (en: string, zh: string): Text => ({ en, zh });
/** The visitor counts in feet (his own setting, src/ui/i18n.ts). */
export const feet = (): boolean => /ft|英尺/.test(height(10));
/** A length as a number, to a tenth, and with its unit in one of the two languages. */
export const num = (m: number): string => (feet() ? m * 3.28084 : m).toFixed(1), unit = (zh: boolean): string => (feet() ? (zh ? '英尺' : 'ft') : zh ? '米' : 'm'), long = (m: number): Text => T(`${num(m)} ${unit(false)}`, `${num(m)} ${unit(true)}`);

export const NAME = T('How tall is this tree?', '量树'), SHORT = T('Tree height', '量树'), TREE = T('Trees', '棵树');
export const KEYS: Activity['hints'] = [EXIT];
/** The one large button for a thumb: this is the top; and afterwards, on to the next. `go`: now is the moment. */
const button = (text: Text, icon: string, go = false): Activity['thumbs'] => [{ id: 'ok', icon, text, big: true, ...(go ? { go: true as const } : {}) }];
const HERE = T('Right here', '就是这里'), ON = T('Next tree', '下一棵'), SUM = T('Results', '看总成绩');
/** None at all: not those for walking either. */ export const NOTHING: Activity['thumbs'] = [];
export const AIMING = button(HERE, 'check'), RIGHT = button(HERE, 'check', true), NEXT = button(ON, 'next', true), LAST = button(SUM, 'next', true);

/** What stands large in the middle below. There is one thing to do, and it is always said the same way: like measuring how tall somebody is. */
type With = 'mouse' | 'touch' | 'pad'; const HAND: Readonly<Record<With, 'mouse' | 'finger' | 'stick'>> = { mouse: 'mouse', touch: 'finger', pad: 'stick' };
/** While the lens goes to the tree. */
export const ASK: readonly Cue[] = [{ text: T('How tall is this tree?', '这棵树有多高？'), line: T('Like measuring a person: bring the golden line to the top.', '像量身高一样：把金线移到树顶。') }, { text: T('And this one?', '这棵呢？') }, { text: T('The last one, and the tallest.', '最后一棵，也是最高的。') }];
export const WAIT: Cue = { text: T('Looking for good trees near you …', '正在附近挑几棵好量的树……') };
const HOW: Readonly<Record<With, Text>> = { mouse: T('Push the mouse forward and the line goes up.', '鼠标往上推，金线就往上走。'), touch: T('Slide a finger up, or tap the top of the tree.', '手指往上滑，或者直接点一下树顶。'), pad: T('Push the stick up and the line goes up.', '摇杆往上推，金线就往上走。') };
const NOW: Readonly<Record<With, Text>> = { mouse: T('At the top? Click', '对准树顶，点一下左键'), touch: T('At the top? Tap “Right here”', '对准树顶，点“就是这里”'), pad: T('At the top? Press A', '对准树顶，按一下 A') };
/** `far`: below the top; `near`: it is there; `over`: past it. */
export const AIM = (where: 'far' | 'near' | 'over', by: With): Cue => (where === 'near' ? { sign: by === 'touch' ? 'finger-press' : by === 'pad' ? 'pad-a' : 'mouse-press', text: NOW[by] } : where === 'over' ? { sign: `${HAND[by]}-down`, text: T('Past the top. A little lower', '过头了，往下一点') } : { sign: `${HAND[by]}-up`, text: T('Bring the golden line to the top', '把金线移到树顶'), line: HOW[by] });
/** He clicks where the top is not. */
export const LOW: Cue = { text: T('The tree goes on. Higher', '树顶还在上面，再往上移') }, HIGH: Cue = { text: T('That is the sky. Lower', '高过树顶了，往下移一点') };

/** Beside the two lines. */
export const YOU = T('You', '你量的'), PLANE = T('Actual', '实际');
/** How good it was; `off` in percent. */
export const RATED = (d: Text, none: boolean, off: number): Text => (none ? T('Exactly right!', '一点不差！') : off <= 1 ? T(`Only ${d.en} off. Spot on!`, `只差 ${d.zh}，神准！`) : off <= 3 ? T(`Only ${d.en} off. Very close!`, `只差 ${d.zh}，很准！`) : off <= 6 ? T(`${d.en} off. Not bad!`, `差 ${d.zh}，不错！`) : T(`${d.en} off. Nearly.`, `差了 ${d.zh}，接近了。`));
/** A storey of a house is about 3.2 metres high. */
export const STOREYS = (h: number): Text => { const n = Math.max(2, Math.round(h / 3.2)); return T(`about ${n} stories high`, `约 ${n} 层楼高`); };
/** Said with the first tree; with the others something about their kind, where there is room for it. */
export const WHENCE = T('The white line is the actual height, measured by laser from an aircraft in the winter of 2018.', '白线是实际高度，2018 年冬天飞机用激光量的。');
export const AND = (kind: Text | null, floors: Text): Text => T(`${kind ? `${kind.en}, ${floors.en}` : floors.en.charAt(0).toUpperCase() + floors.en.slice(1)}.`, `${kind ? `${kind.zh}，` : ''}${floors.zh}。`);
export const RESULT = (text: Text, line: Text, more: Text | null, last: boolean): Cue => ({ text, line, ...(more ? { more } : {}), next: { key: 'key.left', pad: 'A', text: last ? SUM : ON }, good: true });

/** All three. */
export const AVERAGE = T('Average miss', '平均只差'), BEST = T('Best one', '最准的一棵'), TALLEST = T('Tallest', '最高的一棵'), AGAIN = T('Three more trees', '再量三棵'), ENOUGH = EXIT.text;
/** What is said to all of them, up to so many percent. The ten percent: National Core Field Guide 9.5 of the Forest Service, appendix 7, "total length" (data/content/trees.json, source `fia`). */
export const TOTAL: readonly (readonly [number, Text])[] = [
  [3, T('When the Forest Service surveys the woods of the nation, a height within ten percent will pass. You are far inside that.', '美国林务局清查全国的森林，树高误差在 10% 以内就算合格。你可比这准多了。')],
  [Infinity, T('Look for the highest twig of all, not for the edge of the crown. The next ones will be closer.', '找最高的那根枝条，别只看树冠的边。下一组会更准。')],
];

/** Why it does not begin, or what to mind. */
export const SAYS = {
  riding: T('Park the bike first: this takes both hands.', '先把车停好，这得用两只手。'), storm: T('Not under trees in a thunderstorm. They will still be this tall afterwards.', '打雷了，别往树底下站。等雨过了再量，树又不会变矮。'), failed: T('The list of trees did not load, so there is nothing to compare with.', '树木的资料没有加载成功，暂时没法量。'),
  thunder: T('Thunder. Enough for now, the trees can wait.', '打雷了，先收工，树又不会跑。'), fog: T('In this fog nobody sees the top of a tree. Not today.', '雾太浓，看不见树顶，今天量不了。'),
} as const;
