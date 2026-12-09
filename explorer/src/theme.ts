import { useEffect, useState } from "preact/hooks";

// Theme preference: "system" (default), "light" or "dark"; remembered in localStorage (DESIGN rule 13).
export type Pref = "system" | "light" | "dark";
const KEY = "osos.theme";
const mq = () => window.matchMedia("(prefers-color-scheme: dark)");

export function getPref(): Pref {
  try { const v = localStorage.getItem(KEY); if (v === "light" || v === "dark") return v; } catch { /* private mode */ }
  return "system";
}
export function isDark(p: Pref = getPref()) { return p === "dark" || (p === "system" && mq().matches); }
export function applyTheme(p: Pref = getPref()) {
  const r = document.documentElement;
  if (p === "system") r.removeAttribute("data-theme"); else r.setAttribute("data-theme", p);
  window.dispatchEvent(new Event("osos-theme"));
}
export function setPref(p: Pref) {
  try { if (p === "system") localStorage.removeItem(KEY); else localStorage.setItem(KEY, p); } catch { /* ignore */ }
  applyTheme(p);
}
export function useDark() {
  const [d, setD] = useState(isDark());
  useEffect(() => {
    const f = () => setD(isDark()); const q = mq();
    q.addEventListener("change", f); window.addEventListener("osos-theme", f);
    return () => { q.removeEventListener("change", f); window.removeEventListener("osos-theme", f); };
  }, []);
  return d;
}
export function usePref(): [Pref, (p: Pref) => void] {
  const [p, setP] = useState<Pref>(getPref());
  return [p, (v) => { setP(v); setPref(v); }];
}
