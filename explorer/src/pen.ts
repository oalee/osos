// A pen works for this page even with storage disabled. Ignore legacy automatic saves.
const key = "osos.pen";
let current = "";
export function pen() {
  if (current) return current;
  try { return localStorage.getItem(key + ".consent") === "1" ? localStorage.getItem(key) || "" : ""; }
  catch { return ""; }
}

export function usePen(value: string, remember = false) {
  current = value;
  if (remember && value) {
    try {
      localStorage.setItem(key + ".consent", "1");
      localStorage.setItem(key, value);
    } catch { /* page only */ }
  }
}

export function mine() {
  const value = pen();
  return fetch("/say", value ? {
    method: "POST", cache: "no-store", credentials: "omit", redirect: "error",
    headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mine: value }),
  } : { cache: "no-store", credentials: "omit" });
}
