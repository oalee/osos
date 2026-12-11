import { useEffect, useState } from "preact/hooks";
import { Data, loadData } from "./data";
import { redirectToProjects, useRoute } from "./router";
import { Status } from "./Status";
import { Views } from "./Views";
import type { ComponentType } from "preact";

// The header and the bottom bar are the site's one bar (shell/topbar.js), so the Explorer draws none. Status and the old map keep their routes
// and are reached by address or the footer link; everything else is the ideas screens.
const OWN = ["/map", "/status"];
const TITLES: Record<string, string> = { "/map": "Map", "/status": "Status" };

export function App() {
  const route = useRoute();
  const [data, setData] = useState<Data | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [Map_, setMap] = useState<ComponentType<{ data: Data; params: URLSearchParams }> | null>(null);
  const ideas = !OWN.includes(route.path) && route.path !== "/projects";
  const load = () => { setErr(null); loadData().then(setData, (e) => setErr(String(e.message || e))); };
  // the map's data and code are fetched only when the map or the status page is opened; the ideas view reads its own small file
  useEffect(() => { if (!ideas && !data) load(); }, [ideas]);
  useEffect(() => { if (!ideas && route.path !== "/status" && !Map_) import("./MapView").then((m) => setMap(() => m.MapView)); }, [ideas, route.path]);
  useEffect(() => { if (route.path === "/projects") redirectToProjects(route.params); }, [route.path]);
  const path = ideas ? "/people" : OWN.includes(route.path) ? route.path : "/map";
  useEffect(() => { document.title = (TITLES[path] ?? "People") + " · OSOS"; }, [path]);
  return (
    <div class={"shell " + (path === "/map" ? "shell-map" : "")}>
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
