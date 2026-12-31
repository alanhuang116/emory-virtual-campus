"""The working material of the campus, packed for safe keeping and put back again.

git holds the program, the texts and the finished files of the game (public/assets). What those files were made of lies in .cache, which git leaves out: surveys, scans, recordings, the
exports of the houses, the state of the ground. This packs all of it that cannot simply be made again into zip files of less than 2 GB, as large as a file of a GitHub release may be.

  python tools/backup.py fetch FOLDER [group …]   downloads the packages from the project's page at GitHub (only its owner can: they lie in drafts of releases; `gh auth login` first)
  python tools/backup.py restore FOLDER [group …] puts everything back into this copy of the project, with its exact times, and checks every file
  python tools/backup.py check FOLDER [group …]   only compares .cache with the lists
  python tools/backup.py list                     the groups and their sizes
  python tools/backup.py pack FOLDER [group …]    writes <group>.zip (-part2 …) and <group>.tsv, a list with the SHA-1, size and time of every file
  python tools/backup.py send FOLDER [group …]    uploads what `pack` has written, in place of what is there, and compares the SHA-256 that GitHub reports

Use `restore`, not a plain unzip: the lists of rear faces (tools/buildings/peep.py) know the export they belong to by its time, and zip files keep only every second second.
The packages lie in two drafts, `sources` and `sources-private`. The second one, the groups that begin with 9, must never be published: photographs taken by others, private notes.
docs/REBUILD.md tells how to go on after a restore."""
import hashlib, os, re, subprocess, sys, time, zipfile, zlib

REPO = "alanhuang116/emory-virtual-campus"; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); JUNK = r"\.(log|err|tmp)$|\.tmp\.npz$|/__pycache__/"
GROUPS = {  # name: (folders of .cache to look through, what goes in, what stays out)
    "01-maps-and-survey": (["raw", "geo"], r"^(raw/(osm|lidar2018|ept_index)/|raw/[^/]+$|geo/)", JUNK),
    "02-people-raw": (["raw/rocketbox", "raw/gait", "raw/cmu", "raw/mesh2motion", "raw/gso"], r".", JUNK),
    "03-people-made": (["work/characters"], r"^work/characters/((people|wardrobe|anim|mesh|bags|straps|scarf|chair|var|m2m)/|[^/]+$)", r"/(shots|tmp|wt|old)/|" + JUNK),
    "04-ground": (["ground"], r"^ground/((tex|pieces|flat|stage|texnew)/|[^/]+$)", r"^ground/(final_(?!x\.pkl)|heights_0|base_0|footprints_(b|n)|tiles_b5|auto_v6|h1\d\d\d|hstage|hdiff|red_v6|seg_v6|prob\.npy|photo_q|brs\.npy|gb\.npy|ndv\.npy|pls\.npy|ksd|hsteps|gpts0|up_[ab]\.json|drawn_img|kl\.pkl)|^ground/[^/]+\.(png|jpg|txt)$|" + JUNK),
    "05-buildings": (["buildings", "work/bmat", "work/bpack", "work/centre", "work/quad", "work/quadfour", "work/few", "work/amuc", "work/complex", "work/dobbs", "work/eagle", "work/holmes", "work/raoul", "work/turman", "work/peep", "work."], r"^buildings/|^work/bmat/((src|tex|holes)/|sheets_cache)|^work/bpack/(facts\.json|massing\.npz)|^work/(centre|quad|quadfour|few|amuc|complex|dobbs|eagle|holmes|raoul|turman|peep)/|^work/bridges_[a-z]+\.json$", r"^work/(?!bmat)[^/]+/.*\.(png|jpg)$|/_dev-|" + JUNK),
    "06-plants": (["vegetation"], r"^vegetation/((src|tiles|sprites|packb|maple_a|fine2)/|[^/]+$)", r"^vegetation/[^/]+\.(txt|jpg|png)$|" + JUNK),
    "07-things-and-animals": (["props", "life"], r"^props/((hand|veh|obja|baked|tex|dry|clay)/|[^/]+$)|^life/((birds|models|build)/|[^/]+$)", r"/(shots|scr)/|^props/[^/]+\.(txt|jpg|png)$|" + JUNK),
    "08-sound-music-voices": (["audio-src", "audio-work", "voice"], r"^audio-src/|^audio-work/((pack|out)/|music/(buckley|src)/)|^voice/((spare|cast)/|[^/]+\.(json|txt)$|voice-zh-g2)", JUNK),
    "09-fonts-sky-and-others": (["font-src", "sky", "logo", "licences", "pits"], r".", JUNK),
    "10-films": (["film2/sound", "film2/music", "film2/voice", "film2/page", "film2/props", "film2/keep/photo", "film2/keep/scripts", "film2/keep/studio", "film2.", "film3", "film/shots", "film/over", "film/page", "film."], r"^film2/(sound|music|page|keep)/|^film/(shots|over|page)/|^film/[^/]+\.(mjs|py|json|md|ts|bak)$|^film2/voice/(?!.*_v[345]_|.*_v[345]\.)|^film2/props/bricks/|^film2/[^/]+\.(mjs|py|json|md|ts|srt|vtt)$|^film3/", JUNK),
    "11-programs": (["tools/ktx", "tools/audio", "tools/wheels"], r"^tools/(ktx/app|audio|wheels)/", JUNK),
    "12-film-masters": (["film2/keep/shots", "film2/keep/master"], r".", r"/shots/year_master|" + JUNK),
    "13-small-additions": (["props/avatars", "life/py", "raw/dem_probe", "ground/agree", "vegetation/pack", "vegetation/packf", "vegetation/pics"], r".", JUNK),
    "80-pictures-and-short-film": (["../film"], r"^\.\./film/(无人机短片|无人机照片|LinkedIn|朋友圈|新片试渲染|.*\.txt)", JUNK),
    "90-private-reference-photos": (["ref"], r".", r"\.html?$|/_dlg/Winship_Clinic|^ref/centre/studentcenter/(index|rejected)\.json|^ref/centre/studentcenter/sources\.txt|/sitemap\.xml$|/pylibs/|\.pyc$|" + JUNK),
    "91-private-notes-and-scripts": (["kit", "scripts"], r".", JUNK),
}
LIMIT = 1750 * 2**20
# Folders in which the tools leave pictures to look at and work files, and which most of them take for granted.
EMPTY = """tmp vite shots shots/life shots/ui shots/peep shots/views shots/hands shots/voice shots/devices shots/bridges/v7 shots/winship-garden views/sheets ground/agree ground/bstage ground/stage/flat
ground/stage/ground props/shots props/surf props/dry vegetation/pack vegetation/packf vegetation/pics voice/site work/characters/stairs/tmp work/characters/wheels/tmp buildings_test""".split()


def walk(sub, deep=True):
    """Files below a folder of .cache; junctions are left alone, they lead somewhere else."""
    base = os.path.normpath(os.path.join(ROOT, ".cache", sub))
    if not os.path.isdir(base): return
    for e in sorted(os.scandir(base), key=lambda e: e.name):
        rel = sub + "/" + e.name; st = e.stat(follow_symlinks=False)
        if getattr(st, "st_file_attributes", 0) & 0x400 or e.is_symlink(): continue
        if e.is_dir():
            if deep: yield from walk(rel)
        else: yield rel, e.path, st.st_size, st.st_mtime_ns


def members(name):
    subs, a, b = GROUPS[name]; into, out = re.compile(a), re.compile(b); seen = set()
    for s in subs:
        for rel, path, size, t in walk(s.rstrip("."), not s.endswith(".")):  # a dot at the end: only the files that lie directly in it
            if rel not in seen and into.search(rel) and not out.search(rel): seen.add(rel); yield os.path.normpath(".cache/" + rel).replace("\\", "/"), path, size, t


def pays(path, size):
    """Does it get smaller at all? Tried on its beginning and its middle."""
    if size < 512: return False
    with open(path, "rb") as f:
        d = f.read(131072)
        if size > 1 << 20: f.seek(size // 2); d += f.read(131072)
    return len(zlib.compress(d, 3)) < len(d) * .95


def pack(folder, name):
    t0 = time.time(); made, lines, raw = [], [], 0
    def start(): return zipfile.ZipFile(os.path.join(folder, f"{name}{'-part' + str(len(made) + 1) if made else ''}.zip.part"), "w", allowZip64=True)
    def finish(z): z.close(); made.append(z.filename[:-5]); os.replace(z.filename, made[-1])
    z = start()
    for arc, path, size, t in members(name):
        if z.fp.tell() > LIMIT or z.fp.tell() + size > LIMIT * 1.09 and size > 300 * 2**20: finish(z); z = start()
        i = zipfile.ZipInfo(arc, time.localtime(max(t / 1e9, 315619200))[:6]); i.compress_type = zipfile.ZIP_DEFLATED if pays(path, size) else zipfile.ZIP_STORED; h = hashlib.sha1()
        with open(path, "rb") as f, z.open(i, "w", force_zip64=size > 2**31 - 1) as g:
            while d := f.read(1 << 20): h.update(d); g.write(d)
        lines.append(f"{h.hexdigest()}\t{size}\t{t}\t{arc}"); raw += size
    finish(z)
    with open(os.path.join(folder, name + ".tsv"), "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(lines) + "\n")
    print(f"{name}: {len(lines)} files, {raw / 2**30:.2f} GB, packed {sum(map(os.path.getsize, made)) / 2**30:.2f} GB in {len(made)} zip, {time.time() - t0:.0f} s", flush=True)


def listed(folder, name):
    with open(os.path.join(folder, name + ".tsv"), encoding="utf-8") as f: return [(h, int(s), int(t), p) for h, s, t, p in (l.rstrip("\n").split("\t") for l in f)]


def restore(folder, name):
    for d in EMPTY: os.makedirs(os.path.join(ROOT, ".cache", *d.split("/")), exist_ok=True)
    t0 = time.time(); want = {p: (h, s, t) for h, s, t, p in listed(folder, name)}; wrong, done = [], set()
    for f in sorted(os.listdir(folder)):
        if not re.fullmatch(re.escape(name) + r"(-part\d+)?\.zip", f): continue
        with zipfile.ZipFile(os.path.join(folder, f)) as z:
            for i in z.infolist():
                p = i.filename
                if p not in want or p.startswith("/") or ".." in p.split("/") or ":" in p: wrong.append(p); continue  # only what the list knows, and only inside the project
                h, s, t = want[p]; to = os.path.join(ROOT, *p.split("/")); os.makedirs(os.path.dirname(to), exist_ok=True); k = hashlib.sha1()
                with z.open(i) as r, open(to, "wb") as w:
                    while d := r.read(1 << 20): k.update(d); w.write(d)
                os.utime(to, ns=(t, t)); done.add(p)
                if k.hexdigest() != h: wrong.append(p)
    missing = [p for p in want if p not in done]; print(f"{name}: {len(done)} files put back, {len(wrong)} wrong, {len(missing)} missing, {time.time() - t0:.0f} s", *wrong[:5], *missing[:5], flush=True); return not wrong and not missing


def gh(*a): return subprocess.run(["gh", *a, "-R", REPO], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)


def draft(name): return "sources-private" if name.startswith("9") else "sources"


def there(tag):
    """What lies in a draft: name -> (size, sha256)."""
    r = gh("release", "view", tag, "--json", "assets", "--jq", '.assets[]|[.name,.size,.digest]|@tsv')
    if r.returncode: raise SystemExit(f"{tag}: {r.stderr.strip()} (log in with `gh auth login` as the owner of the project)")
    return {n: (int(s), d.removeprefix("sha256:")) for n, s, d in (l.split("\t") for l in r.stdout.splitlines())}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while d := f.read(1 << 22): h.update(d)
    return h.hexdigest()


def files_of(names, name): return sorted(n for n in names if re.fullmatch(re.escape(name) + r"(-part\d+)?\.zip|" + re.escape(name) + r"\.tsv", n))


def fetch(folder, name):
    have = there(draft(name)); mine = files_of(have, name); ok = bool(mine)
    for n in mine:
        to = os.path.join(folder, n)
        for k in range(6):  # a large file may need more than one try; what is there and right is not fetched again
            if os.path.exists(to) and os.path.getsize(to) == have[n][0] and sha256(to) == have[n][1]: break
            gh("release", "download", draft(name), "-p", n, "-D", folder, "--clobber")
        else: ok = False; print("could not be fetched:", n, flush=True)
    print(f"{name}: {len(mine)} files fetched" if ok else f"{name}: NOT complete", flush=True); return ok


def send(folder, name):
    tag = draft(name); mine = files_of(os.listdir(folder), name); ok = bool(mine); old = there(tag)
    for n in mine:
        want = (os.path.getsize(os.path.join(folder, n)), sha256(os.path.join(folder, n)))
        for k in range(6):
            if there(tag).get(n) == want: break
            gh("release", "upload", tag, os.path.join(folder, n), "--clobber")
        else: ok = False; print("could not be sent:", n, flush=True)
    if ok:
        for n in set(files_of(old, name)) - set(mine): gh("release", "delete-asset", tag, n, "--yes")  # a part that the group no longer has
    print(f"{name}: {len(mine)} files sent" if ok else f"{name}: NOT complete", flush=True); return ok


def check(folder, name):
    bad = [p for h, s, t, p in listed(folder, name) if not os.path.isfile(q := os.path.join(ROOT, *p.split("/"))) or os.path.getsize(q) != s or os.stat(q).st_mtime_ns != t]; print(f"{name}: {len(bad)} missing or changed", *bad[:8], flush=True); return not bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); do = sys.argv[1] if len(sys.argv) > 1 else ""
    if do == "list":
        for n in GROUPS: m = list(members(n)); print(f"{sum(v[2] for v in m) / 2**30:6.2f} GB {len(m):6d} files  {n}")
    elif do in ("fetch", "restore", "check", "pack", "send") and len(sys.argv) > 2:
        folder = os.path.abspath(sys.argv[2]); os.makedirs(folder, exist_ok=True)
        names = sys.argv[3:] or [n for n in GROUPS if do in ("pack", "fetch") or os.path.exists(os.path.join(folder, n + ".tsv"))]
        if wrong := [n for n in names if n not in GROUPS]: raise SystemExit("unknown group: " + ", ".join(wrong))
        ok = [{"fetch": fetch, "restore": restore, "check": check, "pack": pack, "send": send}[do](folder, n) for n in names]; sys.exit(0 if do == "pack" or all(ok) else 1)
    else: print(__doc__); sys.exit(2)
