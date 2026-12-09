import { useEffect, useState } from "preact/hooks";
import { Data, loadData } from "./data";
import { href, useRoute } from "./router";
import { Projects } from "./Projects";
import { MapView } from "./MapView";
import { Status } from "./Status";
import { GlobalSearch } from "./Search";
import { Pref, usePref } from "./theme";

const TABS: [string, string][] = [["/map", "Map"], ["/projects", "Find projects"], ["/status", "Status"]];

export function App() {
  const route = useRoute();
  const [pref, setPref] = usePref();
  const [data, setData] = useState<Data | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const load = () => { setErr(null); loadData().then(setData, (e) => setErr(String(e.message || e))); };
  useEffect(load, []);
  const path = TABS.some((t) => t[0] === route.path) ? route.path : "/map";
  useEffect(() => { document.title = (TABS.find((t) => t[0] === path)?.[1] ?? "Map") + " · OSOS Explorer"; }, [path]);
  return (
    <div class={"shell " + (path === "/map" ? "shell-map" : "")}>
      <header class="top">
        <a class="brand" href={href("/map")}>OSOS Explorer</a>
        <nav class="tabs" aria-label="Explorer">
          {TABS.map(([p, label]) => <a href={href(p)} aria-current={path === p ? "page" : undefined}>{label}</a>)}
        </nav>
        {data && <GlobalSearch data={data} />}
        <label class="theme">Theme
          <select value={pref} onChange={(e) => setPref((e.currentTarget.value as Pref))} aria-label="Colour theme">
            <option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option>
          </select>
        </label>
        <a class="back" href="/en/">Back to OSOS</a>
      </header>
      <main id="main">
        {err && <div class="notice" role="alert"><p><strong>The data could not be loaded.</strong> {err}</p><button onClick={load}>Try again</button></div>}
        {!data && !err && <p class="muted pad" role="status">Loading…</p>}
        {data && path === "/projects" && <Projects data={data} params={route.params} />}
        {data && path === "/map" && <MapView data={data} params={route.params} />}
        {data && path === "/status" && <Status data={data} />}
      </main>
    </div>
  );
}
