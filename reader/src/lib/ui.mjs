// Interface strings. English is the source. Farsi reuses strings that already exist on the site (page bar, Explorer,
// the reader trial); where none exists the English text is used (marked lang="en" by the template), never invented here.
const en = {
  skip: 'Skip to content', home: 'Home', menu: 'Menu', search: 'Search', searchPh: 'Search topics, papers, projects, decisions', searchAll: 'Search everything',
  nav: { start: 'Start here', explore: 'Explore', progress: 'Progress', records: 'Records', take: 'Take part' },
  theme: 'Theme', system: 'System', light: 'Light', dark: 'Dark',
  versions: 'Changes', compare: 'Compare with current', noVersions: 'No earlier versions recorded yet', current: 'current',
  qd: 'Questions & decisions about this page', recordsAbout: 'Records about this page',
  read: 'Read', map: 'Map', timeline: 'Timeline', arguments: 'Arguments', history: 'History', discuss: 'Discuss', notOpen: 'not open yet',
  connections: 'Connections', report: 'Report an error or ask a question', reading: 'Reading', plain: 'Plain', standard: 'Standard', expert: 'Expert',
  short: 'Short', full: 'Full', difficulty: 'Difficulty', length: 'Length', resetPlain: 'Reset to plain', next: 'Next', prev: 'Previous',
  onThisPage: 'On this page', references: 'References', footnotes: 'Notes', langSwitch: 'فارسی', langSwitchLabel: 'Read this page in Farsi',
  testing: 'Testing: written with AI, not yet reviewed by a person.',
  discussNone: 'Discussion is not open yet. Until it is, you can report an error or ask a question.',
  noConn: 'No connections recorded yet.', noTl: 'No dated events for this item yet. A timeline appears here when works, versions or milestones are linked to it.',
  noArgs: 'No arguments recorded yet.', supporting: 'Supporting', contradicting: 'Contradicting',
  readInRecords: 'Read in the records page', oneVersion: 'This item has one version only.',
  footer: { how: 'How AI is used', source: 'Source code', error: 'Report an error', design: 'Design document', about: 'About', prov: 'AI provenance' },
  explorerLink: 'Open in the Explorer',
  fallbackNote: 'This page is not translated yet. The English text is shown.',
  aiTranslation: '',
  searchOrAsk: 'Search or ask', allTopics: 'All topics', explorerSub: 'Explorer: map, projects, status', wiki: 'Wiki',
  errorLink: 'Found an error? See how to take part',
  footerLead: 'OSOS is open itself: every page has a public history.', build: 'build',
  untranslated: '', untranslatedBoth: '',
  project: 'Project', commonQuestions: 'Common questions', allQuestions: 'All questions', askAbout: 'How asking will work', andMore: 'and {n} more', seeOnMap: 'See all on the map',
  estCost: 'Estimated cost', path: 'Path', inOtherLangs: 'In other languages on Wikipedia',
  readingNoVersion: 'This item has no {d} version yet. Showing {s}.', readingFromLink: 'Shown at {s}{l} because the link asked for it. ', useMine: 'use my setting ({d})', shortLabel: ', short',
  moreHistory: 'Full history',
  kinds: null, groups: null, titles: {},
};
import faJson from '../i18n/fa.json';
const { _meta, ...fa } = faJson;   // Farsi UI strings: reader/src/i18n/fa.json (AI draft, claude-sonnet-5-5)
export const ui = (lang) => (lang === 'fa' ? { ...en, ...fa } : en);
// strings that fall back to English are marked so the template can set lang="en" on them
export const isFallback = (lang, key) => lang === 'fa' && !(key in fa) && !!en[key];
// Place labels: Farsi from fa.json (never English on a Farsi page)
export function navLabel(place, lang) {
  return { text: ui(lang).nav[place.key], lang: undefined };
}
export const hasFa = (t) => /[\u0600-\u06FF]/.test(t || '');
