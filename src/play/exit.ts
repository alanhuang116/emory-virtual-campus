import type { Text } from '../ui/host.ts';

interface Way { key: string; text: Text }
/** The way out of a game, in the same words whatever is being played: the interface keeps them on the glass from the first moment to the last (src/ui/exit.ts), and the card with the result says them as well. */
export const EXIT: Way = { key: 'G', text: { en: 'Exit game', zh: '退出游戏' } };
/** The same while he is still putting things away: whoever does not want to wait for it is free at once. */
export const AT_ONCE: Way = { key: 'G', text: { en: 'Leave at once', zh: '马上离开' } };
