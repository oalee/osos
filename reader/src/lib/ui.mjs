// Interface strings. English is the source. Farsi reuses strings that already exist on the site (page bar, Explorer,
// the reader trial); where none exists the English text is used (marked lang="en" by the template), never invented here.
import { pages } from './data.mjs';
const en = {
  skip: 'Skip to content', home: 'Home', menu: 'Menu', search: 'Search', searchPh: 'Search topics, papers, projects, decisions', searchAll: 'Search everything',
  nav: { start: 'Start here', explore: 'Explore', progress: 'Progress', records: 'Records', take: 'Take part' },
  theme: 'Theme', system: 'System', light: 'Light', dark: 'Dark',
  versions: 'Versions', compare: 'Compare with current', noVersions: 'No earlier versions recorded yet', current: 'current',
  qd: 'Questions & decisions about this page', recordsAbout: 'Records about this page',
  read: 'Read', map: 'Map', timeline: 'Timeline', arguments: 'Arguments', history: 'History', discuss: 'Discuss', notOpen: 'not open yet',
  connections: 'Connections', report: 'Report an error or ask a question', reading: 'Reading', plain: 'Plain', standard: 'Standard', expert: 'Expert',
  short: 'Short', full: 'Full', difficulty: 'Difficulty', length: 'Length', resetPlain: 'Reset to plain', next: 'Next', prev: 'Previous',
  onThisPage: 'On this page', references: 'References', footnotes: 'Notes', langSwitch: 'فارسی', langSwitchLabel: 'Read this page in Farsi',
  testing: 'Testing: written with AI, not yet reviewed by a person unless a page says so.',
  discussNone: 'Discussion is not open yet. Until it is, you can report an error or ask a question.',
  noConn: 'No connections recorded yet.', noTl: 'No dated events for this item yet. A timeline appears here when works, versions or milestones are linked to it.',
  noArgs: 'No claims support or contradict this item yet.', supporting: 'Supporting', contradicting: 'Contradicting',
  readInRecords: 'Read in the records page', oneVersion: 'This item has one version only.',
  footer: { how: 'How AI is used', source: 'Source code', error: 'Report an error', design: 'Design document', about: 'About', prov: 'AI provenance' },
  explorerLink: 'Open in the Explorer',
  fallbackNote: 'This page is not translated yet. The English text is shown.',
  aiTranslation: '',
};
const fa = {
  home: 'خانه', search: 'جستجو', searchPh: 'جستجو', searchAll: 'جستجو', versions: 'نسخه‌ها', compare: 'مقایسه با نسخه فعلی', noVersions: 'هنوز نسخه قدیمی‌تری ثبت نشده است', current: 'فعلی',
  qd: 'پرسش‌ها و تصمیم‌ها درباره این صفحه', recordsAbout: 'پرسش‌ها و تصمیم‌ها درباره این صفحه',
  read: 'خواندن', map: 'نقشه', timeline: 'خط زمانی', arguments: 'استدلال‌ها', history: 'تاریخچه', discuss: 'گفتگو', notOpen: 'هنوز باز نیست',
  connections: 'ارتباط‌ها', reading: 'خواندن', plain: 'ساده', standard: 'استاندارد', expert: 'تخصصی', short: 'کوتاه', full: 'کامل', next: 'بعدی',
  langSwitch: 'English', langSwitchLabel: 'Read this page in English', report: 'گزارش خطا یا پرسش',
};
export const ui = (lang) => (lang === 'fa' ? { ...en, ...fa, nav: en.nav, footer: en.footer } : en);
// strings that fall back to English are marked so the template can set lang="en" on them
export const isFallback = (lang, key) => lang === 'fa' && !(key in fa);
// Place labels in Farsi: the existing Farsi title of the page the place opens, when the page has one that differs from English
export function navLabel(place, lang) {
  const base = en.nav[place.key];
  if (lang !== 'fa') return { text: base, lang: undefined };
  const t = place.main && pages.fa.get(place.main)?.fm?.title;
  const e = place.main && pages.en.get(place.main)?.fm?.title;
  if (t && e && t !== e && !/^'/.test(t)) return { text: t, lang: 'fa' };
  return { text: base, lang: 'en' };
}
