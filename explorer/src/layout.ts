// Focus layout: the node you are in at the centre, what is inside it on a ring (or, at the top, the disciplines on a ring).
// Deterministic, so the same view always looks the same. Units are about screen pixels at the fitted camera.
export type XY = { x: number; y: number; side: 1 | -1 };

export function layoutFocus(ids: string[], hub: string | null, narrow: boolean): Map<string, XY> {
  const pos = new Map<string, XY>();
  const ring = ids.filter((i) => i !== hub), n = ring.length;
  if (hub) pos.set(hub, { x: 0, y: 0, side: 1 });
  const R = Math.max(narrow ? 120 : 190, (n * (narrow ? 30 : 36)) / (2 * Math.PI));
  ring.forEach((id, i) => {
    const a = -Math.PI / 2 + (i / Math.max(n, 1)) * Math.PI * 2 + (hub ? 0 : Math.PI / Math.max(n, 1));
    const x = Math.cos(a) * R * (narrow ? 1 : 1.35), y = Math.sin(a) * R;
    pos.set(id, { x, y: -y, side: Math.cos(a) >= -0.01 ? 1 : -1 });
  });
  return pos;
}
