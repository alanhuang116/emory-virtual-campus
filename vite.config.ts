import { defineConfig, type Plugin } from 'vite';
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

// Sandbox pages live in dev/*.html and are only served, never shipped, unless DEV_PAGES=1.
const dev = resolve(__dirname, 'dev');
const devPages = process.env.DEV_PAGES && existsSync(dev)
  ? Object.fromEntries(readdirSync(dev).filter((f) => f.endsWith('.html')).map((f) => [f.slice(0, -5), resolve(dev, f)]))
  : {};

/** `virtual:assets`: size and content hash of everything the game downloads, so that browsers can keep unchanged files for ever. */
function assetList(): Plugin {
  const root = resolve(__dirname, 'public/assets'); let build = false;
  const walk = (dir: string, at: string, out: Record<string, [number, string]>): typeof out => {
    for (const e of readdirSync(join(root, dir), { withFileTypes: true })) {
      const p = at + e.name; if (e.isDirectory()) walk(p, `${p}/`, out);
      else { const b = readFileSync(join(root, p)); out[p] = [b.length, createHash('sha256').update(b).digest('base64url').slice(0, 8)]; }
    }
    return out;
  };
  return {
    name: 'asset-list', configResolved(c) { build = c.command === 'build'; },
    resolveId(id) { return id === 'virtual:assets' ? '\0virtual:assets' : null; },
    load(id) { return id === '\0virtual:assets' ? `export default ${JSON.stringify(build && existsSync(root) ? walk('', '', {}) : {})}` : null; },
  };
}

export default defineConfig({
  base: './',
  plugins: [assetList()],
  cacheDir: process.env.VITE_CACHE_DIR || 'node_modules/.vite',
  assetsInclude: ['**/*.glsl'],
  build: {
    target: 'es2022',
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
