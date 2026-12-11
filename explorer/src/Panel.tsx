import { useEffect, useRef } from "preact/hooks";
import { Data, GNode, GLink, KG, KIND_PLURAL, LINK_IN, LINK_OUT, cap, descendants, kindColor, kindLabel, kindRank, shortId } from "./data";
import { useDark } from "./theme";
import { href } from "./router";
import { DoorRow, useDoors } from "./doors";

export function Dot({ kind }: { kind: string }) {
  return <span class="dot" style={{ background: kindColor(kind, useDark()) }} aria-hidden="true" />;
}
export function Badge({ status }: { status: string }) {
  return <span class={"badge s-" + status.toLowerCase().replace(/\s+/g, "-")}>{cap(status)}</span>;
}

interface Props {
  data: Data; g: KG; node: GNode; link: (id: string) => string; isOpen: boolean; canOpen: boolean; onToggle: () => void; onClose: () => void;
}

function Items({ g, ids, link, max = 40 }: { g: KG; ids: string[]; link: (id: string) => string; max?: number }) {
  const list = [...new Set(ids)].map((i) => g.nodes.get(i)!).filter(Boolean)
    .sort((a, b) => kindRank(a.kind) - kindRank(b.kind) || a.title.localeCompare(b.title));
  return (
    <ul class="rel">
      {list.slice(0, max).map((n) => (
        <li><a href={link(n.id)}><Dot kind={n.kind} />{n.type === "record" && <span class="id">{shortId(n)}</span>}{n.title}
          <span class="st">{n.status ? cap(n.status) : kindLabel(n.kind)}</span></a></li>
      ))}
      {list.length > max && <li class="muted small">and {list.length - max} more (use the map to open them)</li>}
    </ul>
  );
}

export function Panel({ data, g, node, link, isOpen, canOpen, onToggle, onClose }: Props) {
  const rec = data.records.get(node.id);
  const proj = data.projects.find((p) => p.slug === node.id);
  const doors = useDoors();
  const pd = node.kind === "project" ? doors?.projects[node.id] : undefined;
  const ref = useRef<HTMLElement>(null), drag = useRef<number | null>(null);
  useEffect(() => { const p = ref.current?.parentElement; if (p) p.scrollTop = 0; }, [node.id]);
  const outs = g.out.get(node.id) ?? [], inns = g.inn.get(node.id) ?? [];
  const used = new Set<string>();
  const kindsIn = (type: string, kinds: string[]) => inns.filter((l) => l.type === type && kinds.includes(g.nodes.get(l.from)!.kind)).map((l) => l.from);
  const section = (title: string, ids: string[], max?: number) => {
    ids.forEach((i) => used.add(i));
    return ids.length ? <><h3>{title}</h3><Items g={g} ids={ids} link={link} max={max} /></> : null;
  };
  // remaining relations, grouped by link type and direction
  const rest = () => {
    const groups = new Map<string, string[]>();
    const add = (l: GLink, o: boolean) => {
      if (o && l.type === "cites" && node.kind !== "work") { /* cited works are listed as evidence */ }
      const label = (o ? LINK_OUT : LINK_IN)[l.type] ?? l.type;
      const id = o ? l.to : l.from;
      groups.set(label, [...(groups.get(label) ?? []), id]);
    };
    outs.forEach((l) => add(l, true)); inns.forEach((l) => add(l, false));
    return [...groups].map(([label, ids]) => <><h3>{label}</h3><Items g={g} ids={ids} link={link} /></>);
  };
  const kids = isTopic(node) ? descendants(g, node.id, ["project", "proposal"]) : [];
  const pickOut = (type: string) => outs.filter((l) => l.type === type).map((l) => l.to);
  let body;
  if (node.kind === "topic") {
    const inTopic = [...new Set([...kindsIn("about", ["project", "proposal"]), ...kids])];
    const sub = inns.filter((l) => l.type === "broader").map((l) => l.from);
    body = <>
      {node.source_url && <p class="small"><a href={node.source_url}>Definition source</a></p>}
      {section("Projects & proposals in this topic", inTopic)}
      {section("Subtopics", sub)}
      {section("Bugs that affect it", inns.filter((l) => l.type === "affects").map((l) => l.from))}
      {section("Addresses bugs", outs.filter((l) => l.type === "addresses").map((l) => l.to))}
      {section("Case studies", inns.filter((l) => l.type === "case-of").map((l) => l.from))}
      {section("Claims", kindsIn("supports", ["claim"]))}
      {section("Broader topics", pickOut("broader"))}
      {section("Ideas, questions and records about it", kindsIn("about", ["idea", "question", "problem", "decision"]))}
      {section("Works about it", kindsIn("about", ["work"]), 12)}
    </>;
  } else if (node.kind === "bug") {
    const src = (node.sources ?? []).filter((s) => g.nodes.has(s));
    body = <>
      {node.note && <p class="muted">{node.note}</p>}
      {node.source_url && <p class="small"><a href={node.source_url}>Source</a></p>}
      {section("Evidence (sources)", src)}
      {section("Affects", pickOut("affects"))}
      {section("Addressed by", inns.filter((l) => l.type === "addresses").map((l) => l.from))}
      {section("Supported by claims", kindsIn("supports", ["claim"]))}
      {section("Contradicted by", inns.filter((l) => l.type === "contradicts").map((l) => l.from))}
    </>;
  } else if (node.kind === "claim") {
    body = <>
      {node.note && <p class="muted">{node.note}</p>}
      {node.source_url && <p class="small"><a href={node.source_url}>Source</a></p>}
      {section("Evidence (sources)", (node.sources ?? []).filter((s) => g.nodes.has(s)))}
      {section("Supports", pickOut("supports"))}
      {section("Contradicts", pickOut("contradicts"))}
      {section("Contradicted by", inns.filter((l) => l.type === "contradicts").map((l) => l.from))}
    </>;
  } else if (node.kind === "case-study") {
    body = <>
      {node.note && <p class="muted">{node.note}</p>}
      {node.source_url && <p class="small"><a href={node.source_url}>Source</a></p>}
      {section("Case of", pickOut("case-of"))}
      {section("Evidence (sources)", (node.sources ?? []).filter((s) => g.nodes.has(s)))}
    </>;
  } else if (node.kind === "work") {
    body = <>
      <p class="small">{node.authors}{node.year ? " (" + node.year + ")" : ""}</p>
      <p class="small">{node.doi ? <a href={"https://doi.org/" + node.doi}>DOI {node.doi}</a> : node.source_url ? <a href={node.source_url}>Source</a> : null}</p>
      {section("Cited by", inns.filter((l) => l.type === "cites").map((l) => l.from))}
      {section("About", pickOut("about"))}
    </>;
  } else if (node.kind === "proposal") {
    body = <>
      {node.cost && <><h3>Cost</h3><p>{node.cost}</p></>}
      {section("Part of", pickOut("part-of"))}
      {section("Addresses", pickOut("addresses"))}
      {section("Topics", pickOut("about"))}
      {section("Cites", pickOut("cites"), 12)}
    </>;
  } else if (node.kind === "project") {
    body = <>
      {proj && <><h3>Goal</h3><p>{proj.goal}</p><p><Badge status={proj.status} /></p></>}
      {proj && <p class="muted small">{proj.repo_url ? <a href={proj.repo_url}>Git repository</a> : "Repository not created yet"}</p>}
      {pd && <><h3>Doors</h3><DoorRow p={pd} /><p class="small"><a href={pd.home}>Project home</a></p></>}
      {section("Topics", pickOut("about"))}
      {section("Proposals", inns.filter((l) => l.type === "part-of").map((l) => l.from))}
      {section("Depends on", pickOut("depends-on"))}
      {section("Needed by", inns.filter((l) => l.type === "depends-on").map((l) => l.from))}
      {section("Supports", pickOut("supports"))}
      {section("Supported by", inns.filter((l) => l.type === "supports").map((l) => l.from))}
      {section("Cites", pickOut("cites"), 12)}
    </>;
  } else {
    const main = rec?.decision;
    body = <>
      {main && main !== node.summary && <><h3>{node.kind === "decision" ? "Decision" : node.kind === "question" ? "Current answer" : "Details"}</h3><p>{main}</p></>}
      {rec && rec.claims.length > 0 && <><h3>Claims</h3><ul class="claims">{rec.claims.map((c) => <li><strong>{c.id.split("/")[1]}</strong> {c.text}</li>)}</ul></>}
    </>;
  }
  // everything not shown above
  const leftover = () => {
    const groups = new Map<string, string[]>();
    const add = (l: GLink, o: boolean) => {
      const id = o ? l.to : l.from;
      if (used.has(id)) return;
      const label = (o ? LINK_OUT : LINK_IN)[l.type] ?? l.type;
      groups.set(label, [...(groups.get(label) ?? []), id]);
    };
    outs.forEach((l) => add(l, true)); inns.forEach((l) => add(l, false));
    return [...groups].map(([label, ids]) => <><h3>{label}</h3><Items g={g} ids={ids} link={link} max={15} /></>);
  };
  void rest;
  const main = node.kind === "topic" ? node.definition || node.summary : node.summary;
  const open = node.page_url || (proj?.wiki_url ?? null) || (node.type === "record" ? node.url : null) || (node.kind === "work" ? node.url : null);
  return (
    <section class="panel" ref={ref} aria-labelledby="panel-h">
      <button class="handle" aria-label="Close details" onClick={onClose}
        onPointerDown={(e) => { drag.current = e.clientY; }}
        onPointerUp={(e) => { if (drag.current !== null && e.clientY - drag.current > 40) onClose(); drag.current = null; }}><span /></button>
      <button class="close" onClick={onClose} aria-label="Close details (Esc)">×</button>
      <p class="kindline"><Dot kind={node.kind} /><strong>{kindLabel(node.kind)}</strong>{node.type === "record" && <span> {node.display_id}</span>}
        {node.status && <Badge status={node.status} />}{node.audience !== "general" && <span class="tag">{cap(node.audience)}</span>}</p>
      <h2 id="panel-h">{node.title}</h2>
      {main && <p>{main}</p>}
      {body}
      {leftover()}
      <p class="actions">
        {canOpen && <button class="btn ghost" onClick={onToggle}>Go inside</button>}
        {open && <a class="btn" href={open}>{node.kind === "work" ? "Open the work" : node.type === "record" ? "Open full record" : "Open page"}</a>}
        {proj && <a class="btn ghost" href={href("/projects", { q: proj.title })}>Find in Projects</a>}
      </p>
    </section>
  );
}
const isTopic = (n: GNode) => n.kind === "topic";
export { KIND_PLURAL };
