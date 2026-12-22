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

// The author's translation pause covers these release and account additions.
// Check the real fallback for each until a translation is supplied. Continue
// requiring the entire existing dictionary and all fourteen translated screens.
const paused = new Set(['Accepted changes', 'Released in version ', 'Accepted, not yet released',
  'Proposal ', 'Nothing here yet.', 'Could not load accepted changes.', 'Write together',
  'Waiting for a first look by a moderator', 'Waiting for a first look by a moderator.',
  'Waiting for the author to review your proposal', 'Running checks…', 'Checks unavailable. Try again later.',
  'Test account', 'Your profile', 'Dashboard · decisions', 'Paper invitations', 'The author checks your first contribution. After admission, invited reviewers can see your proposals. Only a separate decision changes the paper.', 'Changes requested',
  'A moderator takes a first look at each new proposal. If they pass it on, invited reviewers can see it and later edits. The author decides what to accept.']);
// English editor additions during the translation pause.
for (const key of [
  "Left out because the author declined these edits. Change the wording to propose them again.",
  "No wording changed. Revise a paragraph or reply to the author’s request.",
  "Reply to the author’s request (optional)",
  "Offline. Keep this tab open while we reconnect.",
  "Save unconfirmed. Keep this tab open. Retrying…",
  "Reconnected · Autosave on",
  "Offline",
  "Autosave",
  "Version not saved. Keep this tab open and try again after saving.",
  "Keep this tab open. Send your comment after reconnecting.",
  "Comment not sent. Check the selection and try again.",
  "Comment not confirmed. Keep this tab open and try sending again.",
  "An earlier comment was sent. Copy your new words before closing this draft.",
  "Editing your copy",
  "Typing changes the shared text directly.",
  "Editing changes the text. Suggesting marks it for review. Select words and press Ctrl+Alt+M to comment.",
  "Live · Autosave on",
  "Send or cancel your draft before changing documents.",
  "History could not load.",
  "Try again",
  "Return to writing and check your changes before restoring.",
  "Version restored and saved.",
  "Restore not confirmed. Keep this tab open.",
  "This version could not load. Try again.",
  "Read comments and review suggestions",
  "Open private section drafts",
  "Edit Markdown directly",
  "Format text or suggest changes",
  "Editing changes the text. Suggesting marks it for review.",
  "Account",
  "This private section draft is separate from the paper.",
  "No section invitations are active.",
  "Choose a section to write with the other people invited to it. Your edits save automatically.",
  "This draft could not open. Choose the section again to retry.",
  "Owner",
  "Co-writer",
  "This draft is unavailable.",
  "Connecting…",
  "Private draft",
  "Typing edits this section for everyone here. The paper stays unchanged.",
  "Suggestions, comments and version history belong to the paper.",
  "Also here",
  "Disconnected. Keep this page open while reconnecting.",
  "Draft saved",
  "Find it in History without sending changes",
  "Find this draft in History",
  "Version named in your copy. Nothing sent. ",
  "Your draft saves automatically. Naming this version helps you find it in History without sending a proposal.",
  "Your draft saves automatically. A name helps you find this version in History.",
  "Send proposal",
  "Check status",
  "Already sent. You can keep editing while you wait for a moderator.",
  "Describe the change and why it helps in one sentence.",
  "I added the time so readers know when we measured.",
  "If the moderator passes it on, the author can ask for changes or decide on each paragraph.",
  "The review status changed. Check your copy for the next step.",
  "Track replies in your account",
  "Waiting for a first look by a moderator",
  "What changed and why does it help?",
  "Your last edits are not saved. Close and risk losing them?",
  "These edits changed. Review them again before declining.",
  "Why are you declining these edits?",
  "The contributor will see the same reason for each of these edits. Edits that need a separate decision stay open.",
  "Proposals waiting for you come first, oldest first.",
  "Send the manuscript and any selected proposal to the configured external AI service? The review will be shared in Discussion.",
  "Save your changes first.",
  "First-pass review",
  "Requesting a first-pass review…",
  "Saved in Discussion. Verify claims and sources yourself.",
  "See proposed changes",
  "Ask AI to review this paper",
  "Share the review in Discussion and any suggestion in Changes.",
  "Ask AI to review this proposal",
  // WRITE-COLLAB
  "Add reason", "Edit reason", "Reason for this suggestion", "Why would this help?",
  "Review", "Open review", "Section owner", "Open thread", "Jump to text",
  "Lost its place", "Replies", "Comments could not load.", "Try again",
  "Compare saves", "Changed paragraphs", "Choose two different saves.", "The words are the same.",
  "Only the person who suggested this can give a reason.", "Give a reason in 500 characters or less.",
]) paused.add(key);
for (const key of JSON.parse(fs.readFileSync('editor/decision-waits-for-farsi.json'))) paused.add(key);
for (const key of JSON.parse(fs.readFileSync('editor/review-panel-waits-for-farsi.json'))) paused.add(key);
const runtime = fs.readFileSync('editor/src/i18n.js', 'utf8')
  .replace("import fa from './fa.json';", '').replaceAll('export ', '');
const lookup = vm.runInNewContext(runtime + '\nui', {fa:dictionary, URLSearchParams, location:{search:'?lang=fa'}});
for (const file of ['main.js', 'review-list.mjs', 'writing.js', 'prose-diff.mjs', 'i18n.js']) {
  const code = fs.readFileSync('editor/src/' + file, 'utf8');
  for (const [, literal] of code.matchAll(/\bui\(('[^'\\]*(?:\\.[^'\\]*)*'|"[^"\\]*(?:\\.[^"\\]*)*")\)/g)) {
    const key = vm.runInNewContext(literal);
    if (paused.has(key) && !Object.hasOwn(dictionary, key)) assert.equal(lookup(key), key);
    else assert.match(dictionary[key] || '', localized, file + ' ' + key);
  }
}
