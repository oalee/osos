// Small DOM fixture shared by the offline session and sentence controls.
export const ui = (s, ...values) => typeof s === 'string' ? s : String.raw({raw:s}, ...values);
export const text = node => typeof node === 'string' ? node :
  node?.tag === 'kbd' ? '' : node?.items?.map(text).join(' ').trim() || '';
export let focus;
export function el(tag, attrs, ...items) {
  return {
    tag, value:'', ...attrs, items, isConnected:true, dataset:{},
    focus() { focus = this; }, scrollIntoView() {}, showModal() { this.open = true; },
    setAttribute(k,v) { this[k] = v; },
    replaceChildren(...children) { this.items = children; },
    append(...children) { this.items.push(...children); },
    matches(selector) {
      return selector.split(', ').some(s => s === tag ||
        s === '[aria-keyshortcuts="' + this['aria-keyshortcuts'] + '"]');
    },
    querySelectorAll(selector) {
      return this.items.flatMap(c => c?.tag ?
        [...(c.matches(selector) ? [c] : []), ...c.querySelectorAll(selector)] : []);
    },
    querySelector(selector) { return this.querySelectorAll(selector)[0]; },
    requestSubmit() { return this.onsubmit({preventDefault(){}}); }
  };
}
export function key(host, key, extra = {}) {
  let handled = false;
  host.onkeydown?.({key, target:focus, preventDefault() { handled = true; }, ...extra});
  return handled;
}

export const wordParts = (before, after) => [
  {value:before, removed:true}, {value:after, added:true}
];
