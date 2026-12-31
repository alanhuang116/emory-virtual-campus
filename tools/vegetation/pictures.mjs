#!/usr/bin/env node
// Photographs every plant model from four sides at eye level, trees from straight above as well, in full leaf and bare: the pictures that the game shows of distant plants.
// The game's own shaders draw them (dev/vegetation-bake.ts), so near and far trees match. pack_pictures.py makes the sheets from the result.
//
//   node tools/vegetation/pictures.mjs [model names or numbers …] [--above]        --above: only the views from above; writes .cache/vegetation/pics/<model>_<leaf|bare>_<view>.bin and pics.json
//
// One file: width, height (u32), then eight bytes per pixel, row by row from the bottom, all of them means over 4 × 4 samples times the cover:
//   cover | brightness (0.4 = the mean of the leaf tile) | light of a high sun | light of the whole sky, both with the shadows of the crown on itself | wood | normal to the right, up (128 = 0) | depth in the crown / 5
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';

const above = process.argv.includes('--above'), want = process.argv.slice(2).filter((a) => a !== '--above'), root = resolve(dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '../..').replace(/%20/g, ' '), out = resolve(root, '.cache/vegetation/pics'); mkdirSync(out, { recursive: true });
process.on('uncaughtException', (e) => { if (e.code === 'EBUSY' || e.code === 'ENOENT') { console.log(`busy: ${e.path}`); return; } console.error(e); process.exit(1); });
const server = await (await createServer({ root, configFile: resolve(root, 'vite.config.ts'), cacheDir: resolve(root, `.cache/vite/${process.pid}`), logLevel: 'error', server: { port: 20000 + Math.floor(Math.random() * 30000), hmr: false, watch: null } })).listen(), base = server.resolvedUrls.local[0].replace(/\/$/, '');
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }), page = await (await browser.newContext({ viewport: { width: 640, height: 360 } })).newPage(); page.on('pageerror', (e) => console.log('pageerror', e.message.slice(0, 200)));
await page.goto(`${base}/dev/world.html?view=quad&quality=ultra&season=summer&hour=12&weather=clear&skip=props,crowd,life,buildings&beds=0`, { waitUntil: 'commit' }); await page.waitForFunction(() => window.__ready, null, { timeout: 110000 }); await page.evaluate(() => window.__campus.systems.vegetation.late);
const models = await page.evaluate(() => window.__campus.systems.vegetation.kit.models.map((m) => ({ id: m.id, kind: m.kind, sp: window.__campus.systems.vegetation.kit.species[m.sp].name, H: m.H, R: m.R, rc: m.rc, rb: m.rb, hb: m.hb, b8: m.b8, low: m.low, dbh: m.dbh })));
/** In the page: maps of what stands in the way of the light from many sides, and the passes that read them. */
async function prepare() {
  const V = window.__campus.systems.vegetation, { Studio } = await import('/dev/vegetation-bake.ts'), I = (window.__studio = new Studio(V.kit, V.field.shared)), R = window.__campus.engine.renderer, [leaf, wood] = I.scene.children, M = leaf.material.constructor, RT = I.Target, U = leaf.material.uniforms, V3 = I.list[0].D.constructor, M4 = I.cam.matrixWorld.constructor, N = 36, SIZE = 768, COLS = 6;
  // leaves and wood that write their place instead of their colour
  const cut = '{ vec4 c = texture( tLeaf, vec3( vUv, vCut.x ) ); if ( c.a * vCut.w < 0.05 + 0.84 * fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ) ) discard; }';
  const place = [new M({ name: 'place-leaf', glslVersion: leaf.material.glslVersion, vertexShader: leaf.material.vertexShader, fragmentShader: `precision highp sampler2DArray; uniform sampler2DArray tLeaf; in vec2 vUv; flat in vec4 vCut; in vec3 vWp, vN, vBent; out vec4 o; void main() { ${cut} o = vec4( vWp, 1.0 ); }`, uniforms: U, side: 2, blending: 0 }), new M({ name: 'place-wood', glslVersion: leaf.material.glslVersion, vertexShader: wood.material.vertexShader, fragmentShader: 'in vec3 vWp; out vec4 o; void main() { o = vec4( vWp, 2.0 ); }', uniforms: U, side: 2, blending: 0 })];
  // the same as grown, not turned toward the light: what casts the shadow
  const cast = [new M({ name: 'cast-leaf', glslVersion: leaf.material.glslVersion, vertexShader: leaf.material.vertexShader.replace('#define BAKE', '#define BAKE\n#define CASTER'), fragmentShader: `precision highp sampler2DArray; uniform sampler2DArray tLeaf; in vec2 vUv; flat in vec4 vCut; in vec3 vWp; uniform vec3 uView; out vec4 o; void main() { ${cut} o = vec4( dot( vWp, uView ), 0.0, 0.0, 1.0 ); }`, uniforms: U, side: 2, blending: 0 }), new M({ name: 'cast-wood', glslVersion: leaf.material.glslVersion, vertexShader: wood.material.vertexShader, fragmentShader: 'in vec3 vWp; uniform vec3 uView; out vec4 o; void main() { o = vec4( dot( vWp, uView ), 0.0, 0.0, 1.0 ); }', uniforms: U, side: 2, blending: 0 })];
  // directions: a third of them round a high sun, the rest over the whole sky
  const dirs = [], G = Math.PI * (3 - Math.sqrt(5)); for (let k = 0; k < N; k++) { const sun = k < 12, y = sun ? 0.70 + 0.29 * ((k + 0.5) / 12) : 0.08 + 0.92 * ((k - 11.5) / 24), r = Math.sqrt(1 - y * y), a = k * G; dirs.push(new V3(Math.cos(a) * r, y, Math.sin(a) * r)); }
  const map = new RT(SIZE * COLS, SIZE * Math.ceil(N / COLS), { depthBuffer: true, type: 1015, minFilter: 1003, magFilter: 1003, generateMipmaps: false }), cams = dirs.map(() => new M4()), cam = new (I.cam.constructor)(); cam.matrixAutoUpdate = cam.matrixWorldAutoUpdate = false;
  const tri = I.tri, acc = new M({ name: 'gather', glslVersion: leaf.material.glslVersion, depthTest: false, depthWrite: false, blending: 0, uniforms: { tP: { value: null }, tS: { value: map.texture }, uM: { value: cams }, uD: { value: dirs }, uV: { value: new V3() } }, vertexShader: 'void main() { gl_Position = vec4( position.xy, 0.0, 1.0 ); }',
    fragmentShader: `precision highp float; precision highp sampler2D; uniform sampler2D tP, tS; uniform mat4 uM[ ${N} ]; uniform vec3 uD[ ${N} ], uV; out vec4 o;
      void main() { ivec2 p = ivec2( gl_FragCoord.xy ); vec4 w = texelFetch( tP, p, 0 ); if ( w.w < 0.5 ) { o = vec4( 0.0 ); return; } float s = 0.0, a = 0.0, n = 0.0;
        for ( int k = 0; k < ${N}; k ++ ) { vec3 q = ( uM[ k ] * vec4( w.xyz + uV * 0.04, 1.0 ) ).xyz * 0.5 + 0.5; float d = dot( w.xyz, uD[ k ] ), v = 0.0;
          for ( int j = 0; j < 9; j ++ ) { vec2 t = clamp( q.xy + ( vec2( float( j % 3 ), float( j / 3 ) ) - 1.0 ) * 0.0022, 0.001, 0.999 ); ivec2 c = ivec2( ( t + vec2( float( k % ${COLS} ), float( k / ${COLS} ) ) ) * ${SIZE}.0 ); vec2 z = texelFetch( tS, c, 0 ).ra; v += z.y < 0.5 ? 1.0 : 1.0 - smoothstep( 0.18, 0.45, z.x - d ); } v /= 9.0;
          if ( k < 12 ) s += v / 12.0; else { float g = uD[ k ].y; a += v * g; n += g; } }
        o = vec4( s, a / n, 0.0, 1.0 ); }` });
  const draw = (mats, target, c) => { const was = [leaf.material, wood.material]; leaf.material = mats[0]; wood.material = mats[1]; R.setRenderTarget(target); R.render(I.scene, c); leaf.material = was[0]; wood.material = was[1]; };
  window.__bake = {
    has: '', shadows(m) {
      const r = Math.hypot(m.rb, m.hb / 2) * 1.03, col = new (I.clear.constructor)(), alpha = R.getClearAlpha(), auto = R.autoClear; R.getClearColor(col); R.setRenderTarget(map); R.setClearColor(0, 0); R.autoClear = false; map.viewport.set(0, 0, map.width, map.height); R.setRenderTarget(map); R.clear();
      dirs.forEach((D, k) => { const X = new V3(D.z, 0, -D.x).normalize(), Y = new V3().crossVectors(D, X); cam.left = cam.bottom = -r; cam.right = cam.top = r; cam.near = 1; cam.far = 200; cam.updateProjectionMatrix(); cam.matrixWorld.makeBasis(X, Y, D).setPosition(D.x * 90, m.hb / 2 + D.y * 90, D.z * 90); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); I.uView.value.copy(D); cams[k].multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); map.viewport.set((k % COLS) * SIZE, Math.floor(k / COLS) * SIZE, SIZE, SIZE); draw(cast, map, cam); });
      R.setClearColor(col, alpha); R.autoClear = auto;
    },
    where(P, c, D) { const col = new (I.clear.constructor)(), alpha = R.getClearAlpha(), auto = R.autoClear; R.getClearColor(col); R.setClearColor(0, 0); R.autoClear = true; I.uView.value.copy(D); draw(place, P, c); R.setClearColor(col, alpha); R.autoClear = auto; },
    gather(Q, P, D) { const was = tri.material; tri.material = acc; acc.uniforms.tP.value = P.texture; acc.uniforms.uV.value.copy(D); R.setRenderTarget(Q); R.render(I.quadScene, I.quadCam); tri.material = was; },
  };
}
const EVER = new Set(['magnolia', 'holly', 'pine', 'cedar', 'box', 'dwarf', 'laurel', 'ivy', 'azalea']), info = [], t0 = Date.now();
await page.evaluate(prepare);
for (const [i, m] of models.entries()) for (const state of EVER.has(m.sp) ? ['leaf'] : ['leaf', 'bare']) for (let v = 0; v < (m.kind === 'tree' ? 5 : 4); v++) {
  const px = v === 4 ? 12 : m.kind === 'tree' ? 24 : 64, name = `${m.id}_${state}_${v}`; info.push({ name, model: i, state, view: v, px }); if (above && v < 4) continue; if (want.length && !want.includes(m.id) && !want.includes(String(i))) continue;
  const r = await page.evaluate(async ([i, v, px, bare]) => {
    const B0 = window.__bake, V = window.__campus.systems.vegetation, F = V.field, I = window.__studio, R = window.__campus.engine.renderer, m = V.kit.models[i], PAD = 1.03, N = 4, w = Math.ceil(2 * m.rb * PAD * px / 4) * 4, h = v === 4 ? w : Math.ceil(m.hb * PAD * px / 4) * 4, W = w * N, H = h * N;
    const wind = (await import('/src/render/globals.ts')).G.uEmWind.value; /* no waiting after this line: a frame of the game in between would bring its own season back, and a bare tree got its leaves */
    F.season.update(Object.assign(F.season.last.clone(), { x: 0, y: 0, z: 0, w: bare ? 1 : 0 }), true); const blow = wind.z, target = R.getRenderTarget(), auto = R.autoClear; wind.z = 0;
    const T = new I.Target(W, H, { count: 2, depthBuffer: true, type: 1009, minFilter: 1003, magFilter: 1003, generateMipmaps: false }), id = i; let k = 0; for (let g = 0; g * 16 < m.cards; g++) I.leaf.put(k++, id, m.card0 + g * 16); I.leaf.flush(k); k = 0; for (let g = 0; g < m.tubes + m.ribbons; g++) I.wood.put(k++, id, m.wood0 + g * 16); I.wood.flush(k);
    const L = I.list[v === 4 ? 8 : v], c = I.cam, far = 60; c.left = -(w / px) / 2; c.right = w / px / 2; c.top = h / px / 2; c.bottom = -c.top; c.near = 1; c.far = 2 * far; c.updateProjectionMatrix(); c.matrixWorld.makeBasis(L.R, L.U, L.D).setPosition(L.D.x * far, m.hb * 0.5 + L.D.y * far, L.D.z * far); c.matrixWorldInverse.copy(c.matrixWorld).invert(); I.uView.value.copy(L.D); I.uFrame.value.setFromMatrix4(c.matrixWorld);
    const col = new (I.clear.constructor)(), alpha = R.getClearAlpha(); R.getClearColor(col); R.setClearColor(0, 0); R.autoClear = true; R.setRenderTarget(T); R.render(I.scene, c);
    // where everything lies, then how much of the sun and of the sky gets there
    const P = new I.Target(W, H, { depthBuffer: true, type: 1015, minFilter: 1003, magFilter: 1003, generateMipmaps: false }), Q = new I.Target(W, H, { depthBuffer: false, type: 1009, minFilter: 1003, magFilter: 1003, generateMipmaps: false }); if (B0.has !== `${i} ${bare}`) { B0.has = `${i} ${bare}`; B0.shadows(m); }
    B0.where(P, c, L.D); B0.gather(Q, P, L.D); const S = new Uint8Array(W * H * 4); R.readRenderTargetPixels(Q, 0, 0, W, H, S); P.dispose(); Q.dispose();
    const A = new Uint8Array(W * H * 4), B = new Uint8Array(W * H * 4); R.readRenderTargetPixels(T, 0, 0, W, H, A, undefined, 0); R.readRenderTargetPixels(T, 0, 0, W, H, B, undefined, 1); R.setRenderTarget(target); R.setClearColor(col, alpha); R.autoClear = auto; wind.z = blow; T.dispose();
    const o = new Uint8Array(w * h * 8 + 8), s = new Float64Array(8); new Uint32Array(o.buffer, 0, 2).set([w, h]);
    for (let y = 0, q = 8; y < h; y++) for (let x = 0; x < w; x++, q += 8) { s.fill(0); for (let b = 0; b < N; b++) for (let d = 0; d < N; d++) { const p = ((y * N + b) * W + x * N + d) * 4; if (A[p + 3] < 128) continue; s[0] += 255; s[1] += A[p]; s[2] += S[p]; s[3] += S[p + 1]; s[4] += B[p + 2]; s[5] += A[p + 1]; s[6] += A[p + 2]; s[7] += B[p]; } for (let j = 0; j < 8; j++) o[q + j] = Math.round(s[j] / (N * N)); }
    let t = ''; for (let j = 0; j < o.length; j += 32768) t += String.fromCharCode(...o.subarray(j, j + 32768)); return btoa(t);
  }, [i, v, px, state === 'bare']);
  writeFileSync(resolve(out, `${name}.bin`), Buffer.from(r, 'base64')); if (v >= 3) console.log(`${name.slice(0, -2)}  ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
writeFileSync(resolve(out, 'pics.json'), JSON.stringify({ models, pictures: info })); await browser.close(); await server.close(); process.exit(0);
