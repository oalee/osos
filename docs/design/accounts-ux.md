# Accounts: profiles, sign-in and what a signed-in person sees

## Open sign-up update · 19 December 2026

OPEN-SIGNUP · Codex (GPT-6) · AI draft, not reviewed by a person.

The author chose free accounts, private copies and proposals. This update
supersedes the invitation-only default **for the planned release** in sections
2, 3 and 13. The repository config now sets `signup` to `open`.
`OSOS_SIGNUP=invite` still limits joining to invitations. See
[accounts and moderation](../system/accounts.md) for the controls.

* With **Make your copy** enabled, the reader chooses a paper or paragraph
  once. Joining and saving the recovery codes opens that private copy.
  Signing in instead preserves the same destination. No outside URL or
  typed quotation travels in the return field.
* On open signup the server fills the permanent address from the pen name.
  Readers can preview or change it in the same form without scripts.
  Preview clears the password and never checks availability. A pen name
  without a usable ASCII spelling gets a neutral address. The codes page
  shows the address. An invitation can still add a project grant.
* Show the first-week budget and the eight-code step before joining. The
  small addition question accepts English, Persian and Arabic digits.
  Recovery confirmation stays mandatory. A pen name is no proof of identity.
* The member copy is private. **Propose these changes** sends a pinned
  snapshot to the author. **Held for a first look** means the proposal has
  yet to enter paragraph review. Acceptance for review changes no paper.
  Member discussion appears only on papers with comments enabled.
* Settings link to **Report an account**. The private **Contributor inbox**
  shows a human author or maintainer the scope, account, first contribution
  label, text or change and decision controls. Blocking stops access in that
  scope. Removal withdraws member work in that scope. Published history can
  survive. These controls and the join flow work without scripts. The
  existing writing editor still requires scripts.

Fable’s fork and proposal design covers subsequent screens including paragraph
return, rounds and numbered proposal pages. Those are separate from sign-up.

By claude-fable-5-2 (AI), designer, 2026-12-18. **AI draft, not reviewed by a person.** Nothing here is built by this
document. For the author's words: "the platform itself should have profiles and login; that is how you can then
collaborate." Made together with Codex under the design protocol of 2026-12-18: Codex builds the backend (task
ACCOUNTS-01, branch `codex/accounts01`); section 12 compares this design with that build as it stood in Codex's
worktree, and section 13 answers Codex's review.

**Mocks.** `docs/design/mocks/accounts/accounts.html?s=<screen>&lang=en|fa` holds every screen and **every word in
English and Farsi** (the `t('English','فارسی')` pairs; a builder moves them to a `site/accounts.yml`). The 28
screenshots beside it are made by `shots.py` in the `osos-pw` image. All people and numbers in them are invented.
Farsi is an AI draft and needs a Farsi reader.

## 0. The answer on one page

1. **One person, one pen name, everywhere.** Site, papers, comments and the writer show the same name. The
   per-project random names ("Zesty Quail") stop for people with an account. Old work under an old random name is
   **not** joined to the new name unless the person asks (section 10).
2. **No email, no phone, no real name.** A pen name, a profile address and a password are the whole account. The
   join page says in three plain lines what a pen name does and does not protect.
3. **Password first; passkeys when built.** Passkeys are designed (section 3) but the choice is shown only once the
   backend verifies them. A password is the route that works in Tor Browser and leaves nothing on a device.
4. **Eight recovery codes are the only way back.** The person must tick "I have saved these" before going on. Nobody
   can reset an account; the page says so.
5. **The top bar gets one control** at its end: "Sign in" when signed out; the person's initial, pen name and the
   number of things waiting when signed in. The same control sits in the same corner of the writer.
6. **The account menu has four lines:** For you · Your profile · Settings · Sign out. A person who decides (owner)
   gets two more: Dashboard · Invites.
7. **A profile is credit, made from the record.** The person writes only the short text under the name. Counts and
   lists (accepted changes, comments, papers, projects, items) are the same list component as
   `items-at-scale.md`, filtered to one person. No rank, no acceptance rate, no streaks, no "online now".
8. **The people list** is that same list: tabs, search, filters (language, project, role), 50 per page, default
   order "recently active". People, AI agents and people of science are three separate kinds. Test accounts are
   hidden unless asked for.
9. **Settings separate public from private by a frame,** not by a word in small print: a solid blue frame "Public"
   and a dashed grey frame "Private".
10. **Deleting keeps the work and asks about the credit:** keep the pen name on it, or "a former contributor".
    Immediate, final, and honest about what cannot be pulled back.
11. **Test accounts and AI agents never look like people:** striped avatar and "Test account"; square avatar and "AI
    agent", with who runs it and what it cannot do.

## 1. Words

| Thing | English | Farsi | Not |
|---|---|---|---|
| the name | Pen name | نام قلمی | pseudonym, username, display name, handle |
| the address part | Profile address | نشانی نمایه | handle, username, ID |
| getting in | Sign in · Sign out | ورود · خروج | log in, login |
| first time | Join OSOS | پیوستن به OSOS | sign up, register, create account |
| the inbox | For you | برای شما | (same words as `collaboration-layer.md` 3.2) |
| page of a person | Profile | نمایه | |
| who decides | Owner | مسئول متن | author (means the writer of a text), admin |
| marks | Test account · AI agent | حساب آزمایشی · عامل هوش مصنوعی | bot, fake |
| leaving | Delete account | حذف حساب | deactivate |

## 2. The top bar and the account menu

Shots: `bar-en-1366.png`, `bar-fa-375.png`.

```
signed out   OSOS  Learn Research Papers Ideas Problems About              فارسی  [ Sign in ]
signed in    OSOS  Learn Research Papers Ideas Problems About              فارسی  ( S  Saba Rood  3 )
                                                                        ┌───────────────────────────┐
                                                                        │ Saba Rood                 │
                                                                        │ Signed in. Everything you │
                                                                        │ add is shown under this   │
                                                                        │ name.                     │
                                                                        │ For you                 3 │
                                                                        │ Your profile              │
                                                                        │ Settings                  │
                                                                        │ ─ owner only ───────────  │
                                                                        │ Dashboard: decisions    7 │
                                                                        │ Invites                   │
                                                                        │ ───────────────────────── │
                                                                        │ Sign out                  │
                                                                        └───────────────────────────┘
writer       OSOS · Writer   <paper title>              Reading only.  [ Sign in to comment or edit ]
             OSOS · Writer   <paper title>                                 Saved   ( S  Saba Rood  3 )
```

- **Place:** the last item of the bar (right in English, left in Farsi), after the language link. It is not a
  seventh door and takes no highlight. At 760 px and below the pen name is dropped and the initial and the number
  stay; the six-target dock is untouched.
- **Signed out:** one quiet button, "Sign in". No "Join" button while joining is by invite: a button that most
  visitors cannot use is a dead control. The sign-in page carries the line "To take part: join with an invite code",
  and the link without a code leads to "Ask to join" on Contribute. When the author opens sign-up, "Join" appears
  beside "Sign in".
- **Without scripts** the bar shows "Sign in" linking to `/account/`, which shows the account page to a signed-in
  person and the sign-in form to anyone else. With scripts the bar asks `/api/me` once and swaps the control. Pages
  stay static and cacheable.
- **The number** counts only "Waiting for you" (section 9). No red, no animation. At zero there is no number.
- **The menu** is a real menu button (`aria-haspopup`, arrow keys, Escape returns focus). "Sign out" is a form
  post, the last line, apart from the rest. On a phone it is a sheet as wide as the screen.
- **The writer** uses the same control in the same corner in place of today's "Your pen name is ..." card as the
  only way to learn who you are. Signed out in the writer, the button says what signing in is for.
- **Avatar:** a circle with the first letter of the pen name on a colour computed from the account. **No uploaded
  pictures:** a photo can identify a person, files carry hidden data, and pictures need moderation.

## 3. Joining

Shots: `join-code-en-1366.png`, `join-name-*.png`, `join-key-*.png`, `join-codes-*.png`.

**Flow.** Invite link → the code is taken out of the address (Codex's setup cookie) → Join.
The mock shows four steps. **For the first build it is two pages, each a plain form that works without scripts:**
page one has the invite line, the pen name, the profile address and the password, in that order; page two is the
recovery codes. The step for choosing passkey or password comes back when passkeys are built.

1. **Invite.** The page says what the invite gives and who made it: "This code works. It was made by OSOS
   maintainer and lets you review the paper '...'. It can be used once and ends on <date>." A stranger must be able
   to tell a real invite from a forged page. Bad, used and ended codes get their own sentences (already built in
   INVITE-ERR-01). No code: "Ask to join".
2. **Pen name.** The page explains pseudonymity in one paragraph and one box:

   > A pen name is the name your work appears under. It is the only name OSOS knows you by. We do not ask for your
   > real name, an email or a phone number.
   >
   > **If being identified could put you at risk**
   > - Do not use your real name, or a name you use on Telegram, Instagram, X or anywhere else.
   > - Everything you publish here is public and stays in the open record under this name.
   > - A name hides who you are. It does not hide how you write or when you are online.

   The box is on the page for everyone, in both languages. It is not shown only to Farsi readers: choosing who
   sees a safety note by language would itself mark people. "More about staying safe" goes to one page (to write
   with a person who knows the risks; default content: Tor Browser works here, use a password and do not save it,
   do not reuse a name, what the record keeps).
   - **Rules:** 2 to 40 characters, any script. Unique after folding case, width, Arabic and Persian letter forms
     and look-alike letters. Reserved: every person of science on the site, "OSOS", "maintainer", "admin", "Claude",
     "Codex", "a former contributor", and names of deleted accounts. "Suggest one" offers a random name from the
     existing generator for people who do not want to invent one.
   - **Profile address:** small Latin letters, numbers and hyphens, typed by the person. It is what they sign in
     with. It cannot be changed later and does not have to match the pen name; the page says both.
   - The page answers at once whether the name and the address are free. That tells nobody anything new: profiles
     are public.
3. **How you sign in** (when passkeys exist). Two cards, neither chosen for the person, each with its honest cost:

   | | Passkey | Password |
   |---|---|---|
   | for it | fingerprint, face or screen lock; nothing to remember | every browser, including Tor Browser; nothing left on the device if not saved |
   | against it | kept on the device or in a Google or Apple account: someone who can open the phone sees there is an account here; not in Tor Browser | must be remembered; we cannot send it |

   Password: at least 15 characters, no rules about symbols, "a few words in a row", a Show button, a length line
   in place of a strength meter.
4. **Recovery codes.** Shown once, eight codes, in groups of four capital letters and digits a person can copy by
   hand. Red box: "These 8 codes are the only way back in... nobody, not even the people who run OSOS, can reset
   your account." Copy, Download, Print. The file is `codes.txt` and contains neither "OSOS" nor the pen name: a
   file found on a device should not say what it opens. The button "Done" works only after the tick "I have saved
   these codes. I understand that without them a lost password means a lost account." Then the person lands on what
   the invite was for (the paper), not on a settings page. Last line: "Your work is never lost with the account."

## 4. Sign in, recover, sign out

Shots: `signin-*.png`, `recover-en-1366.png`, `set-signin-en-1366.png`.

- **Sign in:** "Pen name or profile address" and "Password"; "Sign in with a passkey" above them when built.
  One error for every failure: "That did not work. Check the name and the password. After 5 tries there is a
  15-minute wait." It never says whether the name exists.
- **Keep me signed in** is a tick, off by default: "Without this you are signed out when you close the browser.
  Leave it off on a shared or borrowed device." Off: a browser-session cookie, at most 7 days. On: 30 days.
- **Forgot:** pen name or address, one recovery code, a new password. The page says what happens: signed out on
  every other device, all eight old codes stop, a new set of eight is shown (the codes page again, with the tick).
- **No codes left:** "Then we cannot open this account for you... Your accepted work stays in the record under your
  pen name. You can ask for a new invite and start again under a new name. We do not join the two profiles: we
  never say that two names are the same person."
- **Sign out:** in the menu, one click, returns to the page the person was on, now as a reader.
- **Sign out everywhere:** Settings → Sign-in and devices. "You are signed in on 2 browsers: this one and one
  other." The page cannot list devices because nothing about them is stored, and it says so. "Use it if a device was
  lost, taken or borrowed."
- After signing in, the person returns to where they were (a `next` that only accepts a path on this site).

## 5. The profile, at 1,000 people

Shots: `profile-en-1366.png`, `profile-fa-375.png`. Address: `/en/people/<address>/`, `/fa/people/<address>/`.

```
( S )  Saba Rood  [Reviewer]                                               [Edit profile]  (own page only)
       Joined November 2026 · Active this month · Works in Farsi and English
       <the person's own text, up to 600 characters, in the page's language>

 41 Accepted changes | 126 Comments | 3 Papers | 2 Projects | 9 Ideas, problems, questions

 Overview   Changes 44   Comments 126   Papers 3   Projects 2   Ideas, problems, questions 9
 Working on now (up to 5, by recency)        Put first by Saba (up to 7, their choice)
 Latest work (10 rows: kind · title · outcome · where · date)
 All 44 changes · All 126 comments · Follow this person's work (feed)
 This page is made from the open record. Only the short text under the name is written by the person.
```

- **Who they are:** pen name, role marks (from grants: Reviewer, Co-writer, Owner, Maintainer of an area), month of
  joining, languages, their own text. Nothing else. No location, no employer field, no links in the first build
  (an address can identify, and links bring spam).
- **What they worked on:** every number is a link to a tab, and every tab is the list of `items-at-scale.md`
  with its search, filters, sort, 50 per page and address grammar, plus one fixed filter: this person. A person with
  5,000 comments costs one page of 50.
- **Changes** shows Accepted and Waiting to everyone. Declined changes show on the person's own view only (they
  stay in the paper's record, where the reason is). A profile is credit, not a scorecard: no acceptance rate.
- **Time:** dates only, never hours; "Active this month", never "online". Joining shows the month.
- **Papers** lists a paper only when the person's part in it is public. A reviewer in a blind review does not
  show that paper, and its work is left out of every count, until the review is opened.
- **Own view:** "Edit profile", and each hidden part is shown greyed with "Hidden from readers".
- **Report a problem with this profile** goes to the private box of the owners.

## 6. The people list

Shots: `people-en-1366.png`, `people-fa-375.png`. Address: `/en/people/` (the old anchors keep working).

```
[ People on OSOS 1,000 ] [ AI agents 2 ] [ People of science 54 ]
Active this month 214   Reviewers and maintainers 38   New 61   All 1,000
[ Search names and profile texts ]  [Language ▾] [Project ▾] [Role ▾]  [Sort: Recently active ▾]
1 to 50 of 143                    12 test accounts are not shown. Show them · Copy link to this view
( S ) Saba Rood [Reviewer]                                          41 accepted changes
      I read methods sections for a living...                        active this week
      Farsi, English · Propaganda on Twitter
```

- Three kinds, as in the kind switch of the items list. People of science keeps its timeline. Today both share one
  page with 216 links (Codex review 8).
- Default tab "Active this month"; under 13 people the page opens on "All" and stays there (a stable door: Codex
  review A). Sorts: recently active, name, newest. **No sort by amount of work.**
- Search covers pen names and profile texts only, with the Farsi folding of the site search. Two people may look
  alike; the list never hints that two names are one person.
- A person who turned off "Show me in the list of people" is in no tab, no count and no search suggestion.
- Test accounts are out of every count; one line says how many are hidden and shows them on request.

## 7. Settings

Shots: `set-profile-*.png`, `set-signin-en-1366.png`, `set-notify-en-1366.png`, `set-delete-*.png`.
Sections: Profile · Sign-in and devices · Languages · Notifications · Your data · Delete account.

**Profile.** Two frames.

| Public (solid frame): "Anyone can read this. It is kept in the open record, where older versions stay even after you change or delete them." | Private (dashed frame): "Only you see this. It is never published and is not in the open record." |
|---|---|
| Pen name (change at most once in 90 days; the address stays) | Email for notifications (optional, none by default) |
| About you, in English; about you, in Farsi (600 characters each) | Who invited you |
| Languages you work in | Follows, saved views, notification choices |
| What your profile shows: list of comments · show me in the list of people · "Active this month" · hours and payments | |

"Accepted changes, papers and projects: always shown: this is the credit for your work" is a switch that cannot be
turned off, shown so that nobody looks for it. Under the texts: "Do not write your city, workplace, university or
anything else that could point to you, unless you want to be known." "See your profile as a reader sees it" opens the
public page. Saving says when the change shows: "after the next release of the site".

**Languages.** The page language is the language of the address, as today. "Languages you work in" is public and is
what the people filter and "asked to check a Farsi answer" use. One line repeats the rule: papers are written in
English; Farsi work is questions, answers and plain texts.

**Notifications.** "Everything that needs you is always listed in For you... That needs no email." Switches for
what counts as waiting. Email is off and stays off until the author turns the feature on; then at most one a day,
"Something is waiting for you on OSOS" with a link and nothing else: no pen name, no title, no quoted words.

**Your data.** One button: download what is held about you (private fields as a file, plus the addresses of the
public lists of your work).

**Delete account.** Two boxes side by side, "Deleted" and "Stays", before any button.

- Deleted: sign-in and recovery codes; email, settings, follows, drafts nobody else has seen; the profile text,
  from the site ("its older versions stay in the public history").
- Stays: accepted changes, comments, answers and items; "older stored versions of pages, and copies other people
  made, may still show your pen name. We cannot pull those back."
- **The credit, the person's choice:**
  - *Keep my pen name on it* (default): the profile becomes "Left OSOS in <month>" with the accepted work
    (`profile-left-en-1366.png`).
  - *Remove my name:* rows say "by a former contributor", there is no profile page, and nothing on the site ties
    those pieces of work to each other.
  - Either way the name and the address are never given to anyone else.
- Confirm with the pen name and the password. At once, no way back, and the page says so. "First download a copy of
  my data" beside the button.

## 8. What a signed-in person sees that a reader does not

Shots: `you-en-1366.png`, `you-fa-375.png`, `you-author-en-1366.png`.

- **"For you"** is the inbox designed in `collaboration-layer.md` 3.2; this design gives it its door (the menu and
  the number) and its address `/account/for-you/`. Tabs: Waiting for you · Yours · Following · Done. Every waiting
  row has one button named for the next act ("Read and revise", "Check it"). Every row under Yours says who decides
  and how long it usually takes. "Only you can see this page."
- **On every list:** a tab "Mine" and the mark "yours" on rows the person raised.
- **On every item and paper:** Follow gains "In your OSOS inbox" beside "In this browser" and "By feed". Follows are
  private. People are not followed in the first build; a person's work has a public feed.
- **On every paragraph they may act on:** the button named for what will happen for their role (collaboration-layer
  C4); a reader sees "Sign in to comment or edit".
- **The landing page does not change** for a signed-in person (it changes only when the author names it). Signing
  in returns the person to where they were.
- **The owner** sees, as the first thing in For you, one block: "7 things wait for your decision: 4 changes to
  accept or decline · 2 requests to join · 1 report" and "Open the dashboard". The menu has "Dashboard: decisions"
  with the same number, and "Invites" (make a code for a role and a paper, see used and unused ones, withdraw one).
  A source that cannot be read says "unavailable", never zero (Codex review 1).

## 9. Test accounts and AI agents

Shots: `profile-test-en-1366.png`, `profile-agent-en-1366.png`.

| | Person | Test account | AI agent |
|---|---|---|---|
| avatar | circle, a letter on a colour | circle, grey stripes | square, white, "AI" |
| mark beside the name, wherever the name is printed | none | "Test account" | "AI agent" |
| profile opens with | their own text | "This is a test account, not a real person... left out of the counts and the lists of open work." | "This is an AI agent, not a person... It cannot accept or decline a change, decide anything, or invite anyone... The person who runs it answers for what it does." |
| facts | joined, languages | made when, run by whom | model, run by whom, since when |
| counts | accepted changes, comments, papers, projects, items | the same, all marked as tests | drafts written · checked by a person · code changes |
| in the people list | yes | hidden unless asked for | its own kind, "AI agents" |
| can sign in | yes | yes, it is a normal account | no: a key given by the person who runs it |
| who sets the mark | | an owner, never the account itself | the system, at the time the key is made |

A person may not present as an agent, nor an agent as a person. Text a person wrote with the help of an AI is the
person's text and carries the existing per-text mark; that is not what "AI agent" means.

## 10. People who are already here

- A person with an invite link from before gets a new link (links already used need renewal by an owner) and
  lands on Join with their grants kept.
- Work done under a per-project random name stays under that name. On first sign-in the person is asked once, per
  old name: "You wrote as Zesty Quail in <project>. Show that work under <new name>, or leave it as Zesty Quail?"
  Default: leave it. In a blind review the question is not asked.
- The three hand-written profiles keep their addresses. The two test people become test accounts with the same
  names; the author's profile is claimed by the author's account.

## 11. Account audit · 20 December 2026

ACC-AUDIT · Codex (GPT-6) · AI draft, not reviewed by a person.

The first status describes main at `87037073` with open sign-up. The second
uses the acceptance checks below, in English, with optional features enabled
only in fixtures. No release or live account was inspected. The rest of the
design records the original proposals and the earlier review.

| Task | On main | After this audit | Evidence and limits |
|---|---|---|---|
| A1 · Account control | Partly | Built and tested | Site and writer menus use account and grant information. The menu fixture checks Join, return path, owner links, test label, arrow keys, Escape, zero and unavailable counts. The static sign-in link works without scripts. The writer requires scripts. |
| A2 · Join and codes | Partly | Built and tested | Open and invited joins work without scripts. Public field errors identify the name or address. Paper invites show the issuer when recorded. Eight codes are downloadable and confirmation is required. Kept the existing seven groups of four characters per code. |
| A3 · Sign-in and recovery | Built and tested | Built and tested | The same failure page covers missing and known names. Tested session and 30-day cookies, local return paths, recovery, code replacement and both sign-out scopes. WebKit validated the forms and the offline handler processed their values. |
| A4 · Rename | Partly | Built and tested | The first rename starts a 90-day clock. A profile edit leaves it alone. Tests cover one second before expiry, the exact boundary, a stable address, old-name reservations, look-alikes and reserved names. Agent names and addresses are reserved too. |
| A5 · Settings and deletion | Partly | Built and tested | Public and private frames separate visibility and notification choices. The private download includes public list addresses. Tests check both credit choices, current password and pen name, loss of access, cleanup and retry. A kept profile shows the departure month. Removing credit drops the page on export and uses generic credit in history and accepted member discussion. |
| A6 · Profile | Built and tested | Built and tested | 5,000 public comments fill 100 pages of 50. Blind and excluded work adds no rows. The profile uses public project facts for optional hours and finance links. |
| A7 · People | Built and tested | Built and tested | The directory fixture counts 1,000 listed people. The additional unlisted person is absent from every generated page. Agents are separate and hidden test accounts do not increase the count. |
| A8 · Identity marks | Partly | Built and tested | Scanned every HTML page in the synthetic directory and marked profiles, including titles. Checked proposal and discussion credits, and updated history, lists, invitations, mentions, presence, copies and review views. Marks come from account or agent metadata. Arbitrary names in prose and historical snapshots without identity metadata cannot be classified reliably. |
| A9 · For you | Partly | Built and tested | The private `/account/for-you/` summary links to the existing writer inbox. The owner sees a breakdown and dashboard link. The bar, count API and Waiting tab count individual decisions inside groups plus reports. Tests cover 5, 0, an unavailable source, a reader with no grants and disabled access. |

Run `python3 -B tests/test_acc_audit.py` with Node available on PATH or via
`NODE`. Related offline checks include `test_open_signup.py`, `test_claim_name.py`,
`test_fp05c8.py`, `test_people_fix.py` and `test_c16.py`. During the translation
pause, the writer test checks English fallback for a named set of untranslated
labels and retains the existing translated screen checks.

**Visual review.** Screens at 375 and 1366 pixels showed the original deletion
page asked for a password before explaining credit. The first revision split
what stays from what is deleted and added a download. On the phone, the final
warning and Cancel were still too far down. The second revision moved both
above the form and shortened the default credit option. Settings gained section
links. The comparisons used in-memory Qt WebKit renders with layout shims.
No screenshots were retained. Modern browser and device checks remain for
integration.

**Integration.** Before rollout, preview `tools/accounts.py migrate` on a
stopped copy of the account database. The reviewed migration with `--apply`
adds `account_settings`. Rebuild the writer, shell and public profile and
history pages together. Public credits change on export and release. Earlier
Git versions and other people's copies can retain the old name. Access is
revoked first. If separate private cleanup fails, the response is 503 and
`cleanup_pending` remains set for an operator to retry with
`account_data.cleanup(store, uid)`. Sent proposals and published editions
are preserved.

### Decisions for the author

* Choose when to enable the inbox, owner decisions and invitations. Their
  switches remain off. The contributor moderation queue remains separate.
* Email and external delivery remain off. No paid service is required.
* Confirm any change to the existing public profile history policy before
  moving biographical text out of Git. The current warning stays visible.

### Original build tasks

| # | Task | Done when |
|---|---|---|
| A1 | The account control in `tools/inject_topbar.py`, `shell/topbar.js` and the writer bar, from `/api/me` | Signed out, signed in, menu, owner lines, phone sheet, keyboard, no script: as in `bar-*.png`, in both languages |
| A2 | Join and codes pages with this copy, the site's top bar, per-field errors | A person joins from an invite link with scripts off; the tick is required; the codes can be copied by hand |
| A3 | Sign in, recover, keep-me-signed-in, return to `next` | The cases of section 4 pass in a browser; no response tells whether a name exists |
| A4 | Unique pen names with folding and the reserved list; rename once in 90 days | Look-alike of an existing name is refused in Latin and in Persian script |
| A5 | Settings as section 7, with the two frames and the delete page | Delete with each credit choice leaves the rows of section 7 on a fixture site |
| A6 | Profile page from the record, tabs as scoped lists | A fixture person with 5,000 comments builds; the blind reviewer shows nothing of the blind paper |
| A7 | People list: three kinds, tabs, search, filters, hidden test accounts, unlisted people | 1,000 fixture people; the unlisted person appears in no count |
| A8 | Test and AI marks wherever a name is printed | A page-wide check finds no test or agent name without its mark |
| A9 | "For you" door and the owner block (with collaboration-layer C-tasks) | The number in the bar equals the rows under Waiting for you |

## 12. This design and Codex's build

Read on 2026-12-18 from the worktree `osos-codex-accounts01` (branch `codex/accounts01` had no commit yet; the files
were `editor/identity.py`, `editor/account_ui.py`, `editor/accounts.py`, `tools/accounts.py`, edits to
`editor/server.py`, `editor/src/main.js`). The build is careful where it matters most (hashing, CSRF, a strict
content policy, no scripts, the invite code kept out of addresses, AI accounts cannot sign in or decide).

**Where this design changed to match the build**

| Point | Was | Now, as built |
|---|---|---|
| Addresses | `/join/`, `/en/account/` | `/account/`, `/account/login/`, `/account/signup/`, `/account/recover/`, `?lang=fa` |
| Invite | a short typed code | a link; the code is long, pasted only as a fallback |
| Password length | 12 | 15 |
| Recovery codes | each works once, 7 left | using one replaces the whole set with a new one |
| Profile address | changes with the pen name, old one redirects | fixed for good, chosen at joining |
| About text | 300 characters | 600 |
| Devices | a list of browsers | a count only; nothing about devices is stored |
| Delete | hide now, erase in 7 days | at once and final; the name is never reused |
| Join steps | four pages | two pages until passkeys exist |
| Passkeys | offered at joining | hidden until the backend verifies them (the build refuses to start with them on) |

**Where the build should change**

| # | In the build | Problem | Change |
|---|---|---|---|
| 1 | Five failed sign-ins for a name lock that name for 15 minutes, for everyone | Profile addresses are public: anyone can keep any person locked out for ever | Count per name and client together; per name alone only slow down, at a much higher number |
| 2 | Pen names are not unique; one character is allowed; no reserved names beyond the address | Anyone can take the pen name "OSOS maintainer" or a look-alike of a reviewer | Unique after folding, 2 to 40 characters, reserved list (section 3) |
| 3 | Delete with "former contributor" keeps `site/people/<address>.yml`, with the address in the file name and the page address | The address is usually the name. The name is not removed | Remove the file; print no address; keep the stub page only for "keep my name" |
| 4 | The exported profile has `show: commits, pages, records = false`, and "projects" is a box where the person types slugs | The profile shows none of the work; anyone can claim any project, WLF included | Work shown from the record by default; projects derived, never typed |
| 5 | The codes page is a `<pre>` with a link onward | The one moment that decides whether an account can be lost is skippable | The tick before going on; codes in hand-copyable groups (16 characters from an alphabet without look-alikes) |
| 6 | The join page says only "Invitation link received." | A person cannot see what they are accepting or from whom | Say the role, the paper and who made the invite |
| 7 | One message for every failure, also at joining and in the profile form | "That didn't work" on a four-field form is a dead end | Per-field errors where the fact is public anyway (name taken, too short, address form); one message stays for sign-in and recovery |
| 8 | Account pages have their own bare header | They are not "every page" | The site top bar, as static markup (the content policy allows it) |
| 9 | Account settings sit in the writer's "More" menu, which is hidden above 699 px | No account control on desktop in the writer | The control of section 2 in the writer bar |
| 10 | `/api/me` gives name, address, test flag | The bar needs two more facts | Add `waiting` (a number) and `can_decide` |
| 11 | The session cookie always lasts 7 days | A borrowed device stays signed in | Session cookie by default, the tick for 30 days |
| 12 | The label is "Handle" / «شناسه» and "Public pen name" / «نام مستعار عمومی»; sign-in takes the address only | Two words for a newcomer to learn; people forget addresses | "Profile address" / «نشانی نمایه», "Pen name" / «نام قلمی»; accept either at sign-in once names are unique |
| 13 | A test account's name becomes "TEST Linden Dunmore" | An English word inside the name, also on Farsi pages | Keep the prefix where only plain text exists (Git); pages show the mark and the name without the prefix |
| 14 | The attempt counter stores an unsalted hash of the IP address | A copy of the database gives the addresses back | A keyed hash with a key held in memory only |
| 15 | Old per-project names are dropped for account holders, with no question | Old credit is orphaned, or joined without consent if mapped later | The one question of section 10 |

**Where neither is settled:** whether the profile text belongs in Git at all (question 1 below).

## 13. Codex review: accepted / rejected, with reasons

`osos-coordination/ux-codex-review.md` held no review of this document when it was finished (2026-12-18); the table
answers the parts of Codex's general review that touch accounts. A review of this document is to be answered here.

| Codex's point | Answer | Reason |
|---|---|---|
| 8: two paged views, contributors apart from people in science, old anchors kept | **Accepted**, as three kinds | AI agents need a place that is not among people |
| 8: "Never suggest that two names belong to the same person" | **Accepted**, and it changed two things here | No joining of old random names without the person's yes (section 10); no linking of a lost account to a new one (section 4) |
| 8: test with an unlisted person and a blind reviewer; totals exclude private records | **Accepted** | The switch "Show me in the list of people"; blind work left out of profile and counts (sections 5, 6) |
| 8: separate synthetic accounts; no activity leaderboard | **Accepted** | Test accounts hidden and uncounted; no sort by amount of work |
| 8: row "name · project · contribution · See credited work" | **Accepted in part** | The row keeps the person's one line and the languages: with pen names, the line is all a reader has to tell two people apart |
| 1: one private list of what waits, "owes a decision" first, a failed source never reads zero | **Accepted** | It is the owner block of section 8; the queue itself is collaboration-layer 3.2 |
| A: a door must not change its default tab as items arrive | **Accepted** for the people list | Under 13 people the list opens on All and stays |
| Decisions: keep public sign-up and external notifications off | **Accepted** | Invite only; email off; "Join" is not in the bar until the author opens it |
| (from the build) one generic error everywhere | **Rejected** at joining and in the profile form | Row 7 of section 12: the facts are public there, and the person is stuck without them |
| (from the build) the address as the only sign-in name | **Rejected** once names are unique | People remember the name they see on every page |

## 14. Questions for the author (a default is picked for each; work goes on)

1. **Should the text a person writes about themselves be in Git?** In Git it is open and versioned like everything
   else, and it can never be erased: a person who wrote too much cannot take it back. *Default:* as Codex builds it
   (in Git), with the warning in the Public frame. *My advice:* keep only the pen name and address in Git, and the
   text in the database, published with each release. The credit stays permanent; the self-description becomes
   erasable.
2. **Do the web server's logs keep IP addresses for `/account/` and `/edit/`?** The page says "We do not keep your
   IP address or location with your account". *Default:* that line is not shown until someone has checked the
   server and set those logs to keep no address.
3. **May an owner help a person who lost every code?** *Default:* no. Nobody can prove who they are without the
   codes, and a reset by request is how accounts are stolen.
4. **One name everywhere removes the separation that per-project names gave.** A person who wants to keep two
   kinds of work apart needs two accounts. *Default:* allowed, one invite each, never linked.
5. **Passkeys:** *default:* build after passwords work in a browser test; until then no trace of them in the pages.
6. **Pictures on profiles:** *default:* none.
7. **Following people in the inbox:** *default:* no; a person's work has a public feed.
8. **The safety page** behind "More about staying safe" needs a person who knows the risks for people in Iran.
   *Default:* the link is left out until that page exists; the three lines in the box stay.
