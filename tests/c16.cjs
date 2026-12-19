// Render the reference controls in both languages without a browser or network.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('docs/design/mocks/fork-pr/forkpr.html', 'utf8');
const source = html.split('<script>')[1].split('document.getElementById')[0];
function render(lang) {
  return vm.runInNewContext(source +
    ';Object.fromEntries(Object.entries(SC).map(([name,view]) => [name,view()]))',
    { location: { search: '?lang=' + lang }, document: { documentElement: {} }, URLSearchParams });
}

const labels = page => [...page.matchAll(/<(a|button|label|summary|option)\b[^>]*>(.*?)<\/\1>/gs)]
  .map(match => match[2].replace(/<[^>]*>/g, '').trim());
const en = render('en'), fa = render('fa');
const dictionary = JSON.parse(fs.readFileSync('editor/src/fa.json'));
// The language selector, names and individual task links are content.
const content = /^(?:فارسی|Carrying ideas further|Saba Rood|Mira Kestrel|Tavi Brook|Noor Alder|Error: |Task: |“Carrying ideas)/;
const localized = /[آ-ی]/;
assert.equal(Object.keys(en).length, 14);
for (const screen in en) {
  const keys = labels(en[screen]), translated = labels(fa[screen]);
  assert.ok(keys.length);
  assert.equal(keys.length, translated.length, screen);
  keys.forEach((label, index) => {
    if (content.test(label)) return;
    let n = 0;
    const key = label.replace(/\d+/g, () => '{' + n++ + '}');
    assert.match(translated[index], localized, screen + ' ' + label);
    assert.match(dictionary[key] || '', localized, screen + ' ' + label);
  });
  for (const [, value] of fa[screen].matchAll(/placeholder="([^"]+)"/g))
    assert.match(value, localized);
}

// Every literal label used at runtime must also exist outside the mock.
for (const file of ['main.js', 'prose-diff.mjs', 'i18n.js']) {
  const code = fs.readFileSync('editor/src/' + file, 'utf8');
  for (const [, literal] of code.matchAll(/\bui\(('[^'\\]*(?:\\.[^'\\]*)*'|"[^"\\]*(?:\\.[^"\\]*)*")\)/g)) {
    const key = vm.runInNewContext(literal);
    assert.match(dictionary[key] || '', localized, file + ' ' + key);
  }
}
