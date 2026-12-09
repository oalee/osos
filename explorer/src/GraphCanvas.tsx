import { useEffect, useRef, useState } from "preact/hooks";
import Graph from "graphology";
import Sigma from "sigma";
import { animateNodes } from "sigma/utils";
import { EdgeArrowProgram, EdgeLineProgram } from "sigma/rendering";
import { KG, kindColor, kindLabel, cap, LINK_OUT } from "./data";
import { View } from "./view";
import { layoutRadial } from "./layout";

export interface Pivot { id: string; n: number }
interface Props {
  g: KG; view: View; dark: boolean; selected: string | null; pivot: Pivot | null; added: string[]; removed: string[]; pulseKey: number;
  resetKey: string; onClick: (id: string | null) => void; onFail: () => void; onStats: (s: unknown) => void;
}
const FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';
const SIZE = [0, 22, 15, 9, 6];
const CROSS: Record<string, string> = {
  addresses: "#2f9e6b", supports: "#2a7fc0", contradicts: "#d1392b", answers: "#00805f", "depends-on": "#6b7385",
  supersedes: "#8a8f9b", "relates-to": "#a4a9b5", implements: "#8e6bc0", "part-of": "#6b7385",
};
const reduce = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function rgba(hex: string, a: number) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
}

export function GraphCanvas(p: Props) {
  const box = useRef<HTMLDivElement>(null);
  const sg = useRef<{ s: Sigma; g: Graph } | null>(null);
  const P = useRef(p); P.current = p;
  const hovered = useRef<string | null>(null);
  const pulse = useRef({ t0: 0, added: new Set<string>(), fade: new Map<string, number>() });
  const lastReset = useRef(""); const lastPivot = useRef(0); const pending = useRef(0); const anim = useRef<(() => void) | null>(null);
  const clusterRef = useRef<{ ratio: number } | null>(null);
  const [tip, setTip] = useState<{ x: number; y: number; title: string; sub: string } | null>(null);
  const narrow = () => (box.current?.clientWidth ?? 1000) < 600;

  // create sigma (again when the colour scheme changes)
  useEffect(() => {
    if (!box.current) return;
    const graph = new Graph({ multi: true, type: "directed" });
    let s: Sigma;
    try {
      s = new Sigma(graph, box.current, {
        renderEdgeLabels: false, defaultEdgeType: "line", edgeProgramClasses: { line: EdgeLineProgram, arrow: EdgeArrowProgram },
        enableEdgeEvents: true, labelFont: FONT, labelSize: 12, labelWeight: "600", labelColor: { color: p.dark ? "#e6e8ec" : "#1c2230" },
        labelDensity: 1.3, labelGridCellSize: 70, labelRenderedSizeThreshold: 0, stagePadding: narrow() ? 40 : 70,
        minCameraRatio: 0.03, maxCameraRatio: 4, zIndex: true, defaultNodeColor: "#888",
        defaultDrawNodeLabel: (ctx, d, st) => {
          if (!d.label) return;
          const size = st.labelSize;
          ctx.font = `${(d as { level?: number }).level && (d as { level?: number }).level! <= 2 ? "700" : "500"} ${size}px ${FONT}`;
          const x = d.x + d.size + 4, y = d.y + size / 3;
          ctx.lineWidth = 4; ctx.lineJoin = "round"; ctx.strokeStyle = P.current.dark ? "#14171d" : "#ffffff"; ctx.strokeText(d.label, x, y);
          ctx.fillStyle = P.current.dark ? "#f2f4f8" : "#10141c"; ctx.fillText(d.label, x, y);
        },
        nodeReducer: (id, d) => {
          const q = P.current, out = { ...d } as Record<string, unknown> & typeof d;
          const lvl = (d as { level?: number }).level ?? 3, ratio = s.getCamera().ratio;
          const act = hovered.current ?? q.selected;
          const fade = pulse.current.fade.get(id);
          if (fade !== undefined) { out.color = rgba("#c0392b", Math.max(0, 1 - fade)); out.label = ""; out.zIndex = 0; return out; }
          const near = act ? id === act || q.g.out.get(act)?.some((l) => l.to === id) || q.g.inn.get(act)?.some((l) => l.from === id) : false;
          const showLabel = lvl <= 2 || (lvl === 3 && ratio < 0.95) || (lvl >= 4 && ratio < 0.6) || id === q.selected || (act && near);
          if (!showLabel) out.label = "";
          if (id === q.selected) { out.size = d.size * 1.35; out.highlighted = true; out.zIndex = 3; }
          else if (act && !near) { out.color = q.dark ? "#3a404c" : "#d9dde4"; if (lvl > 2) out.label = ""; }
          if (pulse.current.added.has(id)) {
            const t = (performance.now() - pulse.current.t0) / 1000;
            if (t < 3.2) { out.size = d.size * (1.4 + 0.4 * Math.sin(t * 7)); out.color = "#f5a300"; out.zIndex = 4; out.label = d.label || ""; }
          }
          return out;
        },
        edgeReducer: (e, d) => {
          const act = hovered.current ?? P.current.selected, out = { ...d };
          const src = graph.source(e), dst = graph.target(e);
          if (pulse.current.fade.has(src) || pulse.current.fade.has(dst)) { out.hidden = true; return out; }
          if (act) {
            if (src === act || dst === act) { out.size = 2.6; out.zIndex = 2; if (d.tree) out.color = P.current.dark ? "#c8ceda" : "#4a5366"; }
            else if (d.tree) out.color = P.current.dark ? "#262b34" : "#eceef2";
          }
          return out;
        },
      });
    } catch { p.onFail(); return; }
    sg.current = { s, g: graph };
    s.on("clickNode", ({ node }) => P.current.onClick(node));
    s.on("clickStage", () => P.current.onClick(null));
    const place = (title: string, sub: string, ev: { x: number; y: number }) => setTip({ x: ev.x, y: ev.y, title, sub });
    s.on("enterNode", ({ node }) => {
      hovered.current = node; box.current!.style.cursor = "pointer";
      const n = P.current.g.nodes.get(node)!, d = s.getNodeDisplayData(node)!, v = s.framedGraphToViewport({ x: d.x, y: d.y });
      place(n.title, kindLabel(n.kind) + (n.status ? " · " + cap(n.status) : "") + " · click to open or close", v); s.refresh({ skipIndexation: true });
    });
    s.on("leaveNode", () => { hovered.current = null; box.current!.style.cursor = ""; setTip(null); s.refresh({ skipIndexation: true }); });
    s.on("enterEdge", ({ edge, event }) => {
      const t = graph.getEdgeAttribute(edge, "ltype") as string | undefined;
      if (t) place(LINK_OUT[t] ?? t, graph.getNodeAttribute(graph.source(edge), "full") + " → " + graph.getNodeAttribute(graph.target(edge), "full"), event);
    });
    s.on("leaveEdge", () => setTip(null));
    s.getCamera().on("updated", () => { /* labels depend on zoom */ s.refresh({ skipIndexation: true }); });
    let raf = 0;
    const loop = () => {
      const pl = pulse.current;
      if (pl.fade.size || (pl.added.size && performance.now() - pl.t0 < 3300)) {
        for (const [id, v] of pl.fade) { const nv = v + 0.025; if (nv >= 1) { pl.fade.delete(id); if (graph.hasNode(id)) graph.dropNode(id); } else pl.fade.set(id, nv); }
        s.refresh({ skipIndexation: true });
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    lastReset.current = "";
    sync();
    return () => { cancelAnimationFrame(raf); anim.current?.(); anim.current = null; s.kill(); sg.current = null; };
  }, [p.dark]);

  // bring the graph in line with the view
  function sync() {
    const cur = sg.current; if (!cur) return;
    const { s, g: graph } = cur, q = P.current, kg = q.g, v = q.view, nar = narrow();
    const pos = layoutRadial(v.ids, v.parent, nar ? 46 : 54, nar ? 96 : 120);
    const keep = new Set(v.ids);
    // removed nodes fade out (timeline), others vanish
    for (const id of graph.nodes()) if (!keep.has(id)) {
      if (q.removed.includes(id) && !pulse.current.fade.has(id)) pulse.current.fade.set(id, 0);
      else if (!pulse.current.fade.has(id)) graph.dropNode(id);
    }
    for (const id of v.ids) {
      const n = kg.nodes.get(id)!, hid = v.hidden.get(id);
      const attrs = {
        label: n.title + (hid ? "  +" + hid : ""), full: n.title, level: n.level, size: SIZE[Math.min(4, Math.max(1, n.level))] * (nar ? 0.85 : 1),
        color: kindColor(n.kind, q.dark), zIndex: n.level <= 2 ? 2 : 1,
      };
      if (graph.hasNode(id)) graph.mergeNodeAttributes(id, attrs);
      else {
        const par = v.parent.get(id), pp = par && graph.hasNode(par) ? graph.getNodeAttributes(par) : null;
        graph.addNode(id, { ...attrs, x: pp ? pp.x : pos.get(id)!.x, y: pp ? pp.y : pos.get(id)!.y });
      }
    }
    graph.clearEdges();
    const seen = new Set<string>();
    for (const id of v.ids) for (const par of kg.parents.get(id) ?? []) if (keep.has(par)) {
      const k = par + ">" + id;
      if (!seen.has(k)) { seen.add(k); graph.addEdgeWithKey("t:" + k, par, id, { size: v.parent.get(id) === par ? 1.6 : 0.8, color: q.dark ? "#4a5262" : "#c3c8d2", tree: true, zIndex: 0 }); }
    }
    for (const l of kg.links) {
      if (!keep.has(l.from) || !keep.has(l.to) || !CROSS[l.type]) continue;
      if ((kg.parents.get(l.from) ?? []).includes(l.to) || (kg.parents.get(l.to) ?? []).includes(l.from)) continue;
      graph.addEdgeWithKey("x:" + l.from + ">" + l.to + ":" + l.type, l.from, l.to, { size: 2, type: "arrow", color: CROSS[l.type], ltype: l.type, zIndex: 1 });
    }
    // fixed frame so the camera does not jump while nodes move
    const xs = [...pos.values()].map((a) => a.x), ys = [...pos.values()].map((a) => a.y);
    const pad = 40, x0 = Math.min(...xs, 0) - pad, x1 = Math.max(...xs, 1) + pad, y0 = Math.min(...ys, 0) - pad, y1 = Math.max(...ys, 1) + pad;
    const nb = { x: [x0, x1] as [number, number], y: [y0, y1] as [number, number] };
    if (lastReset.current !== q.resetKey || !s.getCustomBBox()) s.setCustomBBox(nb);
    else s.setCustomBBox(nb);
    const target: Record<string, { x: number; y: number }> = {};
    for (const id of v.ids) target[id] = pos.get(id)!;
    const finish = () => {
      s.refresh();
      const pv = P.current.pivot;
      if (lastReset.current !== P.current.resetKey) {
        lastReset.current = P.current.resetKey; s.getCamera().animatedReset({ duration: reduce() ? 0 : 400 });
      } else if (pv && pv.n !== lastPivot.current) { lastPivot.current = pv.n; zoomTo(pv.id, pos); }
      publish();
    };
    if (q.pivot && q.pivot.n !== lastPivot.current) pending.current = q.pivot.n;
    anim.current?.();
    anim.current = animateNodes(graph, target, { duration: reduce() || lastReset.current === "" ? 0 : 650 }, finish);
    if (q.added.length) { pulse.current.added = new Set(q.added); pulse.current.t0 = performance.now(); } else pulse.current.added = new Set();
    s.refresh();
  }
  function zoomTo(id: string, pos: Map<string, { x: number; y: number }>) {
    const cur = sg.current; if (!cur) return;
    const { s, g: graph } = cur;
    if (!graph.hasNode(id)) return;
    const v = P.current.view;
    const group = [id, ...v.ids.filter((c) => v.parent.get(c) === id)];
    const pts = group.map((c) => pos.get(c)).filter(Boolean) as { x: number; y: number }[];
    const all = [...pos.values()];
    const ext = (a: { x: number; y: number }[]) => Math.max(Math.max(...a.map((q) => q.x)) - Math.min(...a.map((q) => q.x)), Math.max(...a.map((q) => q.y)) - Math.min(...a.map((q) => q.y)), 1);
    const ratio = Math.min(1, Math.max(0.12, (ext(pts) + 160) / ext(all)));
    const d = s.getNodeDisplayData(id); if (!d) return;
    const cx = pts.reduce((a, b) => a + b.x, 0) / pts.length, cy = pts.reduce((a, b) => a + b.y, 0) / pts.length;
    const pt = s.graphToViewport({ x: cx, y: cy }); const fr = s.viewportToFramedGraph(pt);
    s.getCamera().animate({ x: fr.x, y: fr.y, ratio: Math.min(ratio, 0.9) }, { duration: reduce() ? 0 : 500 });
  }
  function publish() {
    const cur = sg.current; if (!cur) return;
    const { g: graph, s } = cur, q = P.current;
    const lv = graph.nodes().filter((id) => !pulse.current.fade.has(id)).map((id) => graph.getNodeAttribute(id, "level") as number);
    q.onStats({ visible: lv.length, maxLevel: Math.max(0, ...lv), levels: lv.reduce((a: Record<number, number>, l) => { a[l] = (a[l] ?? 0) + 1; return a; }, {}),
      edges: graph.size, ratio: s.getCamera().ratio });
  }
  useEffect(() => { sync(); }, [p.view, p.g, p.pulseKey]);
  useEffect(() => {
    const cur = sg.current; if (!cur) return;
    cur.s.refresh({ skipIndexation: true });
    const pv = p.pivot;
    if (pv && pv.n !== lastPivot.current && pv.n !== pending.current && cur.g.hasNode(pv.id)) {
      // pivot without a layout change (e.g. selecting a leaf): just centre on it
      lastPivot.current = pv.n;
      const d = cur.s.getNodeDisplayData(pv.id);
      if (d) cur.s.getCamera().animate({ x: d.x, y: d.y, ratio: Math.min(cur.s.getCamera().ratio, 0.6) }, { duration: reduce() ? 0 : 400 });
    }
  }, [p.selected, p.pivot?.n]);
  (window as unknown as { __osos_cam?: unknown }).__osos_cam = clusterRef;

  return (
    <div class="stage">
      <div ref={box} class="sigma" role="img" aria-label="Interactive map. The same items are listed as text below the map." />
      {tip && <div class="tip" style={{ left: tip.x + "px", top: tip.y + "px" }}><strong>{tip.title}</strong><span>{tip.sub}</span></div>}
    </div>
  );
}
