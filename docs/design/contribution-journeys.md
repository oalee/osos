# Contribution journeys: every way a person takes part, end to end

By claude-fable-5-2 (AI), designer-writer, 2026-12-18. **AI draft, not reviewed by a person.** Nothing in this file is
built by this file. It follows the author's words: "contribution UX is very important, for all different use cases."
It builds on `docs/design/contributor-path.md` (the page and the writer, partly built as CONTRIB-02) and revises one
part of it (section 2). Internal ids appear here, never on a page. Mocks: `docs/design/mocks-journeys/`.

**Fixed rules this design never bends** (they come from the author and the record):
- Academic papers are English only. The Farsi public gets questions and answers, the FAQ and plain summaries.
- The text of the propaganda paper (WLF) is not open to collaborative editing. Reading, questions and invited review
  comments only. No handle, account name, quoted post or per-account number in any form, example or message.
- An AI never accepts a contribution, never decides, never signs a review. A person presses the button.
- Every public way to write stays **off** until the author says yes. Each journey carries its switch and reads
  "off for now" where that is the state. A step that is off is shown as words, never as a dead button.
- No real name, e-mail or phone is ever required. Nothing is published before a person has read it.

**Evidence used.** Source read on `main` at e917042 (`say/server.py`, `say/join_requests.py`, `tools/open_queue.py`,
`site/contribute.yml`, `site/chipin.yml`, `tools/tasks.py`), the simulated user tests in `osos-coordination/`
(`usertest-*.md`), Codex's `collab-gap.md`, `docs/THREAT-MODEL.md`, `docs/DESIGN-2026-12-12-CONTRIBUTE.md`, and the
item-page mock on `fable/scale`. Live check on 2026-12-18: `/en/contribute/` still serves the old "How to contribute"
text and `/en/contribute/tasks/` answers 404, so CONTRIB-02 and the task page are on `main` and not yet released.
Codex's use-case matrix (`osos-coordination/contrib-matrix.md`) is the evidence of record for "what works on the live
site"; section 12 says what I took from it and where I disagree. One more live check of my own, with scripts on
(Chromium, 1366 px, signed out): the paper page offers a stranger only "Writing is by invitation for now" and a link
to the guide, no paragraph action; "Report an error" on the Questions page leads to `/en/contribute/` with no target;
reading sets no cookie and stores nothing in the browser.

---

## 1. The model: five mechanisms, one status line, one inbox

Nineteen journeys do not need nineteen forms. Every contribution is one of **five mechanisms**. A person learns each
once, and the author's inbox handles all five the same way.

| | Mechanism | What the person makes | Journeys | Exists today |
|---|---|---|---|---|
| A | **A note on a place** | A kind, a sentence, sometimes a source, tied to one paragraph, figure, answer or page | wording, error, missing source, add a source, ask a question, "this was unclear", check one claim, fault on the site | reader reports (built, off); private box kinds (built, off on live) |
| B | **A new item** | A title, one sentence, why it matters | problem, idea, question, a proposal to start a paper or project | open-writing kinds `idea`, `problem`, `proposal` (built on preview, off on live) |
| C | **A proposed change** | A before and after that a person accepts in whole or in part | co-writing, translation, an answer, code, design, data, a longer rewrite | the writer's proposals (works, by invitation); Git change requests (accounts made by hand) |
| D | **A reply in a thread that ends in an outcome** | A reason, a review point, an answer to an objection | discussion and decision, peer review, reproducing a result | reasons for and against (built, off); paragraph threads in the editor (invited) |
| E | **A private offer** | A note only the author reads | ask to join, money and resources, moderating, maintaining, remove my name | join requests (built, off) |

**One contribution record.** Whatever the mechanism, the stored thing has the same eight fields, so one inbox and one
"what happened" page can show them all: `id`, `kind`, `target` (address plus anchor, or none), `by` (pen name, or
"a reader" with a receipt), `sent` (the day, never the hour), `state`, `outcome` (reason code, one sentence, link to
what changed), `credit` (how the person asked to be named). The stores stay where they are (the private queue, the
editor's threads, the Git host); the record is an index over them, not a new database.

**One status line, the same eight words everywhere.** A contributor never has to learn a second vocabulary.

| State | English | Farsi | Meaning |
|---|---|---|---|
| sent | Sent, waiting | فرستاده شد؛ در انتظار | In the private queue. Nobody has opened it |
| seen | Seen by a person | یک نفر آن را دید | Opened. Not decided |
| review | Being looked at | در حال بررسی | Someone is checking it against the source or testing it |
| accepted | Accepted | پذیرفته شد | It changed something. The line links to what changed |
| part | Accepted in part | بخشی از آن پذیرفته شد | Says which part, and why not the rest |
| returned | Returned to you | به شما برگردانده شد | One sentence says what to change. The draft opens again |
| declined | Not accepted: reason | پذیرفته نشد: دلیل | A reason is required. Never a bare "no" |
| answered | Answered | پاسخ داده شد | For questions and private offers |

Two more, set by the person: **Taken back** (پس گرفته شد) and, for removal requests, **Name removed** (نام برداشته شد).

**Who you need to be.** Three levels, each asking for as little as the act needs.

| Level | What the person has | Enough for | Where they hear back |
|---|---|---|---|
| Reader | Nothing | Reading, following a feed | n/a |
| Receipt | A 12-character code shown once, `XXXX-XXXX-XXXX`. No account | Mechanism A and E: a note, a question, an offer | `/contribute/status/`, by typing the code |
| Pen name (account) | An account from an invitation code, one pen name, a passkey or a password (accounts design, `fable/accounts`; Codex ACCOUNTS-01) | Everything else, and credit that adds up | "Your contributions" on the account page; a count beside the pen name in the top bar |

A receipt can later be **claimed** into an account ("I sent this, add it to my name"). The claim screen says plainly
that this links the earlier note to the pen name, in public, for good.

**The promise.** Every form says who reads it and by when. The number is not typed into the page: it is the larger of
one setting, `answer_days` (7), and the measured median of the last twenty answers, so the page cannot promise what the queue cannot
keep (section 8). Today there are two numbers, `join_days: 7` and `review_days: 3` (the matrix caught this); they become
the one setting, and no page may print a number of its own. When the promise is missed the status page says so and apologises, as CONTRIB-02 already does.

---

## 2. The one door: `/contribute/` routes a person in one or two clicks

**What I change in my own earlier design, and why.** CONTRIB-02 opens with two tracks (a paper, the platform) and a
ladder of four steps. That explains how OSOS is organised. The tests show people arrive with an *intent*, not a track:
the teacher wanted to report one mistake (fa-phone), the researcher one correction (en-researcher), the developer one
change (dev-contrib). A track-and-ladder page makes all three read a system before they can act. So the door becomes a
**router by intent**; the ladder stays, lower on the page, as "How taking part grows".

**Most people should never see the door.** The first route is in context: every paragraph, answer, item and result
carries its own action, and that action opens the same form the door would. The door is for people who arrive with
nothing in hand.

### 2.1 The page, top to bottom

1. **Head.** `h1`: "What would you like to do?" / «می‌خواهید چه کاری بکنید؟». One line under it: "Pick one. Most of
   these take a few minutes. You never have to give your real name." Beside it, a quiet link: **"Sent something
   already? See what happened"** / «پیش‌تر چیزی فرستاده‌اید؟ ببینید چه شد» → `/contribute/status/`.
2. **Six tiles** (click one). Each tile: a verb phrase, one example line, and the smallest step with its time.
3. **The sheet** (click two). Choosing a tile opens its rows in place (a bottom sheet at 375 px): one row per journey,
   with a state chip (Open, By invitation, Off for now) and the words "what you need". A row that is open goes
   straight to the form or the place. A row that is off says when it opens and what to do today.
4. **The honest meter.** Three numbers from the inbox, counts only: waiting now, the usual time to an answer, answered
   in the last 30 days. Under it: "Not accepted in the last 30 days: 3 as advertisements, 1 naming a person."
5. **How taking part grows.** The four steps of CONTRIB-02, unchanged, collapsed.
6. **Credit, leaving, safety, rules.** Links to the sections that exist, plus "Is this safe for me?" (section 9),
   which is open by default on the Farsi page.

### 2.2 The six tiles and where each row goes

| Tile (en / fa) | Rows (click two) | Lands on |
|---|---|---|
| **Fix or flag something I read** / «چیزی که خواندم نادرست یا نامفهوم است» | A typo or clumsy sentence · An error · A missing or wrong source · A page that does not work | The paper or text picker, then the reading page in "pick the paragraph" mode. With a link already in hand (`?on=`), straight to the form |
| **Ask or answer a question** / «بپرسم یا پاسخ بدهم» | Ask a question · Say an answer was unclear · Write an answer | The question form; the questions list filtered to "needs an answer" |
| **Bring a problem or an idea** / «مسئله یا ایده‌ای دارم» | A problem · An idea · Join a discussion · Start a paper or a project | The item form; the items list on "Needs you" (`fable/scale`); the proposal form |
| **Check or review** / «بررسی و داوری» | Check one claim against its source · Reproduce a result · Review a whole paper | The "claims to check" list; the results page; the offer-to-review form |
| **Make something with a skill** / «با مهارتم کمک کنم» | Write with others · Translate · Code · Design and usability · Data and analysis | The task page filtered by skill; the writer; the translation view |
| **Support or help run it** / «پشتیبانی و نگهداری» | Money or resources · Help moderate · Look after a part · Work with an AI assistant | The private offer form; the rules for AI assistants |

On the Farsi door the first tile's rows are about the Farsi texts ("a wrong or unclear sentence in a Farsi text", "an
unclear translation"), and the row "an error in a paper" is present but marked «به انگلیسی» and leads to the English
form, because papers are English only. The fourth tile's "review a whole paper" row carries the same mark.

### 2.3 The rule of clicks

- **In context: zero clicks at the door.** `Report an error` under a paragraph opens `/contribute/?do=error&on=<address>#p-…`
  with the place filled in. Every in-context action is this same address with a different `do`, so there is one form
  per mechanism and one code path.
- **From the door: two clicks** to a form or a place, for every row. No row leads to a page of prose.
- **A person who does not know what they are** gets the smallest step per tile printed on the tile (section 6), so
  the answer to "what could I do in five minutes?" is visible before any click.
- Works without scripts: the tiles are links to `/contribute/<tile>/`, the sheet is that page.

### 2.4 Mocks

`mocks-journeys/door-en-1366.png`, `door-fa-375.png` (the sheet open on the first tile), `status-fa-375.png`,
`inbox-en-1366.png`, `form-fa-375.png`. Source: `mocks-journeys/journeys.html` (invented text only).

---

## 3. Key screens, with their words

Words for the builder go into `site/contribute.yml` under `en.door`, `en.forms`, `en.status` and the same under `fa`.
The table is the copy of record for the first build; `{days}` is the computed promise.

### 3.1 The door

| Key | English | Farsi |
|---|---|---|
| `door.h1` | What would you like to do? | می‌خواهید چه کاری بکنید؟ |
| `door.lead` | Pick one. Most of these take a few minutes. You never have to give your real name. | یکی را انتخاب کنید. بیشترشان چند دقیقه وقت می‌گیرند. هیچ‌وقت لازم نیست نام واقعی‌تان را بگویید. |
| `door.status_link` | Sent something already? See what happened | پیش‌تر چیزی فرستاده‌اید؟ ببینید چه شد |
| `door.small` | Smallest step: {what}, about {minutes} minutes | کوچک‌ترین قدم: {what}، حدود {minutes} دقیقه |
| `door.chip.open` | Open | باز |
| `door.chip.invite` | By invitation | با دعوت |
| `door.chip.off` | Off for now | فعلاً بسته |
| `door.off_line` | This is designed and not switched on. Today you can: {today} | این بخش طراحی شده ولی هنوز روشن نیست. امروز می‌توانید: {today} |
| `door.meter.h` | How fast we answer | چقدر زود پاسخ می‌دهیم |
| `door.meter.line` | {waiting} waiting · usual answer in {days} days · {done} answered in the last 30 days | {waiting} مورد در انتظار · پاسخ معمولاً در {days} روز · {done} پاسخ در ۳۰ روز گذشته |
| `door.meter.none` | Nothing has been sent yet. You could be the first. | هنوز چیزی فرستاده نشده. شما می‌توانید نخستین نفر باشید. |
| `door.safe_link` | Is this safe for me? | آیا این برای من امن است؟ |

### 3.2 The note form (mechanism A), the screen most people will ever see

```
375 px, Farsi (drawn left to right here; the page is right to left)

┌───────────────────────────────────────┐
│ ‹ بازگشت به متن                        │
│ گزارش یک خطا                           │
│ ┌───────────────────────────────────┐ │
│ │ «…این رقم فقط برای روان‌شناسی است…» │ │  the paragraph, quoted, not editable
│ └───────────────────────────────────┘ │
│ چه چیزی نادرست است؟                    │
│ ( ) غلط نوشتاری یا جملهٔ نامفهوم       │
│ (•) خطا در محتوا                       │
│ ( ) منبع ندارد یا منبعش نادرست است      │
│ ┌───────────────────────────────────┐ │
│ │                                   │ │  2 to 1000 characters
│ └───────────────────────────────────┘ │
│ منبع (اگر دارید)   [______________]    │  a link or a plain reference
│ ▸ آیا این برای من امن است؟             │  open by default on the first visit
│ [        فرستادن خصوصی        ]         │  full width, 44 px
│ بدون حساب، بدون کوکی. یک انسان تا       │
│ ۷ روز دیگر آن را می‌خواند.             │
└───────────────────────────────────────┘
```

| Key | English | Farsi |
|---|---|---|
| `note.h.error` | Report an error | گزارش یک خطا |
| `note.h.wording` | Suggest better wording | پیشنهاد جملهٔ بهتر |
| `note.h.source` | Add or correct a source | افزودن یا اصلاح منبع |
| `note.h.unclear` | This was not clear | این روشن نبود |
| `note.what` | What is wrong? | چه چیزی نادرست است؟ |
| `note.kinds` | A typo or a clumsy sentence · An error in the content · No source, or the wrong source | غلط نوشتاری یا جملهٔ نامفهوم · خطا در محتوا · منبع ندارد یا منبعش نادرست است |
| `note.text_hint` | One or two sentences. Please do not name other people. | یک یا دو جمله کافی است. لطفاً نام کسی را ننویسید. |
| `note.source_l` | Source (if you have one) | منبع (اگر دارید) |
| `note.source_hint` | A link, a DOI, or the reference in words. | یک پیوند، یک DOI یا نشانی منبع به زبان خودتان. |
| `note.credit_l` | If this is accepted, credit it to | اگر پذیرفته شد، به چه نامی ثبت شود؟ |
| `note.credit_opts` | A reader (no name) · My pen name | یک خواننده (بدون نام) · نام مستعار من |
| `note.send` | Send privately | فرستادن خصوصی |
| `note.promise` | No account, no cookies. A person reads it within {days} days. | بدون حساب، بدون کوکی. یک انسان تا {days} روز دیگر آن را می‌خواند. |
| `note.dupe` | {n} people already reported this. Add yours only if it says something new. | {n} نفر پیش از شما همین را گزارش کرده‌اند. فقط اگر نکتهٔ تازه‌ای دارید بفرستید. |
| `note.metoo` | I saw this too | من هم همین را دیدم |

### 3.3 After sending: the receipt

```
┌───────────────────────────────────────┐
│ ✓  Sent. Only a person at OSOS can     │
│    read it.                            │
│                                        │
│  Your code     K7QD-2MXP-9RTA          │  large, selectable, with Copy
│                                        │
│  This code is the only way to see the  │
│  answer. We cannot recover it. Write   │
│  it down, or:                          │
│  [ ] Remember it on this device        │  unticked by default
│                                        │
│  What happens next                     │
│  1. A person reads it within 7 days.   │
│  2. You see the answer at              │
│     /contribute/status/ with the code. │
│  3. If it changes the text, the page   │
│     says so and links the change.      │
│                                        │
│  [ See its status ]   [ Take it back ] │
│  While you are here: 2 more open       │
│  questions on this paragraph  ›        │
└───────────────────────────────────────┘
```

| Key | English | Farsi |
|---|---|---|
| `receipt.h` | Sent. Only a person at OSOS can read it. | فرستاده شد. فقط یک انسان در اوسوس می‌تواند آن را بخواند. |
| `receipt.code_l` | Your code | کد شما |
| `receipt.keep` | This code is the only way to see the answer. We cannot recover it. Write it down. | این کد تنها راه دیدن پاسخ است و ما نمی‌توانیم آن را بازیابی کنیم. آن را جایی یادداشت کنید. |
| `receipt.remember` | Remember it on this device | روی همین دستگاه نگه دار |
| `receipt.remember_hint` | Leave this off on a shared device, or if someone may look through your phone. | اگر دستگاه مشترک است یا ممکن است کسی گوشی شما را بگردد، این را خاموش بگذارید. |
| `receipt.next_h` | What happens next | بعد چه می‌شود |
| `receipt.undo` | Take it back | پس گرفتن |
| `receipt.more` | While you are here: {n} more open questions on this paragraph | حالا که اینجا هستید: {n} پرسش باز دیگر دربارهٔ همین بند |

### 3.4 What happened: the status page (`/contribute/status/`, and "Your contributions" in an account)

```
┌───────────────────────────────────────┐
│ آنچه فرستاده‌اید                        │
│ کد:  [ K7QD-2MXP-9RTA ]  [ نمایش ]     │
│───────────────────────────────────────│
│ گزارش خطا · بند ۳ از «علم باز…»         │
│ ● پذیرفته شد                           │
│ «درست می‌گویید. جمله اصلاح شد و منبع    │
│  افزوده شد.»  — نویسنده (انسان)        │
│ در نسخهٔ ۳ دیده می‌شود ›  مقایسهٔ قبل و  │
│ بعد ›                                  │
│ ثبت شد به نام: یک خواننده               │
│ [ به نام مستعار من ثبت شود ]            │
│───────────────────────────────────────│
│ قدم بعدی، اگر بخواهید                   │
│ همین بند یک ادعای بی‌منبع دیگر دارد ›   │
└───────────────────────────────────────┘
```

| Key | English | Farsi |
|---|---|---|
| `status.h` | What you sent | آنچه فرستاده‌اید |
| `status.code_l` | Code | کد |
| `status.show` | Show | نمایش |
| `status.unknown` | We do not know this code. Check the letters, or it may have been deleted 30 days after the answer. | این کد را نمی‌شناسیم. حروف را دوباره ببینید؛ شاید هم ۳۰ روز پس از پاسخ پاک شده باشد. |
| `status.late` | We promised an answer within {days} days and missed it. We are sorry. It is still in the queue. | قول داده بودیم تا {days} روز پاسخ بدهیم و نشد. پوزش می‌خواهیم. پیام شما هنوز در صف است. |
| `status.in_version` | You can see it in version {n} | در نسخهٔ {n} دیده می‌شود |
| `status.diff` | Compare before and after | مقایسهٔ قبل و بعد |
| `status.credited` | Credited to: {name} | ثبت شد به نام: {name} |
| `status.claim` | Credit it to my pen name | به نام مستعار من ثبت شود |
| `status.claim_warn` | This links the note to your pen name in public, for good. | این کار یادداشت را برای همیشه و به‌طور عمومی به نام مستعار شما پیوند می‌دهد. |
| `status.declined_do` | What you can do instead | به جای آن چه می‌توانید بکنید |
| `status.next_h` | A next step, if you want one | قدم بعدی، اگر بخواهید |
| `status.clear` | Forget everything on this device | همه‌چیز را از این دستگاه پاک کن |

**The six reasons a note is not accepted** stay the six that exist in the code (names a person, could identify you,
advertisement, insult or threat, off the record, already said), plus two for content, which need a sentence from the
decider: **"The source does not say this"** / «منبع این را نمی‌گوید» and **"Out of scope for this text"** / «در
دامنهٔ این متن نیست». Every reason carries a "what you can do instead" line. "It is wrong" alone is never a reason.

---

## 4. The journeys

Each journey has the same seven lines: **Entry** (where the person starts), **Steps**, **After** (what they see once
sent), **Credit**, **Author** (how it arrives and how it is decided), **Hears back**, **State** (switch, and whether
it is off for now). `M:` names the mechanism of section 1. Words not listed in section 3 reuse its keys.

### Notes on a place

**J1. Fix wording or a typo.** `M: A`
- Entry: the action at the end of any paragraph (always visible on a phone); or door tile 1.
- Steps: (1) tap "Suggest better wording"; (2) the sentence appears in a box, already filled, and the person edits it
  in place; (3) Send. No reason is asked for a change of five words or fewer; longer changes ask "why is this better?".
- After: the receipt (3.3). The paragraph shows a quiet mark to the sender only, "you sent a note here".
- Credit: "a reader" by default; the pen name if signed in. Typo fixes are listed together on the version's page
  ("Wording fixes in this version: 6, by 4 people"), not one line each.
- Author: lane **Quick**. Shown as a word diff. Identical fixes from several people are one row. One key accepts; all
  accepted wording fixes of a paper go into one commit that names every proposer.
- Hears back: Accepted with the version link, or Not accepted with a reason. Batch outcome, twice a day.
- State: needs `reader_reports` on. **Off for now.** WLF: off for good for uninvited readers.

**J2. Report an error or a missing source.** `M: A`
- Entry: "Report an error" under a paragraph; the Errors tab of a paper ("none yet · report one"); door tile 1.
- Steps: the form of 3.2. If someone already reported that paragraph, the form shows `note.dupe` and the one-tap
  "I saw this too" first.
- After: the receipt. Nothing is public. If accepted, the paper's Errors tab gains the author's own summary of the
  error, never the reporter's words (as reader reports work today).
- Credit: "Error found by {name}" on the Errors tab and on the fixing version. A reader may stay "a reader".
- Author: lane **Needs reading**, sorted above wording. One open report per paragraph; later ones attach to it as
  "seen too" with a count. Decisions: Accept and fix · Accept, fix later (becomes a public open error) · Return ·
  Not accepted with a reason.
- Hears back: status page. "Accepted, fix later" tells the person where the open error is listed.
- State: `reader_reports`. **Off for now.** WLF: invited reviewers only.

**J3. Add a source.** `M: A`
- Entry: "Add a source" under a paragraph; a "needs a source" mark on an item's step (item page, `fable/scale`).
- Steps: (1) the link, DOI or reference; (2) **the sentence in the source that supports the claim, copied word for
  word**, and its page or section; (3) "supports / contradicts / adds detail"; (4) Send. The quote is required: it is
  what lets a person verify in a minute, and it is the platform's own rule for sources.
- After: the receipt. A DOI is looked up once on the server to show the title back ("Is this the work?").
- Credit: "Source found by {name}" beside the reference in the item's People list and the paper's contributor block.
- Author: lane **Needs reading**, with the quote and a link to the source side by side. A contradicting source is not
  declined for being inconvenient: it becomes an open error or a doubt on the claim.
  Accepting writes the entry into the paper's bibliography and cites it at the sentence, in one step. (Today a source
  typed as review evidence is checked and then goes nowhere: matrix walk 04.)
- Hears back: Accepted (reference number and where it is cited) or "The source does not say this" with one sentence.
- State: `reader_reports` plus the new kind `source`. **Off for now.**

**J4. Ask a question (Farsi public).** `M: A`
- Entry: «بپرسید» at the end of every plain summary, FAQ answer and lesson; «این روشن نبود» under every answer;
  door tile 2. On an English paper page a Farsi reader sees «دربارهٔ این مقاله به فارسی بپرسید».
- Steps: one field, «پرسش شما»; while typing, up to three existing questions that match are offered ("آیا پرسش شما
  این است؟"). Picking one ends the journey with an answer, which is the best outcome. Otherwise Send.
- After: the receipt. The question is private until it is answered.
- Credit: «پرسیده‌شده از سوی یک خواننده»; a pen name only if the asker ticks it.
- Author: lane **Questions**, Farsi, delegable to the Farsi maintainer. Decisions: Answer (it becomes a public Q&A
  entry, in the asker's wording after a privacy read, or reworded) · Already answered (link) · Not a question for this
  text · Not accepted with a reason. Similar questions are grouped; one answer closes the group.
- Hears back: Answered, with the link to the entry. Every asker in the group gets the same answer.
- State: private box kind `question`. **Off for now.** Questions about the propaganda study pass the privacy scan
  and never quote a post or name an account.

**J5. Answer a question, or improve an answer (Farsi).** `M: C`
- Entry: the questions list filtered to «نیاز به پاسخ دارد»; «این پاسخ را بهتر کنید» under an answer.
- Steps: (1) sign in with a pen name; (2) write the answer in the writer, Farsi interface, with at least one source;
  (3) a check line before sending: «این پاسخ چیزی بیش از خودِ مقاله ادعا نمی‌کند» (the person ticks it); (4) Send.
- After: the answer page for that proposal, state "Sent, waiting".
- Credit: «پاسخ: {name}» under the answer; «بازبینی: {name}» for the maintainer who checked it. Not authorship of
  the paper.
- Author: lane **Changes**, delegated to the Farsi maintainer for language and to the paper's author for the claim.
  Accept, accept in part, return, or decline with a reason.
- Hears back: "Your contributions"; the answer shows "published on {day}".
- State: by invitation. **Open to invited people; public sign-up off for now.**

### New items

**J6. Propose a problem.** `M: B`
- Entry: "Raise a problem" on the Problems list; "this is a problem" from an item's menu; door tile 3.
- Steps: (1) title as a sentence; (2) "who meets this problem, and what happens to them?"; (3) one source or one
  example; (4) the form shows up to five existing problems that look the same; the person may pick "Mine is this one"
  (which becomes a "me too" with their sentence attached) or go on; (5) Send.
- After: receipt or, signed in, a private draft page of the problem in its future place, marked "waiting".
- Credit: "Raised by {name}" on the item for good, also after others rewrite it (the vision: an idea outlives its
  bringer, and the record keeps who brought it).
- Author: lane **New items**. Decisions: Publish · Merge into an existing item (credit kept on that item's People
  list) · Return · Not accepted with a reason. A problem is not declined for lacking a solution.
- Hears back: status; a published problem tells its raiser when someone answers it (follow is on by default for them).
- State: `open_writing` kinds `problem`, `metoo`. **Off for now** on the live site. Broken underneath even on preview:
  the queue accepts a problem and the review tool cannot approve one, and an older second path exists (matrix walk 08).
  One path, and approval that makes the item, are part of the build (CJ-11b).

**J7. Propose an idea.** `M: B`
- Entry: "Propose an idea" on the Ideas list; "I have an idea for this" on a problem; door tile 3.
- Steps: (1) the idea in one sentence; (2) what it answers (pick a problem or question, or write the "why");
  (3) optional: what would show it is wrong; (4) the same duplicate step as J6; (5) Send.
- After, Credit, Author, Hears back: as J6. "Builds on" an existing idea keeps the first idea's credit and adds
  "carried further by {name}".
- An idea can later grow into a proposal (J11). The form says so and does not ask the nine proposal questions now.
- State: `open_writing` kinds `idea`, `feature`. **Off for now.**

**J11. Start a paper or a project.** `M: B, then E`
- Entry: door tile 3, "Start a paper or a project"; "Turn this idea into a proposal" on an idea page.
- Steps: (1) the proposal form: the nine questions that exist (`docs/proposal-template.md`), savable as a draft,
  "I don't know" allowed; (2) Send; (3) a conversation with the author as a private thread; (4) on yes: the project
  gets its own Git repository with a short README, a page, and the proposer as its **keeper** (they decide on its
  text; the author still decides what is published on the platform).
- For a paper: written in English; the proposer names the co-authors' pen names and the authorship rule they accept.
  A project made from another is a fork and says so on its page.
- After: the draft proposal page, private to the proposer and the author.
- Credit: "Proposed by" on the proposal record whether or not it becomes a project; "Keeper" on the project.
- Author: lane **Proposals**, never batch-decided. Decisions: Accept as a project · Keep as an idea (published as an
  idea, with credit) · Return · Not accepted with a written reason.
- Hears back: the private thread and "Your contributions".
- State: kind `proposal` built on preview; project creation by the author's hand. **Off for now**; today ideas reach
  the author directly. Independent forks stay off (a decision for the author, Codex collab-gap).

### Threads that end in an outcome

**J8. Join a discussion or a decision.** `M: D`
- Entry: the Discussion tab of an item or paper; a decision marked "open for comment until {day}"; door tile 3.
- Steps: (1) read the positions (reasons for, against, "it depends"); (2) add **a reason**, with its side and, if
  possible, a source, or mark an existing reason "this is mine too"; (3) Send. There is no free chat box: a reply is
  a reason or an answer to a reason.
- After: signed in, the reason shows to its writer as "waiting to be read".
- Credit: the pen name on the reason. When the decision is written, each reason is marked "answered in the decision"
  with a link to the sentence that answers it.
- Author (or the item's keeper): lane **Discussion**. Publishing a reason is moderation only (the six reasons); the
  keeper may not hold back a reason for disagreeing with it. The decision must answer every published objection in
  writing. No votes and no counting of hands: this platform studies coordinated accounts, and a count is what they
  attack. "Mine too" shows that a reason is shared, never who wins.
- Hears back: "Your reason was answered in the decision", with the link, to everyone who wrote or shared it.
- State: kinds `reason`, `metoo`, and the Discussion switch of the item page. **Off for now.** Even on preview the
  review tool cannot approve either kind yet (matrix, "What reaches the author"; CJ-11b).

**J9. Peer-review a whole paper.** `M: E, then D`
- Entry: "Review this paper" on the paper page; door tile 4. Smaller sibling: **check one claim** (below).
- Steps: (1) "Offer to review": pen name, field in one line, any tie to the authors or the subject (conflict of
  interest), which version; private. (2) The author invites. (3) The review sheet: a summary in the reviewer's words,
  the main claims each marked "supported / partly / not supported / could not check" with a note, comments at
  paragraphs, and what would change the reviewer's mind. No accept-or-reject verdict: the reviewer reports, the
  authors decide and answer. (4) Send the review as a whole; it can be saved and continued.
- After: the review page, private. Each point gets the authors' answer: changed (link to the change) or not changed
  (reason).
- Credit: the reviewer chooses when sending and may change it until publication: review public under the pen name ·
  review public, unnamed · not public, listed only as "reviewed by one person". "Reviewed by" on the version reviewed.
  A reviewer is not an author.
- Author: lane **Reviews**, never batch-decided, shown point by point with the answer field beside each.
- Hears back: "The authors answered your review: 9 points changed, 3 not, with reasons." A new version invites a
  second look at only the points that changed.
- State: invited review works in the editor today (paragraph comments, raised errors). The sheet and the public
  review report: designed in `docs/DESIGN-2026-12-16-REVIEWERS.md`, not built. For the propaganda paper: invited
  reviewers, comments only, nothing public, never a copy of the text to edit.

**J9a. Check one claim (the five-minute review).** `M: A`
- Entry: the "claims to check" list (door tile 4); "Check this" beside any cited sentence.
- Steps: the screen shows the sentence and its source side by side, and one question: "Does the source say this?"
  Yes · Partly · No · I could not open the source. "Partly" and "No" ask for one sentence. Send.
- Credit: "Checked by {n} people" on the claim; names in the paper's contributor block under "Verification".
- Author: Yes answers need no decision and are counted; Partly and No arrive as error reports (J2) already filled in.
- State: new kind `check`. **Off for now.** Today "Report an error" and "Challenge this claim" on a question page lead
  to the general guide and lose the claim (matrix walk 05, marked broken; confirmed live). This is the smallest unit of "check" in the vision, and the best first
  step for a researcher.

**J16. Reproduce a result.** `M: D`
- Entry: "Reproduce this" on a result or figure of the Results tab; door tile 4.
- Steps: (1) the page lists what is needed: the code, the data tier (public data only, without an invitation), the
  command, the expected output and how long it takes; (2) the person runs it on their own machine; (3) the report:
  Same result · Different result · Could not run, with the environment in a line, the output or its checksum, and
  what differed.
- After: the report waits. "Different" is thanked first on the receipt: it is the most useful of the three.
- Credit: "Reproduced by {name} on {day}" under the result. A "Different" that leads to a correction is credited on
  the correction.
- Author: lane **Results**. "Same" is confirmed with a look. "Different" opens an error on the result at once,
  publicly, in the author's words, and is never batch-declined. "Could not run" becomes a task to fix the instructions.
- Hears back: status, and the result shows the count.
- State: Results pages exist and are empty. The report form: not built. **Off for now.** For the propaganda study
  only the public, aggregate data; a report may not contain rows about accounts, and uploads pass the privacy scan.

### Proposed changes

**J10. Co-write a section live.** `M: C`
- Entry: an invitation from the paper's author to a named section; "Write" on the paper page for a co-writer.
- Steps: (1) open the section; the others present are shown by pen name and colour; (2) type; each person's words
  carry their name; (3) the shared draft is not the accepted text: "Send section for acceptance" asks for the claims
  it makes, as a proposal does; (4) the paper's author accepts in whole or in part.
- After: the section's draft page with who wrote what.
- Credit: writing credit by paragraph from the record, CRediT role "Writing"; authorship by the paper's rule.
- Author: grants co-writing per paper and section, and can end it. **Co-writing does not carry the power to accept,
  publish or invite** (Codex collab-gap P0.2: today the only way to share a cursor is to hand over decisions too).
- Hears back: in the writer: "accepted into version N" at the paragraph.
- State: live typing exists between authors only. The co-writer grant: not built. **By invitation; the grant is off
  for now.** Never for the propaganda paper.

**J12. Translate.** `M: C`
- Entry: «این ترجمه را بهتر کنید» on any Farsi paragraph, and the banner of a page that says how much of it is
  machine-translated; the task page filtered to Farsi; door tile 5.
- Steps: (1) the source sentence and the Farsi side by side (stacked on a phone, source first); (2) edit the Farsi;
  (3) optional note; (4) Send. One sentence is a complete contribution. A glossary line under the field shows the
  agreed Farsi for terms in that sentence.
- After: receipt (no account) or the change in "Your contributions".
- Credit: «ترجمه: {name}» and «بازبینی ترجمه: {name}» on the page's history; a page moves from "AI translation" to
  "translation reviewed by a person" only when a person has read all of it.
- Author: delegated to the **Farsi maintainer**: lane **Translation**. Sentence fixes are batch-acceptable like
  wording (J1). A change of an agreed term goes to the glossary as its own small decision.
- Hears back: status. What is translated: plain summaries, Q&A, lessons, the words of pages. **Not the papers.**
  A request for a third language is an idea (J7).
- State: for invited people through the writer. The side-by-side sentence view and no-account fixes: **off for now.**

**J13. Code.** `M: C`
- Entry: the task page (`/contribute/tasks/`); "Improve the platform" on How OSOS works; door tile 5.
- Steps: (1) run OSOS locally from the README; (2) pick a task marked with its size and skill, or bring a fault;
  (3) "I'm taking this" on the task (so two people do not do it twice; it lapses after 14 quiet days); (4) send the
  change. **Two ways to send:** with an account on the Git host under the pen name (made at invitation), as a change
  request; or, with no account, **a patch file uploaded through the private box** (`git format-patch`, text only,
  200 KB). (5) Automatic checks run; a person reviews.
- After: the change request page, or the receipt for a patch.
- Credit: Git authorship under the pen name; "Software" on "Who made what". The patch path rewrites the author line
  to the pen name and a no-reply address and drops the sender's clock and time zone (section 9).
- Author or the **code maintainer**: lane **Code**. Review, ask for changes, merge. A release stays with the author.
- Hears back: on the change request, and in "Your contributions": "merged, live since release {id}".
- State: tasks page and CONTRIBUTING on `main`, not released. Git accounts by invitation. Patch upload: not built.
  **Off for now**; today the page honestly says there is no public channel.

**J14. Design and usability.** `M: A or C`
- Entry: "Was something hard to use here?" in the footer of every page (one field, mechanism A, kind `fault`);
  "Test a journey" tasks on the task page; door tile 5.
- Steps, smallest: say what you tried and where you got stuck. Middle: **test one journey for 15 minutes** with the
  sheet OSOS already uses for its simulated tests (who you are in a line, device, what you tried, what stopped you,
  ranked). Largest: a design proposal: the problem, who meets it, a sketch (an image, with its hidden data removed on
  upload, or a link), and the option of doing nothing.
- Credit: "Usability finding by", "Design by" on "Who made what" and on the change that fixes it.
- Author or the design maintainer: lane **Platform**. Findings become tasks; duplicates raise a task's count. A
  design proposal follows the platform-change rule of CONTRIB-02 (proposed, not yet decided by the author).
- Hears back: "Your finding became this task" → "fixed in release {id}".
- State: kind `fault` designed in CONTRIB-02, not built. **Off for now.**

**J15. Data and analysis.** `M: C`
- Entry: the Data door of a project; a task marked "analysis"; door tile 5.
- Steps: (1) read the data card (what, from where, licence, who is in it); (2) offer a **dataset** by its archived
  address and a filled card, never by uploading rows here; or offer an **analysis** as code through J13 with the
  result it produces; (3) tick: "This contains no personal data, or I describe below how people are protected."
- Credit: "Data curation", "Formal analysis" on the project, and on the result the analysis produces.
- Author or the project's keeper: lane **Results**. Any data about people is read by the author in person before
  anything is linked. A new result goes on the Results tab as "not yet reproduced".
- Hears back: status; the result links back to its contributor.
- State: data requests exist for reviewers (tiers). Public offers: **off for now.** The propaganda study's
  non-public data is never offered through this journey.

### Private offers and roles

**J17. Moderate.** `M: A, then E`
- Entry for every reader: "Report this" in the menu of anything published by a reader. Entry to the role: an offer
  from the author to a contributor with accepted work; nobody applies cold.
- Steps (reporting): pick one of the six reasons, optional sentence, Send. A report that says a text **names or could
  identify a person** hides that text at once until a person has looked: hiding is cheap to undo, exposure is not.
  No other report hides anything, however many arrive, so a crowd cannot silence a text.
- Steps (moderating): a moderator sees the **Safety** lane only: reported items and waiting notes flagged by the
  privacy scan. They can publish, return, or decline with one of the six reasons. They cannot see private offers,
  cannot decide on content, and cannot remove a published criticism of the author's own work alone: that needs a
  second person.
- Credit: "Moderation" on "Who made what", by pen name. Single decisions are signed "a moderator" in public.
- Hears back (reporter): "Looked at: removed / kept, reason". Counts of removals by reason are public.
- State: kind `report` built on preview. The role: not built. **Off for now**, and not needed until writing opens.

**J18. Give money or resources.** `M: E`
- Entry: "Support OSOS" on About and on the public costs page; door tile 6.
- Steps: a private note (kind `support`; the existing kind `offer` is a public offer of work and stays that) saying what:
  hosting or a server · computing time · an expert's hours (security review,
  Farsi editing, statistics) · access to data or a library · money. One sentence, and optional "how to reach you".
- After: the receipt.
- Credit: on the public costs record, as the giver chooses: by name, "a supporter", or not listed at all. **A gift
  buys no decision**, and the page says so above the form.
- Author: lane **Private**, never delegated. Decisions: Accept · Decline · Ask a question.
- Hears back: Answered, on the status page.
- State: **Off for now, and money stays off until the author chooses a channel** (question 5, section 14). A payment
  names the giver to a payment company and can name the receiver; both matter here. The Farsi page says: «اگر در
  ایران هستید، پول نفرستید» and offers the other kinds of help.

**J19. An AI agent working under a person's supervision.** `M: any, through the person`
- Entry: "Work with an AI assistant" in door tile 6; the "For AI agents" part of `/llms.txt`, which states the rules
  to the agent itself.
- Rule: **an AI has no account and sends nothing by itself.** A person with a pen name may connect an assistant to
  their account with a token that can only *draft*.
- Steps: (1) the person creates the token on their account page and names the model; (2) the agent reads the public
  site and API and writes drafts (notes, sources, translations, patches); (3) drafts land in the person's **"Drafts
  from my assistant"**, nowhere else; (4) the person opens each draft, can edit it, and presses "I have read this and
  I stand behind it: send". No "send all" for anything with a claim; wording and translation fixes may be sent ten
  at a time after the person has opened each.
- After: sent drafts are ordinary contributions of that person, labelled.
- Credit: the person, with the label "AI: {model}, checked by {pen name}". The AI is never an author or a reviewer.
- Author: rows carry an **AI** mark and can be filtered. Limits count per person, never per token, so an assistant
  cannot multiply a voice. One valve per kind: "AI-assisted contributions paused". An AI may not review a paper,
  give a reason in a decision, moderate, or mark "mine too".
- Hears back: the person does, as for any contribution. The outcome notes whether the AI label mattered ("declined:
  the source does not say this"), so people learn to check their assistant.
- State: the MCP server and the "AI draft" label exist for the platform's own agents. Tokens for contributors:
  not built. **Off for now.** What works today is the plain version: an invited person sends what their assistant
  drafted as their own; accepted Git metadata can record AI help, and the model is optional (matrix row 26). First
  thing to build: the tick "An AI helped write this" on every send form, the model's name required with it, and the
  mark visible on the inbox row (CJ-04).

**J20. Take something back, remove a name, ask for a second look.** `M: E`
- Entry: the status page and "Your contributions": every row has its own "Take it back" (while waiting), "Remove my
  name" (once public) and "Ask for a second look" (once declined). Also door tile 6 for someone who lost their code.
- Steps: one tap and a confirmation for taking back. Removal asks nothing but which name. A second look takes one
  sentence.
- After: taking back deletes the words at once and shows "Taken back". Removal shows the honest limit first
  (published versions and the public history keep the name as written).
- Author: lane **Private** for removal, always first after Safety, never declined, never delegated. A second look
  goes to someone other than the first decider (8.4).
- Hears back: "Name removed on {day}: these pages" with the list; or the second opinion beside the first decision.
- State: **broken today for everyone** (matrix row 28): the guide promises removal and there is no way to ask.
  Until a form exists the page must say how (through the person who invited you) or not promise it.

**The remaining private offers** use the same form and lane: **ask to join** (CONTRIB-02 section 4; JOIN-01 built,
off) and **look after a part** (maintainer; offered, not applied for).

---

## 5. All journeys at a glance

"Level" is the least a person needs (section 1). "State" is my reading of the source on `main`; Codex's matrix is the
test of the live site.

| # | Journey | M | Level | Switch | State today |
|---|---|---|---|---|---|
| J1 | Fix wording or a typo | A | receipt | `reader_reports` | built for errors, off; wording kind to add |
| J2 | Report an error or missing source | A | receipt | `reader_reports` | built, **off for now** |
| J3 | Add a source | A | receipt | `reader_reports` + kind `source` | not built |
| J4 | Ask a question (Farsi) | A | receipt | kind `question` | not built for the public; off |
| J5 | Answer a question (Farsi) | C | pen name, invited | invitation | works for invited people in the writer |
| J6 | Propose a problem | B | receipt | `open_writing: problem` | queues on preview, cannot be approved; **off on live** |
| J7 | Propose an idea | B | receipt | `open_writing: idea` | built on preview, **off on live** |
| J8 | Join a discussion or decision | D | pen name | `open_writing: reason, metoo` | built on preview, **off on live** |
| J9 | Peer-review a whole paper | E→D | pen name, invited | invitation | paragraph review works; sheet not built |
| J9a | Check one claim | A | receipt | kind `check` | the link exists and loses its target |
| J10 | Co-write a section live | C | pen name, invited | co-writer grant | authors only; grant not built |
| J11 | Start a paper or project | B→E | pen name | `open_writing: proposal` | form on preview; creation by hand |
| J12 | Translate | C | receipt for a sentence; pen name for more | invitation | invited only; sentence view not built |
| J13 | Code | C | pen name; receipt for a patch | Git invitation; kind `patch` | docs and tasks on `main`; no way to send |
| J14 | Design and usability | A/C | receipt | kind `fault` | not built |
| J15 | Data and analysis | C | pen name | invitation | reviewers' data requests only |
| J16 | Reproduce a result | D | receipt | kind `reproduce` | results pages empty; form not built |
| J17 | Moderate | A→E | reader to report; offered role | `open_writing: report` | report built on preview; role not built |
| J18 | Give money or resources | E | receipt | kind `support` | not built; money off until a channel is chosen |
| J19 | AI agent under supervision | any | the person's pen name | draft tokens | not built |
| J20 | Take back, remove a name, second look | E | receipt | always on once writing is on | **promised and not possible** |
| | The inbox | | the author, maintainers | | four separate lists today (section 8) |

Every row except J5, J9 (paragraph part) and J10 (authors) is **off for now**. Nothing here asks to switch any of
them on; it asks that when the author does, the journey behind the switch is whole.

---

## 6. The smallest first contribution, for each kind of person

The first act must be small enough to finish before doubt sets in, and real enough to change something. One per
person; it is printed on the door tile and on the page where that person is most likely to be.

| Who | Smallest first step | Time | Journey | Then offered |
|---|---|---|---|---|
| A Farsi reader on a phone, no science background | Tap «این روشن نبود» under an answer; one sentence optional | 30 s | J4 | ask their own question |
| A student | Ask a question about a plain summary | 2 min | J4 | "check one claim" |
| A teacher | Say which sentence of a lesson a class would not understand | 3 min | J1 | improve one translation sentence |
| A researcher in the field | Check one claim against its source | 5 min | J9a | report an error; offer to review |
| A sceptical researcher from outside | Report one error, with the source | 5 min | J2 | read the authors' answer; review |
| A translator or careful Farsi writer | Fix one sentence of a machine translation | 2 min | J12 | a whole page; the glossary |
| A developer | Run it locally and report the first step of the README that failed; or a task marked "15 minutes" | 15 min | J13, J14 | a small task; the code maintainer's review |
| A designer | Test one journey for 15 minutes and send what stopped them | 15 min | J14 | a design proposal |
| A data person | Rerun one figure and report same or different | 30 min | J16 | an analysis |
| Someone with an idea and no time | One sentence in the idea form | 2 min | J7 | the discussion on it |
| Someone who met a problem | "This happens to me too" on a problem, with one sentence | 1 min | J6 | raise their own |
| A supporter | An offer in one sentence | 2 min | J18 | nothing asked |
| A person with an AI assistant | One assistant draft, read and sent by the person | 10 min | J19 | ten wording fixes |
| A future moderator or maintainer | Nothing: the role is offered after accepted work | | J17 | |

Rule for the builder: the smallest step of each tile must be reachable from the door in two clicks and finishable
without an account. If it is off, the tile says what the smallest thing is **today** (read and keep the link; ask the
author directly if you know them). Never a tile whose only content is "not open yet".

---

## 7. What makes people come back

Ranked by how much I think each matters. All of it is a guess until real people use it; the test for each is named.

1. **An outcome, every time, on time, with a reason.** The largest reason people leave open projects is silence.
   Every contribution reaches one of the final states of section 1. *Test:* nothing in the inbox older than the
   promise without a "late" line on its status page.
2. **Seeing the effect.** "Accepted" links to the version, the paragraph and the before-and-after. The person can show
   someone: this sentence changed because of me. *Test:* from any accepted row, two clicks to the changed words.
3. **Credit that stays and adds up.** The pen name's profile lists what was accepted, by kind, with links. Credit
   survives rewrites ("raised by" stays on an item for good). No points, no ranks, no streaks, no leaderboard: they
   reward volume, invite gaming, and a daily streak is a record of when a person is awake, which is the kind of
   pattern section 9 tries not to create.
4. **A next step that is one size larger and close by.** The outcome page offers one follow-up on the *same* thing:
   another open question on that paragraph, the claim next to the one just checked. Not a generic "contribute more".
5. **Being asked.** The author or a maintainer can send a contributor a request: "you found the error in section 3;
   would you check section 4?" It appears in "Your contributions" as **Asked of you**, declinable in one tap, no
   reason needed. Invitations to roles come this way, from work already accepted.
6. **A decline that respects the person.** A reason, what to do instead, and the draft kept for 90 days. A person
   declined well comes back; a person ignored does not.
7. **"Since your last visit"** on the account page, and Atom feeds per paper and per item (FEEDS-01) for people with
   no account. **No e-mail.** An address is the one thing this platform should not hold for people at risk. Outside
   delivery stays a later option behind its own switch.
8. **Honesty about size.** The meter on the door says how many wait and how long it takes. One person runs this;
   saying so earned trust in the tests (en-researcher 1).

**Measuring without tracking.** No analytics, no client counters. From the inbox only, as counts: sent per kind per
week, share answered within the promise, share accepted, and, for accounts only, how many pen names sent a second
contribution within 30 days of the first. Whether the door routes well cannot be measured this way; that needs
moderated tests with real people (five per language, the usertest sheet).

---

## 8. The author's one inbox, at hundreds waiting

**Today** the author has at least four lists: the private queue behind `tools/open_queue.py` and the local dashboard,
the separate join-request inbox, the Changes list per paper inside the editor with a pending count, and the Git host.
Codex found the same (collab-gap: "missing combined review queue", "join requests have a different inbox"). With five
contributions that works. With five hundred the author will stop opening three of them.

**Design: one inbox, `/inbox/`** (signed in, the author and maintainers only; never in a public build). It is an
index over the existing stores. Each store keeps its data and its rules; the inbox reads them into rows of the
contribution record (section 1) and sends decisions back through each store's own decide function, so no rule about
private rows, pinned wording or WLF is written twice.

### 8.1 The screen (mock: `inbox-en-1366.png`)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Inbox   412 waiting · 37 past the promise · oldest 11 days          [ Promise: 7 days ▾ ]  [ Pause kinds ▾ ] │
├──────────────────┬─────────────────────────────────────────────────────────────┬───────────────────────────┤
│ LANES            │ ☐  Quick · 148 rows in 61 groups                   sort: oldest │ Wording · paragraph 3.2   │
│ ▸ Safety      3  │ ☐ ▸ "recieve" → "receive" · Open science paper §3.2   ×14      │ Open science paper, v3    │
│ ▸ Past promise 37│ ☐ ▸ «پژوهشگر ها» → «پژوهشگران» · خلاصهٔ ساده              ×6    │                           │
│ ▸ Quick      148 │ ☐   Unclear: "life strip" is not explained · §2.1      ×3    │ …so that readers can      │
│ ▸ Needs reading 96│ ☐   Typo in figure 2 caption                            ×1    │ re̶c̶i̶e̶v̶e̶ receive the…     │
│ ▸ Questions   71 │ ─────────────────────────────────────────────────────────── │                           │
│ ▸ New items   44 │ AI sorting suggestion (not a decision): 9 rows look like     │ 14 people sent this       │
│ ▸ Changes     12 │ advertisements. [ Review these 9 ]                           │ first: 9 days ago         │
│ ▸ Reviews      2 │                                                              │ AI-assisted: 2 of 14      │
│ ▸ Code         5 │                                                              │                           │
│ ▸ Private     31 │ With 20 selected:  [ Accept (a) ] [ Return (r) ]             │ [ Accept ]  [ Return ]    │
│ ASSIGNED         │ [ Not accepted… (d) ] [ Assign to… (m) ]                     │ [ Not accepted… ]         │
│ Me 143 · Farsi   │                                                              │ [ Assign to… ]            │
│ maintainer 77 ·  │ Outcomes go out with the next batch at 18:00 UTC · [ Undo ]  │ j/k move · x select       │
│ unassigned 192   │                                                              │                           │
└──────────────────┴─────────────────────────────────────────────────────────────┴───────────────────────────┘
```

### 8.2 Triage: what makes four hundred rows into forty decisions

1. **Group before listing.** Rows with the same target and the same kind are one group: fourteen people who reported
   one typo are one decision, and all fourteen hear the outcome. Grouping is by exact target first (paragraph anchor,
   item id); a second, softer grouping ("these three questions look alike") is an AI *suggestion* the person confirms.
   This is the single largest saving, and it also turns a flood into a signal: `×14` says what readers trip over.
2. **Lanes by the kind of attention needed**, not by source:
   **Safety** (reports that a text names or could identify a person; privacy-scan hits) always first ·
   **Past promise** · **Quick** (wording, typo, translation sentence, "unclear", claim checks: seconds each) ·
   **Needs reading** (errors, sources, reproductions) · **Questions** · **New items** · **Changes** (proposals in the
   writer) · **Reviews** · **Code** · **Private** (join, offers, remove my name; the author only).
3. **Sort inside a lane:** past promise first, then oldest. A switch flips to "largest group first".
4. **One keyboard pass.** `j`/`k` move, `x` selects, `a` accept, `r` return, `d` not accepted, `m` assign,
   `u` undo. The right pane shows what the decision needs and nothing else: the diff for wording, the quote beside the
   source for J3, the paragraph beside the note for J2.
5. **An AI may sort, never decide.** It may group, flag likely advertisements, flag text that may identify the sender,
   draft a reply in the author's language, and translate a Farsi note for a non-Farsi maintainer. Everything it does
   is marked "AI suggestion", and no button it offers completes a decision: a person selects and presses. A row an AI
   has touched and no person has opened cannot leave the inbox.

### 8.3 Batch decisions, and their limits

| Action | Allowed in a batch? | Conditions |
|---|---|---|
| Accept wording, typo, translation sentences | Yes | Each shown as a diff on one scrolling page first; "no new claim" kinds only; one commit per text naming every proposer |
| Accept "seen too", claim check "yes" | Yes | Counted, no text change |
| Not accepted, with one reason for all | Yes, up to 50 rows | A reason code is required; an optional sentence goes to all. Only the six moderation reasons and "already said: link" are available in a batch. "The source does not say this" and "out of scope" are never batch reasons: they need a sentence about *that* contribution |
| Return to sender | Yes, up to 50 | One sentence for all |
| Merge new items into an existing one | Yes | Credit is kept on the surviving item |
| Decide proposals, reviews, reproductions that differ, code, private offers | **No** | One at a time, always |
| Anything in the Safety lane | **No** | One at a time, by a person with the Safety role |

**"Quick" is measured, not claimed.** A note is in the Quick lane, and may be batch-accepted, only when the change
itself is small by measurement: at most five words changed, and no number, name, date, citation or negation touched.
The sender's own label ("just wording") never decides this; a change of meaning must not ride through as a typo.
(The same weakness exists in the writer's send form, where the proposer picks "affects: wording".)

**Why batch decline is safe enough.** Outcomes are not shown to contributors the moment a key is pressed. They go
out in batches twice a day (this already exists as a privacy rule: the public time of a decision should say little
about when the note was written). So every batch decision has a real undo window until the next batch, shown in the
inbox footer. And the public counts of "not accepted, by reason" (the door's meter) make a habit of declining
criticism visible to everyone.

### 8.4 Delegating to maintainers

A maintainer is a pen name with **a scope and a set of kinds**. Scope: a paper, a project, a language, or an area of
the platform (code, design, Farsi, documentation, accessibility). Kinds: the lanes they may act in.

| | Sort and recommend | Decide |
|---|---|---|
| What they do | Open rows in their scope, group, write a recommended outcome and reply | The same, and the decision takes effect |
| When | Every new maintainer's first twenty rows; always for anything that changes a claim in a paper | After those twenty, for the kinds listed in their grant |
| The author sees | "Recommended by {name}: accept" and confirms with one key, or changes it | A daily digest of what was decided in each scope, with one-click reopen for 7 days |

- A maintainer **never**: sees the Private lane; sees how to reach a contributor; issues invitations; publishes a
  release; decides on their own contribution; removes a name; decides for the propaganda paper.
- **A paper's authors decide on that paper's claims.** A language maintainer may accept wording and translation on it;
  a change of meaning goes to the paper's author. The inbox enforces this by kind, not by trust.
- Every decision records who made it. In public: "accepted by {pen name}, maintainer of the Farsi texts".
- **Appeal.** A contributor may ask once for a second look at a decline ("Ask for a second look" on the status
  page); it goes to the author, or, when the author made the decision, to a maintainer for an opinion that is
  recorded beside the decision. This is the modest version of a check on the founder; the fuller one is governance.
- Assign is `m`: to a person, or to a scope ("Farsi") so whoever holds it picks it up. Unassigned rows of a scope
  with no maintainer fall to the author.

### 8.5 When the inbox is losing

Valves, in the order to pull them, each already half-present in `site/chipin.yml`:
1. The promise grows by itself (section 1), and the door says the true number.
2. At 80% of the queue size the forms say "Many notes are waiting; yours may take longer".
3. **Pause by kind** ("Pause kinds" in the inbox header writes the per-kind switch): close ideas for a week and keep
   error reports open. The door shows a paused row as "Paused until {day}", never as broken.
4. Slow mode (exists): only pen names with something accepted may write for an hour.
5. `paused_until` (exists): everything closed until a date, with the date on the door.

What never closes once any writing is open: "remove my name", the Safety report, and the status page.

### 8.6 Words of the inbox (English only: it is a working tool; Farsi when a Farsi-only maintainer exists)

Lane names as above. Batch bar: "With {n} selected". Footer: "Outcomes go out with the next batch at {time} UTC".
Decline dialog: "Reason (required)" · "A sentence for the sender (optional; it goes to all {n})" · "They will see:
Not accepted: {reason}. {sentence} What you can do instead: {instead}". Empty lane: "Nothing waiting here."
Empty inbox: "Nothing is waiting. Last answer: {day}."

---

## 9. Safety for contributors in Iran: pen names and no traces

The honest starting point is already in the record (`docs/THREAT-MODEL.md`, not yet signed): no screen makes an open
text box safe against a state, and the site still points at a home connection. This section does not change that. It
lists what the contribution journeys must do so that taking part adds as little risk as possible, and what the pages
must say so nobody is misled. Three kinds of trace: on the server, on the public record, on the person's device.

### 9.1 Rules, each one checkable

**On the server**
1. No account, e-mail or phone for mechanism A and E. The receipt code is the identity.
2. The network address is used in memory for the rate limit and never written to disk or a log (true of `/say`
   today; **to verify for the web server in front of it**, which the threat model lists as unexamined).
3. Dates are stored and shown as **days**. Outcomes and publications go out in two batches a day.
4. "How to reach you" is optional, discouraged on the Farsi form, and deleted with the note 30 days after the answer.
5. Uploaded files (a design sketch, a patch, an output) have their hidden data removed: image metadata, document
   properties, Git author name, address and time zone. A file whose hidden data cannot be removed is refused.
6. No third party is called by any page of a journey: no outside fonts, scripts, robot tests or maps. The one outside
   call, a DOI lookup (J3), is made by the server with the DOI only.

**On the public record**
7. Public credit is opt-in at the smallest level: "a reader" by default for receipts.
8. A commit that carries a contributor's work is written at **accept time, by the accepting person's clock, in UTC**,
   with the pen name and a no-reply address made from it. Nothing from the contributor's machine reaches public Git.
   The Git host refuses a pushed commit whose author line is not the pen name's no-reply form, and says how to fix it.
9. The privacy scan runs on every note before it is stored and again before it is published. For the propaganda
   study: no handle, account name, quoted post or per-account number passes, in any language.
10. Removal: a waiting note is deleted at once with the code. A published name is replaced within the promise.
    The limit is said before the first send: what was published stays in the public history.

**On the person's device**
11. **Nothing is kept on the device unless the person ticks it.** No cookie for mechanism A and E. The code is shown,
    not stored. (Today open writing keeps a random token in the browser so a reader keeps one name; that becomes the
    ticked option "Remember me on this device", off by default.)
12. A signed-in session ends when the browser closes unless "Stay signed in" is ticked; signing out clears
    everything the site stored. "Forget everything on this device" is on the status page and the account page.
13. **Every form of mechanism A and E works with scripts off**, as a plain form post. This is what Tor Browser's
    safest setting needs, and many people in Iran reach the open web through tools that break heavy pages.
    The pages of a journey stay under 200 KB.
14. The rate limit never rests on the address alone (people behind Tor or a shared VPN share one).
15. Sign-up (for the accounts design to carry): a password works without a passkey. A passkey is easier and resists
    phishing, but it leaves an entry named for this site on the device or in a cloud account; the sign-up screen says
    so in one line and lets the person choose. No recovery by e-mail or phone: recovery codes shown once.

**What I decided against:** a "quick exit" button. It answers someone looking over a shoulder, not a searched phone,
and it would suggest a protection the site does not give. And streaks or activity graphs on profiles (section 7).
A profile shows *what* was accepted, grouped by month, never a calendar of days.

### 9.2 What the page says before she types (Farsi in full on the form, never behind a link on first use)

> **آیا این برای من امن است؟**
> کسی از شما نمی‌پرسد که هستید. این سایت نشانی اینترنتی شما را ذخیره نمی‌کند و چیزی روی دستگاه شما نگه نمی‌دارد،
> مگر اینکه خودتان بخواهید. نام مستعار نام شما را پنهان می‌کند، اما **شیوهٔ نوشتن** و **زمان نوشتن** شما را پنهان
> نمی‌کند، و از شرکت اینترنتی شما هم پنهان نمی‌کند که به این سایت سر زده‌اید. اگر پیوند خوردن این نوشته به شما
> می‌تواند خودتان یا خانواده‌تان را به خطر بیندازد، امروز آن را اینجا ننویسید. جزئیاتی ننویسید که فقط شما
> می‌دانید. آنچه منتشر شود برای همیشه در تاریخچهٔ عمومی می‌ماند، حتی اگر بعداً از صفحه برداشته شود.
> مرورگر شما ممکن است نشانی این صفحه را در تاریخچهٔ خودش نگه دارد؛ اگر لازم است، از پنجرهٔ خصوصی استفاده کنید.

> **Is this safe for me?**
> Nobody asks who you are. This site does not store your network address, and it keeps nothing on your device unless
> you ask it to. A pen name hides your name. It does not hide **how you write** or **when**, and it does not hide
> from your internet provider that you visited this site. If being linked to this text could put you or your family
> in danger, do not write it here today. Do not write details only you would know. What is published stays in the
> public history for good, even if it is later taken off the page. Your browser may keep this page's address in its
> own history; use a private window if you need to.

One more line on any form that offers credit: «نام مستعاری انتخاب کنید که جای دیگری از آن استفاده نکرده‌اید» /
"Choose a pen name you have not used anywhere else."

### 9.3 What this section cannot give, and who must

Serving the site from somewhere that is not a home; an address reachable through Tor; a reading of the threat model
by someone who knows Iranian security practice (a good first use of J18, an expert's hours); and the author's
signature on the threat model. Until then the Farsi door keeps "Is this safe for me?" open by default, and **no
journey that asks an at-risk person to write opens on the live site.**

---

## 10. Credit, in one place

| Kind of work | Public line | Where | Default for a receipt |
|---|---|---|---|
| Wording, typo | "Wording fixes: n, by m people", names on the version page | version page, profile | a reader |
| Error found | "Error found by" | Errors tab, fixing version, profile | a reader |
| Source | "Source found by" | reference, People list | a reader |
| Question | "Asked by a reader" | the Q&A entry | a reader |
| Answer, plain text | "Answer by", "Reviewed by" | under the answer | (needs a pen name) |
| Problem, idea | "Raised by", "Carried further by" | the item, for good | a reader |
| Reason in a discussion | pen name on the reason; "answered in the decision" | the thread, the decision | (needs a pen name) |
| Review | as the reviewer chose (named, unnamed, counted only) | the version reviewed | |
| Claim check, reproduction | "Checked by n", "Reproduced by" | the claim, the result | a reader |
| Writing, translation | CRediT roles; "Translation by" | contributor block, page history | a reader for one sentence |
| Code, design, data | Git authorship; roles on "Who made what" | the change, the release notes | (needs a pen name) |
| Moderation, maintaining | role by pen name; single decisions signed by role | "Who made what" | |
| Money, resources | as the giver chose | the public costs record | not listed |
| AI-assisted | the person's line plus "AI: model, checked by pen name" | wherever the person's line is | |

Rules: credit is offered, never forced. It is given for what was **accepted**; declined work earns no public line
and no public mark against the person. Credit does not make a person an author of a paper; the paper's authorship
rule does. A name can be removed later (the limit of section 9, rule 10).

---

## 11. How this fits the other designs

- **Items at scale and the collaboration layer** (`fable/scale`; only mocks existed when I read it): its item page
  has "Help with this problem", "Follow", a Discussion tab with an "off" state, People and History. J6, J7 and J8 use
  that page as their place. Contract I ask of it: the item page exposes one slot for actions, and each action is a
  link of the form `/contribute/?do=<kind>&on=<item address>`; "needs sources / needs views" on an item's path are
  the entry points of J3 and J8; the list's "Needs you" tab is where door tiles 3 and 4 land. I did not edit its files.
- **Accounts** (`fable/accounts`; Codex ACCOUNTS-01): one pen name per account, invitation code, passkey or
  password, profile. This design adds three things for it to carry: "Your contributions" with **Asked of you** on the
  account page; the claim of a receipt; rule 15 of section 9. No design document was on that branch yet.
- **Science through time** (`fable/timegraph`; nothing to read yet): "raised by" and "carried further by" (J6, J7)
  are the links a time view needs; they are kept on the record for good.
- **The writer** (contributor-path sections 6 and 7; WRITER-01 to 04; collab-gap): J5, J10 and J12 are its users.
  This design takes collab-gap's P0.2 (a co-writer grant without decision power) and P1.1 (one private inbox) as
  given and folds P1.1 into section 8.
- **CONTRIB-02**: its page stays; section 2 puts the router above its ladder. Its form "Ask to join" becomes one row
  of tile 6 and one kind of mechanism E.

---

## 12. Codex review: accepted / rejected, with reasons

**State.** Under the author's protocol Codex reviews this document; that review had not been written when I
finished, so this section answers the Codex evidence that exists: `contrib-matrix.md` (read at 103 lines, while Codex was still writing it: the grid of 28 goals by 10 roles, walks
01 to 28 and "What actually reaches the author"; its ranked tasks were not yet in the file),
`collab-gap.md` and `ux-codex-review.md`. When Codex's review of this file arrives, its points are answered here in
the same form. My critique of the matrix is in `osos-coordination/ux-fable-on-codex.md`.

### 12.1 The matrix

| Matrix finding | Verdict | What changed here, or why not |
|---|---|---|
| The headline: "the most important missing step is the return trip": what was received, who saw it, what changed, where the decision is | **Accepted; it is the spine** | Section 1 (one status line), 3.3 and 3.4 (receipt, status), and P0 is ordered so the return trip exists before the door points at any form |
| Row 28: withdraw, remove a name, appeal are **broken** for every role: promised, not possible | **Accepted** | New journey J20; "second look" in 8.4; CJ-02 carries take-back; CJ-07 fixes the promise on the page now |
| Row 05: "Challenge this claim" and "Report an error" go to the general guide and lose the target | **Accepted** (and confirmed live with scripts on) | J9a; the rule that every in-context action is `?do=&on=` with the place filled (2.3); a test in CJ-03 that no in-context link lands without its target |
| Walk 08: a problem can be queued on preview and cannot be approved; a second older path exists | **Accepted** | J6 state corrected; CJ-11b |
| Walk 04: a source given as review evidence is never written into the bibliography | **Accepted** | J3: accepting writes and cites the entry; test in CJ-12 |
| Walk 06: the FAQ remark has no sender and no way to follow an answer | **Accepted** | J4 uses the receipt; grouped answers reach every asker |
| Walk 07: no way to draft an answer; "answer" in the code means the owner's disposition | **Accepted** | J5; the word "answer" on pages means a reader-facing answer only; the owner's act is called "decision" |
| Walk 02: accepted wording earns a Git trailer and "no guaranteed profile entry" | **Accepted** | Section 10 and CJ-10: the profile is built from accepted rows |
| Seven days in the guide, three in the open-writing settings; neither measured | **Accepted** | One setting, and a measured floor (section 1) |
| Walk 12: no whole review, no point-by-point outcome, no acknowledgement tied to a version | **Accepted** | J9, CJ-17 |
| Walk 14: proposal approval exists; no repository is created from it | **Accepted in part** | J11 keeps creation by the author's hand on purpose: a project is a commitment to host and keep, not an automatic result of a form. What is added is the conversation and the outcome |
| Rows 15 to 17: translation as three goals (interface, Q&A, summaries) | **Accepted in part** | One journey (J12) with one sentence view serves all three; the *inbox* separates them by scope. Three forms for one act would be three things to learn |
| Row 11: "discuss one passage" as its own goal | **Accepted** | It is the invited, working core of J8 and J9; I name it in J9's state instead of adding a journey |
| Row 26: supervised AI draft works for an invited person; accepted Git metadata can carry AI help; the model is optional; a separate assistant inbox and draft-only access are missing | **Accepted**, with one disagreement on the letter | It corrected my first draft, which said there was no label at all. I still would not mark the row as working: with the model optional and the tick the sender's choice, the row rests on honesty alone. J19 makes the model required when the tick is set and shows the mark on the inbox row (CJ-04) |
| "What reaches the author": the review tool can approve ideas and proposals and omits problem, reason, "me too" and report; a join decision sends no invitation; the appeal handler for reader reports is a stub | **Accepted** | CJ-11b widened to all four kinds; J20 and CJ-10 for the second look; CJ-05 requires that deciding "invite" on a join request produces the invitation, not a note to self |
| Walk 25: the existing kind `offer` is a *public* offer of work after moderation, with a warning not to put contact details in it | **Accepted** | My private kind for money and resources is named `support`, so the two cannot be confused (J18) |
| Reader reports accept a source title and refuse links | **Rejected for J3** | A source without its address cannot be checked in a minute. Links are allowed in the *source* field only, pass the link scan, and are never shown publicly before a person has opened them. Settled by: the share of accepted sources that needed a second exchange to locate |
| Rows 24 and 25: money and other resources as two goals | **Accepted** | One form with kinds (J18), money absent until the author picks a channel |
| The role columns (Farsi reader, researcher, student, developer, …) | **Rejected as the axis** | In all 27 goals open to a visitor, the eight visitor columns carry the same letter (I counted): the grid shows that *role does not change what is possible*; identity level and language do. Section 5 uses level and switch. Roles matter for the **first step** (section 6), which the matrix does not have |
| Times "in minutes" per walk | **Accepted as planning numbers only** | The matrix says they are estimates; I use them nowhere as evidence. Section 6's times are the same kind of guess and say so |

### 12.2 Earlier Codex findings

| Codex finding (file) | Verdict | What I did |
|---|---|---|
| No combined review queue; join requests have their own inbox (collab-gap) | **Accepted** | Section 8: one inbox as an index over the stores |
| A cursor today requires author powers; separate co-writing from deciding (collab-gap P0.2) | **Accepted** | J10, CJ-16 |
| Outcomes are not durable: no unread queue, no delivery (collab-gap P1.2) | **Accepted** | Status page and "Your contributions" hold every outcome until read |
| @mention with a recipient picker (collab-gap P1.4) | **Rejected for now** | A picker lists who is in a project, which leaks membership. "Asked of you" (section 7) covers the need from the maintainer's side. Settled by: do invited co-writers ask for it in the first pilot? |
| Labels and a single assignee (collab-gap P1.7) | **Accepted in part** | Assign to a person or a scope: yes (8.4). Free labels: no; lanes and kinds sort, and free labels are a second vocabulary in two languages. Revisit at 500 open rows |
| Optional outside notification behind a switch (collab-gap P2.4) | **Accepted as P2, off** | Section 7; never the text; not on the Farsi door before the threat model is signed |
| Independent project forks (collab-gap P2.3) | **Left to the author** | J11; default off |
| The paragraph panel had no opener on desktop (ux-codex-review) | **Accepted** | Every in-context action must have a visible opener at 375 and 1366: acceptance test of CJ-03 and CJ-04 |

---

## 13. Build plan

Each task is sized for one Codex run, touches a stated set of paths, and ships **switched off** unless it is
read-only. "Indep." marks tasks that do not wait for the matrix review.

### P0: the spine (a contribution can go in, be decided, and come back)

| Id | Task | Acceptance tests |
|---|---|---|
| CJ-01 (indep.) | **The contribution record and index.** `tools/contrib_index.py` reads the private queue, join requests, reader reports and the editor's pending proposals into rows with the eight fields; private output only, never in a public build | Fixture with one row per store gives four rows with all fields; a WLF row keeps its denial; the public build tree contains no index file; run twice gives identical output |
| CJ-02 (indep.) | **Status vocabulary and the status page.** The eight states in `site/contribute.yml` (en, fa); `/contribute/status/` reads a receipt code; works with scripts off | Each state renders in en and fa at 375 and 1366 with no sideways scroll; unknown code shows `status.unknown`; a late row shows `status.late`; form post works with JavaScript disabled; nothing written to cookies or storage unless "remember" is ticked |
| CJ-03 | **The door as a router.** Six tiles and their rows above the existing ladder on `/{en,fa}/contribute/`, from yml; `?do=&on=` deep links; state chips read the real switches | Every row reaches a form, a place or an honest "off" line in two clicks; no row is a dead control; with every switch off the page has zero buttons that post; Farsi door marks English-only rows; keyboard pass; tiles are links without scripts; every in-context link (paper paragraph, question page, item) arrives with its target filled, none at the bare guide |
| CJ-04 | **The note form (mechanism A)** for kinds error, wording, source, unclear, fault, on the receipt flow of CONTRIB-02 section 4; duplicate line and "I saw this too" | Stored outside Git, mode 600; no address on disk; privacy scan refuses a handle-shaped string; second report on a paragraph attaches to the first; undo deletes; 2000-character limit; works with scripts off; switch off returns 403 and stores nothing; a tick "An AI helped write this" with the model name is stored and shown on the inbox row |
| CJ-05 | **The inbox, read and decide one at a time.** `/inbox/` for the author: lanes, grouping by exact target, the right pane per kind, decisions sent through each store's own function | 400 fixture rows render in under one second; fourteen same-target rows are one group and one decision reaches fourteen outcomes; a decline without a reason is refused; deciding "invite" on a join request creates the invitation and the sender's status shows it; an AI identity (`OSOS_MADE_BY` not person) cannot decide; not reachable signed out; absent from the public build |
| CJ-06 | **Outcome batches.** Outcomes become visible to senders at two fixed times a day; undo until then | A decision made after a batch is invisible on the status page until the next; undo before the batch leaves no trace for the sender; stored and shown dates are days |
| CJ-07 (indep.) | **Safety pass and broken promises.** Rules 2, 6, 11, 13 of section 9 checked against what is built; every page that promises removal, withdrawal or an answer time either says how today or stops promising (matrix row 28); one `answer_days` setting replaces the two numbers | A test proves no journey page requests another host; the open-writing token is no longer stored without a tick; the front web server's log format carries no client address for `/say`, or the finding is written up for the author; a test fails if any page prints a number of days that is not the setting; no page promises removal without a way to ask |

### P1: breadth

| Id | Task | Acceptance tests |
|---|---|---|
| CJ-08 | **Batch decisions and keyboard** (8.3) | Batch accept of wording makes one commit naming each proposer; batch decline offers only the allowed reasons and stops at 50; proposals, reviews and Safety rows cannot be selected for a batch |
| CJ-09 | **Maintainers** (8.4): scope, kinds, recommend then decide, digest, reopen | A Farsi maintainer sees no Private row and no row outside scope; first twenty are recommendations; a claim change on a paper routes to its author; a maintainer cannot decide their own row; every decision records its decider |
| CJ-10 | **"Your contributions"** on the account page, with Asked of you, claim of a receipt, and J20 (remove my name, ask for a second look, which also works from the status page with a code) | A second look reaches someone other than the first decider and its result shows beside the first decision; a removal request lists the pages changed; a claimed receipt shows the warning first and moves credit from "a reader" to the pen name; a request can be declined in one tap; nothing of another user is visible |
| CJ-11 | **Farsi questions** (J4, J5): ask with match suggestions, "unclear", grouped answers | Typing a question that exists offers it; one answer closes a group and every asker's status shows it; a question quoting an account is refused by the scan |
| CJ-11b | **Approval for every open kind** (J6, J8, J17): the review tool can decide kinds `problem`, `reason`, `metoo` and `report`, which it omits today; the older second path for problems is removed or redirected | A queued problem can be published, merged or declined; a reason and a "me too" can be published or declined with a code; a report can be closed as removed or kept; credit "raised by" is on the item; the old route answers with the new one; nothing changes on live while the switch is off |
| CJ-12 | **Check one claim and add a source** (J9a, J3) | The source form refuses an empty quote; "partly" and "no" arrive as filled error reports; a DOI lookup sends only the DOI; accepting a source writes the bibliography entry and the citation in one commit |
| CJ-13 | **Sentence translation view** (J12) | Source and Farsi side by side at 1366, stacked at 375; glossary line appears for a known term; a page's label changes to "reviewed by a person" only when every sentence was read |
| CJ-14 | **Patch upload and safe Git identity** (J13, rule 8) | An uploaded patch is applied in a scratch tree only; the resulting commit carries the pen name, a no-reply address and UTC accept time; a pushed commit with another author line is refused with instructions; "I'm taking this" lapses after 14 days |
| CJ-15 | **The meter and valves** (2.1, 8.5) | Counts only, no words; per-kind pause shows "Paused until" on the door; the promise shown equals max(7, measured median) |
| CJ-16 | **Co-writer grant** (J10; Codex collab-gap P0.2) | Two writers converge after reconnect; a co-writer cannot accept, publish, invite or rejoin after the grant ends; WLF denied |

### P2: depth

| Id | Task | Acceptance tests |
|---|---|---|
| CJ-17 | **Review sheet and public review report** (J9) | Each point has an authors' answer before a report can be published; the reviewer's choice of credit is honoured in three variants; nothing of a WLF review is public |
| CJ-18 | **Reproduction reports** (J16) | "Different" opens a public error in the author's words; a report with account-level rows is refused |
| CJ-19 | **Assistant draft tokens** (J19) | A token cannot send; a draft reaches the inbox only after the person's confirmation; limits count per person across tokens; rows carry the AI mark; an AI-marked identity cannot review, give a reason or moderate |
| CJ-20 | **Moderator role and report handling** (J17) | "Names a person" hides at once and is restorable; no number of other reports hides a text; removal of criticism of the decider's own work needs a second person |
| CJ-21 | **Offers form** (J18), money row absent until a channel is chosen | Offers are private rows that can never be published; the Farsi page shows the no-money line |
| CJ-22 | **Design findings and journey tests** (J14); upload with hidden data removed | An image with location data comes out without it; a file that cannot be cleaned is refused |
| CJ-23 | **Outside notification adapter**, off | As collab-gap P2.4; never on the Farsi door before the threat model is signed |

Order inside P0: CJ-01 and CJ-02 first (both independent and read-only), then CJ-04, CJ-05, CJ-06, with CJ-03 last so
the door never points at a form that does not exist. CJ-07 can run at any time.

---

## 14. Open questions for the author, each with the default I built on

1. **Is the door a router by intent, above the ladder?** Default: **yes** (section 2). The ladder stays below it.
2. **May the smallest acts need no account at all** (a receipt code), even after accounts exist? Default: **yes**:
   an account is the largest barrier to a first step and the largest trace for a person at risk.
3. **No e-mail notifications, at all, for now?** Default: **yes, none**; outcomes on the status page, the account
   page and feeds.
4. **May maintainers decide** (not only recommend) wording, translation and answers in their scope after twenty
   recommended rows? Default: **yes**, with your daily digest and seven days to reopen; claims in a paper always go
   to that paper's author.
5. **Money.** Default: **accept no money for now**; take offers of hosting, computing and expert time. Opening a
   payment channel is your decision because it can tie a legal identity to the project.
6. **Votes in discussions?** Default: **no**; reasons, "mine too" as a signal, and a written decision that answers
   each objection.
7. **AI assistants of contributors.** Default: **allowed only through a person's account, draft-only, labelled**, and
   barred from reviews, reasons and moderation. The alternative is to refuse them entirely, which cannot be enforced
   and would only remove the label.
8. **Code from people without an account: patch upload through the private box?** Default: **yes** (P1); and **no**
   intake through the GitHub mirror, which would be a second inbox and requires an identity tied to a phone or e-mail.
9. **A second look at a decline** (8.4, appeal): one request per contribution? Default: **yes**.
10. **Which journey opens first when you say yes to writing?** Default: **J2 on the open-science paper only**
    (error reports, receipts, no accounts), then J4 in Farsi once the threat model is signed.
