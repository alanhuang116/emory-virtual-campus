import { defineConfig, type Plugin, type ViteDevServer } from 'vite';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { gunzipSync } from 'node:zlib';
// @ts-expect-error a tool without types
import { packSoup } from './tools/buildings/pack/soup.mjs';
import { firstPicture } from './tools/views/plugin.ts';

// Sandbox pages live in dev/*.html and are only served, never shipped, unless DEV_PAGES=1.
const dev = resolve(__dirname, 'dev');
const devPages = process.env.DEV_PAGES && existsSync(dev)
  ? Object.fromEntries(readdirSync(dev).filter((f) => f.endsWith('.html')).map((f) => [f.slice(0, -5), resolve(dev, f)]))
  : {};

/** Triangles that stop the visitor: the tools read and write them plain, the campus gets them packed to a third (src/world/buildings/soup.ts). Files only the tools need stay at home. */
const SOUPS = new Set(['ground/walk.bin.gz', 'ground/solid.bin.gz', 'buildings/colliders.bin.gz']), HOME = new Set(['buildings/soup.bin.gz', 'world/trees.bin.gz', 'vegetation/models.bin.gz', 'vegetation/placement.bin.gz']);
function shipped(path: string, b: Buffer): Buffer {
  if (!SOUPS.has(path)) return b; const keep = resolve(__dirname, '.cache/soup', `${createHash('sha256').update(b).digest('hex').slice(0, 16)}.gz`); if (existsSync(keep)) return readFileSync(keep);
  const raw = gunzipSync(b), a = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length) as ArrayBuffer, [n, m] = new Uint32Array(a, 0, 2), out = packSoup(new Float32Array(a, 8, n * 3), new Uint32Array(a, 8 + n * 12, m)) as Buffer; mkdirSync(resolve(__dirname, '.cache/soup'), { recursive: true }); writeFileSync(keep, out); return out;
}

/** `virtual:assets`: size and content hash of everything the game downloads, so that browsers can keep unchanged files for ever; of packed files also the size once unpacked. */
function assetList(): Plugin {
  const root = resolve(__dirname, 'public/assets'); let build = false;
  const walk = (dir: string, at: string, out: Record<string, [number, string, number?]>): typeof out => {
    for (const e of readdirSync(join(root, dir), { withFileTypes: true })) {
      const p = at + e.name; if (e.isDirectory()) walk(p, `${p}/`, out);
      else if (!HOME.has(p)) { const b = shipped(p, readFileSync(join(root, p))); const h = createHash('sha256').update(b).digest('base64url').slice(0, 8); out[p] = p.endsWith('.gz') ? [b.length, h, b.readUInt32LE(b.length - 4)] : [b.length, h]; }
    }
    return out;
  };
  return {
    name: 'asset-list', configResolved(c) { build = c.command === 'build'; },
    resolveId(id) { return id === 'virtual:assets' ? '\0virtual:assets' : null; },
    load(id) { return id === '\0virtual:assets' ? `export default ${JSON.stringify(build && existsSync(root) ? walk('', '', {}) : {})}` : null; },
    // The folder was copied as it is; now the packed files take their place.
    writeBundle(o) { const to = resolve(__dirname, o.dir ?? 'dist', 'assets'); for (const p of SOUPS) if (existsSync(join(to, p))) writeFileSync(join(to, p), shipped(p, readFileSync(join(root, p)))); for (const p of HOME) rmSync(join(to, p), { force: true }); },
  };
}

/** files.json: every part of the program and every picture beside it, for the worker that keeps the campus for the next visit (public/sw.js). */
function fileList(): Plugin {
  const pub = resolve(__dirname, 'public'), more = readdirSync(pub, { withFileTypes: true }).flatMap((e) => (e.isDirectory() && !['assets', 'film', 'year', 'drone'].includes(e.name) ? readdirSync(join(pub, e.name)).map((f) => `${e.name}/${f}`) : []));
  return { name: 'file-list', apply: 'build', enforce: 'post', generateBundle(_o, bundle) { this.emitFile({ type: 'asset', fileName: 'files.json', source: JSON.stringify([...Object.keys(bundle).filter((f) => !/\.(html|map)$/.test(f)), ...more]) }); } };
}

/** The recorded voices (tools/voice) are not part of the project: some seven thousand files, made by a machine, kept with a release. Here they come from where they were made: in `public/` every build would copy them all. */
function voiceFiles(): Plugin {
  const root = resolve(__dirname, process.env.VOICE_DIR || '.cache/voice/site'), give = (server: { middlewares: ViteDevServer['middlewares'] }): void => { server.middlewares.use('/voice', (q, r) => { const f = /^\/([\w-]+\/[\w-]+\.mp3|index\.\w+\.bin)(\?|$)/.exec(q.url ?? '')?.[1], p = f && join(root, f); if (!p || !existsSync(p)) { r.statusCode = 404; r.end(); return; } r.setHeader('Content-Type', p.endsWith('.mp3') ? 'audio/mpeg' : 'application/octet-stream'); r.end(readFileSync(p)); }); };
  return { name: 'voice-files', configureServer: give, configurePreviewServer: give };
}

/** The public address stands in index.html for link previews. SITE=https://… builds the same campus for another address. The list of sources goes along as plain text, for the credits. */
const PUBLISHED = 'https://alanhuang116.github.io/emory-virtual-campus/', SITE = process.env.SITE ? process.env.SITE.replace(/\/*$/, '/') : PUBLISHED;
function siteAddress(): Plugin {
  return { name: 'site-address', transformIndexHtml: { order: 'post', handler: (html) => html.split(PUBLISHED).join(SITE) }, generateBundle() { this.emitFile({ type: 'asset', fileName: 'sources.txt', source: readFileSync(resolve(__dirname, 'docs/SOURCES.md')) }); } };
}

export default defineConfig({
  base: './',
  plugins: [assetList(), firstPicture(), fileList(), siteAddress(), voiceFiles()],
  cacheDir: process.env.VITE_CACHE_DIR || 'node_modules/.vite',
  assetsInclude: ['**/*.glsl'],
  build: {
    target: ['es2020', 'chrome87', 'edge88', 'firefox78', 'safari14'], // iPhones that stay at iOS 15 (WebGL 2) see the campus, older ones the pictures; missing functions: src/core/old.ts, src/core/inflate.ts
    sourcemap: false,
    chunkSizeWarningLimit: 1500,
    rollupOptions: {
      input: { main: resolve(__dirname, 'index.html'), ...devPages },
      output: { manualChunks: { three: ['three'] } },
    },
  },
  resolve: { dedupe: ['three'] },
  // three stays un-bundled in dev so that every module (and every ShaderChunk patch) sees the same instance.
  optimizeDeps: { exclude: ['three'], include: ['three-mesh-bvh'], entries: ['index.html'] },
});
