// The same ordered form specification as the script-free account pages.
import spec from '../decision.json' with {type:'json'};
export {spec};

export function decisionForm(el, ui, {accept = true, request = false, decline = true, submit}) {
  const allowed = {accept, return:request, decline};
  const select = el('select', {name:'decision', required:true},
    el('option', {value:''}, ui(spec.prompt)),
    ...Object.entries(spec.choices).filter(([key]) => allowed[key])
      .map(([key, label]) => el('option', {value:key}, ui(label))));
  const reason = el('textarea', {name:'reason', dir:'auto', maxlength:300, required:true, rows:3});
  const save = el('button', {class:'btn primary', type:'submit'}, ui(spec.save));
  const alert = el('div', {role:'alert'});
  const form = el('form', {class:'decision rq-form'},
    el('label', {}, ui(spec.label), select),
    request ? el('small', {}, ui(spec.round)) : null,
    el('label', {}, ui(spec.reason), reason), alert, save);
  form.onsubmit = async event => {
    event.preventDefault();
    if (save.disabled) return;
    if (!Object.hasOwn(allowed, select.value) || !allowed[select.value]) return select.focus();
    if (!/[\p{L}\p{N}]/u.test(reason.value)) {
      alert.textContent = ui(spec.reason);
      return reason.focus();
    }
    alert.textContent = '';
    save.disabled = true;
    try { await submit(select.value, reason.value.trim()); }
    finally { save.disabled = false; }
  };
  return form;
}
