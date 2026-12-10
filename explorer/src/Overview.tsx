import { KG, kindColor } from "./data";
import { View, VNode } from "./view";
import { Filters, kidsOf } from "./view";

interface Props { g: KG; view: View; dark: boolean; f: Filters; link: (id: string) => string }

// kind -> how many of this node's children, for the little previews
function mix(g: KG, id: string, f: Filters, cap = 36): { kind: string; id: string }[] {
  const kids = kidsOf(g, id, f).map((c) => g.nodes.get(c)!).sort((a, b) => a.kind.localeCompare(b.kind) || a.title.localeCompare(b.title));
  return kids.slice(0, cap).map((n) => ({ kind: n.kind, id: n.id }));
}
const sum = (g: KG, n: VNode) => g.nodes.get(n.id)?.summary ?? "";

// Variant B: a plain grid of cards, one per project and per kind of content, each with a tiny preview of what is inside.
export function OverviewCards({ g, view, dark, f, link }: Props) {
  const part = (h: string, l: VNode[]) => (
    <section class="ovb-sec" aria-label={h}>
      <h2>{h}</h2>
      <ul class="ovb-grid">{l.map((n) => {
        const dots = mix(g, n.id, f, 24), cols = 8;
        return (
          <li><a href={link(n.id)} class="ovb-card" aria-label={n.title + ", " + n.kids + " items"}>
            <svg viewBox={`0 0 ${cols * 14} 42`} preserveAspectRatio="xMinYMin meet" class="ovb-prev" aria-hidden="true">
              {dots.map((d, i) => <circle cx={(i % cols) * 14 + 7} cy={Math.floor(i / cols) * 14 + 7} r="5" fill={kindColor(d.kind, dark)} />)}
            </svg>
            <span class="ovb-t">{n.title}</span><span class="ovb-n">{n.kids}</span>
            <span class="ovb-s">{sum(g, n).replace(/\s+/g, " ").slice(0, 120)}</span>
          </a></li>
        );
      })}</ul>
    </section>
  );
  return <div class="ovb">{part("Projects", view.nodes.filter((n) => !n.area))}{part("Kinds of content", view.nodes.filter((n) => n.area))}</div>;
}

// Variant C: projects as islands (a big round shape with its items as dots on it), the kinds of content as a strip of pills below.
export function OverviewIslands({ g, view, dark, f, link }: Props) {
  const projects = view.nodes.filter((n) => !n.area), areas = view.nodes.filter((n) => n.area);
  const W = 260, H = 250;
  return (
    <div class="ovc">
      <h2>Projects, each with what belongs to it</h2>
      <ul class="ovc-islands">{projects.map((n) => {
        const dots = mix(g, n.id, f, 60), R = 84 + Math.min(26, Math.sqrt(n.kids) * 3);
        return (
          <li><a href={link(n.id)} aria-label={n.title + ", " + n.kids + " items"}>
            <svg viewBox="30 50 200 150" aria-hidden="true">
              <ellipse cx={W / 2} cy={H / 2 - 8} rx={R * 0.62 + 16} ry={R * 0.5 + 14} class="isle" />
              {dots.map((d, i) => { const a = i * 2.4, rr = 12 + 7.3 * Math.sqrt(i); return <circle cx={W / 2 + Math.cos(a) * rr * 1.2} cy={H / 2 - 8 + Math.sin(a) * rr * 0.95} r="4.5" fill={kindColor(d.kind, dark)} />; })}
            </svg>
            <span class="ovc-t">{n.title}</span><span class="ovc-n">{n.kids} items</span>
          </a></li>
        );
      })}</ul>
      <h2>Kinds of content, shared by all projects</h2>
      <ul class="ovc-pills">{areas.map((n) => (
        <li><a href={link(n.id)} aria-label={n.title + ", " + n.kids + " items"}><span class="dotc" style={{ background: kindColor(n.kind, dark) }} aria-hidden="true" />{n.title}<b>{n.kids}</b></a></li>
      ))}</ul>
      <p class="muted small">Each dot is one item inside the project; its colour is the kind of item (see the pills for the kinds). Click an island to open it.</p>
    </div>
  );
}
