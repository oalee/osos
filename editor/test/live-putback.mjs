// Randomized check of the live put-back (localDiffOps in src/live.js): keys typed here and never confirmed must come back exactly once.
// (1) the server's text lacks the keys (T = base): result must equal what was typed; (2) the server already has them (T = typed): nothing is added;
// (3) someone else changed another place meanwhile: our keys are added, theirs stay. Run: node test/live-putback.mjs (from editor/, needs node_modules)
import { localDiffOps } from '../src/live.js';
let seed = 12345; const rnd = (n) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed % n; };
const WORDS = ['that', 'the', 'was', 'a', '-', 'over', 'is', 'and', '', ' ', '\n'];
const mk = (n) => { let t = ''; for (let i = 0; i < n; i++) t += WORDS[rnd(WORDS.length)] + (rnd(3) ? ' ' : rnd(2) ? '\n' : ''); return t; };
const apply = (T, ops) => { for (const o of ops) T = T.slice(0, o.from) + o.ins + T.slice(o.to); return T; };
const ins = (t, at, s) => t.slice(0, at) + s + t.slice(at);
const SNIP = ['\n', ' ', 'that ', '- ', 'that that ', 'e', 's ', '\n\n', 'a longer sentence typed here. ', 'abcdefgh'];
let bad = 0; const N = 20000;
for (let k = 0; k < N; k++) {
  const base = mk(3 + rnd(12)); let local = base;
  const nIns = 1 + rnd(2);
  for (let j = 0; j < nIns; j++) local = ins(local, rnd(local.length + 1), SNIP[rnd(SNIP.length)]);
  const fail = (why) => { if (bad++ < 5) console.log('FAIL', why, JSON.stringify({ base, local })); };
  const r = { base, local };
  const got1 = apply(base, localDiffOps(r, base)); if (got1 !== local) fail('lost/changed: ' + JSON.stringify(got1));
  const got2 = apply(local, localDiffOps(r, local)); if (got2 !== local) fail('doubled when delivered: ' + JSON.stringify(got2));
  // (3) other person appended a line at the very end of the file and we typed earlier
  const other = base + 'Other person line.\n'; const want = apply(other, localDiffOps(r, other));
  if (!want.includes('Other person line.\n')) fail('lost their text');
  if (want.length !== other.length + (local.length - base.length)) fail('their edit: our keys not exactly once: ' + JSON.stringify(want));
}
console.log(bad ? `FAILED ${bad} of ${N}` : `PASS ${N} cases: no loss, no doubling`);
process.exit(bad ? 1 : 0);
