// The reading link carries lang in the fragment. Preserve it when switching files
// and on stand-alone proposal pages. Paper text never goes through ui().
import fa from './fa.json';

export function language({ hash = '', search = '' } = {}, locale = '') {
  const hint = new URLSearchParams(hash.slice(1)).get('lang') || new URLSearchParams(search).get('lang');
  if (hint === 'en' || hint === 'fa') return hint;
  return /^fa(-|$)/i.test(locale) ? 'fa' : 'en';
}

export const lang = language(globalThis.location, globalThis.navigator?.language);

const names = globalThis.document?.documentElement?.dataset;
const brand = lang === 'fa' ? names?.brandFa : names?.brandEn;

export function ui(text, ...values) {
  // Tagged templates translate a whole sentence. Interpolate only after lookup,
  // so even user input that matches a label or contains "{0}" is left alone.
  const key = typeof text === 'string' ? text :
    text.map((part, i) => (i ? '{' + (i - 1) + '}' : '') + part).join('');
  const template = lang === 'fa' && Object.hasOwn(fa, key) ? fa[key] : key;
  const phrase = template.replaceAll('{brand}', () => brand);
  return values.length ? phrase.replace(/\{(\d+)\}/g, (_, i) => values[i]) : phrase;
}

export function localizeShell(doc) {
  doc.documentElement.lang = lang;
  doc.documentElement.dir = lang === 'fa' ? 'rtl' : 'ltr';
  if (lang !== 'fa') return;
  // Run once on static controls before any documents or user data are loaded.
  // The initial HTML already contains the English name for no-script readers.
  doc.title = ui('{brand} Writing');
  for (const element of doc.body.querySelectorAll('*:not(script)')) {
    const label = element.id === 'bar-osos' || element.id === 'osos-bar'
      ? text => ui(text.replaceAll(names.brandEn, '{brand}')) : ui;
    for (const attr of ['title', 'aria-label', 'placeholder']) {
      if (element.hasAttribute(attr)) element.setAttribute(attr, label(element.getAttribute(attr)));
    }
    for (const child of element.childNodes) {
      if (child.nodeType === 3 && child.data.trim()) child.data = label(child.data);
    }
  }
}

export function errorText(message, status) {
  if (lang !== 'fa') return message;
  if (Object.hasOwn(fa, message)) return fa[message];
  if (message?.startsWith('The check for private words')) {
    return ui('The privacy check found sensitive information. Nothing was published.');
  }
  const fallback = { 401: 'Not signed in', 403: 'Not allowed', 404: 'Not found',
    409: 'Check the latest changes and retry.', 413: 'Too large', 429: 'Slow down' };
  return ui(fallback[status] || 'Unable to complete this request. Try again later.');
}
