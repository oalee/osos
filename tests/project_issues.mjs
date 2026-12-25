// Exercise the read-only enhancement without a browser, network or account.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

function element() {
  return {
    children: [], dataset: {}, textContent: '',
    append(...items) { this.children.push(...items); },
    prepend(...items) { this.children.unshift(...items); },
    replaceChildren(...items) { this.textContent = ''; this.children = items; },
    addEventListener(name, callback) { this[name] = callback; },
    setAttribute(name, value) { this[name] = value; },
    getAttribute(name) { return this[name]; }
  };
}
const reports = element(), personal = element(), button = element(), window = element();
reports.dataset.paper = '/en/papers/example/';
button.dataset.paperIssues = 'example';
const document = Object.assign(element(), {
  getElementById: name => ({'pw-reports': reports, 'pw-personal': personal})[name],
  querySelector: () => button,
  createElement: element
});
const requests = [];
let release;
async function fetch(url, options) {
  requests.push(url);
  assert.equal(options.cache, 'no-store');
  if (url === '/api/me?paper=example') return {ok:true, json:()=>({features:{reader_reports:true}})};
  if (url === '/edit/api/reader-reports') {
    assert.equal(options.credentials, 'omit');
    return {ok: true, json: () => ({errors: [
      {summary: 'Reviewed', version: 1, anchor: 'p-intro-1'},
      {summary: 'Closed', state: 'resolved'}
    ]})};
  }
  assert.equal(url, '/edit/api/paper-work?issues=1&paper=example');
  assert.equal(options.credentials, 'same-origin');
  return new Promise(resolve => {
    release = () => resolve({ok: true, json: () => ({issues: [{kind: 'error', text: '<private>'}]})});
  });
}
runInNewContext(readFileSync(new URL('../shell/project-issues.js', import.meta.url), 'utf8'),
                {document, window, fetch});
await new Promise(resolve => setImmediate(resolve));
assert.deepEqual(requests, ['/api/me?paper=example', '/edit/api/reader-reports']);
assert.equal(reports.children[0].children.length, 1);
const [row] = reports.children[0].children;
assert.equal(row.textContent, 'Reviewed');
assert.equal(row.children[0].href, '/en/papers/example/#p-intro-1');
const pending = button.click();
window.pagehide();
release();
await pending;
assert.equal(personal.children.length, 0);
const showing = button.click();
release();
await showing;
assert.equal(personal.children[0].children[0].textContent, '<private>');
document.hidden = true;
document.visibilitychange();
assert.equal(personal.children.length, 0);
assert.equal(button['aria-expanded'], 'false');


// A page cached while reports were open must recheck the switch.
reports.closest = () => null;
const disabled = [];
runInNewContext(readFileSync(new URL('../shell/project-issues.js', import.meta.url), 'utf8'),
  {document, window, fetch: async url => {
    disabled.push(url);
    return {ok:true, json:()=>({features:{reader_reports:false}})};
  }});
await new Promise(resolve => setImmediate(resolve));
assert.deepEqual(disabled, ['/api/me?paper=example']);
assert.equal(reports.hidden, true);
