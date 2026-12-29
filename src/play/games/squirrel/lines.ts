import type { Text } from '../../../ui/host.ts';
import { getLang, height } from '../../../ui/i18n.ts';

export const T = (en: string, zh: string): Text => ({ en, zh });
/** The visitor counts in feet: his own setting (src/ui/i18n.ts). */ const feet = (): boolean => /ft|英尺/.test(height(10));
const chinese = (): boolean => getLang() === 'zh';
/** A length, to a tenth of a metre or to the foot. */
export const metres = (m: number, zh = chinese(), digits = 1): string => (feet() ? `${Math.round(m * 3.28084)} ${zh ? '英尺' : 'ft'}` : `${m.toFixed(digits)} ${zh ? '米' : 'm'}`);
/** For the board, where it changes all the time: half metres close by, else whole ones. */
export const about = (m: number): string => metres(m < 10 ? Math.round(m * 2) / 2 : m, chinese(), m < 9.75 && Math.round(m * 2) % 2 ? 1 : 0);
export const seconds = (s: number, digits: number): string => `${s.toFixed(digits)} ${chinese() ? '秒' : 's'}`;

export const SAYS = {
  night: T('The squirrels are asleep. They are about by day.', '松鼠都睡了。它们白天才出来。'),
  rain: T('In rain like this they sit in their trees. Try again when it has eased.', '雨太大，松鼠都躲在树上。等雨小了再来吧。'),
  dusk: T('It is getting dark, and the squirrel is off to bed. Come back by day.', '天黑了，松鼠回树上睡觉去了。白天再来吧。'), shelter: T('That is too much rain, even for a squirrel. It is going up its tree.', '雨太大了，连松鼠也要上树躲一躲。'),
  none: T('No squirrel to be found just now.', '现在找不到松鼠。'), coming: T('One moment, the squirrels are on their way …', '稍等，松鼠马上就来……'), riding: T('Get off first, then go after it.', '先下来，再去追松鼠。'),
  left: T('You walked off, and the squirrel goes on with its lunch.', '你走远了，松鼠接着吃它的午饭。'),
};
export const NAME = T('Squirrel chase', '追松鼠'), AWAY = T('Distance', '离它'), WITH = T('Kept up', '跟着它'), NEAREST = T('Closest', '最近时'), CAME = T('Crept up to', '悄悄走到'), AGAIN = T('Another one', '再追一只'), ENOUGH = T('Let it be', '放过它'), FREEZE = T('Don’t move', '别动');
export const NOTES = {
  seek: T('A squirrel is a few steps away. Follow the mark.', '附近有只松鼠，跟着标记走过去。'), steal: T('Slowly. When it looks up, stand still.', '慢慢靠近。它抬头时，站住别动。'), stared: T('It is looking at you. Don’t move.', '它在看你，别动。'), get run() { return T(`After it! Stay within ${metres(9, false, 0)}, and cut the corners.`, `追！别落后 ${metres(9, true, 0)}，抄近路。`); }, trip: T('Off to where the squirrels are.', '去松鼠多的地方。'),
};
export const HINTS = [{ key: 'W A S D', text: T('Steal up to it', '悄悄靠近') }, { key: 'Shift', text: T('Run, once it runs', '它一跑，你就追') }, { key: 'G', text: T('Stop playing', '不玩了') }];

/** What is said at the end. The numbers and habits are from the sources named; nothing here is about Emory's own squirrels, for nobody has counted those. */
interface Line { when(r: Run): boolean; text(r: Run): Text }
export interface Run { /** Seconds he kept up. */ kept: number; /** Metres when it bolted, and at the least while it ran. */ came: number; least: number; /** He fell too far behind. */ lost: boolean }
export const LINES: readonly Line[] = [
  { when: (r) => r.kept < 5, text: () => T('Gone before you had your feet sorted. When people ran at squirrels in Louisville, half of the squirrels simply took the nearest tree (Eason and others, 2019).', '你还没迈开腿，它已经没影了。有人在路易斯维尔朝松鼠跑过去，看它们往哪儿逃：一半直接选了最近的那棵树（Eason 等，2019）。') },
  { when: (r) => r.kept < 16, text: () => T('A gray squirrel runs up to 14 miles an hour, says Georgia’s Department of Natural Resources. So do you. It just corners better.', '佐治亚州自然资源局说，灰松鼠每小时能跑 22 公里。你刚才也有这么快，只是没它会拐弯。') },
  { when: (r) => r.kept >= 5 && !r.lost, text: () => T('Did you see it go round the back of the trunk and peek? It keeps the tree between the two of you until it is sure (Georgia Department of Natural Resources).', '看见了吗？它先绕到树干背面，再探头看你。没弄清你想干什么之前，它一直让树挡在你们中间（佐治亚州自然资源局）。') },
  { when: (r) => r.kept >= 14, text: () => T('Squirrels dart from side to side when they run away (National Geographic). You stayed with it all the same.', '松鼠逃跑时会左右乱窜（《国家地理》）。就这样，你还是跟住了它。') },
  { when: (r) => r.kept >= 22 && !r.lost, text: () => T('That was a long one. The tail and the barking up there are for everybody on the lawn: watch out for this person (McRae and Green, 2014).', '跟了这么久，不简单。它在上面甩尾巴、咕咕叫，是说给整片草坪听的：小心这个人（McRae 和 Green，2014）。') },
  { when: (r) => r.came < 3.3, text: (r) => T(`You were ${metres(r.came, false)} away before it bolted. In Manhattan nine out of ten moved off when somebody left the path, looked at them and walked up (Bateman and Fleming, 2014).`, `它跑之前，你离它只有 ${metres(r.came, true)}。有人在曼哈顿试过：离开步道、看着松鼠走过去，十只里有九只会躲开（Bateman 和 Fleming，2014）。`) },
  { when: (r) => r.came > 7, text: (r) => T(`It had seen enough of you at ${metres(r.came, false)}. People who ran at squirrels in Louisville got no nearer than ${metres(9.2, false)} on average (Eason and others, 2019). Slower works better.`, `还隔着 ${metres(r.came, true)}，它就看够你了。有人在路易斯维尔朝松鼠跑过去，平均还差 ${metres(9.2, true)}它们就逃了（Eason 等，2019）。慢一点，会近得多。`) },
];
