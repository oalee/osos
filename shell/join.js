// Import { renderJoin } from '/assets/join.js' and pass the container element.
export async function renderJoin(root, lang = document.documentElement.lang) {
  const fa = lang.startsWith('fa');
  const t = (en, persian) => fa ? persian : en;
  const closed = t('Requests are not open yet. Today you can read a paper, pick a paragraph and draft a change offline.',
    'درخواست همکاری هنوز باز نیست. امروز می‌توانید مقاله‌ای بخوانید، بندی را انتخاب کنید و تغییر پیشنهادی خود را آفلاین بنویسید.');
  root.textContent = closed;
  const options = { credentials: 'omit', cache: 'no-store', redirect: 'error', referrerPolicy: 'no-referrer' };
  try {
    const status = await fetch('/say?join', options);
    if (!status.ok || (await status.json()).enabled !== true) return;
  } catch { return; }

  const link = document.createElement('a');
  link.href = '/say?join-form&lang=' + (fa ? 'fa' : 'en');
  link.textContent = t('Ask to join', 'درخواست همکاری');
  root.replaceChildren(link);
}
