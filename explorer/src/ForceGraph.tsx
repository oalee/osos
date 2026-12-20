import { useEffect, useRef, useState } from "preact/hooks";
import { forceCenter, forceLink, forceManyBody, forceSimulation, forceX, forceY } from "d3-force";
import type { Simulation, SimulationLinkDatum, SimulationNodeDatum } from "d3-force";
import { useDark } from "./theme";

// One drawing of nodes and links for the local graph and the graph view (docs/DESIGN-2026-12-12-WORKSPACE.md section 4).
// A canvas with a force layout (d3-force, ISC licence): drag a node, drag the background to pan, wheel or pinch to zoom.
// Hover lights up a node's neighbourhood; labels fade in with zoom. With a mouse a click opens the node; by touch a tap shows a card with Open.
// The canvas is a picture only: whoever uses it renders the same nodes as real links next to it (the lists are the equal of the picture).
// Nothing here knows a kind or a record: colours, marks and labels are given by the caller.
export interface FNode { id: string; label: string; color: string; mark?: string; deg: number; centre?: boolean; sub?: string; text?: string }
export interface FLink { s: string; t: string; label?: string }
export interface FSettings { repel: number; dist: number; fade: number }
interface P extends SimulationNodeDatum { id: string; d: FNode; r: number; lines: string[]; lw: number }
interface L extends SimulationLinkDatum<P> { d: FLink }

const rOf = (n: FNode, big: boolean) => (big ? (n.centre ? 12 : 7.5) : Math.min(16, 4 + Math.sqrt(n.deg) * 1.5));
const wrap_ = (t: string): string[] => { const lines = [""]; for (const w of t.split(" ")) { const cur = lines[lines.length - 1]; if (cur && (cur + " " + w).length > 22 && lines.length < 3) lines.push(w); else lines[lines.length - 1] = cur ? cur + " " + w : w; } return lines; };
let meter: CanvasRenderingContext2D | null = null;
const widthOf = (t: string) => { meter ??= document.createElement("canvas").getContext("2d"); if (!meter) return t.length * 6; meter.font = "11.5px system-ui, sans-serif"; return meter.measureText(t).width; };
const cut = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, "") + "…" : s);

export function ForceGraph({ nodes, links, lit, settings, big, onOpen, label, words }: {
  nodes: FNode[]; links: FLink[]; lit?: Set<string> | null; settings: FSettings; big?: boolean;
  onOpen: (id: string, newTab: boolean) => void; label: string; words: { open: string; close: string; zoomIn: string; zoomOut: string; fit: string; hint: string };
}) {
  const wrap = useRef<HTMLDivElement>(null), cv = useRef<HTMLCanvasElement>(null);
  const dark = useDark();
  const [card, setCard] = useState<{ n: FNode; x: number; y: number; touch: boolean } | null>(null);
  // everything the drawing needs lives in one ref, so pointer moves and ticks never re-render the component
  const S = useRef({
    pos: new Map<string, { x: number; y: number }>(), ps: [] as P[], order: [] as P[], ls: [] as L[], adj: new Map<string, Set<string>>(), sim: null as Simulation<P, L> | null,
    t: { x: 0, y: 0, k: 1 }, w: 0, h: 0, hover: null as P | null, lit: null as Set<string> | null, touched: false, raf: 0, big: !!big, fade: settings.fade,
    col: { text: "#000", muted: "#666", line: "#ccc", bg: "#fff", accent: "#066" },
  });
  const s = S.current;
  s.lit = lit && lit.size ? lit : null; s.big = !!big; s.fade = settings.fade;

  const draw = () => {
    const c = cv.current; if (!c) return;
    const ctx = c.getContext("2d")!, dpr = window.devicePixelRatio || 1, { x: tx, y: ty, k } = s.t;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, s.w, s.h);
    const hov = s.hover, near = hov ? s.adj.get(hov.id) : null;
    const on = (id: string) => (hov ? id === hov.id || !!near?.has(id) : s.lit ? s.lit.has(id) : true);
    const X = (p: P) => p.x! * k + tx, Y = (p: P) => p.y! * k + ty;
    // links: quiet first, then the ones of the hovered node
    ctx.lineWidth = 1;
    for (const pass of [0, 1]) {
      ctx.beginPath();
      for (const l of s.ls) {
        const a = l.source as P, b = l.target as P, strong = !!hov && (a.id === hov.id || b.id === hov.id);
        if (strong !== !!pass) continue;
        ctx.moveTo(X(a), Y(a)); ctx.lineTo(X(b), Y(b));
      }
      ctx.strokeStyle = pass ? s.col.accent : s.col.line; ctx.globalAlpha = pass ? 0.95 : hov || s.lit ? 0.25 : s.big && s.ls.length > 40 ? 0.72 : 0.9; ctx.lineWidth = pass ? 1.6 : 1; ctx.stroke();
    }
    ctx.globalAlpha = 1;
    // the word of a link, only in a small picture and only on the links of the centre (or of the hovered node)
    if (s.big && s.ps.length <= 16 && k > 0.75) {
      ctx.font = "10px system-ui, sans-serif"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      for (const l of s.ls) {
        const a = l.source as P, b = l.target as P;
        if (!l.d.label || !(hov ? a.id === hov.id || b.id === hov.id : a.d.centre || b.d.centre)) continue;
        const mx = (X(a) + X(b)) / 2, my = (Y(a) + Y(b)) / 2, w = ctx.measureText(l.d.label).width + 6;
        ctx.fillStyle = s.col.bg; ctx.globalAlpha = 0.85; ctx.fillRect(mx - w / 2, my - 7, w, 14);
        ctx.globalAlpha = 1; ctx.fillStyle = s.col.muted; ctx.fillText(l.d.label, mx, my);
      }
    }
    // nodes
    for (const p of s.ps) {
      const lit_ = on(p.id), r = Math.max(2.5, p.r * Math.min(1.6, Math.max(0.55, k)));
      ctx.globalAlpha = lit_ ? 1 : 0.3;
      ctx.beginPath(); ctx.arc(X(p), Y(p), r, 0, 6.2832); ctx.fillStyle = p.d.color; ctx.fill();
      ctx.lineWidth = 2; ctx.strokeStyle = s.col.bg; ctx.stroke();                 // a ring in the surface colour keeps touching nodes apart
      if (p.d.centre || p === hov || (s.lit && lit_ && !hov)) { ctx.beginPath(); ctx.arc(X(p), Y(p), r + 3, 0, 6.2832); ctx.lineWidth = 2; ctx.strokeStyle = s.col.text; ctx.stroke(); }
      if (p.d.mark && r >= 8) { ctx.fillStyle = "#fff"; ctx.font = "700 " + Math.round(r) + "px system-ui, sans-serif"; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(p.d.mark, X(p), Y(p) + 0.5); }
    }
    // labels: always for the centre, the hovered neighbourhood and what a search found; the others fade in with zoom. A label is only drawn where
    // it does not cover one already drawn: the open note first, then the lit ones, then the most linked.
    ctx.textAlign = "center"; ctx.textBaseline = "top";
    const boxes: number[][] = [];
    let rank = 0;
    for (const p of s.order) {
      const strong = p.d.centre || p === hov, top = rank++ < 14;                 // the most linked few are always named, so a picture seen from afar still has words
      const special = strong || (hov ? on(p.id) : !!s.lit && s.lit.has(p.id) && s.lit.size <= 40);
      const a = special ? 1 : !on(p.id) ? 0 : s.big || (top && !hov && !s.lit) ? 1 : Math.min(1, Math.max(0, (k * (1 + p.r / 10) - s.fade) / 0.5));
      if (a <= 0.02) continue;
      const x = X(p), r = Math.max(2.5, p.r * Math.min(1.6, Math.max(0.55, k))), y0 = Y(p) + r + 4;
      if (x < -80 || x > s.w + 80 || y0 < -40 || y0 > s.h + 10) continue;
      ctx.font = (strong ? "650 " : "") + "11.5px system-ui, sans-serif";
      const lines = strong ? wrap_(cut(p.d.label, 70)) : p.lines, w = (strong ? Math.max(...lines.map((ln) => ctx.measureText(ln).width)) : p.lw) + 6, h = lines.length * 13 + 2;
      const box = [x - w / 2, y0 - 1, x + w / 2, y0 + h];
      if (!strong && boxes.some((b) => box[0] < b[2] && box[2] > b[0] && box[1] < b[3] && box[3] > b[1])) continue;
      boxes.push(box);
      ctx.globalAlpha = a;
      if (special) { ctx.fillStyle = s.col.bg; ctx.globalAlpha = 0.85 * a; ctx.fillRect(box[0], box[1], w, h); ctx.globalAlpha = a; }
      ctx.fillStyle = s.col.text; if (!special && !s.big) ctx.globalAlpha = a * 0.8;
      lines.forEach((ln, i) => ctx.fillText(ln, x, y0 + i * 13));
    }
    ctx.globalAlpha = 1;
  };
  const ask = () => { if (!s.raf) s.raf = requestAnimationFrame(() => { s.raf = 0; draw(); }); };

  const fit = () => {
    if (!s.ps.length || !s.w) return;
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const p of s.ps) { x0 = Math.min(x0, p.x!); x1 = Math.max(x1, p.x!); y0 = Math.min(y0, p.y!); y1 = Math.max(y1, p.y!); }
    const pad = s.big ? 50 : 44, k = Math.min(s.big ? 1.4 : 2, Math.max(0.05, Math.min((s.w - (s.big ? 150 : pad * 2)) / Math.max(1, x1 - x0), (s.h - pad * 2 - 40) / Math.max(1, y1 - y0))));
    s.t = { k, x: s.w / 2 - ((x0 + x1) / 2) * k, y: s.h / 2 - 20 - ((y0 + y1) / 2) * k }; ask();
  };
  const zoom = (f: number, cx = s.w / 2, cy = s.h / 2) => {
    const k = Math.min(6, Math.max(0.08, s.t.k * f)), r = k / s.t.k;
    s.t = { k, x: cx - (cx - s.t.x) * r, y: cy - (cy - s.t.y) * r }; s.touched = true; ask();
  };

  // colours follow the theme: read from the page's own tokens
  useEffect(() => {
    const cs = getComputedStyle(wrap.current!), v = (n: string, d: string) => cs.getPropertyValue(n).trim() || d;
    s.col = { text: v("--text", "#1c2230"), muted: v("--muted", "#596273"), line: v("--g-line", "#b8bfcc"), bg: v("--g-bg", "#fff"), accent: v("--accent", "#1f5f8b") };
    ask();
  }, [dark]);

  // size
  useEffect(() => {
    const el = wrap.current!, c = cv.current!;
    const size = () => {
      const w = el.clientWidth, h = el.clientHeight, dpr = window.devicePixelRatio || 1;
      if (!w || !h) return;
      const first = !s.w; s.w = w; s.h = h; c.width = Math.round(w * dpr); c.height = Math.round(h * dpr);
      if (first || !s.touched) fit(); else ask();
    };
    const ro = new ResizeObserver(size); ro.observe(el); size();
    return () => ro.disconnect();
  }, []);

  // the simulation: nodes keep their place when the set changes, new ones start next to a neighbour that is already placed
  useEffect(() => {
    const ids = new Set(nodes.map((n) => n.id));
    const ls: L[] = links.filter((l) => ids.has(l.s) && ids.has(l.t)).map((l) => ({ source: l.s, target: l.t, d: l }));
    const adj = new Map<string, Set<string>>();
    for (const l of ls) { const a = l.source as string, b = l.target as string; (adj.get(a) ?? adj.set(a, new Set()).get(a)!).add(b); (adj.get(b) ?? adj.set(b, new Set()).get(b)!).add(a); }
    const kept = nodes.filter((n) => s.pos.has(n.id)).length;
    const ps: P[] = nodes.map((n, i) => {
      let at = s.pos.get(n.id);
      if (!at) {
        const nb = [...(adj.get(n.id) ?? [])].map((id) => s.pos.get(id)).find(Boolean);
        const a = i * 2.39996, rad = nb ? 30 : 12 * Math.sqrt(i + 1);                              // a sunflower spiral: spread out, the same on every load
        at = { x: (nb?.x ?? 0) + Math.cos(a) * rad, y: (nb?.y ?? 0) + Math.sin(a) * rad };
      }
      const lines = wrap_(cut(n.label, big ? 44 : 36));
      return { id: n.id, d: n, r: rOf(n, !!big), x: at.x, y: at.y, lines, lw: Math.max(...lines.map(widthOf)) };
    });
    s.order = ps.slice().sort((a, b) => Number(!!b.d.centre) - Number(!!a.d.centre) || b.d.deg - a.d.deg);
    s.ps = ps; s.ls = ls; s.adj = adj; s.hover = null; setCard(null);
    const centre = ps.find((p) => p.d.centre);
    if (centre && big) { centre.fx = 0; centre.fy = 0; }
    const sim = forceSimulation<P, L>(ps)
      .force("link", forceLink<P, L>(ls).id((p) => p.id).distance(settings.dist).strength((l) => 1 / Math.min(8, Math.max(1, Math.min(adj.get((l.source as P).id)!.size, adj.get((l.target as P).id)!.size)))))
      .force("charge", forceManyBody<P>().strength(-settings.repel).distanceMax(600))
      .force("x", forceX<P>(0).strength(big ? 0.03 : 0.06)).force("y", forceY<P>(0).strength(big ? 0.03 : 0.06))
      .force("center", forceCenter<P>(0, 0).strength(0.05))
      .stop();
    s.sim = sim;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const save = () => { for (const p of ps) s.pos.set(p.id, { x: p.x!, y: p.y! }); };
    sim.tick(still ? 300 : kept > nodes.length * 0.6 ? 20 : 80); save();
    if (!s.touched || kept < nodes.length * 0.6) { s.touched = false; fit(); }
    if (centre && big) { centre.fx = null; centre.fy = null; }
    let settled = false;
    sim.on("tick", () => { save(); if (!s.touched) fit(); else ask(); }).on("end", () => { settled = true; });
    if (!still) sim.alpha(kept > nodes.length * 0.6 ? 0.25 : 0.5).restart();
    ask();
    return () => { sim.stop(); void settled; };
  }, [nodes, links, settings.repel, settings.dist, big]);

  useEffect(() => { ask(); }, [lit, settings.fade]);

  // pointers: drag a node, pan, pinch; a click or a tap without movement opens or shows the card
  useEffect(() => {
    const c = cv.current!;
    const pts = new Map<number, { x: number; y: number }>();
    let drag: P | null = null, down: { x: number; y: number; moved: boolean; at: P | null } | null = null, pinch = 0;
    const xy = (e: PointerEvent | WheelEvent) => { const r = c.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    const hit = (x: number, y: number, slack: number): P | null => {
      let best: P | null = null, bd = Infinity;
      for (const p of s.ps) { const dx = p.x! * s.t.k + s.t.x - x, dy = p.y! * s.t.k + s.t.y - y, d = Math.hypot(dx, dy), r = Math.max(2.5, p.r * Math.min(1.6, Math.max(0.55, s.t.k))) + slack; if (d <= r && d < bd) { best = p; bd = d; } }
      return best;
    };
    const cardAt = (p: P, touch: boolean) => setCard({ n: p.d, x: p.x! * s.t.k + s.t.x, y: p.y! * s.t.k + s.t.y, touch });
    const pd = (e: PointerEvent) => {
      if (e.button) return;
      c.setPointerCapture(e.pointerId); const q = xy(e); pts.set(e.pointerId, q);
      if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = Math.hypot(a.x - b.x, a.y - b.y); if (drag) { drag.fx = null; drag.fy = null; drag = null; } down = null; return; }
      const at = hit(q.x, q.y, e.pointerType === "touch" ? 14 : 4);
      down = { ...q, moved: false, at };
      if (at) { drag = at; at.fx = at.x; at.fy = at.y; }
    };
    const pm = (e: PointerEvent) => {
      const q = xy(e), prev = pts.get(e.pointerId);
      if (!prev) {                                                       // hover, mouse only
        if (e.pointerType === "touch") return;
        const at = hit(q.x, q.y, 4);
        if (at !== s.hover) { s.hover = at; c.style.cursor = at ? "pointer" : "grab"; if (at) cardAt(at, false); else setCard((cd) => (cd?.touch ? cd : null)); ask(); }
        return;
      }
      pts.set(e.pointerId, q);
      if (pts.size === 2) { const [a, b] = [...pts.values()], d = Math.hypot(a.x - b.x, a.y - b.y); if (pinch) zoom(d / pinch, (a.x + b.x) / 2, (a.y + b.y) / 2); pinch = d; return; }
      if (!down) return;
      if (Math.hypot(q.x - down.x, q.y - down.y) > 5) down.moved = true;
      if (!down.moved) return;
      s.touched = true;
      if (drag) { drag.fx = (q.x - s.t.x) / s.t.k; drag.fy = (q.y - s.t.y) / s.t.k; s.sim?.alphaTarget(0.25).restart(); setCard(null); }
      else { s.t = { ...s.t, x: s.t.x + q.x - prev.x, y: s.t.y + q.y - prev.y }; ask(); }
    };
    const pu = (e: PointerEvent) => {
      pts.delete(e.pointerId); pinch = 0;
      if (drag) { drag.fx = null; drag.fy = null; drag = null; s.sim?.alphaTarget(0); }
      const d = down; down = null;
      if (!d || d.moved || e.type === "pointercancel") return;
      if (!d.at) { s.hover = null; setCard(null); ask(); return; }
      if (e.pointerType === "touch" || e.pointerType === "pen") { s.hover = d.at; cardAt(d.at, true); ask(); }
      else onOpenRef.current(d.at.id, e.ctrlKey || e.metaKey);
    };
    const leave = (e: PointerEvent) => { if (e.pointerType !== "touch" && !pts.size && s.hover) { s.hover = null; setCard((cd) => (cd?.touch ? cd : null)); ask(); } };
    const wheel = (e: WheelEvent) => { e.preventDefault(); const q = xy(e); zoom(Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0015)), q.x, q.y); };
    c.addEventListener("pointerdown", pd); c.addEventListener("pointermove", pm); c.addEventListener("pointerup", pu); c.addEventListener("pointercancel", pu);
    c.addEventListener("pointerleave", leave); c.addEventListener("wheel", wheel, { passive: false });
    return () => { c.removeEventListener("pointerdown", pd); c.removeEventListener("pointermove", pm); c.removeEventListener("pointerup", pu); c.removeEventListener("pointercancel", pu); c.removeEventListener("pointerleave", leave); c.removeEventListener("wheel", wheel); };
  }, []);
  const onOpenRef = useRef(onOpen); onOpenRef.current = onOpen;
  // where a node is on the canvas, by its words: for the click tests (tools and screenshots), which cannot see into a canvas
  useEffect(() => { (cv.current as unknown as { nodeAt?: (t: string) => { x: number; y: number } | null }).nodeAt = (t) => { const p = s.ps.find((x) => x.d.label.includes(t)); return p ? { x: p.x! * s.t.k + s.t.x, y: p.y! * s.t.k + s.t.y } : null; }; }, []);

  const key = (e: KeyboardEvent) => {
    const step = e.shiftKey ? 120 : 40;
    if (e.key === "+" || e.key === "=") zoom(1.25); else if (e.key === "-") zoom(0.8);
    else if (e.key === "ArrowLeft") { s.t.x += step; s.touched = true; ask(); } else if (e.key === "ArrowRight") { s.t.x -= step; s.touched = true; ask(); }
    else if (e.key === "ArrowUp") { s.t.y += step; s.touched = true; ask(); } else if (e.key === "ArrowDown") { s.t.y -= step; s.touched = true; ask(); }
    else if (e.key === "Escape") { s.hover = null; setCard(null); ask(); }
    else return;
    e.preventDefault();
  };

  return (
    <div class={"fg" + (big ? " fg-big" : "")} ref={wrap}>
      <canvas ref={cv} dir="ltr" role="img" aria-label={label} tabIndex={0} onKeyDown={key as unknown as (e: Event) => void} />
      <div class="fg-zoom" dir="ltr">
        <button type="button" aria-label={words.zoomIn} title={words.zoomIn} onClick={() => zoom(1.3)}>+</button>
        <button type="button" aria-label={words.zoomOut} title={words.zoomOut} onClick={() => zoom(1 / 1.3)}>−</button>
        <button type="button" aria-label={words.fit} title={words.fit} onClick={() => { s.touched = false; fit(); }}>⤢</button>
      </div>
      {!nodes.length && <p class="fg-none muted small">{words.hint}</p>}
      {card && !card.touch && (
        <div class="fg-card fg-tip" aria-hidden="true">
          {card.n.sub && <p class="kind">{card.n.sub}</p>}<p class="pt">{card.n.label}</p>{card.n.text && <p class="ps">{cut(card.n.text, 150)}</p>}
        </div>
      )}
      {card && card.touch && (
        <div class="fg-card dock" role="dialog" aria-label={card.n.label}>
          {card.n.sub && <p class="kind">{card.n.sub}</p>}<p class="pt">{card.n.label}</p>{card.n.text && <p class="ps">{cut(card.n.text, 200)}</p>}
          <p class="acts"><button type="button" class="btn" onClick={() => onOpen(card.n.id, false)}>{words.open}</button> <button type="button" class="ghost" onClick={() => { s.hover = null; setCard(null); ask(); }}>{words.close}</button></p>
        </div>
      )}
    </div>
  );
}
