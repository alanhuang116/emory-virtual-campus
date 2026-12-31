# Making everything again from GitHub

## 中文：电脑上的文件夹丢了怎么办

所有内容都在这一个项目里，不需要别的备份。

| 内容 | 在哪里 | 谁能看到 |
|---|---|---|
| 程序、文字、成品模型、贴图、声音、地图 | git 本身（`main` 分支） | 所有人 |
| 两部影片、无人机短片、真人语音 | [Releases](https://github.com/alanhuang116/emory-virtual-campus/releases) 里的 `film`、`year`、`drone`、`voice` | 所有人 |
| 制作素材：测量数据、人物原件、建筑导出、地面、植物、录音、影片母版 | 同一页上的草稿 `sources` | 只有登录后的项目主人 |
| 别人拍的参考照片、工作笔记 | 草稿 `sources-private`，**永远不要点“发布”** | 只有登录后的项目主人 |

**第一次准备（只做一次）**：安装 [Git](https://git-scm.com)、[Node.js](https://nodejs.org) 20 或更新、[Python 3.11](https://www.python.org/downloads/)（64 位）和 [GitHub 命令行工具](https://cli.github.com)，然后运行 `gh auth login`，用项目主人的账号登录。

**只想让网站重新跑起来（约 1 分钟）：**

```sh
git clone https://github.com/alanhuang116/emory-virtual-campus.git
cd emory-virtual-campus
npm ci
npm run dev
```

**连同全部素材一起取回**（下载约 20 GB，解开后约 28 GB；一共要留出约 50 GB 空间）：

```sh
python tools/backup.py fetch ../sources
python tools/backup.py restore ../sources
```

第二条命令把每个文件放回原来的位置，并逐个核对。最后显示 `0 wrong, 0 missing` 就是全部完好，这时 `../sources` 可以删掉。
之后想修改或重做模型、地面、人物，按下面的英文说明做，或者直接把这一页交给编程助手。

---

This page is for whoever wants to change what the campus is made of, or has lost the working copy. To run or change the program alone, `npm ci` and `npm run dev` are enough: every finished file is in git.

## What lies where

* **git**, branch `main`: program, texts, tools, and the finished files in `public/assets` that the tools make.
* **Releases `film`, `year`, `drone`, `voice`**: the films and the recorded voices. `.github/workflows/pages.yml` fetches the last three when it builds the site, so they have to stay.
* **Draft of a release, `sources`**: the working material, everything in `.cache` that cannot simply be made again. A draft is seen only by those who may write to the repository; others get "404".
* **Draft `sources-private`**: photographs that other people have taken and that were only looked at, and working notes. It must never be published.

`tools/backup.py` knows the packages. Each is a zip of less than 2 GB, or several, with a list (`.tsv`) of the SHA-1, size and time of every file.

| Package | Unpacked | What |
|---|---|---|
| `01-maps-and-survey` | 1.0 GB | OpenStreetMap, the laser survey of 2018, the aerial photograph of 2025, and the grids made from them |
| `02-people-raw` | 6.6 GB | the people of the Rocketbox library, recorded movements |
| `03-people-made` | 4.3 GB | the 156 people of the campus with their clothes, before they are packed |
| `04-ground` | 3.3 GB | scans of lawn and paving, every step of the ground |
| `05-buildings` | 0.7 GB | one export for each house, its rear faces, materials, wishes to the ground |
| `06-plants` | 3.1 GB | scans of leaves and bark, twigs |
| `07-things-and-animals` | 2.1 GB | benches, cars, tools, birds, squirrels |
| `08-sound-music-voices` | 0.8 GB | recordings, music, references of the voices |
| `09-fonts-sky-and-others` | 0.1 GB | fonts, stars, the department's logo |
| `10-films` | 0.4 GB | sound, music, titles, camera scripts and studio of the films |
| `11-programs` | 0.6 GB | texture encoder, ffmpeg, all Python packages as files |
| `12-film-masters` | 4.4 GB | the shots of "A Year in One Day" and its master without titles |
| `13-small-additions` | 0.5 GB | small things that a trial of this page found missing, and the photographs of the trees that the pictures of distant trees are put together from |
| `80-pictures-and-short-film` | 0.6 GB | stills in 4K, the short film of the drone, early trials |
| `90-…`, `91-…` | 1.9 GB | only in `sources-private`: nothing here needs them |

## Putting it back

```sh
python tools/backup.py fetch ../sources          # needs `gh auth login` as the owner; may be started again at any moment, what is there and right is kept
python tools/backup.py restore ../sources        # one minute; "0 wrong, 0 missing" for every package
```

A plain unzip is not enough: zip files keep only every second second, and the lists of rear faces (`tools/buildings/peep.py`) know the export they belong to by its exact time. Both commands take names of packages if only some are wanted.

## The tools

Everything was made on Windows 11 with Python 3.11 (64 bit), Node 20 and Chrome. The graphics card is only needed where the table says so.

```sh
python -m venv .cache/tools/venv
.cache/tools/venv/Scripts/python.exe -m pip install -r tools/requirements.txt
.cache/tools/venv/Scripts/python.exe -m pip install --no-deps opencv-python-headless==5.1.0.95 tokenizers==0.21.4
```

Without the net, add `--no-index --find-links .cache/tools/wheels` to both lines. The encoder for textures (KTX-Software 4.4.2) and ffmpeg come with the package `11-programs`. New voices need a kit of their own, about 20 GB (`tools/voice/speak.py` says what is in it); the voices that exist do not.

`PY` below stands for `.cache/tools/venv/Scripts/python.exe -X utf8`. All commands run from the root of the project.

## Making things again

Only what has changed needs its step. The head of every script says more; the order counts.

| Part | Commands | Time |
|---|---|---|
| **All that hangs on the houses** | `node tools/refresh.mjs` (or only some steps: `pack props shrubs ivy treads windows light lamps seal paths`), after `paths` always `node tools/characters/wheels.mjs` and `node tools/characters/stairs.mjs` | 8 min, and 5 min |
| One house by hand | `PY tools/buildings/landmarks/<file>.py`, then the steps above (`docs/buildings/KIT.md`) | 15 s |
| Houses by rule | `PY tools/buildings/generate.py way/<number> …` | 10 s each |
| Faces nobody can see | `PY tools/buildings/peep.py --stale --all --jobs 13`, `PY tools/buildings/above.py --all --jobs 6`, for every house whose export is new, before `pack` | minutes per house |
| Materials of the houses | `PY tools/buildings/textures/build.py` (graphics card) | minutes |
| **Ground** | `PY tools/ground/build_all.py [from] [to]`, then `node tools/refresh.mjs` | 22 min from the first step |
| One place of the ground: paving, a walk, a crossing | an entry in `tools/ground/places.json`; for crossings and lines a row in `BY_HAND`, `NOT` or `LINES` of `tools/ground/markings.py`. Then the two commands above, the first one as `LATE_FROM=final_x.pkl PY tools/ground/build_all.py late` (`final_x.pkl` is the layout before all such corrections). Where a street or a kerb has moved, also `PY tools/props/pack_places.py` (heights of things, lanes of the cars) and `PY tools/play/shuttle_path.py` (way of the bus) | 10 min |
| Maps and terrain | `PY tools/geo/build_terrain.py`, `build_buildings.py`, `build_trees.py`, `build_paths.py`, `build_names.py`, `thickets.py`; to survey again from the net: `fetch_lidar.py`, `fetch_naip.py`, `register_naip.py` | minutes |
| **Trees** | the order stands at the head of `tools/vegetation/build.mjs` | minutes; `pictures.mjs` needs the graphics card. Give it the names of the models that have changed: it would photograph all the others again too |
| **People** | the order stands at the head of `tools/characters/encode.mjs`; movements: `build_anim.py` | half a minute for one person, a quarter of an hour to pack all 156, 1 min for the movements |
| Things | `PY tools/props/run.py` (the step `props` above). It places everything anew by its rules, and small things of daily life then lie elsewhere; the places in use are in `data/geo/props.json` | 3 min |
| Animals | `PY tools/life/build.py`, `node tools/life/build.mjs` | 2 min |
| Sounds | `node tools/audio/decode.mjs`, `PY -I tools/audio/build.py`; music: `music.py` | 1 min |
| Voices | `node tools/voice/lines.mjs`, `tools/voice/record.py`, `node tools/voice/pack.mjs`, then the files go to the release `voice` | hours |
| Fonts, icons, map relief | `PY -I tools/ui/fonts.py build`, `node tools/ui/icons.mjs`, `node tools/ui/ramps.mjs`, `PY -I tools/ui/relief.py` | 1 min |
| Sky | `node tools/sky/build_stars.mjs`, `bake_noise.mjs`, `bake_light.mjs` (the last two: graphics card) | minutes |

Then look at it (`npm run dev`, `node tools/shot.mjs`), test it (`node tools/play/check.mjs`, `node tools/perf.mjs`; browsers for `tools/browsers.mjs`: `npx playwright-core install firefox webkit`), and push to `main`: that builds and publishes the site.

If the repository itself had to be set up anew: Settings → Pages → Source "GitHub Actions", and the releases `year`, `drone` and `voice` with their files, without which the site is not built.

## What comes out

On 30 December 2026 all this was tried in an empty folder with nothing but git and the packages, on the computer on which the campus was made (32 threads, GeForce RTX 4090). Every file came back whole. Made again and compared with the published files:

* **The same, byte for byte:** all houses and their materials, treads of the stairs, ivy, windows, daylight, sounds, music, movements, birds and squirrels, the shapes of the trees with their leaves and bark, the pictures of distant trees (put together from the photographs in the package), clouds, stars, icons.
* **The same but for rounding:** a house modelled anew (92 of 27,548 corners come in another order), the rooms behind the windows, map relief, fonts, the terrain far away. The people are the same persons, with up to one corner in a hundred more or fewer.
* **The ground from its first step:** the same height at nine points of ten, within 5 cm at 99 of 100. The rest lies at walls and steps, where an edge may come out a little elsewhere. So begin with the step that has changed, not with the first.
* **Other by rule:** the places of small things (see "Things"), and with them shrubs, lamps and footways round about.

Three things that are published are better kept than made again, unless what they show has changed:

* `public/assets/sky/light.bin.gz`. All entries with a sun come out the same. Those for nights with a moon were measured before the moon got its present strength, and the nights have since been judged by eye with them.
* `public/assets/ground/outer*.ktx2`, the land beyond the campus. A new run paints a grey piece beyond its northern edge green. After a run: `git checkout -- "public/assets/ground/outer*.ktx2"`.
* The photographs of the trees in `.cache/vegetation/pics`. Most are of 22 December; the tool of today gives crowns a somewhat deeper shade.

## Keeping the copy fresh

After work that changes something in `.cache`:

```sh
python tools/backup.py list                              # sizes
python tools/backup.py pack ../sources 05-buildings      # the packages that have changed
python tools/backup.py send ../sources 05-buildings      # in place of the old ones, compared by SHA-256
```

## What is not kept

About 100 GB of test pictures, old builds, frames of the films and caches: all of it can be made again or is of no more use. So are the models for speech, which their makers publish.

