/**
 * What browsers of the last years lack and the program (or three.js) takes for granted. An iPhone that has stayed at iOS 15 shall see the campus too. First import of the page and of its workers.
 * What Safari only understands since 16.4, unpacking files, is in inflate.ts; syntax is made older by the build (vite.config.ts).
 */
const put = (o: object, name: string, value: unknown): void => { if (!(name in o)) Object.defineProperty(o, name, { value, writable: true, configurable: true }); };
function at(this: ArrayLike<unknown>, i: number): unknown { const n = Math.trunc(i) || 0; return this[n < 0 ? n + this.length : n]; }
for (const T of [Array, String, Int8Array, Uint8Array, Uint8ClampedArray, Int16Array, Uint16Array, Int32Array, Uint32Array, Float32Array, Float64Array]) put(T.prototype, 'at', at);
put(Array.prototype, 'findLast', function (this: unknown[], f: (v: unknown, i: number, a: unknown[]) => unknown) { for (let i = this.length - 1; i >= 0; i--) if (f(this[i], i, this)) return this[i]; return undefined; });
put(Array.prototype, 'findLastIndex', function (this: unknown[], f: (v: unknown, i: number, a: unknown[]) => unknown) { for (let i = this.length - 1; i >= 0; i--) if (f(this[i], i, this)) return i; return -1; });
put(Object, 'hasOwn', (o: object, k: PropertyKey) => Object.prototype.hasOwnProperty.call(o, k));
/** Enough for plain data, which is all it is asked for. */
put(globalThis, 'structuredClone', (v: unknown) => JSON.parse(JSON.stringify(v)) as unknown);
// Safari before 16.4 sometimes hands a frame a time from long ago (2 ms, when 5000 have passed); everything that moves would then run backwards.
if (typeof DecompressionStream !== 'function' && typeof requestAnimationFrame === 'function') { const raf = requestAnimationFrame; globalThis.requestAnimationFrame = (f) => raf((t) => { const now = performance.now(); f(now - t > 500 ? now : t); }); }
export {};
