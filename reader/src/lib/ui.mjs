// Interface strings. English is the source. Farsi reuses strings that already exist on the site (page bar, Explorer,
// the reader trial); where none exists the English text is used (marked lang="en" by the template), never invented here.
import { notes } from './decision-notes.mjs';
const en = {
  log: {
    notes, related: 'related record', file: 'source file', area: 'Area', reset: 'Clear filters', trial: 'Trial', newest: 'Newest first',
    why: 'Why', choice: 'What changed', proposed: 'Proposed change', person: 'Who decided',
    author: 'The OSOS author', request: 'The author requested the direction. Approval of the details is unrecorded.',
    pending: 'Awaiting a decision from the author', unknown: 'No human approval recorded',
    missing: 'No reason recorded', revision: 'See the edit that added this entry', versions: 'Browse all versions of the log',
    intro: 'Search what people asked, what OSOS tried and why decisions were made. Dates refer to the record. A decision can precede changes to the site.',
    search: 'Search titles, reasons and changes', project: 'Research project'
  },
  skip: 'Skip to content', home: 'Home', menu: 'Menu', search: 'Search', searchPh: 'Search topics, papers, projects, decisions', searchAll: 'Search everything',
  answersProblem: 'Answers the problem',
  nav: { start: 'Start here', explore: 'Explore', progress: 'Progress', records: 'Records', take: 'Take part' },
  moreDetail: 'More detail', explainSimpler: 'Explain more simply', moreDetailOn: 'on', simplerOn: 'about',
  theme: 'Theme', system: 'System', light: 'Light', dark: 'Dark',
  source: 'Source in Git', versions: 'Changes', compare: 'Compare with current', noVersions: 'No earlier versions recorded yet', current: 'current',
  qd: 'Questions & decisions about this page', recordsAbout: 'Records about this page',
  read: 'Read', map: 'Map', timeline: 'Timeline', arguments: 'Arguments', history: 'History', discuss: 'Discuss', notOpen: 'not open yet',
  connections: 'Connections', report: 'Ways to contribute', reading: 'Reading', plain: 'Plain', standard: 'Standard', expert: 'Expert',
  short: 'Short', full: 'Full', up: 'Up', problemsCite: 'Problems that cite this', onPlatform: 'On the platform: {n} plans and records also link to this topic (not shown here)', seeThem: 'See them on the map', difficulty: 'Difficulty', length: 'Length', resetPlain: 'Reset to plain', next: 'Next', prev: 'Previous',
  onThisPage: 'On this page', references: 'References', footnotes: 'Notes', langSwitch: 'فارسی', langSwitchLabel: 'Read this page in Farsi',
  testing: 'AI draft, not reviewed by a person.',
  challengeClosed: 'Challenges are closed. Save the claim and its source.',
  decisionDiscussion: { title: 'Discussion · read only', empty: 'No reasons from readers have been published for this decision.',
    for: 'For', against: 'Against', depends: 'It depends' },
  discussNone: 'Discussion is not open yet. Save the page link and your notes.',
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
  untranslated: '', bibliographyReference: 'Reference (from the bibliography)',
  project: 'Project', commonQuestions: 'Common questions', allQuestions: 'All questions', askAbout: 'How asking will work', andMore: 'and {n} more', seeOnMap: 'See all on the map',
  estCost: 'Estimated cost', path: 'Path', inOtherLangs: 'In other languages on Wikipedia',
  readingNoVersion: 'This item has no {d} version yet. Showing {s}.', readingFromLink: 'Shown at {s}{l} because the link asked for it. ', useMine: 'use my setting ({d})', shortLabel: ', short',
  moreHistory: 'Full history',
  iv: { kinds: { theory: 'Theory', finding: 'Finding', challenge: 'Challenge', method: 'Method' }, show: 'Show', all: 'All',
    rel: { 'builds-on': 'Builds on', challenges: 'Challenges', supersedes: 'Supersedes', builtOnBy: 'Built on by', challengedBy: 'Challenged by', supersededBy: 'Superseded by' },
    source: 'Source', now: 'Now', certainty: 'Certainty', notRated: 'not rated', lane: 'School of thought', lanes: {},
    tlTitle: 'How ideas on this topic developed', tlCaption: 'Curated by {c}. AI draft, not reviewed by a person. This is not the map\'s history of OSOS itself.',
    tlHow: 'Time runs downward. On a wide screen each column is one school of thought; on a phone the events are one list. Each event names its source.',
    argTitle: 'The argument', argIntro: 'A claim, the reasons for it (because), the objections (but) and the replies (however). Every reason names its source.',
    claim: 'Claim', because: 'Because', but: 'But', however: 'However', open: 'objection open', addressed: 'objection addressed', openClaim: 'Open the claim',
    cmpTitle: 'Three models of propaganda effects, side by side', cmpIntro: 'The same four questions asked of each model. Events refer to the timeline above.',
    model: 'Model', claims: 'What it claims', evidence: 'Evidence', challenges: 'Challenges', sources: 'Sources', compare: 'Compare', seeEvent: 'see in the timeline' },
  kinds: null, groups: null, titles: {},
  goal: {
    title: 'Goal and progress', desc: 'The goal of OSOS, the ways we are trying, their proposals and deliverables, each with status and how it is measured.',
    intro: 'Our goal is accessible knowledge: anyone, whatever their background, can find knowledge, understand it, check it and add to it. Each way below is a hypothesis with a measure. Until it has been tried with people it says "untested", and where nothing has been measured it says "not measured".',
    filter: 'Filter by status', all: 'All', shown: '{n} of {m} rows shown', expand: 'Open all', collapse: 'Close all',
    measure: 'Measure', result: 'Result', notMeasured: 'not measured', noMeasure: 'no measure set yet', perDeliverable: 'measured per deliverable ({n})',
    outcome: 'Outcome', due: 'Due', hypothesis: 'Hypothesis',
    kindsRow: { goal: 'Goal', way: 'Way', project: 'Project', proposal: 'Proposal', exploration: 'Exploration', idea: 'Idea', deliverable: 'Deliverable' },
    status: {}, propose: 'Propose another way (not open yet)', note: 'Titles and descriptions stay in English; the Farsi interface is an AI draft.',
  },
  ppl: {
    title: 'People', desc: 'Public profile of a person who works on OSOS, generated from the record.', crumb: 'People', role: 'Role', about: 'About', aboutNone: 'not written yet: the person writes this',
    intro: 'This profile is generated from the public record (Git, the decision log and the finance ledger). Only the display name is published. The person chooses what is shown.',
    projects: 'Projects worked on', project: 'Project', commits: 'Commits', pages: 'Pages', records: 'Records in the decision log', hours: 'Estimated hours', est: 'estimate',
    recKinds: { question: 'Questions', problem: 'Problems', idea: 'Ideas', decision: 'Decisions' }, finance: 'Costs of these projects', team: 'Team', pseudo: 'Works under a pseudonym.',
    none: 'none', openPage: 'Project page', costs: 'Costs of this project', note: 'Names and titles stay in English; the Farsi interface is an AI draft.',
  },
  fin: {
    title: 'Finances', desc: 'What every OSOS project costs, in public: the author\'s active time, the AI subscription and the server. Every line has a source.',
    intro: 'Every project\'s costs are public here. Money spent is counted one way everywhere: the author\'s active time (from the times of his own messages) at his own hourly rate, plus the AI subscription fee, plus AI billed per token if any. AI use covered by the flat fee is shown but not added. The server is not given yet. Hours of activity in the repository (author and AI agents, from Git) are shown as activity, never as money. A number that has not been given yet says "not given yet" and is never guessed.',
    how: 'How hours are estimated', hoursNote: 'Hours are an estimate, not paid working time.',
    rate: 'Author hourly rate', currency: 'Currency', notGiven: 'not given yet', estimate: 'estimate', exact: 'stated',
    total: 'Total', allTime: 'All time', month: 'Month', hours: 'Hours', money: 'Money', kind: 'Kind', item: 'Item', amount: 'Amount', source: 'Source', date: 'Date',
    kinds: { subscription: 'Subscription', server: 'Server', hours: 'Activity in the repository', other: 'Other' },
    byMonth: 'Totals per month', chartHours: 'Chart: estimated hours per month', chartMoney: 'Chart: money given, per month', lines: 'Every line, with its source',
    unknownN: '{n} lines have no amount yet', projectBlock: 'Finances', seeAll: 'All finances', hoursOf: '{h} hours (estimate)', moneyKnown: 'Amounts given', none: 'No lines recorded yet.',
    calcTitle: 'How the hourly rate is calculated', calc: 'Contract: {m} per month for {h} hours a week. Hours per month = {h} x 52 weeks / 12 months = {hm}. Rate = {m} / {hm} = {r} per hour.', role: 'Role', curNote: 'Currency {n}.', ratePlaceholder: 'This rate is a placeholder so that costs can be counted. It is not a decided pay rule.', ratePlaceholderLink: 'The open idea: a fair, open method to decide pay.', costNote: 'The author\'s time in money spent is his active hours x this rate. Because the hours are estimates, so is the sum.',
    ai: {"title": "AI usage (tokens)", "intro": "Besides money and hours, this work uses AI. Tokens are the pieces of text an AI model reads and writes. We count them from the usage records of the AI sessions: numbers only, never the text. All of this work is counted for the project OSOS unless it is clearly something else.", "plain": "If this work were paid per token at list prices it would cost {x}; the flat subscription costs {y} per month.", "estimate": "The API-equivalent cost is an estimate. It multiplies the token counts by the public list prices of each model (read on {d} from {s}) and ignores discounts. USD is converted to EUR at the ECB reference rate of {fd}: 1 EUR = {fx} USD. Nobody paid these amounts: the subscription is a flat fee, not a price per token.", "paid": "Actually paid for AI", "paidNote": "flat subscription, stated by the author", "apiEq": "API-equivalent cost (estimate)", "ratio": "The flat subscription covers the usage at about {p}% of the API-equivalent cost so far (one month of subscription against all days counted).", "totals": "Totals", "days": "Days counted", "requests": "Requests", "tokens": "Tokens", "tokensIn": "Input (not cached)", "cw5": "Cache write 5 min", "cw1": "Cache write 1 h", "cr": "Cache read", "out": "Output", "usd": "USD (estimate)", "eur": "EUR (estimate)", "byRole": "By role", "byModel": "By model", "byDay": "Per day", "role": "Role", "model": "Model", "day": "Day", "roles": {"coordinator": "Coordinator (main session, Opus)", "builder": "Builders (subagents, Sonnet and others)", "reviewer": "Reviewers (subagents, Fable)"}, "tokenKinds": "Cache reads are most of the tokens: the same conversation is read again at every step, at a much lower price.", "chartCost": "Chart: API-equivalent cost per day (estimate)", "chartTok": "Chart: tokens per day (millions)", "mt": "M", "totalCost": "Total cost of this project", "totalCostHow": "Subscription + server + author hours. Amounts not given yet are not included.", "apiSep": "AI at API list prices (comparison, not added)", "apiWhy": "This is not added to the total: it is a comparison, not money spent. The AI was paid by the flat subscription, which is already in the total; adding the API-equivalent as well would count the AI twice.", "attrib": "Counted for the project OSOS: {a}", "sourceNote": "Source: {s}. Daily figures in site/finances/ai-usage.yml, prices in site/finances/ai-prices.yml."},
    n: { activity: 'Activity in the repository: {h} hours (author and AI agents)', activityCol: 'Repository activity, hours', spent: 'Money spent so far', parts: 'The author\'s active time {a} and the AI subscription fee {s}{api}', api: ', AI billed per token {x}', serverNg: 'Server cost: not given yet.', notMeasured: 'not measured yet' },
    ledger: 'The ledger is in Git', tableOf: 'Table: {t}', ratePlain: 'not given yet, so hours are not turned into money yet.', note: 'Titles and sources stay in English; the Farsi interface is an AI draft.',
  },
  qa: {"crumbPath": "Path", "evDrafted": "drafted", "home": "Home", "questions": "Questions", "question": "Question", "status": {"open": "Open: nobody has answered it yet", "drafted": "Drafted: only an AI draft exists; no person has checked it", "answered": "Answered: a person checked the answer", "accepted": "Accepted", "contested": "Contested", "duplicate": "Duplicate", "moved": "Moved"}, "statusWord": "Question status", "readingAria": "Reading setting: how much of the answer to show", "readingSetting": "Reading setting", "short": "Short", "full": "Full", "history": "History", "map": "Map", "howAsking": "How asking will work", "shortAnswer": "Short answer", "draftBold": "An AI draft is waiting for a person to check it.", "draftRest": " Treat it as a starting point, not as a checked answer.", "fullAnswer": "Full answer", "whereFrom": "Where the answer comes from", "howWeChose": "This is a \"how we chose\" question. Its answer is a decision record:", "claimsH": "Claims and sources", "claimsIntro": "Each claim is one sentence with its source. Certainty is \"not rated\": nobody has rated how sure we are yet, and an AI never does.", "source": "Source", "sourceSee": "Source: see the record", "quoteFrom": "Quote from the source (original language):", "certainty": "Certainty", "notRated": "not rated", "checkedByPerson": "Checked by a person", "yes": "yes", "notYet": "not yet", "counterClaims": "Counter-claims", "noCounter": "No counter-claims recorded yet.", "reply": "Reply", "sourceWord": "source", "challenge": "Challenge this claim", "related": "Related", "noRelated": "No related items recorded.", "seeOnMap": "See this question on the map", "allQuestions": "All questions", "commonQuestions": "Common questions", "historyH": "History", "answerStatus": "Answer status", "draftedBy": "Drafted by", "checkedBy": "Checked by", "on": "on", "nobodyChecked": "Checked by a person: nobody yet.", "prompt": "Prompt", "askedBy": "Asked by", "fileInGit": "Question and answer are a file in Git:", "historyLink": "history", "slugNote": "Question IDs here are readable slugs; whether to keep slugs or use numbers is an open decision of the author.", "badge": {"ai-draft": "AI draft, not checked by a person", "checked": "Checked by a person", "accepted": "Accepted", "contested": "Contested", "superseded": "Replaced by a newer answer"}, "qtype": {"fact": "Fact question", "explanation": "Explanation", "how-we-chose": "How we chose", "values": "Values question", "research": "Research question", "error": "Error report"}, "faqTitle": "Common questions about OSOS", "faqDesc": "Common questions about OSOS, each with a short answer, its sources and a link to the full answer.", "faqIntro": "Quick answers to the questions people ask most about OSOS. Each answer is short, links to the pages it was drafted from, and links to the full answer with its claims and sources.", "faqPending": "{n} of {m} entries are AI drafts awaiting the author.", "faqPendingRest": " They were drafted only from pages that already exist on this site. No person has checked them or approved them yet; each entry says so.", "readFull": "Read the full answer ›", "draftedFrom": "Drafted from:", "whyListed": "Why it is listed:", "picked": "picked", "by": "by", "approvedBy": "Approved by:", "nobody": "nobody yet", "lastChange": "Last change", "notCommitted": "not yet committed", "faqHistory": "history of this list in Git", "askNotOpen": "Ask a question (not open yet)", "qTitle": "Questions", "qDesc": "Questions asked in OSOS, with answers built from sourced claims.", "qIntro": "Each question has a short answer, a full answer, and the claims and sources behind it. Every answer here is an AI draft that no person has checked yet, and each says so.", "faqAbout": "Common questions about OSOS", "askTitle": "Asking is not open yet: here is how it will work", "askDesc": "Asking questions in OSOS is not open yet. This page explains, in plain words, how it will work.", "askNotice": "**You cannot send a question through this site yet.** The search box only searches pages in your browser; nothing you type is sent anywhere. This page describes the plan, so you know what to expect.", "askNowH": "What you can do now", "askNow": ["Search the site for an answer that already exists. Start from the search box on the [front page](home).", "Read the [common questions about OSOS](faq) and the [questions that already have an answer](questions).", "Tell the author an idea or a mistake. Ideas reach the author directly and are recorded with credit to you. See [how to contribute](contribute)."], "askHowH": "How asking will work", "askSteps": ["**You write one question.** You do not need an account. You may add a name to show (or stay \"a reader\") and a way to reach you. Both are optional.", "**You see what already exists.** Before anything is sent, the site shows up to five similar questions and answers. If one answers yours, you open it and that is counted as \"asked again\". If yours is different, you send it.", "**A person reads every question.** Nothing you send is public until a person approves it. Questions about private people, personal data, spam or abuse are not published. If yours is not, you can see why from a short fixed list.", "**Your question is sorted.** A question about a fact or an explanation gets an answer made of claims, each with a source. A question about why OSOS chose something points to the decision. A question about values (\"should we...?\") goes to an open discussion, where many people vote on short statements and everyone can see what most people agree on. That discussion tool is not set up yet. A question nobody can answer yet can become a research question.", "**An answer is drafted and checked.** An AI may draft the answer. It is labelled \"AI draft\" until a named person has checked every claim against its source. Only then is it shown as an answer.", "**You can follow it.** You get a private link, with no email needed, that shows what happened: received, waiting, published, merged with an older question, or not published and why.", "**Anyone can challenge a claim.** A challenge also goes to a person first. Once approved, it appears next to the claim as a counter-claim, and the answer says \"Contested\" until it is addressed."], "askPrivH": "Your privacy", "askPriv": "No account and no cookies are needed. A pseudonym is fine. Contact details are optional, kept only in a private inbox, never in the public record, and deleted 30 days after your question is closed. Published questions are shared under the licence CC BY 4.0, under the name you chose.", "askWhyH": "Why it is not open yet", "askWhy": "Letting anyone write to a public site needs moderation, and one person runs OSOS. Opening it needs the author's explicit approval. Until then, the common questions and the questions page show how answers will look. The full design is in the [Q&A design document](design).", "contribute": "How to contribute"},
  backToResults: 'Back to results',
  rec: {
    kind: { Q: 'Question', P: 'Problem', I: 'Idea', D: 'Decision' },
    aud: { general: 'General', feature: 'Feature', technical: 'Technical' },
    history: 'History', map: 'Map', index: 'All records', qaPage: 'Read as a question page', date: 'Date',
    answers: 'Answers', answeredBy: 'Answered by', pairHead: 'Question and answer', related: 'Related records', otherRelated: 'Also connected to',
    record: 'The record', prov: 'Where this record comes from', claimLink: 'Link to this claim',
    provText: 'AI draft ({m}), not reviewed by a person.', source: 'The record is one entry of site/decisions.md in Git:', sourceLink: 'history of the file',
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

// Tiny markup for strings that carry links and bold: "[text](key)" becomes a link to links[key]; "**bold**" becomes <b>.
export const rich = (s, links = {}) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  .replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>')
  .replace(/\[([^\]]+)\]\(([^)]+)\)/g, (m, t, k) => `<a href="${links[k] ?? k}">${t}</a>`);
