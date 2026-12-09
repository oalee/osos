import { useEffect, useRef, useState } from "preact/hooks";
import Graph from "graphology";
import { layoutMap } from "./layout";
import Sigma from "sigma";
import { EdgeArrowProgram, EdgeLineProgram, drawDiscNodeLabel } from "sigma/rendering";
import { Data, GNode, KIND_COLOR, cap } from "./data";

interface Props {
  data: Data; ids: string[]; selected: string | null; focus: string | null; dark: boolean; membership: boolean;
  onSelect: (id: string | null) => void; onFail: () => void;
}

const FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';
const truncate = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s);

function hash(s: string) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return (h >>> 0) / 4294967296;
}

// project labels wrap onto at most three centred lines so long titles never run off the stage or into a neighbour
export function wrapLabel(ctx: CanvasRenderingContext2D, text: string, maxW: number): string[] {
  const words = text.split(/\s+/), lines: string[] = [];
  let cur = "";
  for (const w of words) {
    const t = cur ? cur + " " + w : w;
    if (cur && ctx.measureText(t).width > maxW) { lines.push(cur); cur = w; } else cur = t;
  }
  if (cur) lines.push(cur);
  if (lines.length > 3) { let l2 = lines.slice(2).join(" "); while (l2.length > 3 && ctx.measureText(l2 + "…").width > maxW) l2 = l2.slice(0, -1).trimEnd(); lines.length = 2; lines.push(l2 + "…"); }
  return lines;
}

export function nodeLabel(n: GNode) {
  return n.type === "project" ? n.title : (n.display_id ?? n.id) + " " + truncate(n.title, 30);
}

export function GraphCanvas({ data, ids, selected, focus, dark, membership, onSelect, onFail }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const sigmaRef = useRef<Sigma | null>(null);
  const hovered = useRef<string | null>(null);
  const sel = useRef<string | null>(selected);
  const clicked = useRef<string | null>(null);
  const memb = useRef(membership);
  memb.current = membership;
  const cb = useRef(onSelect);
  cb.current = onSelect;
  sel.current = selected;
  const [tip, setTip] = useState<{ id: string; x: number; y: number } | null>(null);
  const key = ids.join("|") + (dark ? "#d" : "#l");

  useEffect(() => {
    if (!box.current) return;
    const idset = new Set(ids);
    const g = new Graph({ multi: true, type: "directed" });
    const edges: [string, string][] = data.links.filter((l) => idset.has(l.from) && idset.has(l.to)).map((l) => [l.from, l.to]);
    const narrow = box.current.clientWidth < 600;
    const mc = document.createElement("canvas").getContext("2d")!;
    mc.font = "700 " + (narrow ? 12 : 14) + "px " + FONT;
    const labels = new Map<string, { w: number; h: number }>();
    for (const id of ids) {
      const n = data.nodes.get(id)!;
      if (n.type !== "project") continue;
      const ls = wrapLabel(mc, n.title, narrow ? 104 : 150);
      labels.set(id, { w: Math.max(...ls.map((t) => mc.measureText(t).width)) + 6, h: ls.length * ((narrow ? 12 : 14) + 2) + 6 });
    }
    const pos = layoutMap(ids.map((id) => { const n = data.nodes.get(id)!; return { id, scope: n.scope, project: n.type === "project" }; }), edges,
      Math.min(1.8, Math.max(0.5, box.current.clientWidth / Math.max(box.current.clientHeight, 1))), labels, narrow, box.current.clientWidth, box.current.clientHeight);
    ids.forEach((id) => {
      const n = data.nodes.get(id)!;
      const deg = [...(data.adj.get(id) ?? [])].filter((x) => idset.has(x)).length;
      g.addNode(id, {
        x: pos.get(id)!.x, y: -pos.get(id)!.y,
        label: nodeLabel(n), size: n.type === "project" ? (narrow ? 13 : 17) : 6 + Math.min(Math.sqrt(deg) * 1.6, 5), hub: n.type === "project",
        color: KIND_COLOR[n.kind][dark ? 1 : 0], forceLabel: n.type === "project" || id === focus, zIndex: n.type === "project" ? 2 : 1,
      });
    });
    data.links.forEach((l, i) => {
      if (idset.has(l.from) && idset.has(l.to)) g.addEdgeWithKey("e" + i, l.from, l.to, { size: 1.6, type: "arrow", color: dark ? "#5b6472" : "#b9bec8" });
    });
    // implicit "belongs to" edges: every record to its project hub, so nothing floats alone
    ids.forEach((id) => {
      const n = data.nodes.get(id)!;
      if (n.type === "record" && idset.has(n.scope) && data.nodes.get(n.scope)?.type === "project")
        g.addEdgeWithKey("m:" + id, id, n.scope, { size: 1, type: "line", color: dark ? "#3b4352" : "#d6dae2", membership: true, zIndex: 0 });
    });
    let sigma: Sigma;
    try {
      sigma = new Sigma(g, box.current, {
        renderEdgeLabels: false, defaultEdgeType: "arrow", edgeProgramClasses: { arrow: EdgeArrowProgram, line: EdgeLineProgram },
        labelFont: FONT, labelSize: 12, labelWeight: "500", labelColor: { color: dark ? "#e6e8ec" : "#1c2230" },
        labelDensity: 1, labelGridCellSize: 90, labelRenderedSizeThreshold: 14, stagePadding: narrow ? 52 : 84,
        defaultDrawNodeLabel: (ctx, d, st) => {
          if (!(d as { hub?: boolean }).hub) return drawDiscNodeLabel(ctx, d, st);
          const size = narrow ? 12 : 14;
          ctx.font = "700 " + size + "px " + FONT;
          wrapLabel(ctx, d.label ?? "", narrow ? 104 : 150).forEach((t, i) => {
            const x = d.x - ctx.measureText(t).width / 2, y = d.y + d.size + size + 3 + i * (size + 2);
            ctx.lineWidth = 4; ctx.lineJoin = "round"; ctx.strokeStyle = dark ? "#14171d" : "#ffffff"; ctx.strokeText(t, x, y);
            ctx.fillStyle = dark ? "#f2f4f8" : "#10141c"; ctx.fillText(t, x, y);
          });
        }, minCameraRatio: 0.04, maxCameraRatio: 8,
        defaultNodeColor: "#888", zIndex: true, allowInvalidContainer: false,
        nodeReducer: (node, d) => {
          const act = hovered.current ?? sel.current;
          const out = { ...d };
          if (node === sel.current) { out.highlighted = true; out.forceLabel = true; }
          if (d.hub) return out;
          if (act && node !== act && !data.adj.get(act)?.has(node)) {
            out.color = dark ? "#3a404c" : "#dde0e6"; out.label = ""; out.zIndex = 0; out.forceLabel = false;
          } else if (act) { out.forceLabel = true; out.zIndex = 1; }
          return out;
        },
        edgeReducer: (edge, d) => {
          const act = hovered.current ?? sel.current;
          const out = { ...d };
          if (d.membership) {
            out.hidden = !memb.current;
            if (act && g.source(edge) !== act && g.target(edge) !== act) out.color = dark ? "#262b34" : "#eef0f4";
            return out;
          }
          if (act) {
            if (g.source(edge) === act || g.target(edge) === act) { out.color = dark ? "#c8ceda" : "#4a5366"; out.size = 2.4; out.zIndex = 1; }
            else out.color = dark ? "#2b303a" : "#eceef2";
          }
          return out;
        },
      });
    } catch {
      onFail();
      return;
    }
    sigmaRef.current = sigma;
    // read-only diagnostics for automated checks: project label boxes (screen px) and records without any visible edge
    (window as unknown as { __osos?: () => unknown }).__osos = () => {
      const c = document.createElement("canvas").getContext("2d")!;
      const size = narrow ? 12 : 14;
      c.font = "700 " + size + "px " + FONT;
      const boxes = g.filterNodes((_, a) => a.hub).map((id) => {
        const d = sigma.getNodeDisplayData(id)!, v = sigma.framedGraphToViewport({ x: d.x, y: d.y });
        const ls = wrapLabel(c, g.getNodeAttribute(id, "label"), narrow ? 104 : 150), w = Math.max(...ls.map((t) => c.measureText(t).width));
        return { id, x0: v.x - w / 2, x1: v.x + w / 2, y0: v.y + d.size + 3, y1: v.y + d.size + 6 + ls.length * (size + 2) };
      });
      let overlaps = 0;
      for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i], b = boxes[j];
        if (a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1) overlaps++;
      }
      const isolated = g.filterNodes((n, a) => !a.hub && g.edges(n).filter((e) => memb.current || !g.getEdgeAttribute(e, "membership")).length === 0);
      return { boxes, overlaps, isolated, records: g.filterNodes((_, a) => !a.hub).length, w: box.current!.clientWidth, h: box.current!.clientHeight };
    };
    let dragging: string | null = null, moved = false;
    const place = (id: string) => {
      const d = sigma.getNodeDisplayData(id);
      if (!d) return setTip(null);
      const v = sigma.framedGraphToViewport({ x: d.x, y: d.y });
      setTip({ id, x: v.x, y: v.y });
    };
    sigma.on("enterNode", ({ node }) => { hovered.current = node; box.current!.style.cursor = "pointer"; place(node); sigma.refresh({ skipIndexation: true }); });
    sigma.on("leaveNode", () => { hovered.current = null; box.current!.style.cursor = ""; setTip(null); sigma.refresh({ skipIndexation: true }); });
    sigma.on("downNode", (e) => { dragging = e.node; moved = false; });
    sigma.getMouseCaptor().on("mousemovebody", (e) => {
      if (!dragging) return;
      const p = sigma.viewportToGraph(e);
      g.setNodeAttribute(dragging, "x", p.x); g.setNodeAttribute(dragging, "y", p.y);
      moved = true; setTip(null);
      e.preventSigmaDefault(); e.original.preventDefault(); e.original.stopPropagation();
    });
    const tc = sigma.getTouchCaptor();
    tc.on("touchmove", (e) => {
      if (!dragging || e.touches.length !== 1) return;
      const p = sigma.viewportToGraph(e.touches[0]);
      g.setNodeAttribute(dragging, "x", p.x); g.setNodeAttribute(dragging, "y", p.y);
      moved = true; setTip(null);
      e.preventSigmaDefault(); e.original.preventDefault(); e.original.stopPropagation();
    });
    tc.on("touchup", () => { dragging = null; });
    const up = () => { dragging = null; };
    sigma.getMouseCaptor().on("mouseup", up);
    sigma.getMouseCaptor().on("mousedown", () => { if (!sigma.getCustomBBox()) sigma.setCustomBBox(sigma.getBBox()); });
    sigma.on("clickNode", ({ node }) => { if (!moved) { clicked.current = node; cb.current(node); } moved = false; });
    sigma.on("clickStage", () => cb.current(null));
    sigma.on("afterRender", () => { if (hovered.current) place(hovered.current); });
    return () => { sigma.kill(); sigmaRef.current = null; setTip(null); hovered.current = null; };
  }, [key, focus]);

  useEffect(() => { sigmaRef.current?.refresh({ skipIndexation: true }); }, [membership]);

  useEffect(() => {
    const s = sigmaRef.current;
    if (!s) return;
    s.refresh({ skipIndexation: true });
    if (selected && clicked.current !== selected) {
      const d = s.getNodeDisplayData(selected);
      if (d) s.getCamera().animate({ x: d.x, y: d.y, ratio: Math.min(s.getCamera().ratio, 0.7) }, { duration: 350 });
    }
    clicked.current = null;
  }, [selected]);

  const n = tip ? data.nodes.get(tip.id) : null;
  return (
    <div class="stage">
      <div ref={box} class="sigma" role="img" aria-label="Interactive map. The same items are listed as text below or beside it." />
      {tip && n && (
        <div class="tip" style={{ left: tip.x + "px", top: tip.y + "px" }}>
          <strong>{n.title}</strong><span>{cap(n.kind)} · {cap(n.status)}</span>
        </div>
      )}
    </div>
  );
}
