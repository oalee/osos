import { useEffect, useState } from "preact/hooks";
import { Data, loadData } from "./data";
import { redirectToProjects, useRoute } from "./router";
import { Status } from "./Status";
import { Views } from "./Views";

// The header and the bottom bar are the site's one bar (shell/topbar.js), so the Explorer draws none. Status keeps its route and is reached
// by address or the footer link; everything else is the ideas screens and the workspace. The old map's address (#/map) opens the graph view (D-041).
export function App() {
  const route = useRoute();
  const [data, setData] = useState<Data | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const status = route.path === "/status";
  const load = () => { setErr(null); loadData().then(setData, (e) => setErr(String(e.message || e))); };
  // the status page's data is fetched only when it is opened; the ideas view reads its own small file
  useEffect(() => { if (status && !data) load(); }, [status]);
  useEffect(() => { if (route.path === "/projects") redirectToProjects(route.params); }, [route.path]);
  useEffect(() => { if (status) document.title = "Status · OSOS"; }, [status]);
  return (
    <div class="shell">
      <main id="main">
        {!status && route.path !== "/projects" && <Views route={route} />}
        {status && err && <div class="notice" role="alert"><p><strong>The data could not be loaded.</strong> {err}</p><button onClick={load}>Try again</button></div>}
        {status && !data && !err && <p class="muted pad" role="status">Loading…</p>}
        {status && data && <Status data={data} />}
      </main>
    </div>
  );
}
