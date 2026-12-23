// Development pages read the ground build that is not published yet: import this first, then the page itself.
//   ?stage=1 ground from .cache/ground/stage (tools/ground/publish.py), with its records for world.json   &pieces=1 buildings, stairs and walls from .cache/ground/bstage
const q = new URLSearchParams(location.search);
if (q.has('stage')) {
  const f = window.fetch.bind(window), dir = `/.cache/ground/${q.get('stage') === '1' ? 'stage' : q.get('stage')}/`, rec = await (await f(`${dir}record.json`)).json() as Record<string, unknown>, has = new Map<string, Promise<Response>>();
  window.fetch = async (u, o) => {
    const url = String(u instanceof Request ? u.url : u), m = /assets\/((?:ground|world)\/[\w./]+)/.exec(url); if (!m) return f(u, o);
    if (m[1] === 'world/world.json') { const w = await (await f(u, o)).json(); for (const [k, v] of Object.entries(rec)) { const p = k.split('.'), last = p.pop()!; let t = w; for (const x of p) t = t[x]; t[last] = v; } return new Response(JSON.stringify(w), { headers: { 'content-type': 'application/json' } }); }
    if (!has.has(m[1])) has.set(m[1], f(dir + m[1])); const r = (await has.get(m[1])!).clone(); return r.ok && !(r.headers.get('content-type') ?? '').includes('html') ? r : f(u, o);
  };
}
if (q.has('pieces')) {
  const f = window.fetch.bind(window), has = new Map<string, Promise<Response>>();
  window.fetch = async (u, o) => { const m = /assets\/buildings\/([\w./+-]+)/.exec(String(u instanceof Request ? u.url : u)); if (!m) return f(u, o); if (!has.has(m[1])) has.set(m[1], f(`/.cache/ground/bstage/${m[1]}`)); const r = (await has.get(m[1])!).clone(); return r.ok && !(r.headers.get('content-type') ?? '').includes('html') ? r : f(u, o); };
}
export {};
