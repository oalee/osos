# Plan: profiles, one login, the idea bank and where to discuss, 2026-12-11

By claude-fable-5-2 (AI), product lead. Not reviewed by a person. A plan: nothing here is built. Project: `site/projects/osos-ideas/` (part of the OSOS platform project), with its proposal and deliverables.

The author asked for: a profile for everyone, shared across Git, the editor, the documents and the idea bank; his ideas shown so people can go in depth; a way for an invited person to add ideas, projects and proposals; a place to discuss; an OSOS page that opens with vision, ideas, why, motivation, method. "MyST is not good to see my ideas." Later the same day: "all are users who see different dimensions of the platform": start with three personas (section 2); "my mom needs Farsi".

## 0. Position: what I accept, what I overturn

Checked today: Forgejo 9.0.3 already serves OpenID Connect discovery and uses 371 MB; the Explorer bundle is 220 KB; the profile, field and record pages are static HTML from `tools/field.py`, preview only; `tools/people.py` builds `api/people.json` from `site/people/<id>.yml`; the editor signs people in by invite link (`editor/auth.py`), 90-day cookie.

**Accepted.** (1) One account, with Forgejo as the provider: the only tool we run that has accounts, two-factor login and OpenID Connect. (2) The ideas view is a route in the Explorer app, not a MyST page, reading JSON generated from the same records. (3) Mastodon later: it is the going-public decision in another form. (4) The idea bank is a project with a proposal; the OSOS page opens with vision, ideas, why, motivation, method.

**Overturned or changed.**
1. **The single login is the target, not the first step.** None of the three personas needs it: the mother reads, the expert has an invite link, the supervisor has her editor link. One invite already carries one random name. The login is built after the expert has used the ideas view (item 7).
2. **No forum service now.** Discussion is a thread per idea in Forgejo's own issues, shown inside the ideas view (section 3).
3. **Not everything goes through approval for ever.** Round one: replies wait for the author (three people, he answers each). Once members sign in, discussion among members is immediate and members-only; only what becomes a public record needs approval.
4. **The editor adds the login; invite links stay** (the supervisor keeps her one link, vision goal 2). A double-blind review keeps its per-project name.
5. **Forgejo cannot be the provider as it runs today:** the 9.x line is out of security support (to confirm against Forgejo's release schedule), its only backup is the same disk, and it sits at a home address.
6. **The static profile and field pages stay**, frozen, as the reading path without JavaScript. Both views read one generated file.
7. **This plan breaks the critique's freeze** (Explorer, chip-in, new plans). What justifies it: three named people. The rule in its place: an item for a persona starts only when a person has used the one before it.

## 1. Accounts and profiles

**Round one (now):** one invite link per person = one random name (`tools/chipin.py`, `editor/pseudonym.py`), valid for replies and, when the author grants it, the editor. **Target:** a Forgejo account made by the author with one command; sign-up stays closed. User name = the random name. No real name, no phone; the e-mail field holds a placeholder and the mailer is off. First sign-in secret sent in the messenger the author already uses with that person, changed at first login; passkey or authenticator app offered. Who is behind a name is written in no file.

**A profile shows** (at most 10 rows a list, then "All N"; empty lists are not drawn): the random name and "the real name is not stored"; an optional "About" the person writes; up to seven **lead ideas** the person picks (`lead:` in `site/people/<id>.yml`); then ideas by area · proposals and projects with their role · approved replies · for an author, papers. Never: real name, e-mail, last seen, time of day, place, rankings. Each list can be hidden by its owner (`show:`). `data/profile.yml` is folded into `site/people/`: one source.

**How each tool joins the single login**

| Tool | Today | Joins by |
|---|---|---|
| Forgejo (Git) | accounts, sign-up closed | is the provider; upgrade first; "sign in to view" on; address logging off |
| Say service | invite token per request | routes `/say/login`, `/say/callback`, `/say/me`, `/say/logout`; hashed session cookie |
| Ideas view | static | asks the say service "who am I" |
| Editor | invite link → cookie | "Sign in" beside invite links (below) |
| Documents, reader | public, static | nothing; a quiet "signed in as" in the top bar |

**What changes in the editor's auth** (`auth.py`, `server.py`, `pseudonym.py`): (1) a user row gains `sub`, the Forgejo account id; role and roots stay in the editor (Forgejo says who you are, the editor what you may do); (2) `/login` (redirect with state and PKCE) and `/callback` (exchange the code, ask Forgejo's userinfo over the loopback address, so no crypto dependency); sessions stay random cookies stored hashed; (3) no automatic access: an unknown `sub` sees "ask the author", who links people in the People panel; (4) login sessions last 14 days, not 90, with "Sign out everywhere"; (5) the shown name is the Forgejo name except in a double-blind project; (6) issuer, client id, secret and callback come from `osos.env` (DESIGN §2a), in one stdlib module shared with the say service; (7) invite links work unchanged.

## 2. Personas, first screens, and the ideas view

**Personas are data** (`site/personas.yml`, read by the invite tool and the shell; no persona is named in code). An invite carries a persona id; the link lands on that persona's first screen.

| Persona | Level · language | First screen | Surfaces | May | Success |
|---|---|---|---|---|---|
| **Layman** (the author's mother) | plain · Farsi | `/fa/`: the name, about 60 plain Farsi words, the layman video in Farsi, one "go deeper" link. No menu of parts, no map, no projects, no codes | home, layman video, case | read, listen | in her own words she says what OSOS is for (the D-025/D-026 real-people test); the author writes her words down verbatim |
| **Contributor** (a digital-democracy expert) | expert · English | the author's profile: vision, his lead ideas, areas, his one question to her | profile, ideas view, discussion | reply, add an idea, propose | within 15 minutes she adds an idea, a criticism or a proposal the author calls useful |
| **Academic** (the supervisor) | academic · her choice | the paper's method chapter in the editor's review mode, with a link to the academic explanation | editor, paper, academic video; ideas view if she wants | comment, suggest, add an idea | a first comment or suggestion in her first session, none lost, her name nowhere; ten in all (vision goal 2) |
| *Later:* a social scientist | expert | his field's page, then across fields | as contributor | as contributor | as contributor |

**The Farsi path for the layman screen:** English script → the author approves it → Farsi version (AI draft, `video/scripts-fa/`, header `status: ai-draft`) → native check → render (`video/run-fa.sh`, Piper, the `check_fa` CER/WER gate) → the mother test. The 60 words on `/fa/` go through the same check. The paused-translation policy already allows Farsi for videos and the case. **What the native check needs** (FARSI-VIDEO F3): a native speaker reads the Farsi beside the English, about 15 minutes; same meaning, words a grandmother uses, names and numbers right; answers the script's open wording questions (at most five); listens once to the render for mispronounced words, which the CER/WER gate cannot judge. Then a commit names the reviewer (a random name is enough) and the date and sets `status: reviewed`. No AI may set it. The mother is the test, so she cannot be the checker.

**The ideas view** (Explorer). Routes: `#/ideas`, `#/ideas/<area>`, `#/idea/<project>/<id>`, `#/people/<name>`, `#/add`. Lists first; the map code loads only when opened. Every screen: at most 10 items, one filled button, plain titles, no ids, phone first.
- **Areas are data:** platform, design, education, participation, science, civic tech, digital democracy; a file maps each to topic ids in `graph.yml` (platform, design and participation are missing as topics and are added). An idea belongs to an area through `about` links.
- **A visitor's first screen** (the contributor): "You are here as Quiet Heron"; the author's question as the filled button; the author's name, vision sentence and lead ideas (5 to 7 rows); "By area" as one row that opens the seven areas. Without an invite: the same without the first two lines.
- **The author's first screen:** "Waiting for you: 3" as the filled button (not drawn at zero); "Since your last visit", up to three rows; the seven area rows with his count; "Add an idea".
- **An area:** its sentence; up to 10 ideas, those with an open question first; each row is title, one sentence, "4 reasons · 2 replies · 1 proposal". Foot: "Problems here (N) · Tried and dropped (N) · All (N)".
- **In depth, one idea, one page:** title, one sentence, whose, area, state in one word. Then four rows that open in place (a ladder, not tabs): **Why** (the problem it answers, reasons, objections and their answers) · **Related** (needs, is part of, helps with, replaced by; "See on the map" once) · **Discussion** (three newest answered, "All N", reply box) · **Proposals** (state and funding; "Propose something").
- **Adding an idea:** three fields: the idea in one sentence (140 characters); why, as an existing problem found by search or a new one; area, pre-filled. "Sent. Jolly Ocelot reads it first. · Undo". On approval a tool mints the id and writes the record with `raised_by`. A proposal adds "What would it take?" and becomes a project (`tools/new_project.py`) only on approval. Records stay in `graph.yml` and the log; one file per idea is a later migration.

## 3. Discussion

RAM for Forgejo is measured here; the rest is approximate, from documentation. RAM is not our limit (62 GB); one person's upkeep and the attack surface are.

| | Forgejo issues | Flarum | NodeBB | Discourse |
|---|---|---|---|---|
| New service | none | PHP + MySQL | Node + Redis or Postgres | Ruby + Postgres + Redis, own container tool |
| Extra RAM | 0 (371 MB already) | about 0.3 GB | about 0.5 GB | 2 GB or more |
| Login with Forgejo | is the account | community extension | plugin | official plugin |
| E-mail | not needed | address required | optional | required; outbound mail to run well |
| Upkeep | none added | updates, extensions | updates, plugins | frequent updates, rebuilds, mail |
| A member at risk (Iran) | one login page, one private store | a second store of her words | a second store | a second store, e-mail expected |
| For non-coders | poor as itself; fine inside the ideas view | good | good | best |
| Categories, moderation | labels, lock, delete | yes | yes | best |

**Recommendation: Forgejo issues, never shown as Forgejo.** One private repository, one thread per idea, opened on the first reply; the ideas view shows it and the say service posts through Forgejo's API as that member. No new service, no second copy of anyone's words. Its weakness: flat threads, no categories, no digest. Enough for three to fifteen people. **Change when** more than about 15 people write in a month: look at NodeBB first (lighter, and it speaks ActivityPub, so forum and Mastodon may become one decision); Discourse only if someone else runs it. **Mastodon later**, outward only: announcing and public conversation. It waits for the going-public decision and the threat model; then an account on an existing instance, not our own. Member discussion is never federated.

## 4. The OSOS project page

Today `osos-overview.md` opens with five document links and its proposal says "Not written yet". New opening, five blocks, each at most five rows and a way to the rest, generated for any project from its own proposal and links (no OSOS-specific code):

| Block | Says | Fed by |
|---|---|---|
| Vision | one sentence and how we would know | the goal record `accessible-knowledge` |
| Why | the problems and requirements it answers | `answers:` in the proposal (requirement records, problems, bugs) |
| Motivation | the author's own words, quoted and dated, never an AI paraphrase | a `motivation:` list in the proposal, each with its source instruction |
| Method | reuse first; each way is an experiment with a measure; everything kept | `ways:` in the graph, DESIGN §2, explorations |
| Ideas | lead ideas, then the seven areas with counts | the ideas file of section 2 |

## 5. Build items, in order

Every item passes the UX gate (`UX-PASS-2026-12-11.md` §4). Items 1 to 3 need no author time beyond section 6B.

| # | Item | Done when |
|---|---|---|
| 1 | **Backup off the machine**, encrypted, daily, restored once | the author can say what happens if the disk dies |
| 2 | **Personas and ideas data:** `site/personas.yml`; areas file; `lead:` on the author's profile; every general idea has a plain title, one sentence, an area; `api/ideas.json` | the build fails on an idea without area or sentence; an invite made with a persona lands on that persona's first screen |
| 3 | **Ideas view, read only**, with the profile route | on a phone the author reaches any of his ideas in three taps and says it shows them better than the pages did |
| 4 | **Layman screen in Farsi** (the path in section 2) | **the mother**, on her phone, unhelped, says what OSOS is for. If not, the script is rewritten before anything else |
| 5 | **OSOS page opening** (needs the OSOS proposal, with the author's words) | the author reads it aloud and changes no sentence of his own |
| 6 | **Reply, add an idea, propose**, live for invited links; the author's approve and answer step | **the expert**, with only her link, adds an idea, criticism or proposal in 15 minutes; the author answers in one of four words |
| 7 | **Supervisor's link** to the method chapter (works today) | **the supervisor** leaves her first comment; nothing lost |
| 8 | **Safe base for accounts:** Forgejo on a supported release, threat model, no address logging; then the **single login** for say and ideas | the expert signs in with a secret she chose and sees the same name as on her link |
| 9 | **Discussion threads** in Forgejo issues, inside the ideas view | the expert and the author exchange three replies under one idea without opening Forgejo; signed out, the thread is not visible |
| 10 | **Editor joins the login** | the expert opens a document with the same login; the supervisor's old link still works |

A rehearsal comes before each real person: an agent that has not read this plan plays the persona. Two failures with a real person: stop, hold a call, rethink. **Frozen:** a forum service; Mastodon; open sign-up; per-idea files; votes, reactions, e-mail notices; map and timeline; new record kinds or link types; site-wide Farsi beyond the layman screen, videos and the case.

## 6. Decisions

**A. Decided by me, or recommended.**
1. **Live site, own devices, invite-only replies held for approval: yes.** Safety: the site is already public, so three known readers add no exposure. One write path opens (`/say` with a valid invite): rate-limited, refused without an invite, queue outside Git, no address stored. The Git login stays closed to them. Remaining risks are the old ones: a home address and no backup (item 1 comes first). If the mother is in Iran she only reads a public page over a link her son sent; she should not be asked to write anything on it.
2. **Approved replies and the author's answers: public under the random name by default**, said in one sentence on the reply box, with a tick "only the author sees this". Open criticism on the record is what OSOS claims; a members-only view would be new building for three people. The author keeps private anything about a person's own situation or Iranian politics, whatever the tick says.
3. **Q-022 does not go on the public profile.** It states the fear that the thesis reads as an attack on a political camp; published under his name it invites that reading and ties the name to it. It is shown only as the invite's question to the expert and the supervisor, the people it asks.
4. **Lead ideas for the author's profile** (vision above them: accessible knowledge): Living knowledge · A history of what we know, with certainty levels · Verification before anything is called reviewed · Explain from the basics, by narrated video · Every project in the open: proposal, deliverables, costs · Deliberative digital democracy as research · Moshkelat: from a shared problem to a funded project. Not leading: I-015 (dictatorships, Iran), for the reason in 3. The list is his to change in `site/people/`.
5. **Recommended answer to Q-022: science first, and neither leads the home.** OSOS opens with its own idea (the mother's test contains no thesis). The thesis is the first worked example, shown as method ("how we know"): groups named by hashtag community, a sentence that any actor may run such accounts, the same lens on every group, and one reader from each side plus the supervisor before it goes beyond known people. Digital democracy has no result yet: it is the open invitation, the expert's area, and moves up when it has one.
6. **Order of everything open:** (a) backup; (b) the OSOS script: the author rewrites, then Farsi, native check, render, the mother test: the critical path, and it runs on his time; (c) beside it, by agents: items 2, 3, 5; (d) the expert's invitation (item 6) and the supervisor's link (item 7, ready today, independent); (e) login and threads (8 to 10), only after (d) produced something; (f) the knowledge-tree part waits for (b) and (d): it is content nobody has asked to read; (g) Moshkelat stays a saved idea, shown under participation and a good first question to the expert. No records are built for it.

**B. Only the author can decide.**
1. Rewrite and approve the English OSOS script. *Recommend:* do this first; everything for the mother waits on it.
2. Pick the Farsi voice (A-023, two minutes). *Recommend:* listen; if none is good enough, say so and the Farsi video is dropped for text.
3. Who checks the Farsi. *Recommend:* you, 15 minutes, labelled "checked by the author, a native speaker", until an independent reader exists.
4. Sit with your mother for the test, silent. *Recommend:* her phone, no help, write down her words.
5. Whom to invite as expert and when to send the supervisor her link. *Recommend:* supervisor now; expert after item 3 passes rehearsal.
6. Where the backup goes and under which account (GitHub or other). *Recommend:* a private repository under an account not tied to your real name, content encrypted before upload.
7. Q-022: keep it off the public site, and accept or reject the answer in A5. *Recommend:* both yes.
8. Replies public under random names (A2). *Recommend:* yes, with the tick.
9. Opening the Git login to invited people (item 8). *Recommend:* not before backup, upgrade and a signed threat model.
10. Going public (Mastodon, social posts). *Recommend:* not now.

## 7. Risks

- **A person at risk** (any persona in Iran, now or later): the server is a home address under a free dynamic name; a seized device shows she visited; one name links everything she does; writing style identifies. Hence: no e-mail or phone, short sessions, sign out everywhere, dates not times, the three-way choice (name, no name, private) on anything public, every screen usable in Tor Browser without WebGL. The threat model (item 8) decides whether such a person gets an account at all.
- **The provider is a single point:** if Forgejo is broken into, every tool is. Supported release, two-factor for the author, sign-up closed.
- **One maintainer:** this adds login code in two services and one public route, no container. If item 8 takes more than two sessions, stay on invite links. The author becomes the sign-in help desk and the only approver; "Waiting for you" must stay short.
- **AI Farsi nobody checked** reaches the one reader who cannot be asked twice. The native check is a gate, not a courtesy.
- **Building for people who are not here.** Items 4, 6 and 7 are where a real person can stop this plan.

## 8. Views v2: one graph of typed records, people first, a picture you can follow (2026-12-11, evening)

By claude-fable-5-2 (AI). Not reviewed by a person. Built on the preview only. It replaces the list screens of section 2 ("lists first" is withdrawn). The author rejected the first view ("the ideas are not connected to users. It should be my user, then my ideas; other users, other ideas… just a simple list?? Things should be easy to follow and visualised"), then widened it: "where are my feature lists, ideas, user stories? Design view, idea view, problem view, proposal view… this is like n-dimensional", "make it open… anyone can see it, make a comment, bring an idea for a new feature", and "what matters most is easy flow and navigation".

**What the research says** (two topics in the knowledge tree, each claim with its source and what was read: `site/projects/osos-ideas/research/browsing-connected-ideas.yml`, `idea-and-argument-mapping.yml`):
- A dots-and-lines picture reads well and is best for following a path while it is small; past about twenty nodes it is not (Ghoniem et al. 2005). So: one centre and at most nine things around it.
- Explore from a known point outward and expand on demand, not from a picture of everything (van Ham and Perer 2009). So: start from a person.
- A graph and a hierarchy help in different ways (Sarrafzadeh et al. 2016). So: areas, stages and the knowledge tree are hierarchies over the same records.
- People hold three to five chunks at once (Cowan 2001). So: five line colours, not twenty.
- Issue maps since IBIS use few typed things and named links (Conklin and Begeman 1988). So: every thing has a kind with its own mark, every line says what it means, and the problem an idea answers comes first.
- Deliberation tools show whose a point is, a timeline and an outcome (ConsiderIt, Loomio, Decidim profiles). So: every record shows its person, where it stands and its dated story.
- Rejected, with reasons in those files: a whole-network first screen, fisheye and zoom, a matrix, IBIS notation for contributors, pro/con trees and opinion clustering (they need many people), an unlabelled radial overview, badges and follower counts.

**One component, every screen.** A centre card and the things connected to it. Phone (375 px): the centre on top, the others left and right of one vertical line, each a tap target with the link's name on it. Desktop: the centre in the middle, the others on a ring, the detail in a column beside it. HTML links over an SVG of lines: no canvas, no WebGL, works with a keyboard and in Tor Browser. The Explorer's Sigma map was not reused (a canvas, labels cannot wrap, 190 KB for ten nodes); it stays its own tab.

**Following.** Tapping a thing makes it the centre. A trail on top ("All views › Jolly Ocelot › Living knowledge") shows where you came from, lives in the address, and each step is a way back. One filled button per screen: "Next: <the first thing here you have not seen>". A thing says how many links it has, so you see where a tap leads.

**The views** (`site/map/views.yml`; a view with no records is not drawn; `#/views` shows them all around one centre, with "show what is connected to" a person, an infrastructure, a kind of user or an objective):
1. **People** (the Ideas tab opens it). A row of seats: the author filled; a seat nobody has taken is a dashed ring with the kind of person it is for and its true state from data ("Seat kept, not invited yet" or "Invited, not yet joined"), never a made-up name; an invited visitor sees "You · Quiet Heron". Under it the person, their vision, their lead ideas around them, and "Everything <name> raised".
2. **Ideas** by area. 3. **Problems and questions** by where they stand. 4. **Proposals and projects** by where they stand.
5. **Features** by where they stand (a bar of built, under way, planned, proposed); a feature shows the deliverable that carries it out, its infrastructure and "Try it".
6. **User stories and flows** by kind of user; a flow shows its steps, each marked works, works in part, does not work, or built and untried.
7. **Infrastructures**: the seven, each with its features, needs and research.
8. **Knowledge tree** (below).
Any record (`#/r/<id>`): its kind, title, one sentence, whose it is, a four-step track (Proposed, Under way, Decided, Built), then around it, in the order of a trail: what it answers · what it needs · related · what was tried · what carries it out. Under the picture: Why, in the person's words · Its story so far, dated · Discussion · one foot: Try it, the full page, Source in Git (made from the record's own file). There is no "Changes" menu.
Postponed, to put flow first: a Design view and a view of decisions and things tried (their records are reachable from ideas and features; each is one line in `views.yml`).

**The knowledge tree** (`#/v/knowledge`; the author rejected it as document pages: "MyST is not a tree"). The flow:
1. Open it: Science is the trunk; its branches are around it. A branch with written topics is lit and says how many; a branch nobody wrote is faint and says "not written yet", never filled with invented text.
2. Tap a branch: it becomes the centre, its branches around it, the path from the trunk on top. On a desktop each branch also names its own first branches.
3. Tap a written topic: one plain sentence, then a switch "Plain | Expert, with sources". Plain is the layman text. Expert is the claims, each with its sources and what was checked, and what the sources do not show. "First understand: 1 … 2 …" lists its prerequisites in order. Key moments (proposed, accepted, rejected) where the data has them. "Used by": the project that brought it and the decisions that rest on it.
4. "I want to learn …" on the trunk finds a topic; opening it shows its path from the trunk and its prerequisites.
5. Every node: Comment, Propose a topic here, and on an unwritten one "I can write this".
Critique of the flow as asked for: time from roots upward is not drawn, because no topic has a date; drawing it would be invented. A topic with two parents is shown under each; the path on top takes the parent with more written topics. Video is not shown: no topic has one yet.

**Open to everyone** (the say service, `tools/open_queue.py`, `site/chipin.yml` `open_writing`). One action row per record, in the Discussion block: Comment · I have an idea for this (on a problem: Propose an idea or feature for this, linked as its answer). No account: the browser keeps a random token, the service derives a made-up name from it ("Quiet Heron 4821"), so one reader keeps one name. Nothing is public until a person approves it; the writer sees their own text marked "Waiting for review" with "Take back". Approved, a comment shows under its record and an idea, feature or topic becomes a record linked to its parent, in `site/map/contributions.yml`. Limits as before: five a minute per address (kept in memory only, never stored), 2,000 characters, twenty waiting per reader, 500 in the queue. The switch is data: on for the preview, off for live until the coordinator turns it on.

**Data** (`tools/ideas.py` → `api/graph-views.json`; kinds, link words, stages, views, filters and seats are in `site/map/views.yml`, nothing is named in code): records, links, projects, proposals, goals, ways and topics from `graph.yml`; features, stories, flows, infrastructures and needs from the other files in `site/map/` (any list file there is read: a field that names another record becomes a link); deliverables; research topics; people and seats; approved contributions. `by` is `raised_by` on a record, else the author where the record says so. The stage is the honest word in each `decisions.md` heading (explored, built), else the status. An area takes a topic only if no narrower area holds it (before, Science took everything).

**User stories served** (`site/map/stories.yml`). People and Ideas: U-019 (see the ideas and open questions about digital democracy, add an idea or criticism), U-005 (what was decided, is open, was dropped). Any record: U-006 (say what is wrong or missing), U-031 (a discussion under a problem or idea, writing as a newcomer; held for review, not "at once"), U-004 and U-017 in part (write without an account or a name; English only). Problems: U-009 (a proposal tied to a problem), U-034 (what became of a problem). Features: U-015 in part (built is not called used or reviewed). Knowledge tree: U-033 (the source one tap away, with what was checked), U-003 in part (plain or expert). Flows FL-002 and FL-006 (an expert takes part) can now be walked to the end on the preview.

**Not in this build:** real ideas of a second person (needs an invite or an approved contribution); the single login and profiles shared with Git and the editor (items 8 to 10); Farsi for these views; the OSOS page opening (item 5); approving from the dashboard (today a command); telling a writer that a message was declined; time on the tree; version history to compare (saved as a feature, not now).
