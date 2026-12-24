// All lookups are ordinary POSTs. Saving a receipt is optional.
(() => {
  const brand = document.documentElement.lang === 'fa' ? 'BrandNameFa' : 'BrandNameEn';
  document.title = document.title.replace(/ · OSOS$/, ' · ' + brand);
  const key = 'osos.receipt';
  const code = document.querySelector('#code');
  const remember = document.querySelector('#remember');
  const forget = document.querySelector('#forget');
  function save() {
    try {
      if (remember.checked && code.value) localStorage.setItem(key, code.value);
      else if (!remember.checked) localStorage.removeItem(key);
    } catch { remember.checked = false; }
  }
  if (code) {
    try {
      const saved = localStorage.getItem(key);
      if (!code.value && saved) code.value = saved;
      remember.checked = !!saved && saved === code.value;
    } catch { return; }
    document.querySelector('#device').hidden = false;
    code.addEventListener('input', () => { remember.checked = false; });
    remember.addEventListener('change', save);
    document.querySelector('#lookup').addEventListener('submit', () => {
      if (remember.checked) save();
    });
  }
  forget.hidden = false;
  forget.addEventListener('click', () => {
    for (const storage of [localStorage, sessionStorage]) {
      for (const name of Object.keys(storage)) {
        if (/^osos\.(receipt|pen(\.consent)?|draft(\..*)?|metoo\..*|pos\..*|chipin)$/.test(name)) storage.removeItem(name);
      }
    }
    location.replace('/' + document.documentElement.lang + '/contribute/status/');
  });
})();
