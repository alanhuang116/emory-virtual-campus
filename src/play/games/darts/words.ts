import type { Text } from '../../../ui/host.ts';
import type { Activity } from '../../contracts.ts';
import { AT_ONCE, EXIT } from '../../exit.ts';

const T = (en: string, zh: string): Text => ({ en, zh });
export const HINTS: Activity['hints'] = [{ key: 'key.mouse', pad: 'RT', text: T('Hold to aim, let go to throw', '按住瞄准，松开出手') }, { key: 'V', text: T('Over the shoulder or your own eyes', '换个视角') }, EXIT], /** While he hangs his darts into the shelf. */ LEAVING: Activity['hints'] = [AT_ONCE];
/** The large button on the glass: what it does now. */
export const THUMBS = { aim: [{ id: 'throw', icon: 'dart', text: T('Hold', '按住'), hold: true, big: true }], skip: [{ id: 'throw', icon: 'next', text: T('Faster', '快进'), hold: true, big: true }] } as const;
export const W = {
  name: T('Darts', '投飞镖'), you: T('You', '你'), them: T('Student', '同学'), turn: T('This round', '本轮'), again: T('One more game', '再来一局'), stop: EXIT.text,
  total: T('Your total', '你的总分'), best: T('Best round', '最好的一轮'), good: T('Trebles and bulls', '三倍和牛眼'), theirs: T('Student', '同学'),
  aim: T('Hold, aim, let go', '按住瞄准，松开出手'), skip: T('Press once to go faster', '按一下可以快进'), home: T('Darts back into the shelf', '先把飞镖放回搁架'), leave: T('Keep pushing to leave', '继续推着就离开'),
} as const;
/** Why there is no game just now. */
export const NOT = {
  rain: T('It is raining too hard: the darts would slip out of your fingers. Come back when it eases off.', '雨太大，飞镖会打滑。等雨小一点再来。'), storm: T('No darts in a thunderstorm.', '打雷下雨的，先别玩飞镖了。'), wind: T('Too windy today: the darts would go wherever they like.', '风太大，飞镖会自己选地方落。'),
  snow: T('Snow has covered the line to stand behind.', '雪把投掷线盖住了。'), flakes: T('So much snow in the air that nobody could find the treble twenty.', '雪下得太密，三倍 20 在哪儿都看不清。'), none: T('Board and darts could not be fetched. Please try again.', '镖盘没有搬出来，请再试一次。'), riding: T('Get off first, then we can throw.', '先下车，再来投镖。'),
} as const;
/** What the students say, now and then. */
export const SAYS = {
  first: [T('You first. One rule: feet behind the line.', '你先来，规矩就一条：脚别过线。')],
  treble: [T('Treble twenty. All right, I saw that.', '三倍 20！这一下我服。'), T('That one was no accident.', '这一支可不是蒙的。')], bull: [T('Right in the middle!', '正中靶心！')], miss: [T('That is what the surround is for.', '挡板就是给这种时候准备的。')], own: [T('That was the wind.', '风，是风的问题。')],
} as const;
export const END = {
  won: T('You win. The student wants to know where you practise.', '你赢了。同学想知道你平时在哪儿练的。'), lost: T('Close enough to be annoying. The student has offered a rematch.', '就差这么一点。同学说随时奉陪。'), less: T('The student wins, and compliments your stance.', '同学赢了，还夸你姿势标准。'), far: T('The board has survived, and so has the hedge behind it.', '镖盘没事，后面的树篱也没事，这就很好。'), even: T('A draw: nobody buys the coffee.', '平局，谁也不用请咖啡。'), alone: T('Nine darts, and nobody saw the bad ones.', '九支投完，投得不好的那几支没人看见。'),
} as const;
/** The round, and how many darts whoever throws has still in hand. */
export const ROUND = (n: number, left: number): Text => (left ? T(`Round ${n}/3 · ${left} left`, `第 ${n}/3 轮 · 剩 ${left} 支`) : T(`Round ${n}/3`, `第 ${n}/3 轮`));
export const ALSO = (what: Text, points: number): Text => ({ en: `${what.en} · ${points}`, zh: `${what.zh} · ${points} 分` });
