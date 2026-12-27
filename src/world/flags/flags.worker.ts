import { Cloth } from './cloth.ts';
import { EVERY, NETS, sheets, type Answer, type Ask } from './rig.ts';

/** Moves the cloth on beside the page, one snapshot for every message; see Flags in ../flags.ts. Nobody asks, nothing moves. */
let cloth: Cloth | null = null;
self.onmessage = ({ data: { run, air, net, back } }: MessageEvent<Ask>) => {
  if (net) cloth = Cloth.blown(sheets(net), NETS[net].steps, air); if (!cloth) return;
  cloth.advance(EVERY, air); const [w, h] = cloth.size, at = back?.length === w * h * 4 ? back : new Float32Array(w * h * 4); cloth.write(at);
  (self as unknown as { postMessage(m: Answer, t: Transferable[]): void }).postMessage({ run, at }, [at.buffer as ArrayBuffer]);
};
