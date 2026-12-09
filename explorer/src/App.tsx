import { useEffect, useState } from "preact/hooks";
import { Data, loadData } from "./data";
import { href, useRoute } from "./router";
import { Projects } from "./Projects";
import { MapView } from "./MapView";
import { Status } from "./Status";

const TABS: [string, string][] = [["/projects", "Projects"], ["/map", "Map"], ["/status", "Status"]];

export function App() {
  const route = useRoute();
  const [data, setData] = useState<Data | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const load = () => { setErr(null); loadData().then(setData, (e) => setErr(String(e.message || e))); };
  useEffect(load, []);
  const path = TABS.some((t) => t[0] === route.path) ? route.path : "/projects";
  useEffect(() => {
    document.title = (TABS.find((t) => t[0] === path)?.[1] ?? "Projects") + " · OSOS Explorer";
  }, [path]);

  return (
    <div class={"shell " + (path === "/map" ? "shell-map" : "")}>
      <header class="top">
        <a class="brand" href={href("/projects")}>OSOS Explorer</a>
        <nav class="tabs" aria-label="Explorer">
          {TABS.map(([p, label]) => (
            <a href={href(p)} aria-current={path === p ? "page" : undefined}>{label}</a>
          ))}
        </nav>
        <a class="back" href="/en/">Back to OSOS</a>
      </header>
      <main id="main">
        {err && (
          <div class="notice" role="alert">
            <p><strong>The data could not be loaded.</strong> {err}</p>
            <button onClick={load}>Try again</button>
          </div>
        )}
        {!data && !err && <p class="muted pad" role="status">Loading…</p>}
        {data && path === "/projects" && <Projects data={data} params={route.params} />}
        {data && path === "/map" && <MapView data={data} params={route.params} />}
        {data && path === "/status" && <Status data={data} />}
      </main>
    </div>
  );
}
