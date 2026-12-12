import type { G, N, Rung } from "./common";
import { partCounts, rungGroups, rungRecs, groupTo } from "./common";
import { GroupScreen, Back, threadsOf } from "./Group";
import { StageParts, Tile, keysOf, linkedWith } from "./Tile";
import { href } from "./router";
import type { Where } from "./common";

// S7 the platform ladder and S8 a rung (docs/UX-DESIGN.md section 4). The rungs, their questions and their groups come from `ladder:` in site/map/views.yml.
const first3 = (recs: N[]) => recs.slice(0, 3);

function words(g: G, r: Rung, recs: N[]): string {
  const by = r.kinds.map((k) => { const n = recs.filter((x) => x.kind === k).length; return n ? n + " " + (n === 1 ? g.kind.get(k)?.label : g.kind.get(k)?.plural)?.toLowerCase() : ""; }).filter(Boolean).join(", ");
  const done = partCounts(g.stage_parts, recs)[0];
  return by + (done ? ", " + done + " " + g.stage_parts[0].label.toLowerCase() : "");
}

export function Ladder({ g }: { g: G }) {
  const page = g.ladder_page;
  return (
    <>
      <h1>{page.title}</h1>
      <p class="lead">{page.sentence}</p>
      <ol class="ladder">
        {g.ladder.map((r) => {
          const recs = rungRecs(g, r);
          return (
            <li>
              <span class="lq">{r.question}</span>
              <a class="rung" href={href("/osos/" + r.id)}>
                <span class="rn">{r.title}</span>
                <span class="rw">{words(g, r, recs)}</span>
                <StageParts parts={g.stage_parts} recs={recs} />
                <span class="rt">{first3(recs).map((n) => <span class="ti">{n.title}</span>)}</span>
              </a>
            </li>
          );
        })}
      </ol>
    </>
  );
}

// a rung with groups shows its tiles; a rung with none shows its records, in thread order
export function RungScreen({ g, r, via, w }: { g: G; r: Rung; via: string[]; w: Where }) {
  const groups = rungGroups(g, r);
  if (!groups.length) return <GroupScreen g={g} w={w} via={via} here={"g:osos/" + r.id} bare={r.bare} />;
  const { keyOf, titleOf } = keysOf(groups), recs = rungRecs(g, r);
  return (
    <>
      <Back items={w.back} />
      <header class="ghead">
        <h1>{r.title}</h1>
        <p class="lead">{r.question}</p>
        <div class="gbar"><StageParts parts={g.stage_parts} recs={recs} /></div>
      </header>
      <div class="tiles">
        {groups.map((x) => <Tile g={g} grp={x} parts={g.stage_parts} link={linkedWith(g, x, keyOf, titleOf)} to={href(groupTo("osos", r.id, x.key), { via: via.join(",") || null })} />)}
      </div>
    </>
  );
}
export { threadsOf };
