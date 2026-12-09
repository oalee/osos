import { Data, PlanItem } from "./data";
import { Badge } from "./Projects";

function Group({ title, hint, items, open }: { title: string; hint: string; items: PlanItem[]; open?: boolean }) {
  const body = (
    <ul class="steps">
      {items.map((i) => (
        <li>
          <div class="step-head"><span class="step">{i.step}</span><Badge status={i.status} /></div>
          <p class="meta">{i.phase}</p>
          {i.note && <p class="note">{i.note}</p>}
        </li>
      ))}
    </ul>
  );
  if (open === undefined) return <section class="group"><h2>{title} <span class="n">{items.length}</span></h2><p class="hint">{hint}</p>{body}</section>;
  return (
    <details class="group" open={open}>
      <summary><h2>{title} <span class="n">{items.length}</span></h2></summary>
      <p class="hint">{hint}</p>
      {body}
    </details>
  );
}

export function Status({ data }: { data: Data }) {
  const by = (...s: string[]) => data.plan.filter((i) => s.includes(i.status));
  const now = by("Blocked", "In progress");
  return (
    <div class="page">
      <h1>Status</h1>
      <p class="lead">What is being done now, what comes next, and what is done. Built {new Date(data.generatedAt).toUTCString().replace(" GMT", " UTC")}{data.commit ? " from commit " + data.commit : ""}.</p>
      <Group title="Now" hint="In progress or blocked." items={now} />
      <Group title="Next" hint="To do." items={by("To do")} />
      <Group title="Paused" hint="Waiting for a decision or another step." items={by("Paused")} />
      <Group title="Done" hint="Finished steps." items={by("Done")} open={false} />
      <p class="muted small">Notes that mention local addresses or private details are replaced by “(note withheld)”.</p>
    </div>
  );
}
