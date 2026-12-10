import { useEffect, useRef, useState } from "preact/hooks";
import Graph from "graphology";
import Sigma from "sigma";
import { animateNodes } from "sigma/utils";
import { EdgeArrowProgram, EdgeLineProgram } from "sigma/rendering";
import { KG, kindColor, kindLabel, cap, LINK_OUT } from "./data";
import { View } from "./view";
import { layoutFocus, layoutOverview } from "./layout";

interface Props {
  g: KG; view: View; dark: boolean; selected: string | null; pulse: string[]; pulseKey: number; resetKey: string;
  onClick: (id: string) => void; onBackground: () => void; onZoom: (dir: "in" | "out", id: string | null) => void;
  onFail: () => void; onStats: (s: unknown) => void;
}
const FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';
const CROSS: Record<string, string> = {
  addresses: "#2f9e6b", supports: "#2a7fc0", contradicts: "#d1392b", answers: "#00805f", "depends-on": "#6b7385",
  supersedes: "#8a8f9b", "relates-to": "#a4a9b5", implements: "#8e6bc0", "part-of": "#6b7385",
};
const reduce = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
// fade towards the page background (a plain hex colour, so every browser draws it the same)
const mix = (hex: string, bg: string, t: number) => {
  const a = parseInt(hex.slice(1), 16), b = parseInt(bg.slice(1), 16), k = Math.min(1, Math.max(0, t));
  const c = (sh: number) => Math.round(((a >> sh) & 255) * (1 - k) + ((b >> sh) & 255) * k);
  return "#" + [16, 8, 0].map((sh) => c(sh).toString(16).padStart(2, "0")).join("");
};
const trunc = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s);
// labels run over two lines (cut with "…" only after that), so names stay readable instead of ending at 25 characters
function wrap(s: string, n: number): string {
  if (s.length <= n) return s;
  const words = s.split(" "); let a = "", i = 0;
  while (i < words.length && (a ? a + " " : "").length + words[i].length <= n) { a = a ? a + " " + words[i] : words[i]; i++; }
  if (!a) { a = words[0].slice(0, n); i = 1; }
  return a + "\n" + trunc(words.slice(i).join(" "), n);
}

interface LabelData { x: number; y: number; size: number; label: string | null; side?: number; hub?: boolean }
let DARK = false;
function drawLabel(ctx: CanvasRenderingContext2D, a: LabelData, labelSize: number) {
  if (!a.label) return;
  const size = labelSize + (a.hub ? 2 : 0);
  ctx.font = `${a.hub ? "700" : "600"} ${size}px ${FONT}`;
  const lines = a.label.split("\n"), lh = size * 1.18, cw = ctx.canvas.clientWidth || 9999;
  lines.forEach((ln, k) => {
    const w = ctx.measureText(ln).width;
    let x: number, y: number;
    if (a.hub) { x = a.x - w / 2; y = a.y + a.size + size + 6 + k * lh; }
    else { x = a.side === -1 ? a.x - a.size - 7 - w : a.x + a.size + 7; y = a.y + size / 3 + (k - (lines.length - 1) / 2) * lh; }
    x = Math.max(4, Math.min(x, cw - 4 - w));   // never cross the edge of the map
    ctx.lineWidth = 4; ctx.lineJoin = "round"; ctx.strokeStyle = DARK ? "#14171d" : "#ffffff"; ctx.strokeText(ln, x, y);
    ctx.fillStyle = DARK ? "#f2f4f8" : "#10141c"; ctx.fillText(ln, x, y);
  });
}

export function GraphCanvas(p: Props) {
  const box = useRef<HTMLDivElement>(null);
  const sg = useRef<{ s: Sigma; g: Graph } | null>(null);
  const P = useRef(p); P.current = p; DARK = p.dark;
  const hovered = useRef<string | null>(null);
  const fx = useRef({ t0: 0, pulse: new Set<string>(), fade: new Map<string, number>() });
  const lastReset = useRef(""); const anim = useRef<(() => void) | null>(null);
  const cool = useRef(0);
  const [tip, setTip] = useState<{ x: number; y: number; title: string; sub: string } | null>(null);
  const narrow = () => (box.current?.clientWidth ?? 1000) < 600;

  useEffect(() => {
    if (!box.current) return;
    const graph = new Graph({ multi: true, type: "directed" });
    let s: Sigma;
    try {
      s = new Sigma(graph, box.current, {
        renderEdgeLabels: false, defaultEdgeType: "line", edgeProgramClasses: { line: EdgeLineProgram, arrow: EdgeArrowProgram },
        enableEdgeEvents: true, labelFont: FONT, labelSize: narrow() ? 12 : 14, labelWeight: "600",
        labelDensity: 4, labelGridCellSize: 20, labelRenderedSizeThreshold: 0, stagePadding: narrow() ? 105 : 200,
        minCameraRatio: 0.2, maxCameraRatio: 2.4, zIndex: true, defaultNodeColor: "#888",
        defaultDrawNodeLabel: (ctx, d, st) => drawLabel(ctx, d as unknown as LabelData, st.labelSize),
        defaultDrawNodeHover: (ctx, d) => drawLabel(ctx, d as unknown as LabelData, narrow() ? 12 : 14),
        nodeReducer: (id, d) => {
          const q = P.current, out = { ...d } as typeof d & Record<string, unknown>;
          const fade = fx.current.fade.get(id);
          if (fade !== undefined) { out.color = mix((d.base as string) ?? "#888888", q.dark ? "#171b23" : "#ffffff", fade); out.size = d.size * (1 - 0.5 * fade); out.label = ""; out.zIndex = 0; return out; }
          const act = hovered.current ?? q.selected;
          const near = act ? id === act || q.g.out.get(act)?.some((l) => l.to === id) || q.g.inn.get(act)?.some((l) => l.from === id) || (graph.hasNode(act) && graph.areNeighbors(act, id)) : false;
          if (id === q.selected) { out.size = d.size * 1.25; out.highlighted = true; out.zIndex = 3; }
          else if (act && !near && !d.hub) out.color = q.dark ? "#4a5060" : "#cfd4dc";
          if (fx.current.pulse.has(id)) {
            const t = (performance.now() - fx.current.t0) / 1000;
            if (t < 3.4) { out.size = d.size * (1.25 + 0.3 * Math.sin(t * 7)); out.color = "#f5a300"; out.zIndex = 4; }
          }
          return out;
        },
        edgeReducer: (e, d) => {
          const act = hovered.current ?? P.current.selected, out = { ...d };
          const src = graph.source(e), dst = graph.target(e);
          if (fx.current.fade.has(src) || fx.current.fade.has(dst)) { out.hidden = true; return out; }
          if (act && (src === act || dst === act)) { out.size = (d.size as number) + 1; out.zIndex = 2; }
          return out;
        },
      });
    } catch { p.onFail(); return; }
    sg.current = { s, g: graph };
    s.on("clickNode", ({ node }) => P.current.onClick(node));
    s.on("clickStage", () => P.current.onBackground());
    const place = (title: string, sub: string, ev: { x: number; y: number }) => setTip({ x: ev.x, y: ev.y, title, sub });
    s.on("enterNode", ({ node }) => {
      hovered.current = node; box.current!.style.cursor = "pointer";
      const vn = P.current.view.nodes.find((x) => x.id === node), n = P.current.g.nodes.get(node);
      const d = s.getNodeDisplayData(node)!, v = s.framedGraphToViewport({ x: d.x, y: d.y });
      place(vn?.chip ? vn.title : n?.title ?? node, vn?.chip ? "Click to show them" : n?.kind === "area" ? n.summary + " Click to open." : kindLabel(n?.kind ?? "") + (n?.status ? " · " + cap(n.status) : "") + (vn && vn.kids ? " · click to go inside" : ""), v);
      s.refresh({ skipIndexation: true });
    });
    s.on("leaveNode", () => { hovered.current = null; box.current!.style.cursor = ""; setTip(null); s.refresh({ skipIndexation: true }); });
    s.on("enterEdge", ({ edge, event }) => {
      const t = graph.getEdgeAttribute(edge, "ltype") as string | undefined, tp = graph.getEdgeAttribute(edge, "tip") as string | undefined;
      if (tp) { place(graph.getNodeAttribute(graph.source(edge), "full") + " and " + graph.getNodeAttribute(graph.target(edge), "full"), tp, event); return; }
      if (t) place(LINK_OUT[t] ?? t, graph.getNodeAttribute(graph.source(edge), "full") + " → " + graph.getNodeAttribute(graph.target(edge), "full"), event);
    });
    s.on("leaveEdge", () => setTip(null));
    // zooming is navigation: far in goes inside the node nearest the middle, far out goes up one level
    s.getCamera().on("updated", (st) => {
      const now = performance.now();
      if (now < cool.current || anim.current) return;
      if (st.ratio < 0.42) {
        let best: string | null = null, bd = Infinity;
        for (const vn of P.current.view.nodes) {
          if (!vn.kids && !vn.chip) continue;
          const d = s.getNodeDisplayData(vn.id); if (!d) continue;
          const dd = Math.hypot(d.x - st.x, d.y - st.y);
          if (dd < bd) { bd = dd; best = vn.id; }
        }
        cool.current = now + 1900; P.current.onZoom("in", best);
      } else if (st.ratio > 1.9) { cool.current = now + 1900; P.current.onZoom("out", null); }
    });
    let raf = 0;
    const loop = () => {
      const f = fx.current;
      if (f.fade.size || (f.pulse.size && performance.now() - f.t0 < 3500)) {
        for (const [id, v] of f.fade) { const nv = v + 0.045; if (nv >= 1) { f.fade.delete(id); if (graph.hasNode(id)) graph.dropNode(id); } else f.fade.set(id, nv); }
        s.refresh({ skipIndexation: true });
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    lastReset.current = "";
    sync();
    return () => { cancelAnimationFrame(raf); anim.current?.(); anim.current = null; s.kill(); sg.current = null; };
  }, [p.dark]);

  function sync() {
    const cur = sg.current; if (!cur) return;
    const { s, g: graph } = cur, q = P.current, kg = q.g, v = q.view, nar = narrow();
    const pos = v.at ? layoutFocus(v.ids, v.at, nar) : layoutOverview(v.nodes, nar);
    const keep = new Set(v.ids);
    for (const id of graph.nodes()) if (!keep.has(id) && !fx.current.fade.has(id)) fx.current.fade.set(id, 0);
    for (const id of v.ids) if (fx.current.fade.has(id)) { fx.current.fade.delete(id); }
    for (const vn of v.nodes) {
      const isHub = vn.id === v.at;
      const size = (nar ? 0.8 : 1) * (isHub ? 26 : vn.chip ? 8 : v.at ? (vn.kids ? 14 : vn.level >= 4 ? 7 : 10) : Math.min(34, 16 + Math.sqrt(vn.kids) * 1.6));
      const base = vn.chip ? (q.dark ? "#8b95a8" : "#8590a2") : kindColor(vn.kind, q.dark);
      const attrs = {
        label: wrap(vn.title + (vn.kids && !isHub ? "  · " + vn.kids : ""), nar ? 17 : 26), full: vn.title, level: vn.level, size, color: base, base, hub: isHub,
        side: pos.get(vn.id)!.side, zIndex: isHub ? 3 : 1, chip: !!vn.chip,
      };
      if (graph.hasNode(vn.id)) graph.mergeNodeAttributes(vn.id, attrs);
      else {
        const hubPos = v.at && graph.hasNode(v.at) ? graph.getNodeAttributes(v.at) : null;
        graph.addNode(vn.id, { ...attrs, x: hubPos ? hubPos.x : pos.get(vn.id)!.x * 0.2, y: hubPos ? hubPos.y : pos.get(vn.id)!.y * 0.2 });
      }
    }
    graph.clearEdges();
    const tree = q.dark ? "#566075" : "#b4bac6";
    for (const vn of v.nodes) { const h = v.parent.get(vn.id); if (h) graph.addEdgeWithKey("t:" + h + ">" + vn.id, h, vn.id, { size: 1.6, color: tree, zIndex: 0 }); }
    for (const e of v.edges) {
      graph.addEdgeWithKey("o:" + e.from + ">" + e.to, e.from, e.to, { size: Math.min(5, 1 + Math.sqrt(e.n) * 0.6), color: q.dark ? "#6b7690" : "#aab1c0", zIndex: 1, tip: e.tip });
    }
    for (const l of kg.links) {
      if (v.edges.length) break;
      if (!keep.has(l.from) || !keep.has(l.to) || !CROSS[l.type]) continue;
      if (l.from === v.at || l.to === v.at) continue;
      graph.addEdgeWithKey("x:" + l.from + ">" + l.to + ":" + l.type, l.from, l.to, { size: 2, type: "arrow", color: CROSS[l.type], ltype: l.type, zIndex: 1 });
    }
    s.setSetting("stagePadding", v.at ? (nar ? 85 : 48) : 70);
    const xs = [...pos.values()].map((a) => a.x), ys = [...pos.values()].map((a) => a.y);
    const pad = 30;
    s.setCustomBBox({ x: [Math.min(...xs) - pad, Math.max(...xs) + pad], y: [Math.min(...ys) - pad, Math.max(...ys) + pad] });
    const target: Record<string, { x: number; y: number }> = {};
    for (const id of v.ids) target[id] = { x: pos.get(id)!.x, y: pos.get(id)!.y };
    fx.current.pulse = new Set(q.pulse); fx.current.t0 = performance.now();
    anim.current?.();
    const first = lastReset.current === "";
    anim.current = animateNodes(graph, target, { duration: reduce() || first ? 0 : 700 }, () => {
      anim.current = null; s.refresh();
      s.getCamera().setState({ x: 0.5, y: 0.5, ratio: 1, angle: 0 });
      publish();
    });
    lastReset.current = q.resetKey;
    s.getCamera().setState({ x: 0.5, y: 0.5, ratio: 1, angle: 0 });
    s.refresh();
  }
  function publish() {
    const cur = sg.current; if (!cur) return;
    const q = P.current, ids = q.view.ids;
    q.onStats({ visible: ids.length, labelled: ids.length, maxLevel: Math.max(0, ...q.view.nodes.filter((n) => !n.chip).map((n) => n.level)), edges: cur.g.size });
  }
  useEffect(() => { sync(); }, [p.view, p.g, p.pulseKey]);
  useEffect(() => { sg.current?.s.refresh({ skipIndexation: true }); }, [p.selected]);

  return (
    <div class="stage">
      <div ref={box} class="sigma" role="img" aria-label="Interactive map, one level at a time. The same items are listed as text beside the map." />
      {tip && <div class="tip" style={{ left: tip.x + "px", top: tip.y + "px" }}><strong>{tip.title}</strong><span>{tip.sub}</span></div>}
    </div>
  );
}
