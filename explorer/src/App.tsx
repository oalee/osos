import { useEffect, useState } from "preact/hooks";
import { Data, loadData } from "./data";
import { href, redirectToProjects, useRoute } from "./router";
import { Status } from "./Status";
import { Views, loadViews } from "./Views";
import type { ComponentType } from "preact";

const IDEAS_TAB: [string, string] = ["/ideas", "Ideas"];   // people, ideas and every other view; drawn only when /api/graph-views.json exists
const TABS: [string, string][] = [["/map", "Map"], ["/status", "Status"]];
// the ideas view, its areas, one idea and the profiles all sit under the Ideas tab
const isIdeas = (p: string) => p === "/ideas" || p === "/views" || ["/ideas/", "/idea/", "/people/", "/v/", "/r/"].some((x) => p.startsWith(x));

export function App() {
  const route = useRoute();
  const [data, setData] = useState<Data | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [Map_, setMap] = useState<ComponentType<{ data: Data; params: URLSearchParams }> | null>(null);
  const ideas = isIdeas(route.path);
  const [hasIdeas, setHasIdeas] = useState(false);
  useEffect(() => { loadViews().then((x) => setHasIdeas(!!x)); }, []);
  const tabs = hasIdeas ? [IDEAS_TAB, ...TABS] : TABS;
  const load = () => { setErr(null); loadData().then(setData, (e) => setErr(String(e.message || e))); };
  // the map's data and code are fetched only when the map or the status page is opened; the ideas view reads its own small file
  useEffect(() => { if (!ideas && !data) load(); }, [ideas]);
  useEffect(() => { if (!ideas && route.path !== "/status" && !Map_) import("./MapView").then((m) => setMap(() => m.MapView)); }, [ideas, route.path]);
  useEffect(() => { if (route.path === "/projects") redirectToProjects(route.params); }, [route.path]);
  const path = ideas ? "/ideas" : TABS.some((t) => t[0] === route.path) ? route.path : "/map";
  useEffect(() => { document.title = ([IDEAS_TAB, ...TABS].find((t) => t[0] === path)?.[1] ?? "Map") + " · OSOS Explorer"; }, [path]);
  return (
    <div class={"shell " + (path === "/map" ? "shell-map" : "")}>
      <header class="top subtabs">
        <nav class="tabs" aria-label="Explorer">
          {tabs.map(([p, label]) => <a href={href(p)} aria-current={path === p ? "page" : undefined}>{label}</a>)}
        </nav>
      </header>
      <main id="main">
        {ideas && <Views route={route} />}
        {!ideas && err && <div class="notice" role="alert"><p><strong>The data could not be loaded.</strong> {err}</p><button onClick={load}>Try again</button></div>}
        {!ideas && (!data || (path === "/map" && !Map_)) && !err && <p class="muted pad" role="status">Loading…</p>}
        {!ideas && data && Map_ && path === "/map" && <Map_ data={data} params={route.params} />}
        {!ideas && data && path === "/status" && <Status data={data} />}
      </main>
    </div>
  );
}
