// One record -> page parts. The record is a heading plus: a bold title, a line "`scope/ID` · audience: X · <summary>", and a bullet list
// of fields (**Decision:**, **Context:**, ... **Status history:**, **Links:**). Each field becomes a titled section; each claim
// "**D-001/C1** ... Evidence: ... Counter-claims: ..." gets its own anchor (#c1), so `osos/D-001/C1` is a working link (US-27).
import { renderNodes, textOf } from './mdast.mjs';
import { SITE } from './data.mjs';

const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
export const slugify = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

export function recordParts(blocks, lang, claimLabel = 'Link to this claim') {
  const ctx = { lang, cited: new Set(), footRefs: new Set(), footDefs: [], origin: SITE };
  const R = (n) => renderNodes(n, ctx);
  const paras = blocks.filter((b) => b.type === 'paragraph');
  const list = blocks.find((b) => b.type === 'list');
  // the line with the ID and audience: drop the leading code and "audience: x ·", keep the summary with its links
  let lead = '';
  const idp = paras.find((p) => p.children?.[0]?.type === 'inlineCode');
  if (idp) {
    const kids = idp.children.slice(1);
    if (kids[0]?.type === 'text') kids[0] = { ...kids[0], value: kids[0].value.replace(/^\s*·\s*(?:audience|مخاطب):\s*[^\s·]+\s*·?\s*/, '') };
    lead = R([{ type: 'paragraph', children: kids }]);
  }
  const sections = [];
  for (const li of list?.children || []) {
    const [first, ...rest] = li.children || [];
    const st = first?.children?.[0];
    if (!first || first.type !== 'paragraph' || st?.type !== 'strong') continue;
    const label = textOf(st).replace(/:\s*$/, '').trim();
    const body = first.children.slice(1);
    if (body[0]?.type === 'text') body[0] = { ...body[0], value: body[0].value.replace(/^\s+/, '') };
    let html = (body.length && textOf(body).trim() ? R([{ type: 'paragraph', children: body }]) : '') + R(rest);
    html = html.replace(/<li([^>]*)>(<p[^>]*>)?<strong>([A-Z]-\d+)\/(C\d+)<\/strong>/g, (m, a, p, id, c) => {
      const cid = c.toLowerCase();
      return `<li${a} id="${cid}" class="claimrow">${p || ""}<a class="cid" href="#${cid}" title="${esc(claimLabel)}"><strong>${lang === 'en' ? esc(claimLabel) : id + '/' + c}</strong></a>`;
    });
    sections.push({ label, id: slugify(label), html });
  }
  return { lead, sections };
}
