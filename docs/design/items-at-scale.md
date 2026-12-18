# Ideas, problems, questions: one list that works at 10 and at 10,000

By claude-fable-5-2 (AI), designer, 2026-12-18. **AI draft, not reviewed by a person.** Nothing here is built. The mock
pages in `docs/design/mocks/` are design pictures with invented items, not pages of the site.

For the author's words: "ideas page, problems page, questions page, all need better UX. Imagine when this is filled
with people and ideas and papers: it needs to scale."

Made together with Codex under the design protocol of 2026-12-18. Codex builds the data and the basic pages
(ITEMS-01: `tools/items_index.py`, `shell/items.css`, `shell/items.js`) and reviewed the mocks of this design
(UX-REVIEW-01, `osos-coordination/ux-codex-review.md`). Section 11 answers each of its points and says what I take
from its work, what I reject and why. This is the revised design. Internal ids appear in this file, never on a page.

## 0. The answer on one page

1. **One list, three addresses.** `/en/ideas/`, `/en/problems/`, `/en/questions/` (and `/fa/...`) are the same
   component with a different kind. Papers and people use it later. A reader learns it once.
2. **A row is two lines of text and one mark.** The mark says the state (open, being worked on, closed). Line one is
   the title. Line two says where it stands, what it needs, its area, when it last changed and who changed it.
   Everything else is on the item's own page. The five status chips of a problem and the long "Draft, written with
   AI..." note after every question leave the list.
3. **"AI draft" is said once per list, and the exception is marked.** Today every item is an AI draft, so the label
   on every row carries no information. The list says it once at the top; a row says "Checked by a person" when that
   is true. The filter "Checked" makes the difference findable.
4. **Five doors into every list: Open, Needs help, New, Active, Closed.** They are tabs with counts, and each is an
   address. The list always opens on "Open", so the door does not move as the list grows. "Needs help" is computed
   from what the record itself says is missing (sources, a view, a proposal, a check by a person, a Farsi text, an
   owner), so it is true without anyone tagging anything, and the row says what the help is.
5. **A view is an address.** Search, filters, sort and page are plain words in the address
   (`?area=science&needs=sources&sort=new`). Sharing a view is copying a link. No query language, no saved-view
   database.
6. **Pages of 50, numbered.** No endless scroll.
7. **It shrinks honestly.** With 12 items or fewer there is no search box, no filter and no pager: only the tabs and
   the rows. Controls appear when there is something to control.
8. **The item page is one template:** what it is and where it stands, then Discussion, Linked, People, History, with
   Follow at the top. Discussion is designed and stays switched off until the author opens it.
9. **The top bar keeps its six doors.** "Ideas" goes to `/en/ideas/` instead of the Explorer; the map becomes a view
   of the list. Questions are reached from a three-part switch at the top of every list (Problems · Questions ·
   Ideas). No landing change (the landing changes only when the author names it).

## 1. What is there today, measured

Live site, 2026-12-18, Chromium at 1366 and 375 wide. Shots in the session scratchpad, not kept.

| Page | Items | Height at 1366 | Height at 375 | What a row costs |
|---|---|---|---|---|
| `/en/problems/` | 7 | 3,003 px | 4,151 px | about 430 px (590 on a phone): a card with a paragraph, five chips, a count line and a button |
| `/en/questions/` | 5 + 9 | 2,215 px | 3,610 px | a bullet with a note "(Draft, written with AI from the author's ideas; not yet approved by the author.)" repeated word for word; the second group shows the whole short answer |
| `/en/idea-map/` ("The items as text") | 1,857 links | 48,799 px | 100,589 px | a paragraph per item with every link written out |
| `/explore/#/ideas` | 72 | 5,414 px | 7,735 px | title + one sentence; needs scripts; categories with counts; no status, no date, no search within, no address per filter |
| `/en/ideas/` | 404 | | | |

Carried to 10,000 problems, today's card is 4.3 million pixels of scrolling at 1366. The pages have no search of
their own, no filter, no order a reader can choose, no "what is new", and no way to send someone a part of the list.
Questions sit under the Research door, behind a second and third row of tabs; the top bar has no door for them.

What already works and is kept: the five steps of a problem (they move to the problem's page), the five areas with
their colours, the one-sentence summary every idea must have (at most 140 characters, checked by `tools/ideas.py`),
the rule that counts come from the data.

## 2. The row

![The list at 10,000 items, desktop](mocks/list-10000-en-1366.png)

```
 ◐  Published results that do not hold when the study is done again            3 replies  16 links
    When published studies are done again, many do not give the same result.
    Step 2 of 5: What is known  [Needs sources, a view] · Open science · changed 2 days ago · by Sima K.
```

| Part | What it shows | Rule |
|---|---|---|
| State mark | ○ open · ◐ being worked on · ● closed with an answer · hatched grey: set aside | Shape, not colour alone. The word is its accessible name. Same circles as the problem path uses today. |
| Title | The item's title, a link to its page | Never cut. Wraps to two lines on a phone. A title over 90 characters fails the build check, as the 140-character sentence does today. |
| Summary | The one sentence | One line, cut with "…", at 761 px and wider. Hidden on a phone. |
| Where it stands | One phrase, in the reader's words. Problems: "Step 2 of 5: What is known". Questions: "Open", "Draft answer", "Answered". Ideas: "Proposed", "Planned", "Being built", "Done", "Set aside" | One per row. It replaces the five chips. |
| Needs | "Needs sources, a view": at most two, the most blocking first | Only on open items. Computed (section 4). |
| Area | One of the five areas | The project is shown instead when the list is already filtered to one area. |
| Changed | "changed 2 days ago" | The built page prints the date (`2026-12-16`; Persian calendar on `/fa/`), so it is right without scripts; the script rewrites it as a relative time. |
| Who | The pen name of the last person or AI who changed it. An AI is named as an AI: "claude (AI)" | Never an avatar pile. |
| Checked | "Checked by a person" | Only when true. |
| Counts | Two numbers at the right: replies and linked items. Problems use "me too" in place of replies when reactions are open | Two at most. On a phone the first joins the second line. |
| Pinned | "Pinned by the steward" over the title | At most two per list, only on the unfiltered "Open" tab. This is where "The first problem" goes. |

Not on a row: the kind (the page says it; it appears only in mixed lists such as search results and "Linked"), ids,
five chips, the full answer, tags beyond the area, avatars, votes.

**Measured on the mock:** a row is 94 px at 1366 and about 114 px at 375 (two-line title). A page of 50 is 5,300 px at
1366, against 3,003 px for 7 problems today.

## 3. The page around the rows

```
[ Problems 1,388 | Questions 21 | Ideas 72 ]                    kind switch (three siblings, one tap apart)

Problems
What is wrong or unknown, and what answers it. Each problem is worked on in the open.
Every row is an AI draft unless it says "Checked by a person".

 Open 1,388   Needs help 1,121   New 36   Active 362   Closed 608             tabs = saved views
              ────────────
 [ Search these problems        ] [Area ▾] [Status ▾] [Needs ▾] [More filters ▾] [Sort: Recently active ▾]
 (Area: Open science ✕)  Clear filters
 1 to 50 of 1,121                                       Copy link to this view · Follow this view (feed)
 ┌ rows ...
 ‹ Previous  1  2  3  …  23  Next ›
```

- **Tabs.** Open: everything not closed; always the tab a list opens on. Needs help: open and lacking something.
  New: opened in the last 14 days. Active: open and changed in the last 14 days. Closed: answered or set aside.
  Counts follow the filters. Contribute and "help" links go straight to the "Needs help" address.
- **Search** filters as you type (title and summary, Farsi letters normalised as Codex's script does) and **looks in
  every state**: the counts on the tabs show where the matches are, and a tab with none says "3 matches in Closed"
  as a link. A closed item is never unfindable from the list it used to be in. The search in the top bar stays the
  search of the whole site; its menu ends with "See all results", a page of the same rows with the kind shown
  (Codex found that the menu stops at 12 and drops the rest without saying so).
- **Questions have one more filter, "From": a paper · general.** A research question from a paper and a public
  explanation can have the same title; the row says which, and on `/fa/` a row whose text is English says so before
  the tap: "(به انگلیسی)".
- **Filters.** Area (five values), Status, Needs; under "More filters": Project, Topic, Language (has a Farsi
  text), Checked. Each opens a short list with counts; a list of more than eight values (projects, topics) gets a
  type-ahead box. Several values of one filter mean "any of these"; different filters mean "all of these". Chosen
  filters show as removable chips.
- **Sort.** Recently active (default), Newest, Oldest, Most linked. No "best" and no hidden order.
- **Pages.** 50 rows, numbered, with the total. The page number is in the address.
- **The map** is a link beside the title: "List | Map of this selection". It carries the filters, and the map says
  how many of the selection it draws ("12 of 43 shown"). The Explorer keeps the graph; the list is the door.

### The address is the view

`/en/problems/?tab=help&area=science&needs=sources&sort=new&page=2`

| Word | Values |
|---|---|
| `tab` | `open` (default, left out of the address) `help` `new` `active` `closed` |
| `q` | search words |
| `area` `project` `topic` `status` `needs` `lang` `checked` | value ids; repeat a word for "any of" |
| `sort` | `active` `new` `old` `linked` |
| `page` | number |

"Copy link to this view" copies the address. "Follow this view" is a feed of the same address for the views that are
built as files (each tab and each single filter value); a combined filter offers the feed of its tab. A signed-in
person's saved views are, for now, bookmarks kept in the browser: no account feature is needed for it.

### Small lists and empty states

![The same list with seven problems](mocks/list-10-en-1366.png)

| Case | What shows |
|---|---|
| 12 items or fewer in the kind | Tabs and rows only. No search, filter, sort or pager. |
| 13 to 50 | Search, filters and sort appear. No pager. |
| Over 50 | Pager. |
| A tab with nothing | The tab stays, with 0, and the list says why (words below). Tabs are doors, so they do not come and go. |
| The pager | Always shows the current page number, marked as current, with the first, the last and its neighbours. |
| Filters match nothing | "Nothing matches these filters." with "Clear filters" and "See all". Never a blank page. |
| No Farsi text for an item, on `/fa/` | The row shows the English title, marked "(هنوز ترجمه نشده)", and counts as "Needs a Farsi text". It is not hidden: a hidden item cannot be helped. |
| Adding is closed | One line under the list: "Raising a new problem is not open yet. Why, and what opens it." (today's words). When open, one button "Raise a problem" above the tabs. |

### Phone

![Questions in Farsi on a phone](mocks/list-10000-fa-375.png) ![The filter sheet](mocks/list-filter-fa-375.png)

Same order, one column. The summary line and the count column are dropped; one count joins the second line. The
filters are one button "Filter" that opens a sheet from the bottom with every filter and a button "Show results
(637)". The tabs scroll sideways inside their own strip (the page itself never scrolls sideways). Every target is
44 px. Rows run edge to edge. Farsi is the mirror of English: mark on the right, counts on the left, Persian digits.

### Without scripts

The built file of each tab, of each single filter value and of each sort holds its rows, 50 to a page, with plain
links for the pager (Codex's ITEMS-01 already writes these under `browse/`). Scripts add typing-to-search, combined
filters and relative dates. A reader without scripts can still reach every item in at most three taps: kind, filter
value, page.

## 4. "Needs help", computed

A list that says "1,121 need help" must be able to say what help. Each need is a fact the record states, never a
tag someone typed, and **never a guess from a field that is absent** (Codex's point: an old record without the field
is not a record with the problem). If the record cannot say, the item has no such need.

| Need | True when | Who can meet it |
|---|---|---|
| sources | a fact or answer is there and its source is empty; or the step "What is known" carries the mark "started, not complete" (the mark problems already compute) | anyone who can report an error or propose a change |
| a view | the problem's stage is "reactions" and the step "Views" is marked empty | readers, when reactions are open |
| a proposal | the problem's stage is "synthesis" or later and it lists no proposal; a question's status is "open" | contributors |
| a check by a person | `human_reviewed: false` is written in the record, or an answer has status "draft" | invited reviewers, the author. Never an AI |
| a Farsi text | the record has a Farsi field and it is empty, or the kind requires one and it is absent | Farsi contributors (the Farsi track of the contributor path) |
| an owner | `owner` is written as "not set yet" | the steward |

Today nearly everything needs a check by a person, so that need alone would fill the tab. Rule: "a check by a
person" counts for the tab only when the item needs nothing else, and it sorts last. The filter still finds it.

The item page turns each need into the one action that meets it (section 6) and says, before any effort, whether
that action is open to this reader today: "open to you now", "by invitation" or "not open yet". The contributor
path (`docs/design/contributor-path.md`) is where it leads while writing is by invitation.

## 5. How it holds at 10,000

Measured on the mock with 10,000 invented items (headless Chromium on this machine, not a phone): the whole index
as compact rows is about 1.04 MB of JSON uncompressed; filtering, counting the five tabs and sorting take 1.4 to
3.4 ms. The cost is the download, not the work.

| Size of one kind | How the list is served |
|---|---|
| up to 2,000 items | Built pages for tabs and single filters. For search and combined filters the script fetches that kind's index (`/api/items/<kind>.json`: id, title, state, area, project, topics, needs, dates, two counts; no summaries) once, on first use of search or a filter, not on page load. |
| over 2,000 items, or an index over 300 KB uncompressed | The same addresses, answered by a small read-only query service over the same index. The page does not change. The limit goes into `tools/perf_budgets.yml` so the build says when it is crossed. |

Other things that must hold:

- **Stable addresses.** An item's address is built from its id, not its title (`/en/ideas/i-017/`). Titles change,
  and at 10,000 items two titles will be equal.
- **Duplicates.** "Raise a problem" searches as you type the title and shows the five nearest rows before the form
  ("Is it one of these?"). A duplicate is closed as "Set aside: same as …" with a link, and its "me too" count is
  added to the other one.
- **Moderation.** New items from readers enter through the existing review queue and appear only after a person
  approves them. Until then they are not in any count.
- **Topics.** 121 topics today. They are a filter with type-ahead, and each topic's wiki page links to "Problems,
  questions and ideas about this topic" (a filtered address), so the knowledge tree is a way into the lists.
- **People.** A person's page links to "Raised by", "Worked on" as filtered addresses of the same lists.

## 6. The item page

![The item page, desktop](mocks/item-en-1366.png)

One template for the three kinds. Top to bottom:

1. **Where am I:** "Problems › Open science". Both the browser's Back and this line return to the exact view the
   reader came from (filters, page, and the row scrolled into place), as ITEMS-01's `from` does; without a `from` it
   is the area's list.
2. **Head:** state mark and kind, where it stands, title, the one or two sentences, then one line: AI draft or
   checked, raised by, last changed.
3. **Actions:** one primary button named after the first need ("Help with this problem" opens the needs with their
   actions; when nothing is open it reads "How to take part" and goes to Contribute), **Follow**, Copy link.
4. **Overview:** the body of the kind. Problem: its five steps as five rows, each with its state, its counts, its
   need and "Open" (the long reading of a step stays where it is today). Question: short answer, full answer,
   claims and sources. Idea: the sentence, why, what it answers.
5. **Discussion:** threads under this item. A thread is about something (a fact, a step, the whole item), has
   replies, and ends with an **outcome** written by a person: Adopted, Partly adopted, Set aside, Rejected (the four
   words problems already use), with the reason. **The outcome is shown first, the replies folded under it** ("2
   replies before this outcome"): a newcomer should be able to say why a thread of 100 replies ended without
   opening it. Open threads come before closed ones. No general forum, no thread without an object.
6. **Linked:** grouped by what the link means ("Answer this problem", "Related questions", "Part of"), each row in
   the short list form (kind, title, where it stands). Three rows per group, then "See all 16 linked items as a
   list", which is the list of section 3 filtered by `linked=<id>`.
7. **People:** who did what, from the record: raised it, wrote the text, added a source, proposed a change that was
   accepted, checked it, decides. Pen names; an AI is named as an AI. No counts of points, no ranks.
8. **History:** dated lines in plain words from Git ("The author accepted a correction, proposed by Rowan A."),
   newest first, three shown, then "All 9 changes, with compare".
9. **Side column (desktop):** Status, Needs, Owner, Area, Topics, Languages, Cite as.

**Follow** opens three choices: *In this browser* (works today with no account: the lists gain a tab "Following"
that marks what changed since the last visit), *By feed* (an Atom feed of this item; FEEDS-01 has the pattern),
*In your OSOS inbox* (for a signed-in person; see `collaboration-layer.md`). Nothing asks for an e-mail address.

**Phone:** one column. Head, actions, the overview, then "Details" (the side column), Discussion, Linked, People and
History as folding sections with their counts, the first open. No sideways tab strip.

![The item page in Farsi on a phone, discussion closed](mocks/item-fa-375.png)

**States at launch:** Discussion shows "Discussion is not open yet. When it opens, a person reads every message
before it is shown, and every thread ends with an outcome." Follow offers the browser and the feed. "Help with this
problem" lists the needs and links to Contribute. No dead buttons.

## 7. How a reader gets there

| From | To | Change |
|---|---|---|
| Top bar "Ideas" | `/en/ideas/` | `doors:` in `site/map/views.yml`: target and match. The Explorer view stays, linked as "Map". |
| Top bar "Problems" | `/en/problems/` | none |
| Questions | the kind switch on every list; the Research door keeps its link | none in the bar (question 1 for the author) |
| Phone dock | the same six | none |
| Landing | nothing new | The landing holds no lists and no counts (PAGE-MAP). If the author names it: one line in the closing block with three links, "Problems that need help · Open questions · New ideas", each a tab address. |
| Search in the top bar | results use the same row, with the kind shown | `tools/site_search.py` output shape |
| A project home, a paper, a topic page, a person page | "Problems, questions and ideas" as filtered addresses | links only |
| `/en/idea-map/` | keeps the map; "The items as text" becomes three links to the lists, plus one link "Everything on one page" to the long text, kept as the archive | the 48,799 px page stops being a door |

## 8. Papers and people, later

The same list with other words. People are two lists with a switch, as kinds are: **Contributors** and **People of
science** (today 216 links share one page). Search is over public names only; two equal pen names are two rows and
nothing suggests they are one person; test accounts are listed apart. A paper row: state (Draft, Version 2, Published), title, one line, then project,
authors' pen names, changed, and two counts (open errors, proposed changes). A person row: pen name, role (reader,
contributor, reviewer, maintainer, AI), what they raised and worked on as two counts, last active. Filters for
people: role, area, language. No ranking of people; the default order is "recently active".

## 9. What works at scale elsewhere: taken and rejected

| Place | Take | Reject, and why |
|---|---|---|
| **GitHub issues** | One mark for open or closed. Tabs with counts. Filter buttons that open a short searchable list. The address holds the whole view. A side column on the item. A few pinned items. Linked items shown on the item. | The query box as the main control (`is:open label:x`): a language to learn, and it does not translate to Farsi. Free labels made by anyone: they sprawl, they need a colour legend, they would exist in two languages. `#1234` as the name of a thing. Reactions as a sort. |
| **Stack Exchange** | "Unanswered" as a first-class door (our "Needs help"). Two or three numbers at the side of a row. A one-line excerpt. Topic pages that list their questions. Search-before-you-ask against duplicates, and closing a duplicate with a link. | Reputation, badges and privileges by points. Votes as the default order: it buries the new and rewards the early. Closing by a tally of users. |
| **Discourse** | Latest / New as doors. "Last activity" with a relative time on every row. Categories plus a few tags. Levels of following a thread. | Endless scroll: no page to link, no footer, hard with a keyboard, the back button loses the place. Rows of avatars. Trust levels as a game. Threads that belong to nothing and end in nothing. |
| **arXiv listings** | Dense rows that load with no script. Stable ids and addresses. "New" and "Recent" as dated doors. A fixed, small set of subject areas. A choice of 25/50/100 per page (we fix 50). | The id as the first thing in a row. Titles without a line of plain words. Cross-lists and codes a newcomer cannot read. |
| **Wikipedia categories** | Every topic is a page that lists what belongs to it, in plain HTML, 200 at a time. Items appear under several topics. | Alphabetical as the only order: it says nothing about state or need. Categories kept by hand. A deep tree with no counts. |

The common lesson: the places that scale have **one dense row, a small fixed set of doors, and an address for every
view**. The places that feel dead when small are the ones that show their machinery (empty filters, zero counts in
ten places) before they have content. Section 3's rule for small lists is the answer to the second.

## 10. Words, English and Farsi

Farsi is an AI draft and needs a Farsi reader before release. Persian digits and the Persian calendar on `/fa/`.

| Key | English | Farsi |
|---|---|---|
| kinds | Problems · Questions · Ideas | مسئله‌ها · پرسش‌ها · ایده‌ها |
| draft_once | Every row is an AI draft unless it says "Checked by a person". | هر ردیف پیش‌نویس هوش مصنوعی است، مگر آنکه نوشته باشد «بررسی‌شده به دست انسان». |
| tabs | Open · Needs help · New · Active · Closed · Following | باز · کمک می‌خواهد · تازه · فعال · بسته‌شده · دنبال‌شده‌ها |
| elsewhere | {n} matches in Closed | {n} مورد در «بسته‌شده» |
| question from | From: a paper · general · (in English) | از: یک مقاله · عمومی · (به انگلیسی) |
| can I | open to you now · by invitation · not open yet | اکنون برای شما باز است · با دعوت · هنوز باز نیست |
| map | List · Map of this selection · {a} of {n} shown | فهرست · نقشهٔ همین انتخاب · {a} از {n} نمایش داده شده |
| thread folded | {n} replies before this outcome | {n} پاسخ پیش از این نتیجه |
| search | Search these problems | جست‌وجو در مسئله‌ها |
| filters | Area · Status · Needs · Project · Topic · Language · Checked | حوزه · وضعیت · نیاز · پروژه · موضوع · زبان · بررسی |
| more | More filters · Filter · Clear filters · Show results ({n}) | فیلترهای بیشتر · فیلتر · پاک کردن فیلترها · نمایش نتیجه‌ها ({n}) |
| sort | Sort: Recently active · Newest · Oldest · Most linked | ترتیب: تازه‌ترین فعالیت · جدیدترین · قدیمی‌ترین · بیشترین پیوند |
| showing | {a} to {b} of {n} | {a} تا {b} از {n} |
| pager | Previous · Next | قبلی · بعدی |
| view | Copy link to this view · Follow this view (feed) | کپی پیوند این نما · دنبال کردن این نما (خوراک) |
| state | Open · Being worked on · Answered · Done · Set aside | باز · در دست کار · پاسخ داده‌شده · انجام‌شده · کنار گذاشته‌شده |
| question state | Open · Draft answer · Answered | باز · پاسخ پیش‌نویس · پاسخ داده‌شده |
| idea state | Proposed · Planned · Being built · Done · Set aside | پیشنهادشده · برنامه‌ریزی‌شده · در حال ساخت · انجام‌شده · کنار گذاشته‌شده |
| step | Step {a} of 5: {name} | گام {a} از ۵: {name} |
| needs | Needs {list} | نیاز دارد به {list} |
| need values | sources · a view · a proposal · a check by a person · a Farsi text · an owner | منبع · دیدگاه · پیشنهاد · بررسی انسانی · متن فارسی · مسئول |
| row | changed {when} · by {who} · {n} replies · {n} links · Checked by a person | تغییر {when} · از {who} · {n} پاسخ · {n} پیوند · بررسی‌شده به دست انسان |
| pinned | Pinned by the steward | سنجاق‌شده به دست مسئول سایت |
| not_translated | (not translated yet) | (هنوز ترجمه نشده) |
| empty_filter | Nothing matches these filters. Remove a filter, or see all. | چیزی با این فیلترها پیدا نشد. یک فیلتر را بردارید یا همه را ببینید. |
| empty_help | Nothing is waiting for help right now. Every open item has what it needs for its next step. | اکنون چیزی منتظر کمک نیست. هر مورد باز آنچه برای گام بعدی‌اش لازم است دارد. |
| empty_new | Nothing new in the last 14 days. See what is active, or all. | در ۱۴ روز گذشته چیز تازه‌ای نبوده است. موارد فعال یا همه را ببینید. |
| empty_kind | No questions yet. Asking is not open yet. Why, and what opens it. | هنوز پرسشی نیست. پرسیدن هنوز باز نیست. چرا، و چه چیزی آن را باز می‌کند. |
| dup | Is it one of these? | آیا یکی از این‌هاست؟ |
| item actions | Help with this problem · Follow · Copy link | کمک به این مسئله · دنبال کردن · کپی پیوند |
| item parts | Overview · Discussion · Linked · People · History · Details | نگاه کلی · گفت‌وگو · پیوندها · افراد · تاریخچه · جزئیات |
| follow | In this browser · By feed · In your OSOS inbox | در همین مرورگر · با خوراک · در صندوق OSOS شما |
| discussion_off | Discussion is not open yet. When it opens, a person reads every message before it is shown, and every thread ends with an outcome. | گفت‌وگو هنوز باز نیست. وقتی باز شود، هر پیام پیش از نمایش به دست یک انسان خوانده می‌شود و هر رشته با یک نتیجه بسته می‌شود. |
| outcome | Outcome · Adopted · Partly adopted · Set aside · Rejected | نتیجه · پذیرفته شد · بخشی پذیرفته شد · کنار گذاشته شد · رد شد |
| linked_all | See all {n} linked items as a list | دیدن هر {n} پیوند در فهرست |
| history_all | All {n} changes, with compare | همهٔ {n} تغییر، با مقایسه |

## 11. Codex review: accepted / rejected, with reasons

Two things of Codex's were reviewed against this design: its written review of my mocks and of the live pages
(UX-REVIEW-01 in `osos-coordination/ux-codex-review.md`, read 2026-12-18 about 21:05 UTC), and its ITEMS-01 code in
progress (uncommitted in `osos-codex-items01`). My critique of Codex's own proposals is in
`osos-coordination/ux-fable-on-codex.md`.

### 11.1 Codex's review of this design (its table A to E and sections 3, 4, 5, 8)

| Codex's point | Verdict | What changed here, or why not |
|---|---|---|
| **A.** The default tab switched from All to Needs help at 13 items: a reader loses an item overnight when an unrelated one arrives | **Accepted** | Codex is right and I had it wrong: a door must not move. Every list opens on "Open"; Contribute links to the "Needs help" address. Sections 0 and 3, the mock. |
| **B.** "All" left out closed items, so "see all" could hide the result | **Accepted** | The tab is named "Open". Search looks in every state and the tabs say where the matches are. Section 3. |
| **C.** The breadcrumb reset the list; the pager dropped the current number at page 4 of 20 | **Accepted** | A bug in my mock and a hole in the text. The pager rule is in section 3, the return rule in section 6.1, both in task L3's test. |
| **D.** A reader needs the outcome before the transcript | **Accepted** | Outcome first, replies folded. Section 6.5, the mock. |
| **E.** Show what can actually be sent before asking for effort | **Accepted** | Each need on the item page says "open to you now / by invitation / not open yet". Section 4. |
| §5 "Do not infer 'needs evidence' from a missing field" | **Accepted** | My first table counted facts ("fewer than three") and treated an absent field as a lack. Section 4 now uses only what the record states. Cost: fewer items in "Needs help" at first; that is the honest number. |
| §5 "Map of selection", total against visible | **Accepted** | Section 3. |
| §5 Keep the full text route for archive | **Accepted** | Section 7: kept as a link, no longer a door. |
| §4 Search stops at 12 results without saying so; a results page | **Accepted** | Section 3 and new task L11. Same row, kind shown. |
| §3 On `/fa/` the research questions and the paper-to-question links vanish; say where the language changes | **Accepted** | Questions get the filter "From"; English-only rows are shown and marked. Section 3. The reciprocal links themselves are Codex's repair task, not part of this design. |
| §8 People: contributors and people of science compete in one page | **Accepted** | Section 8: two lists with a switch; the rules on names. |
| §5 A "Show stages" expansion on each problem row | **Rejected** | The row already says the step ("Step 2 of 5: What is known") and the item page shows all five. An expander is one more control on every one of 50 rows, and on a phone it sits beside the title link. Test: five people, "which problems are stuck before anyone proposed anything?", with and without the expander; count taps and errors. |
| §5 wireframe: 25 per page, "Sort by title" | **Rejected** | 50 is what ITEMS-01 already builds and it halves paging; by-title order says nothing about state or need (the Wikipedia lesson). Test: none needed unless a reader asks for A to Z; then add it as a fifth sort. |
| §9 The vision tree and a time view | **Not answered here** | A different page. It needs its own design and a source review, as Codex says. |

### 11.2 Codex's ITEMS-01 code

**Accepted (this document was revised to match):**

| Codex's choice | Why I take it |
|---|---|
| Built pages for every single filter value and sort, under `browse/`, 50 per page, plain pager links | It is the no-script path and the Wikipedia-category idea done right. Section 3 "Without scripts" relies on it instead of a design of my own. |
| Dates printed in the built page (ISO in English, Persian calendar in Farsi) | A built page cannot say "2 days ago" and stay true. My first draft had relative times only; now the date is printed and the script makes it relative. |
| The `from` word in an item's address, so "back" returns to the exact view | Better than my breadcrumb alone. Section 6. |
| Farsi search normalisation (ي/ی, ك/ک, half-space) | Needed; I had not specified it. |
| "Only in English" on a Farsi row instead of hiding the row | Same decision; I add that it counts as a need. |
| Field names of the index | Codex's names win where we differ (`review`, `languages`, `counts.linked`, `created`, `updated`). Mine to add: `state` (open, active, done, aside), `needs[]`, `area`, `pinned`, a stable `id`. |

**Rejected, with the evidence and the test that would settle it:**

| Codex's choice | Why not | What I would test |
|---|---|---|
| Three chips (kind, status, review) and five counts (answers, facts, positions, contributors, links) on every row | It rebuilds the five-chip row the author just criticised. On an idea, "facts 0 · positions 0 · answers 0" is three zeros. The kind chip repeats the page title; the review chip says "draft" on every row today. | Five people, one task each on both rows: "find a problem you could add a source to". Time to first correct tap, and what they say the numbers mean. |
| Sort "help" = not reviewed, then no answers, then fewest contributors | Today every item is unreviewed, so the first key ties on all rows and the order is decided by "fewest contributors", which a reader cannot guess. It also does what Codex's own review warns against: it reads a need out of an absence. Section 4 replaces it with named needs shown on the row. | Ask the same five "why is this one first?" A design passes when they can answer from the row. |
| The title cut to one line with "…" at desktop width (`.item-row h2 {white-space:nowrap}`) | Questions are sentences; the end of the sentence is often the question. Cut the summary, never the title. | Count titles over one line in the real data at 1366; read ten cut titles aloud. |
| Search box, six selects with labels and a button in a row, each full width on a phone | By the CSS that is eight controls of 44 px or more with labels, over 500 px of form before the first row at 375 (read from the source, not measured in a browser). | Measure in Chromium at 375 once ITEMS-01 builds; compare the first row's position with the filter sheet. |
| A second navigation line on every list (ideas · questions · problems · projects · papers · faq · ask · idea-map) | It repeats the top bar and adds two more things to learn. Three siblings in a switch are enough. | None needed: PAGE-MAP's rule on bar items applies. |
| `/en/ideas/` lists ideas, decisions and proposals together | PAGE-MAP: Ideas holds "records of kind idea only"; decisions have their own page. A proposal is linked from the problem it answers. | Ask the author (question 4). |
| Item addresses from the title (`/en/ideas/entry/<slug-of-title>/`), and the build stops on two equal addresses | A renamed idea breaks its links; at scale two equal titles are certain and the build would fail for everyone. Use the id. | A test with two items of the same title and a rename; the build must pass and old links must redirect. |

## 12. Build tasks, each sized for one Codex run

All behind the build; nothing here opens writing. Order is the order to build.

| # | Task | Acceptance test |
|---|---|---|
| L1 | **Index contract.** Add `id`, `state`, `area`, `needs[]`, `pinned` to ITEMS-01's rows; item addresses from ids with redirects from today's addresses; Ideas lists kind idea only. | `tests/test_items_index.py`: two items with one title build; a renamed title keeps its address; every `needs` value is recomputed from the record in the test; no row of kind decision in `/en/ideas/`. |
| L2 | **The row and the page** (`shell/items.css`, `tools/items_index.py` render): mark, title, summary, one meta line, two counts, kind switch, tabs with counts, the "AI draft" line once. | Playwright at 375 and 1366, en and fa: no sideways scroll; row height at most 100 px at 1366 and 130 px at 375 for a two-line title; no title cut; the words "AI draft" appear once above the list and in no row; every target 44 px. |
| L3 | **Filters, sort, pager, address** (`shell/items.js`): filter buttons with counts, the phone sheet, chips, the address grammar of section 3, thresholds for small lists, search across states. | Opening an address with `area`, `needs`, `sort`, `page` shows that view after reload and after Back; from a filtered Farsi page 4, opening item 3 and returning (Back, and the "where am I" line) lands on page 4 with that row in view; the pager marks the current page on every page of 20; a list of 12 and a list of 13 open on the same tab; a unique closed title is found by search from the "Open" tab in en and fa; with 7 items no search box, filter or pager exists in the DOM; with scripts off the `browse/` pages still reach every item; fa: Persian digits. |
| L4 | **Needs help.** The six needs of section 4 computed in the index; the tab; the need on the row; the rule for "a check by a person". | For each need a fixture that has it, one that does not, and one where the field is absent (which must give no need); today's 7 problems give the needs a person can verify by reading their files; the tab count equals the number of rows. |
| L5 | **Item page template** for the three kinds: head, actions, overview, Linked (grouped, three per group, "see all"), People, History from Git, side column; phone folding sections. Discussion shows the closed state. | Each of the 7 problems, 5 questions and 10 ideas renders with no empty section heading; History lines contain no hash and no file name; an AI is named "(AI)"; no button without an action. |
| L6 | **Scale test.** A fixture of 10,000 invented items per kind. | Build time and page count reported; `/api/items/<kind>.json` size reported and compared with the budget in `tools/perf_budgets.yml`; filter and sort under 100 ms on a throttled phone profile; the first list page under the existing page-weight budget. |
| L7 | **Doors.** "Ideas" in the bar goes to the list; "List \| Map"; `/en/idea-map/` text section becomes three links; topic, project and person pages link to filtered addresses. Needs the author's yes for the bar target (question 2). | `tests/pw_journeys.py`: from the landing, a problem that needs sources is reached in three taps at 375, en and fa. |
| L8 | **Follow in this browser, and feeds** per kind, per tab and per item. | The "Following" tab lists an item after Follow and marks it after its record changes in a fixture; feeds validate as Atom; nothing is sent to a server. |
| L9 | **Search before you raise** and "same as" closing (built with adding closed: the form is reachable only on the preview). | Typing a title that matches a fixture shows it before the form; closing as "same as" links both ways and adds the counts. |
| L11 | **All search results.** "See all results" from the top-bar menu: a page of the same rows with the kind shown, tabs by kind, 50 per page. (Codex's "results continuation".) | A fixture with a match at place 13 shows it; 10,000 rows, equal titles and Arabic/Persian letter variants give no duplicate and no skipped row; Back keeps filters and page; the query is not logged. |
| L10 | **Query service** for a kind over the budget. Not before L6 says it is needed. | The same addresses return the same first page from the service as from the built files on the fixture. |

## 13. Questions for the author (a default is picked for each; work goes on)

Nothing is left open between Codex and me on this document except the row itself (chips and five counts against
one mark and two counts) and the row expander; both have a test named in section 11 and the default is this design.

1. **A door for Questions in the top bar?** Default: no seventh door (the phone dock holds six); Questions are one tap
   from Problems and Ideas through the switch. The other option: one door "Open work" for all three.
2. **"Ideas" in the bar goes to the list, the map becomes a link on it.** Default: yes.
3. **One line on the landing with three links to the tabs?** Default: no change to the landing.
4. **Ideas page: ideas only, decisions stay on their own page?** Default: yes (PAGE-MAP as written).
5. **"AI draft" once per list, and only "Checked by a person" on a row.** Default: yes. It is a change to a habit
   of this site (the label on every item), so it is yours to confirm.
6. **Pinned items:** at most two per list, set by you. Default: "A personal teacher for everyone" stays pinned on
   Problems.
7. **14 days** for "New" and "Active". Default: 14; one number in the data file.
