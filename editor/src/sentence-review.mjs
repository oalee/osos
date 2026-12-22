import {spec} from './decision.mjs';
// The server provides ordered pairs bound to one revision. Send indices only.
export function sentenceReview(el, ui, choices, submit) {
  const box = el('details', {class:'sentence-review'}, el('summary', {}, ui('Review by sentence')),
    el('p', {}, ui('Check the changes to accept. The others will be declined.')));
  const checks = choices.map(({before, after}) => {
    const input = el('input', {type:'checkbox'});
    box.append(el('label', {}, input, ' ', ui(spec.choices.accept), ' ',
      before ? el('del', {dir:'auto'}, before) : null, ' ',
      after ? el('ins', {dir:'auto'}, after) : null));
    return input;
  });
  const reason = el('textarea', {dir:'auto', maxlength:300, required:true});
  const message = el('p', {role:'alert'});
  const save = el('button', {type:'button', class:'btn primary', onclick:async () => {
    const indices = checks.flatMap((check, i) => check.checked ? [i] : []);
    if (!indices.length || indices.length === checks.length) {
      message.textContent = ui('Choose some changes to accept and some to decline.');
      checks[0].focus();
      return;
    }
    if (!reason.value.trim()) {
      message.textContent = ui('Give a reason for declining the other changes.');
      reason.focus();
      return;
    }
    save.disabled = true;
    try { await submit(indices, reason.value.trim()); }
    finally { save.disabled = false; }
  }}, ui(spec.save));
  box.append(el('label', {}, ui(spec.reason), reason), message, save);
  return box;
}

export function sentenceResults(el, ui, sentences) {
  if (!sentences) return null;
  return el('ul', {}, ...sentences.map(s => el('li', {},
    s.state === 'accepted' ? ui(spec.status.accepted) : ui(spec.status.declined), ' ',
    s.before ? el('del', {dir:'auto'}, s.before) : null, ' ',
    s.after ? el('ins', {dir:'auto'}, s.after) : null)));
}
