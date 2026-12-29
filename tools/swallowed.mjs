#!/usr/bin/env node
// Finds code that a comment has swallowed: a `//` in the middle of a long line turns everything after it into words, and neither the type check nor the build says so. (It once took the height of the feet on stairs with it.)
//   node tools/swallowed.mjs        → lists the places, exit 1 when there is one
import { readFileSync, readdirSync } from 'node:fs'; import { execSync } from 'node:child_process';
const KNOWN = [/^ File, little endian: /]; // formats of files, written like code
const list = () => { try { return execSync('git ls-files --cached --others --exclude-standard src dev tools public', { encoding: 'utf8', maxBuffer: 1 << 26, stdio: ['ignore', 'pipe', 'ignore'] }).split('\n'); } catch { return ['src', 'tools'].flatMap((d) => readdirSync(d, { recursive: true }).map((q) => `${d}/${String(q).replaceAll('\\', '/')}`)); } }; // without git: a copy of the files
const files = list().filter((f) => /\.(ts|mjs|js)$/.test(f) && !/\.min\.js$/.test(f)); let found = 0;
/** Where a line comment begins in a line, −1 without one; strings, templates and other comments are passed over. */
function comment(line) {
  let quote = null; for (let i = 0; i < line.length - 1; i++) { const c = line[i]; if (quote) { if (c === '\\') i++; else if (c === quote) quote = null; } else if (c === '"' || c === "'" || c === '`') quote = c; else if (c === '/' && line[i + 1] === '*') { const end = line.indexOf('*/', i + 2); if (end < 0) return -1; i = end + 1; } else if (c === '/' && line[i + 1] === '/' && line[i - 1] !== ':' && line[i - 1] !== '\\') return i; } return -1;
}
for (const f of files) {
  let text; try { text = readFileSync(f, 'utf8'); } catch { continue; }
  text.split('\n').forEach((line, n) => { const at = comment(line.replace(/\r$/, '')); if (at < 0) return; const words = line.slice(at + 2).trimEnd(), signs = (words.match(/[\w)\]]\s*[-+*/]?=\s*[-!\w(\[{'"`]|\)\s*;|;\s*(?:const|let|if|for|return|this|[a-z]\.)\b/g) ?? []).length; if (signs < 2 || !/[;}]$/.test(words) || KNOWN.some((k) => k.test(words))) return; found++; console.log(`${f}:${n + 1}  ${words.trim().slice(0, 160)}`); });
}
console.log(found ? `${found} places where a comment seems to have swallowed code` : `no code in comments (${files.length} files)`); process.exit(found ? 1 : 0);
