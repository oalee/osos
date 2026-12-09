import { useEffect, useRef, useState } from "preact/hooks";
import { VersionEntry, loadVersions } from "./data";

export const COMMIT_BASE = "https://ososcience.duckdns.org/git/osos/osos/commit/";

interface Props { version: string; onPick: (sha: string) => void; busy: boolean; onEntries: (e: VersionEntry[]) => void }

// Version selector + slider + play over /api/versions (oldest to newest). "Current" is the live graph.
export function Timeline({ version, onPick, busy, onEntries }: Props) {
  const [list, setList] = useState<VersionEntry[] | null>(null);
  const [err, setErr] = useState(false);
  const [playing, setPlaying] = useState(false);
  const timer = useRef<number | null>(null);
  useEffect(() => { loadVersions().then((v) => { setList([...v].reverse()); onEntries(v); }, () => setErr(true)); }, []);
  const idx = list ? (version ? list.findIndex((v) => v.sha === version) : list.length - 1) : 0;
  const cur = list && version ? list[idx] : null;
  const stop = () => { setPlaying(false); if (timer.current) { clearTimeout(timer.current); timer.current = null; } };
  const pos = useRef(idx); pos.current = idx;
  const busyRef = useRef(busy); busyRef.current = busy;
  useEffect(() => {
    if (!playing || !list) return;
    const tick = () => {
      if (busyRef.current) { timer.current = window.setTimeout(tick, 400); return; }
      const next = pos.current + 1;
      if (next >= list.length) { stop(); return; }
      onPick(list[next].sha);
      timer.current = window.setTimeout(tick, 2600);
    };
    timer.current = window.setTimeout(tick, 200);
    return () => { if (timer.current) clearTimeout(timer.current); };
  }, [playing]);
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);
  if (err) return <p class="muted small">The version history could not be loaded.</p>;
  if (!list) return <p class="muted small">Loading versions…</p>;
  const play = () => {
    if (playing) return stop();
    if (!version || idx >= list.length - 1) onPick(list[0].sha);
    setPlaying(true);
  };
  return (
    <div class="timeline" role="group" aria-label="Version timeline">
      <button class="btn ghost play" onClick={play} aria-label={playing ? "Pause" : "Play through the versions"}>{playing ? "❚❚ Pause" : "▶ Play"}</button>
      <label class="tl-sel"><span class="lab">Version</span>
        <select value={version} onChange={(e) => { stop(); onPick((e.target as HTMLSelectElement).value); }}>
          <option value="">Current (live)</option>
          {[...list].reverse().map((v) => <option value={v.sha}>{v.date.slice(0, 10)} · {v.subject.slice(0, 48)}{v.subject.length > 48 ? "…" : ""}</option>)}
        </select></label>
      <label class="tl-slide"><span class="lab">Oldest to newest ({idx + 1} of {list.length})</span>
        <input type="range" min={0} max={list.length - 1} step={1} value={idx} aria-label="Version"
          onInput={(e) => { stop(); const i = +(e.target as HTMLInputElement).value; onPick(list[i].sha); }} /></label>
      <p class={"caption" + (cur ? "" : " empty")} role="status" aria-live="polite">
        {cur ? <>
          <strong>{cur.date.slice(0, 16).replace("T", " ")}</strong> · {cur.subject.length > 140 ? cur.subject.slice(0, 140) + "…" : cur.subject}
          {" "}<span class="delta"><span class="plus">+{cur.added.length}</span> / <span class="minus">−{cur.removed.length}</span></span>
          {" "}<a href={COMMIT_BASE + cur.sha}>commit {cur.sha}</a>{busy && " (loading…)"}
        </> : <span class="muted">Showing the current graph. Press play to watch it grow, version by version.</span>}
      </p>
    </div>
  );
}
