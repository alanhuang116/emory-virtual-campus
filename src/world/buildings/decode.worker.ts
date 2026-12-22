import { decodePage } from './decode.ts';

/** Unpacks one page per message, away from the main thread. */
self.onmessage = (e: MessageEvent<{ id: number; buf: ArrayBuffer }>) => {
  const { id, buf } = e.data;
  try { const d = decodePage(buf); (self as unknown as Worker).postMessage({ id, d }, [d.aPos, d.aUv, d.aNrm, d.aEm, d.index].filter(Boolean).map((a) => a!.buffer as ArrayBuffer)); }
  catch (err) { (self as unknown as Worker).postMessage({ id, error: String(err) }); }
};
