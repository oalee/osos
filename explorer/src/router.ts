import { useEffect, useState } from "preact/hooks";

export interface Route { path: string; params: URLSearchParams }

function parse(): Route {
  const h = location.hash.replace(/^#/, "") || "/map";
  const i = h.indexOf("?");
  const path = i < 0 ? h : h.slice(0, i);
  return { path: path || "/map", params: new URLSearchParams(i < 0 ? "" : h.slice(i + 1)) };
}

export function href(path: string, params: Record<string, string | null | undefined> = {}): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v) q.set(k, v);
  const s = q.toString().replace(/%2F/gi, "/").replace(/%2C/gi, ",");
  return "#" + path + (s ? "?" + s : "");
}

export function go(path: string, params: Record<string, string | null | undefined> = {}, replace = false) {
  const target = href(path, params);
  if (replace) history.replaceState(null, "", location.pathname + location.search + target);
  else history.pushState(null, "", location.pathname + location.search + target);
  window.dispatchEvent(new Event("osos-route"));
}

export function useRoute(): Route {
  const [r, setR] = useState(parse());
  useEffect(() => {
    const f = () => setR(parse());
    window.addEventListener("hashchange", f);
    window.addEventListener("popstate", f);
    window.addEventListener("osos-route", f);
    return () => { window.removeEventListener("hashchange", f); window.removeEventListener("popstate", f); window.removeEventListener("osos-route", f); };
  }, []);
  return r;
}

// The project finder is one page, /en/projects/ (docs/PLAN-2026-12-11-PROJECTS.md): the old Explorer address goes there with its filters.
export function redirectToProjects(params: URLSearchParams) {
  const q = new URLSearchParams();
  for (const k of ["q", "topic", "status"]) { const v = params.get(k); if (v) q.set(k, v); }
  const s = q.toString();
  location.replace("/en/projects/" + (s ? "?" + s : ""));
}
