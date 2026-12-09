import { useEffect, useRef, useState } from "preact/hooks";
import Graph from "graphology";
import { layout } from "./layout";
import Sigma from "sigma";
import { EdgeArrowProgram } from "sigma/rendering";
import { Data, GNode, KIND_COLOR, cap } from "./data";

interface Props {
  data: Data; ids: string[]; selected: string | null; focus: string | null; dark: boolean;
  onSelect: (id: string | null) => void; onFail: () => void;
}

const FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';
const truncate = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s);

function hash(s: string) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return (h >>> 0) / 4294967296;
}

export function nodeLabel(n: GNode) {
  return n.type === "project" ? n.title : (n.display_id ?? n.id) + " " + truncate(n.title, 30);
}

export function GraphCanvas({ data, ids, selected, focus, dark, onSelect, onFail }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const sigmaRef = useRef<Sigma | null>(null);
  const hovered = useRef<string | null>(null);
  const sel = useRef<string | null>(selected);
  const clicked = useRef<string | null>(null);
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
    const pos = layout(ids, edges, Math.min(1.8, Math.max(0.5, box.current.clientWidth / Math.max(box.current.clientHeight, 1))));
    ids.forEach((id) => {
      const n = data.nodes.get(id)!;
      const deg = [...(data.adj.get(id) ?? [])].filter((x) => idset.has(x)).length;
      g.addNode(id, {
        x: pos.get(id)!.x, y: -pos.get(id)!.y,
        label: nodeLabel(n), size: n.type === "project" ? 13 : 6 + Math.min(Math.sqrt(deg) * 2, 6),
        color: KIND_COLOR[n.kind][dark ? 1 : 0], forceLabel: n.type === "project" || id === focus,
      });
    });
    data.links.forEach((l, i) => {
      if (idset.has(l.from) && idset.has(l.to)) g.addEdgeWithKey("e" + i, l.from, l.to, { size: 1.6, type: "arrow", color: dark ? "#5b6472" : "#b9bec8" });
    });
    let sigma: Sigma;
    try {
      sigma = new Sigma(g, box.current, {
        renderEdgeLabels: false, defaultEdgeType: "arrow", edgeProgramClasses: { arrow: EdgeArrowProgram },
        labelFont: FONT, labelSize: 12, labelWeight: "500", labelColor: { color: dark ? "#e6e8ec" : "#1c2230" },
        labelDensity: 1, labelGridCellSize: 140, labelRenderedSizeThreshold: 10, stagePadding: 70, minCameraRatio: 0.04, maxCameraRatio: 8,
        defaultNodeColor: "#888", zIndex: true, allowInvalidContainer: false,
        nodeReducer: (node, d) => {
          const act = hovered.current ?? sel.current;
          const out = { ...d };
          if (node === sel.current) { out.highlighted = true; out.forceLabel = true; }
          if (act && node !== act && !g.areNeighbors(node, act)) {
            out.color = dark ? "#3a404c" : "#dde0e6"; out.label = ""; out.zIndex = 0; out.forceLabel = false;
          } else if (act) { out.forceLabel = true; out.zIndex = 1; }
          return out;
        },
        edgeReducer: (edge, d) => {
          const act = hovered.current ?? sel.current;
          const out = { ...d };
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
    const up = () => { dragging = null; };
    sigma.getMouseCaptor().on("mouseup", up);
    sigma.getMouseCaptor().on("mousedown", () => { if (!sigma.getCustomBBox()) sigma.setCustomBBox(sigma.getBBox()); });
    sigma.on("clickNode", ({ node }) => { if (!moved) { clicked.current = node; cb.current(node); } moved = false; });
    sigma.on("clickStage", () => cb.current(null));
    sigma.on("afterRender", () => { if (hovered.current) place(hovered.current); });
    return () => { sigma.kill(); sigmaRef.current = null; setTip(null); hovered.current = null; };
  }, [key, focus]);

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
