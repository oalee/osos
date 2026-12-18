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

  const form = document.createElement('form');
  form.method = 'post';
  form.autocomplete = 'off';
  form.textContent = t('Only the author sees your request. Only weekly totals are public. Use a pen name.',
    'فقط نویسنده درخواست شما را می‌بیند. تنها آمار هفتگی عمومی است. نام مستعار بنویسید.');
  function field(name, title, size, tag = 'input') {
    const label = document.createElement('label');
    label.textContent = title;
    const input = document.createElement(tag);
    input.name = name;
    input.dir = 'auto';
    if (size) input.maxLength = size;
    input.required = !['contact', 'website'].includes(name);
    if (name === 'website') label.hidden = true;
    else label.style.display = 'block';
    label.append(input);
    form.append(label);
    return input;
  }
  field('pen', t('Pen name', 'نام مستعار'), 60);
  field('track', t('Track', 'مسیر'), 0, 'select').append(
    new Option(t('Paper', 'مقاله'), 'paper'), new Option(t('Platform', 'سامانه'), 'platform'));
  field('area', t('Which paper or area?', 'کدام مقاله یا بخش؟'), 160);
  field('text', t('What would you like to do? (1000 characters)', 'چه کاری می‌خواهید انجام دهید؟ (۱۰۰۰ نویسه)'), 1000, 'textarea');
  field('contact', t('How can the author reach you? (optional)', 'راه تماس با شما (اختیاری)'), 254);
  field('website', 'Website', 200);
  const submit = document.createElement('button');
  submit.textContent = t('Ask to join', 'درخواست همکاری');
  const feedback = document.createElement('output');
  form.append(submit, feedback);
  form.onsubmit = async event => {
    event.preventDefault();
    submit.disabled = true;
    try {
      const body = JSON.stringify({ kind: 'join', ...Object.fromEntries(new FormData(form)) });
      const response = await fetch('/say', { ...options, method: 'POST', headers: { 'Content-Type': 'application/json' }, body });
      const result = await response.json();
      if (response.ok && result.ok) {
        root.textContent = t('Request received. The author will review it privately.', 'درخواست رسید. نویسنده آن را خصوصی بررسی می‌کند.');
        return;
      }
      if (result.enabled === false) { root.textContent = closed; return; }
      feedback.textContent = response.status === 400 ? t('Check the fields.', 'پاسخ‌ها را بررسی کنید.') :
        t('Please try again later.', 'لطفاً بعداً دوباره تلاش کنید.');
    } catch { feedback.textContent = t('Could not confirm delivery.', 'دریافت درخواست تأیید نشد.'); }
    finally { submit.disabled = false; }
  };
  root.replaceChildren(form);
}
