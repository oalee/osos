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
  rec: {
    kind: { Q: 'Question', P: 'Problem', I: 'Idea', D: 'Decision' },
    aud: { general: 'General', feature: 'Feature', technical: 'Technical' },
    history: 'History', map: 'Map', index: 'All records', qaPage: 'Read as a question page', date: 'Date',
    answers: 'Answers', answeredBy: 'Answered by', pairHead: 'Question and answer', related: 'Related records', otherRelated: 'Also connected to',
    record: 'The record', prov: 'Where this record comes from', claimLink: 'Link to this claim',
    provText: 'Written with AI ({m}). Not reviewed by a person.', source: 'The record is one entry of site/decisions.md in Git:', sourceLink: 'history of the file',
    idPrefix: 'Record ID', scopeLabel: 'Project', technical: 'Technical record: how the platform is built.', crumb: 'Decisions and questions',
    ix: { h1: 'Ideas, questions and decisions', intro: 'The public record of what OSOS has asked, decided and tried. Each record has its own page with its claim, options, reasons with sources, how it was decided and its history. Kinds: Q question, P problem, I idea, D decision.',
      search: 'Search records (try D-023)', kind: 'Kind', status: 'Status', scope: 'Project', all: 'All', tech: 'Show technical records (how it is built)', shown: '{n} of {m} records shown', none: 'No record matches. Clear a filter or try a shorter word.',
      expl: 'Explorations: what we tried', explDesc: 'What was tried, what came of it and what was dropped.', explAll: 'All explorations', sup: 'Records that were replaced or retired stay on record and in Git.', noteTesting: 'Nothing here has been checked by a person unless a record says so.', filters: 'Search and filters' },
  },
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
