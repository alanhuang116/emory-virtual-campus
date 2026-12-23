import { LOOPS, shape } from './forge.ts';

/** Makes the computed loops one after the other and hands them over; see Forge.prepare. */
for (const name of LOOPS) { const y = shape(name, Math.random); (self as unknown as { postMessage(m: unknown, t: Transferable[]): void }).postMessage({ name, y }, [y.buffer]); }
