import { patchBlock } from '../src/docmodel.js';
const S = 'Computational propaganda is the use of automated accounts [@woolley2018]. Earlier work focused on bots, but later studies show that coordinated human accounts matter just as much, with an effect size of ⟦i:0⟧ in the pilot data.';
const nOld = S.replace('[@woolley2018]', '\\[@woolley2018\\]');
const nNew = nOld.replace('later', 'newer').replace('effect size', '{==effect size==}{>>c<<}');
console.log(patchBlock(S, nOld, nNew));
