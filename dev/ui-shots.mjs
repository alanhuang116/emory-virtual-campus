// Every screen of the interface in one browser start:  node dev/ui-shots.mjs en 1600x900 [screen,screen…] [extra query]
import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
const [lang = 'en', size = '1600x900', list = '', extra = ''] = process.argv.slice(2);
const all = 'load0,load10,load60,loadBook,loadBack,loadLast,start,hints,play,arrive,prompt,say,sit,guide,turn,behind,names,talk,talk2,gestures,ride,shuttle,card,sheet,menu,map,mapWide,mapPlace,mapSearch,mapRead,mapLayers,mapArt,walks,walk,visit,settings,help,credits,sky,skyWinter,skyNight,photo,shot'.split(','), names = list ? list.split(',') : all, dir = `.cache/shots/ui/${lang}-${size}${extra.replace(/\W+/g, '-')}`;
mkdirSync(dir, { recursive: true }); const f = `${dir}/steps.json`; writeFileSync(f, JSON.stringify(names.map((n) => ({ eval: `return await window.__go(${JSON.stringify(n)})`, wait: /map|walk/.test(n) ? 1100 : /start/.test(n) ? 700 : 450, out: `${dir}/${n}.jpg` }))));
const r = spawnSync(process.execPath, ['tools/shot.mjs', '--page', 'dev/ui.html', '--query', `lang=${lang}${extra ? `&${extra}` : ''}`, '--size', size, '--steps', f, '--settle', '300', '--dpr', process.env.DPR ?? '1'], { encoding: 'utf8' }); console.log(r.stdout.split('\n').filter((l) => !/"saved"|"step"/.test(l)).join('\n'), r.stderr); process.exit(r.status ?? 1);
