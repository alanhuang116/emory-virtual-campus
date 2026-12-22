/** The behaviour of src/audio/music.ts with the real mixing desk, the real files and a real click: run by tools/audio/music-check.mjs --page lab. */
import * as THREE from 'three';
import { AudioSystem } from '../src/audio/audio.ts';
import { Music, type Piece } from '../src/audio/music.ts';
import { Events } from '../src/core/events.ts';
import type { EnvironmentState, GameContext } from '../src/core/types.ts';

type Row = [string, boolean, string]; const rows: Row[] = [], sleep = (s: number) => new Promise((r) => setTimeout(r, s * 1000)), db = (v: number) => 20 * Math.log10(v + 1e-9), f = (v: number) => v.toFixed(1);
const ok = (name: string, yes: boolean, more: unknown = '') => { rows.push([name, yes, String(more)]); const tr = document.createElement('tr'); for (const x of [yes ? 'ok' : 'FAIL', name, String(more)]) tr.append(Object.assign(document.createElement('td'), { textContent: x })); document.getElementById('out')!.append(tr); console.log('music lab', yes ? 'ok  ' : 'FAIL', name, more); };
const until = async (test: () => boolean, seconds: number) => { const t = performance.now(); while (!test()) { if (performance.now() - t > seconds * 1000) return NaN; await sleep(0.02); } return (performance.now() - t) / 1000; };

localStorage.removeItem('campus.music');
const env: EnvironmentState = { hour: 12, dayOfYear: 290, season: 'autumn', weather: 'clear', lightDir: new THREE.Vector3(0, 1, 0), sunElevation: 0.7, night: 0, cloudCover: 0, rain: 0, snowfall: 0, wetness: 0, snowCover: 0, fog: 0, wind: new THREE.Vector3(), exposure: 1 };
const base = `${import.meta.env.BASE_URL}assets/`, asked: string[] = [], events = new Events(), assets = { url: (p: string) => { if (p.includes('music/')) asked.push(p.replace(/^.*\/|\.mp3$/g, '')); return base + p; }, json: async (p: string) => (await fetch(base + p)).json(), bytes: async (p: string) => (await fetch(base + p)).arrayBuffer() };
const ctx = { camera: new THREE.PerspectiveCamera(), env, events, assets, quality: { tier: 'low' }, player: { velocity: new THREE.Vector3(), position: new THREE.Vector3() }, world: { groundHeight: () => 0 } } as unknown as GameContext;
const a = new AudioSystem(); await a.init(ctx); const m = a.music!, day = () => Object.assign(env, { hour: 12, sunElevation: 0.7, night: 0 }), night = () => Object.assign(env, { hour: 22, sunElevation: -0.5, night: 1 });
interface Inside { el: HTMLAudioElement; source: AudioNode; ac: AudioContext } const inside = m as unknown as Inside, desk = () => (a as unknown as { desk: { ac: AudioContext; bus: { music: GainNode } } }).desk;

/** The gain between the recording and the bus, measured on the sound itself. */
let before: AnalyserNode, behind: AnalyserNode; const x = new Float32Array(4096), power = (n: AnalyserNode) => { n.getFloatTimeDomainData(x); let s = 0; for (const v of x) s += v * v; return s / x.length; };
async function gain(seconds = 0.6): Promise<number> { let p = 0, q = 0; for (let t = 0; t < seconds; t += 0.05) { p += power(before); q += power(behind); await sleep(0.05); } return 10 * Math.log10((q + 1e-14) / (p + 1e-14)); }

async function run(): Promise<void> {
  await until(() => !!desk(), 1e4); const { ac, bus } = desk(); before = ac.createAnalyser(); behind = ac.createAnalyser(); before.fftSize = behind.fftSize = 4096; inside.source.connect(before); bus.music.connect(behind); await sleep(0.3);
  a.setVolume('music', 0); events.emit('ui:mode', { mode: 'play' }); await sleep(4); ok('volume 0 from the start: nothing is asked for', asked.length === 0 && m.state === 'rest');

  a.setVolume('music', 0.5); const first = await until(() => m.state === 'play', 5), t0 = performance.now(), curve: [number, number][] = []; ok('volume back: a piece begins soon, the first of the list for a new visitor', first < 3 && m.now === m.pieces[0], `${f(first)} s, ${m.now?.title}`);
  while (performance.now() - t0 < 5600) { const t = (performance.now() - t0) / 1000; curve.push([t, await gain(0.15)]); } const full = curve.filter(([t]) => t > 4.4).reduce((s, [, g], _, l) => s + g / l.length, 0), at = (s: number) => curve.reduce((p, q) => (Math.abs(q[0] + 0.1 - s) < Math.abs(p[0] + 0.1 - s) ? q : p))[1] - full;
  ok('fades in over four seconds', Math.abs(at(1) + 12) < 3 && Math.abs(at(2) + 6) < 2 && Math.abs(at(3) + 2.5) < 1.5, `after 0.5, 1, 2, 3, 4 s: ${[0.5, 1, 2, 3, 4].map((s) => f(at(s))).join(', ')} dB of the full level`); ok('level behind the campus: about 17 dB under the recording', Math.abs(full + 17.1) < 0.6, `${f(full)} dB`);

  const level = async (name: string, want: number, wait: number) => { await sleep(wait); const g = (await gain(0.8)) - full; ok(name, Math.abs(g - want) < 0.6, `${f(g)} dB, wanted ${f(want)}`); };
  a.talking(true); await level('conversation', -6, 1.6); a.talking(false); await level('conversation over', 0, 5); events.emit('ui:mode', { mode: 'map' }); await level('map open', -3, 1.6); events.emit('ui:mode', { mode: 'play' }); env.rain = 1; env.weather = 'rain'; await level('rain', -3.5, 1.8); env.weather = 'storm'; await level('storm', -6, 1.6); env.rain = 0; env.weather = 'clear'; await level('sky clears', 0, 5.5);

  const hide = (on: boolean) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => on }); document.dispatchEvent(new Event('visibilitychange')); }, el = inside.el; hide(true); await sleep(0.7); const held = el.currentTime; ok('hidden page: piece and sound system stand still', el.paused && ac.state === 'suspended'); await sleep(1.2); ok('hidden page: position kept', el.currentTime === held && m.state === 'play', `${f(held)} s`); hide(false); const back = await until(() => !el.paused && el.currentTime > held + 0.2, 4); ok('page seen again: goes on where it was', back < 2 && el.currentTime < held + 1.5, `${f(back)} s`);

  const one = m.now; m.gap = [1.5, 2.5]; el.currentTime = el.duration - 1.5; await until(() => m.state === 'rest', 6); const pause = await until(() => m.state === 'play', 8); ok('piece, pause, another piece', pause > 1.2 && pause < 3.6 && m.now !== one, `${one?.title}, ${f(pause)} s, ${m.now?.title}`); m.gap = [40, 90];
  const n = asked.length; a.setVolume('music', 0); await sleep(0.3); const quiet = db(Math.sqrt(power(behind))); await sleep(2); ok('volume 0 while playing: silent at once, then file released', quiet < -90 && !el.hasAttribute('src') && m.state === 'rest', `${f(quiet)} dB`); await sleep(3); ok('volume 0: nothing more is asked for', asked.length === n);

  (m as unknown as { heard: string[] }).heard = ['x']; a.random = () => 0; a.setVolume('music', 0.5); await until(() => m.state === 'play', 5); const bright = m.now; night(); await until(() => m.state === 'leave', 3); await until(() => m.state === 'rest', 9); const calm = await until(() => m.state === 'play', 12); ok('day turned into night: the piece leaves, a calm one follows', !bright?.calm && !!m.now?.calm, `${bright?.title}, ${f(calm)} s, ${m.now?.title}`); await level('night', -3, 5.2); a.random = Math.random; day();

  const real = m.pieces.slice(), bad = { ...real[0], id: 'missing', title: 'missing', file: 'audio/music/not-there.mp3', calm: false } as Piece; a.setVolume('music', 0); await sleep(2); m.pieces.length = 0; m.pieces.push(bad, real[1]); (m as unknown as { heard: string[] }).heard = []; a.setVolume('music', 0.5); await until(() => asked.at(-1) === 'not-there', 4); const skipped = await until(() => m.state === 'play', 16); ok('a file that cannot be played is passed over', m.now?.id === real[1].id, `${f(skipped)} s later ${m.now?.title}`); m.pieces.length = 0; m.pieces.push(...real);

  a.setVolume('music', 0); await sleep(2); const play = el.play.bind(el); let tries = 0; el.play = () => { tries++; return Promise.reject(new DOMException('no gesture', 'NotAllowedError')); }; a.setVolume('music', 0.5); await sleep(4); const t1 = tries; el.play = play; const still = m.state; dispatchEvent(new PointerEvent('pointerdown')); const again = await until(() => m.state === 'play', 4); ok('refused by the browser: asks once, waits for the next gesture, then plays', t1 === 1 && still === 'rest' && again < 2, `${t1} try, ${f(again)} s after the gesture`); a.setVolume('music', 0);

  // the choice, without sound
  const count = (calm: boolean, first: string[]) => { const k = new Music(ctx, Math.random), h = k as unknown as { heard: string[] }; h.heard = first; const seen: Record<string, number> = {}; let twice = 0, wrong = 0; for (let i = 0; i < 4000; i++) { const p = k.pick(calm)!; if (p.id === h.heard[0]) twice++; if (calm && !p.calm) wrong++; seen[p.id] = (seen[p.id] ?? 0) + 1; h.heard = [p.id, ...h.heard.filter((q) => q !== p.id)]; } k.dispose(); return { seen, twice, wrong }; };
  const d = count(false, []), e = count(true, []); ok('4000 choices by day: never twice in a row, every piece comes', d.twice === 0 && Object.keys(d.seen).length === m.pieces.length, JSON.stringify(d.seen)); ok('4000 choices by night: calm ones only, never twice in a row', e.twice === 0 && e.wrong === 0, JSON.stringify(e.seen));
  const last = JSON.parse(localStorage.getItem('campus.music') ?? '[]') as string[], later = new Music(ctx, Math.random); let same = 0; for (let i = 0; i < 500; i++) if (later.pick(false)!.id === last[0]) same++; later.dispose(); ok('after a reload: remembers, and does not begin with the piece heard last', last.length > 1 && same === 0, last.join(', '));
  const rests = Array.from({ length: 2000 }, () => (m as unknown as { rest(): number }).rest()); ok('pauses between 40 and 90 seconds', Math.min(...rests) >= 40 && Math.max(...rests) <= 90, `${f(Math.min(...rests))} to ${f(Math.max(...rests))} s`);
  const evening: [number, number, boolean][] = [[12, 0.7, false], [17.5, 0.2, false], [18.6, 0.05, true], [22, -0.5, true], [3, -0.8, true], [7.6, 0.02, false]]; ok('evening begins with the low sun, day with sunrise', evening.every(([hour, sun, want]) => { env.hour = hour; env.sunElevation = sun; return m.dark() === want; })); day();
  Object.assign(window, { __result: rows, __curve: curve });
}
Object.assign(window, { __ready: true }); void run().catch((e: Error) => { ok('the test itself', false, e.stack); Object.assign(window, { __result: rows }); });
