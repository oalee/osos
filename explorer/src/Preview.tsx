import { useEffect, useRef, useState } from "preact/hooks";
import { Mark } from "./common";
import type { G, N } from "./common";

// C3: a small card for any record link, where the device can hover and on keyboard focus (docs/DESIGN-2026-12-12-CONNECTIONS.md part A, section 2.1 item 5).
// One listener for every link to a record or a person in the Explorer, so no link needs to know about it. It opens after 300 ms, stays while the pointer is
// on it, closes with Escape (focus stays where it was), and never holds the only copy of anything: the same words are on the page it leads to.
// Touch: no preview and no long press; a tap opens the record (the cards already carry title and stage).
const DELAY = 300, LEAVE = 160;
const idOf = (a: HTMLAnchorElement): string | null => {
  const h = a.getAttribute("href") ?? "";
  const m = /^#\/(r|idea)\/([^?]+)/.exec(h) ?? null;
  if (m) return decodeURIComponent(m[2]);
  const p = /^#\/people\/([^/?]+)\/?(\?.*)?$/.exec(h);
  return p ? "person/" + decodeURIComponent(p[1]) : null;
};

export function Preview({ g }: { g: G }) {
  const [shown, setShown] = useState<{ n: N; r: DOMRect; link: HTMLAnchorElement } | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const st = useRef<{ open?: number; close?: number; link?: HTMLAnchorElement | null; dismissed?: HTMLAnchorElement | null }>({});
  const [pos, setPos] = useState<{ left: number; top: number } | null>(null);

  useEffect(() => {
    const s = st.current;
    const clear = () => { clearTimeout(s.open); clearTimeout(s.close); };
    const close = () => { clear(); setShown(null); setPos(null); };
    const linkOf = (t: EventTarget | null) => { const a = (t as HTMLElement | null)?.closest?.("a") as HTMLAnchorElement | null; return a && !a.closest(".preview") && idOf(a) ? a : null; };
    const want = (a: HTMLAnchorElement, delay: number) => {
      if (s.dismissed === a) return;
      clear(); s.link = a;
      s.open = window.setTimeout(() => { const n = g.by.get(idOf(a)!); if (n) setShown({ n, r: a.getBoundingClientRect(), link: a }); }, delay);
    };
    const later = () => { clearTimeout(s.open); clearTimeout(s.close); s.close = window.setTimeout(close, LEAVE); };
    const over = (e: PointerEvent) => { if (e.pointerType === "touch") return; const a = linkOf(e.target); if (a) want(a, DELAY); else if ((e.target as HTMLElement).closest?.(".preview")) clearTimeout(s.close); };
    const out = (e: PointerEvent) => { if (e.pointerType === "touch") return; const t = e.relatedTarget as HTMLElement | null; if (linkOf(e.target) && !t?.closest?.(".preview") && linkOf(t) !== s.link) { s.dismissed = null; later(); } else if ((e.target as HTMLElement).closest?.(".preview") && !linkOf(t) && !t?.closest?.(".preview")) { s.dismissed = null; later(); } };
    const focus = (e: FocusEvent) => { const a = linkOf(e.target); if (a && a.matches(":focus-visible")) want(a, DELAY); };
    const blur = () => { s.dismissed = null; later(); };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape" && (s.open || s.close || document.querySelector(".preview"))) { s.dismissed = s.link ?? null; close(); } };
    const hide = () => close();
    document.addEventListener("pointerover", over); document.addEventListener("pointerout", out);
    document.addEventListener("focusin", focus); document.addEventListener("focusout", blur);
    document.addEventListener("keydown", key); window.addEventListener("scroll", hide, true); window.addEventListener("hashchange", hide);
    return () => { clear(); document.removeEventListener("pointerover", over); document.removeEventListener("pointerout", out); document.removeEventListener("focusin", focus); document.removeEventListener("focusout", blur); document.removeEventListener("keydown", key); window.removeEventListener("scroll", hide, true); window.removeEventListener("hashchange", hide); };
  }, [g]);

  // place it under the link (over it when there is no room), inside the window
  useEffect(() => {
    if (!shown || !box.current) { return; }
    const w = box.current.offsetWidth, h = box.current.offsetHeight, vw = document.documentElement.clientWidth, vh = window.innerHeight, r = shown.r;
    const below = r.bottom + 6 + h <= vh || r.top - 6 - h < 0;
    setPos({ left: Math.max(8, Math.min(r.left, vw - w - 8)), top: below ? r.bottom + 6 : r.top - 6 - h });
  }, [shown]);

  useEffect(() => { // the link says which card describes it
    if (!shown) return;
    shown.link.setAttribute("aria-describedby", "osos-preview");
    return () => shown.link.removeAttribute("aria-describedby");
  }, [shown]);

  if (!shown) return null;
  const n = shown.n, k = g.kind.get(n.kind), who = n.by ? g.by.get(n.by) : null;
  const sentence = n.sentence.length > 220 ? n.sentence.slice(0, 218).replace(/\s+\S*$/, "") + "…" : n.sentence;
  return (
    <div class="preview" id="osos-preview" role="tooltip" ref={box} style={pos ? { left: pos.left + "px", top: pos.top + "px" } : { left: "0px", top: "0px", visibility: "hidden" }}
      onPointerEnter={() => clearTimeout(st.current.close)}>
      <p class="kind"><Mark g={g} kind={n.kind} />{k?.label}{n.stage ? " · " + (g.stage.get(n.stage) ?? n.stage) : ""}</p>
      <p class="pt">{n.title}</p>
      {sentence && <p class="ps">{sentence}</p>}
      {who && <p class="pb">By {who.title}</p>}
    </div>
  );
}
