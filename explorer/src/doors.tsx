import { useEffect, useState } from "preact/hooks";

// The seven doors of each project, read at run time from /api/doors.json (tools/doors.py, docs/CONNECTIONS.md K1/K4).
export interface Door { id: string; label: string; state: string; url?: string; reason?: string; fact?: string }
export interface ProjectDoors { title: string; home: string; doors: Door[] }
export interface DoorsData { projects: Record<string, ProjectDoors> }

let cache: Promise<DoorsData | null> | null = null;
export function loadDoors(): Promise<DoorsData | null> {
  return cache ?? (cache = fetch("/api/doors.json").then((r) => (r.ok ? (r.json() as Promise<DoorsData>) : null)).catch(() => null));
}

export function useDoors(): DoorsData | null {
  const [d, setD] = useState<DoorsData | null>(null);
  useEffect(() => { let on = true; loadDoors().then((x) => { if (on) setD(x); }); return () => { on = false; }; }, []);
  return d;
}

// The doors of one project as a short row: links when the door is open, grey text with its reason when it is not.
export function DoorRow({ p }: { p: ProjectDoors }) {
  return (
    <ul class="doors" aria-label={"Doors of " + p.title}>
      {p.doors.map((d) => (
        <li>{d.state === "ok" && d.url
          ? <a href={d.url} title={d.fact}>{d.label}</a>
          : <span class="muted" title={d.reason}>{d.label}</span>}</li>
      ))}
    </ul>
  );
}
