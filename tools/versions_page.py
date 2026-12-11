#!/usr/bin/env python3
"""Write /versions/index.html and /osos-versions.json into the current build from site/_snapshots/<name>.json files.
Usage: versions_page.py SNAPSHOTS_DIR DIST"""
import html, json, os, sys
snaps, dist = sys.argv[1:3]
vs = []
for f in os.listdir(snaps):
    if f.endswith(".json"):
        v = json.load(open(os.path.join(snaps, f)))
        v["stored"] = os.path.isdir(os.path.join(snaps, f[:-5]))   # the full copy is still on disk
        vs.append(v)
vs.sort(key=lambda v: (v["date"], v["created"]), reverse=True)
os.makedirs(dist + "/versions", exist_ok=True)
json.dump({"versions": vs}, open(dist + "/osos-versions.json", "w"), indent=1)
rows = ""
for i, v in enumerate(vs):
    note = f'<span class="note">{html.escape(v["note"])}</span>' if v.get("note") else ""
    rows += (f'<li><div><b>{html.escape(v["date"])}</b> <code>{html.escape(v["commit"])}</code>{" <em>latest</em>" if i == 0 else ""}<br>'
             f'{html.escape(v["message"])}{note}</div>'
             + (f'<button data-v="{html.escape(v["name"])}">View the site as it was</button>' if v["stored"] else
                f'<div class="off">Not stored &mdash; can be rebuilt from Git (commit <code>{html.escape(v["commit"])}</code>)'
                f'<code class="local" hidden>tools/build_version.sh {html.escape(v["name"])}</code></div>')
             + '</li>\n')
page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>Versions of OSOS</title>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<link rel="stylesheet" href="/assets/osos-doors.css"><script src="/assets/osos-doors.js"></script>
<style>
body{{font:17px/1.55 system-ui,sans-serif;margin:0;color:#1d2330;background:#fff}}
@media(prefers-color-scheme:dark){{body{{background:#14181f;color:#e6e9ef}}li{{border-color:#333b4a!important}}code{{background:#262d3a!important}}}}
main{{max-width:46rem;margin:0 auto;padding:1rem 1.2rem 3rem}}ul{{list-style:none;padding:0}}
li{{display:flex;gap:1rem;align-items:center;justify-content:space-between;border:1px solid #cfd5df;border-radius:10px;padding:.7rem 1rem;margin:.6rem 0}}
code{{background:#eef1f5;padding:0 .3rem;border-radius:4px}}.note{{display:block;font-size:.85rem;opacity:.75}}
button,.btn{{font:inherit;padding:.5rem .9rem;border-radius:8px;border:1px solid #0b6e6e;background:#0b6e6e;color:#fff;cursor:pointer;white-space:nowrap}}
a.btn{{text-decoration:none;display:inline-block}}
.off{{font-size:.85rem;opacity:.8;max-width:16rem}}.local{{display:block;margin-top:.3rem;word-break:break-all}}
@media(max-width:560px){{li{{flex-direction:column;align-items:stretch}}}}
</style></head><body><main>
<h1>Versions of the whole platform</h1>
<p>Every build is listed. The newest few and the published ones are stored in full; older ones are not stored but can be rebuilt from Git by the author. For a stored version, pick it and the reader, the map (Explorer), the data behind it and the search all show OSOS as it was then. A bar on every page says which version you are in and takes you back to today.</p>
<p><a class="btn" href="/en/" id="today">Stay with today's site</a></p>
<ul>
{rows}</ul>
<script>
if(['localhost','127.0.0.1','::1','[::1]'].indexOf(location.hostname)>-1)document.querySelectorAll('.local').forEach(function(e){{e.hidden=false}});
var cur=(document.cookie.match(/(?:^|;\\s*)osos_version=([^;]+)/)||[])[1];
document.querySelectorAll('button[data-v]').forEach(function(b){{
  if(b.dataset.v===cur){{b.textContent='Viewing this one';b.disabled=true;}}
  b.addEventListener('click',function(){{document.cookie='osos_version='+b.dataset.v+'; Path=/; Max-Age=31536000; SameSite=Lax';location.href='/en/';}});}});
document.getElementById('today').addEventListener('click',function(){{document.cookie='osos_version=; Max-Age=0; Path=/; SameSite=Lax';}});
</script><script src="/osos-version-bar.js" defer></script></main></body></html>'''
open(dist + "/versions/index.html", "w").write(page)
print(f"versions page: {len(vs)} versions, {sum(v['stored'] for v in vs)} stored")
