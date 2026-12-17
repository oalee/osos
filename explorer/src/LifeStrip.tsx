import { toRec } from "./common";
import type { G, N } from "./common";
import { isFa } from "./Workspace";

// The life strip (docs/SYSTEM-REDESIGN-2026-12-17.md, slice 4): Brought, Evidence, Doubted, Carried on. The data is made once, in
// tools/life_strip.py, and arrives on the record as `life`; the static record page draws the same thing from the same data.
// An empty step is said as an invitation. Words (English and an unreviewed Farsi draft) come from site/map/life-strip.yml.
interface Item { rel: string; title?: string; title_fa?: string; id?: string; href?: string; proposed?: boolean; date?: string; why?: string; model?: string; by?: string; state?: string }
interface Step { id: string; items: Item[]; more: number }
interface Words { title: string; proposed: string; more: string; steps: Record<string, { label: string; empty: string }>; rel: Record<string, string> }
type WithLife = { life?: { steps: Step[] } };

export function LifeStrip({ g, n, via }: { g: G; n: N; via: string[] }) {
  const life = (n as unknown as WithLife).life, all = (g as unknown as { life_words?: Record<string, Words> }).life_words;
  const fa = isFa(), W = all ? all[fa ? "fa" : "en"] ?? all.en : undefined;
  if (!life || !W) return null;
  const lang = fa ? "fa" : "en";
  const label = (it: Item) => (W.rel[it.rel] ?? it.rel).replace("{by}", it.by ?? "");
  const link = (it: Item) => {
    const t = (fa && it.title_fa) || it.title;
    const o = it.id ? g.by.get(it.id) : undefined;
    const h = it.rel === "raised_by" && it.href ? it.href.replace("{lang}", lang) : o ? toRec(o, via, n.id) : it.href ? it.href.replace("{lang}", lang) : undefined;
    const en = fa && !it.title_fa && !!it.title && it.rel !== "raised_by" ? { lang: "en", dir: "ltr" as const } : {};
    return t ? (h ? <a href={h} {...en}>{t}</a> : <span {...en}>{t}</span>) : null;
  };
  return (
    <section class="life" aria-labelledby="life-h" dir={fa ? "rtl" : undefined}>
      <h2 id="life-h" class="vh">{W.title}</h2>
      <ol class="life-steps">
        {life.steps.map((s, i) => {
          const empty = s.items.length === 0, W_ = W.steps[s.id];
          return (
            <li class={"life-step" + (empty ? " is-empty" : "")}>
              <p class="life-head"><span class="life-n" aria-hidden="true">{i + 1}</span> <b>{W_.label}</b></p>
              {empty ? <p class="life-none">{W_.empty}</p> : (
                <ul class="life-items">
                  {s.items.map((it) => (
                    <li>
                      <span class="life-rel">{it.rel === "raised_ai" && it.model ? W.rel.raised_ai_model.replace("{model}", it.model) : label(it)}</span>{" "}
                      {link(it)}
                      {it.proposed && <span class="life-prop"> {W.proposed}</span>}
                      {it.date && it.rel.startsWith("raised") && <span class="life-date" dir="ltr"> {it.date}</span>}
                      {it.why && <span class="life-why">{it.why}</span>}
                    </li>
                  ))}
                  {s.more > 0 && <li class="life-more">{W.more.replace("{n}", String(s.more))}</li>}
                </ul>
              )}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
