# OSOS accounts and collaboration

ACCOUNTS-01 and OPEN-SIGNUP · 19 December 2026 · Codex (GPT-6) · AI draft, not reviewed by a person.

One person signs in to the site and editor with the same account. A public
pen name cannot prove someone's identity. The author chose free accounts,
private copies and proposals on open papers. Registration remains set to
`invite` until the coordinator switches it at release. No
service, proxy, release job or mail provider is changed by this patch.

## Trust boundaries and stored data

| Location | Data and access |
| --- | --- |
| Private SQLite store selected by `OSOS_EDITOR_DB` | `accounts` uses the existing grant key, creation time, permanent public address, editable pen name, language-specific bios, directory preference, optional private email, test/AI/disabled flags and setup/export state. `grants` keeps compatible editor metadata. `roles` holds a role per root. Agents and draft submissions stay separate. |
| Same private database | `credentials` stores a salted password verifier. `invites`, `recovery` and `sessions` use SHA-256 digests of random secrets. Sessions carry expiry and persistence. `attempts` holds short-lived counters. `reservations` keeps hashed name skeletons, including retired names. Low-entropy name hashes can be guessed. |
| Member review in that database | `self_registered` gates profile export. `intake` stores comments, replies, pinned proposals and private account reports, their authors, decisions and reasons. `paper_blocks` and `moderation_log` hold scope and action history. Treat the full database and its backups as private review material. |
| Browser | Secure, HttpOnly, SameSite=Lax, host-only cookies at path / for session, form nonce and temporary setup. No account data in local storage. Eight recovery codes appear together once. Anyone holding a code and the login name can reset the password. |
| Private editor and review stores | Original grant keys, submitted text, review and decision records, timestamps and historic credits. These may outlive login access. The public builder never queries them. |
| Reviewed Git checkout and subsequent releases | Only the public projection in `site/people/<handle>.yml`, explicit public credits and derived public project names. The YAML id is the public address. Never include a grant key, contact address, credentials, private paths, raw review threads or activity logs. |
| Operator output | Setup link, invitation or fixture passwords go only to a new private file outside the checkout, mode 0600. Protect its parent directory and remove the file after secure delivery. Never attach it to a review or bundle. |

Keep database files, journals, snapshots, operator output and logs outside all
web and Git roots, with private parent directories and protected backups.
A database reader can learn contact details and relationships and try password
guesses offline. A database writer controls every account. Protect the host
and restrict access to the release checkout separately.

## Requests and authority

Serve through one trusted HTTPS origin. Forward `/account/*` and **exactly**
`/api/me` to the editor handler without a prefix. Preserve the canonical Host
and Origin. For `/edit/*`, strip the path prefix and supply trusted
`X-Forwarded-Prefix: /edit`. The latter selects the editor's existing private
`/edit/api/me` representation. Drop client-supplied forwarding headers and set
the actual client address as the final forwarded hop. Keep the listener and
internal collaboration calls private. Disable shared caches and cross-origin
reads. Review access and error logs for invitation paths, query strings, IPs,
cookies, headers and bodies before issuing real accounts.

The public bar requests only the signed-in person's name, address, test badge,
profile export status, editor and decision availability, optional private
waiting count and sign-out form token. An unavailable inbox yields null.
Without scripts the static link leads to the server-rendered settings or
login page. Account pages accept `?lang=fa`. All ordinary site pages remain
readable signed out. A successful export can precede the corresponding static
release, so a profile link may be early during that interval.

Every account form posts a token bound by HMAC to a random browser nonce,
action and current session. Requests require an exact HTTPS Origin, a bounded
URL-encoded body and unique fields. The handler rejects absent or null Origin.
Use same-origin referrer policy on these pages so a normal POST carries the
origin under the [Fetch rules](https://fetch.spec.whatwg.org/#append-a-request-origin-header).
Setup links use no-referrer and redirect to a clean form with a 15-minute
setup cookie. GET does not consume the invitation. Existing JSON editor
actions retain their custom-header and authorization checks. The account
pages disallow scripts, framing and cross-origin form submissions.

Cookies at the site root reach every route on the host. Strip them before
unrelated handlers. Untrusted scripts or HTML on the same origin could use
the signed-in browser despite HttpOnly and CSRF checks. Isolate untrusted
previews and uploads. A stolen setup link can be used before its intended
recipient. A stolen session works until rotated, expired or revoked. Browser
history and restored tabs may outlive a session.

* With `features.open_copies` enabled, every confirmed person can make
  a private copy and propose on each open paper. With it off, invited
  reviewers retain their scoped access. Paragraph discussion requires
  `features.paragraph_comments`.
  The server derives these capabilities from the open manuscripts on each
  request. It never writes a wildcard or reviewer grant for a new reader.
  A reviewer can also work within explicitly granted roots.
  Author and maintainer use the editor's author permissions in their project.
  A scoped author cannot administer the site-wide join queue. Wildcard
  grants are privileged. WLF stays excluded even for wildcard holders.
* Recheck the account and roles on each authenticated request. Revocation,
  disablement, expired grants, deletion and pending recovery acknowledgement
  block ordinary account access. The human decision gate also requires a
  person session and `OSOS_MADE_BY=person`. An AI account cannot obtain one.
  Agent bearer credentials remain draft-only. An operator must still verify
  who controls a purported human account.
* The test flag is independent of the name. Settings, editor and profiles
  identify test accounts. Public work carries TEST. Test entries appear in
  a closed group in the people list. Hiding an entry from this directory
  leaves the URL, public JSON, Git and credited work accessible.

## Login, abuse and recovery

The English and Persian form at `/account/signup/` works without scripts.
In open mode it asks for the sum of two small numbers. Persian and Arabic
decimal digits work. The server signs the question with an in-memory key
bound to the browser's form nonce. A correct answer expires in ten minutes
or the attempt window, whichever is shorter. It is spent even on a failed
name claim. A supplied invitation must still be valid. A script-free address
suggestion neither reserves a name nor checks availability.

Both modes allow eight signup attempts per client and sixty overall per
900-second window by default. Checks precede password hashing and reservation.
Bad answers count. A client over its limit stops spending the shared budget.
The forwarded client must come from the trusted final hop. IPv6 uses a /64
and mapped IPv4 shares the IPv4 bucket. The global bucket survives restarts.
Registration failures never identify a particular account. The same applies
to reports for unknown handles. A successful registration necessarily reveals
that a name could be claimed.

### Open paper boundary and moderation

`features.open_copies` ships off. It is independent of open registration.
Use the same setting during the paper build and at runtime. Rebuild the
paper links and editor assets together. The public link carries a local
`next` with `do=copy`, paper slug, language and optional paragraph fragment.
The sign-in or recovery confirmation POST opens or creates the copy.
The editor GET checks ownership again and includes a script-free paragraph
view of the private draft. Editing requires JavaScript.

An open paper has an entry in `proposals.allow` and `proposals.papers` with
a single manuscript and a positive `released_version`. The open science paper
is pinned to version 2. At release, check the tag against the public version
and advance this number with the release. A missing tag fails closed. Member
copies use a separate mirror of the tagged text. Private, blind, sandbox and
WLF manuscripts remain outside this path, including WLF aliases and the
isolated text experiment. A member can reopen one private copy per paper.
Only the owner can read and save that copy. Shared files, private reviewer
threads, live typing, decisions and invitations require separate authority.

The copy route accepts the public paper slug. A member without a project
grant can see released paragraphs and admitted member discussion only.
New member comments and replies, and proposals from pinned copies, spend
one budget across all papers. The first seven days allow five submissions
in any rolling 24 hours, then fifty. Age starts at enrollment, independent of
when the invitation was issued. Declined and removed submissions still count.
The inbox stops taking held work at 500 entries. A submission is limited to
one million bytes of serialized content including both proposal snapshots.

Before any approval, every submission is held privately. Neither a second
submission nor a week of inactivity bypasses the hold. A moderator sees
“new contributor, first contribution” in `/account/inbox/`. Accepting a
comment shares that item with members where comments are enabled. Later
member comments can appear directly. A proposal always takes a first look,
one pending admission per person per paper. Admission sends the pinned
version into the existing private suggestion workflow. Merging still requires
a separate paragraph decision. Held material never supplies public counts,
shared marks or private reviewer threads. The sender can check the proposal
status even after discarding a copy. Self-registered profiles wait for
admission before the offline export can include them.

Use the contributor inbox from account settings or the editor. An author
or maintainer can block someone who contributed on their paper and remove
all their member submissions there. Site-wide authority is required for a global
block, which disables login and clears sessions and setup links. Site-wide
removal also queues profile removal at the next export. These are separate
actions. Removal clears intake text and withdraws outstanding proposal marks.
It preserves merged words, historic credit, private working copies, safety
reports and audit history. Old Git history and previous releases can persist.
The operator must handle a safety withdrawal of already published material.
No self-moderation or automatic action against privileged grants. Decisions
require an active human session, a current grant, a reason and
`OSOS_MADE_BY=person`.

Signed-in people can report a profile address privately at `/account/report/`.
Reports go to site moderators, with three attempts per account and forty
overall per attempt window. Reports stay separate from paper decisions.

### Threat model update

* A script can solve arithmetic. It adds friction without contacting another
  service or proving personhood. Shared networks can exhaust one budget,
  distributed registrations can fill the global bucket and aged accounts
  can coordinate abuse. Monitor saturation, storage, moderation capacity and
  false positives. Returning to `invite` stops code-free enrollment while
  existing accounts remain active.
* Never trust a pen, AI disclosure or submitted markup. Reserved staff names
  and confusable checks reduce impersonation. Editors escape inbox text.
  Isolate preview and review code from the release origin. Test revocation,
  copied links and stale grants with multiple browsers before cutover.
* A full queue or private copy pool can deny service. Existing Git copies
  have a twenty-copy ceiling per paper. Monitor disk and stale drafts.
  A crash across SQLite and private Git can leave partially written marks.
  Compare the ticket, pinned revision and private threads before retrying or
  restoring. Restore the stores together and reapply blocks and withdrawals.

Passwords default to 15–256 characters with no trimming. Use Argon2id through
argon2-cffi if available. The [OWASP scrypt fallback](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
uses a random 16-byte salt, N = 131072, r = 8, p = 1. Keep the chosen runtime
available, especially when restoring Argon2id verifiers. Missing handles incur
a password hash too. Use library verification or constant-time digest
comparison. Login and recovery return matching failure status and copy for
missing and incorrect names. Public profiles and the success of a valid
registration inherently reveal some name availability. There is no separate
availability or password-reset lookup.

After five failures, delay the client and login-name pair for 30 seconds,
doubling up to the window. Recovery has its own pair. Password and deletion
attempts use a session bucket. Limit clients to 60 account submissions per
window except sign-outs. The client key uses a random process-memory HMAC
key. Expired buckets are purged during subsequent submissions. A restart
resets client throttles, shared connections share a budget, and multiple
workers or distributed traffic weaken this defense. Add trusted edge limits
before opening registration. SQLite serializes claims and resets. Hashing
under the write lock costs memory and can delay other writers. Check capacity
and busy errors under load.

Rotate the session at sign-in, signup, confirmation, profile changes and
credential replacement. The default cookie lasts for a browser session with
a server-side seven-day ceiling. Remembering the device opts into 30 days.
Signing out everywhere invalidates all sessions. Rotate all sessions and the
entire recovery set on password change or recovery. Each code has 28 random
base32 symbols in groups of four. A pending session cannot enter the editor.
An interrupted acknowledgement requires signing in again for fresh codes.
Losing both password and codes means losing access. There is no email reset
or operator bypass for an enrolled account.

## Identity, credit and deletion

The login name is a normalized pen name or the permanent ASCII profile
address. Both share a reservation namespace. Normalize Persian and Arabic
letter variants and use [ICU confusable skeletons](https://unicode-org.github.io/icu-docs/apidoc/released/icu4c/uspoof_8h.html).
Reserve staff, system, AI and curated names. The Linux runtime needs system
libicui18n and PyYAML for enrollment and renaming. Missing ICU fails closed.
Review collisions and rebuild reservations from a protected snapshot before
changing Unicode or ICU versions. Similar names can still mislead readers.

Account holders use their chosen pen across projects. The legacy pseudonym
module remains for anonymous blind work and earlier records. A shared pen
can connect projects. Do not promise anonymity to account holders. The
migration preserves ownership by grant key, leaves old bylines intact and
never infers that two pens are the same person. Pre-migration work does not
gain a new public handle automatically. Curated profiles remain reserved except for their verified owners.

### Claiming an existing profile

For new migrations a trusted private grant can carry `profile_id` equal to
the public page slug. Enrollment binds that slug to the grant key in the
private `profile_owners` table. The public name and handle must match the
page exactly to use its reservation. Staff names and lookalikes stay blocked.

For an already provisioned account whose original grant lacked this field,
use a reviewed private JSON object mapping public profile slugs to original
grant keys (`users` keys from the migration). Verify ownership independently
before supplying this file. Never derive it from a current name or handle.
Keep it outside Git. On a stopped private snapshot, run

```sh
python3 -B tools/accounts.py rename --db "$snapshot" --account "$current_handle" --to-profile "$slug" --owners "$private_map"
```

Omit `--owners` when the binding already exists. The default checks the
change in memory. Add `--apply` only after review. The previous names stay
reserved. Credentials, roles and historical credits stay with the same grant.
Review any already exported old page separately before the next export.
The command neither writes public files nor redirects old addresses.

Settings update the signed-in row and queue a public export. A separate
operator command commits changed profiles as OSOS Platform with the pen
credited. It checks the destination, rejects unrelated changes and uses only
the public fields. The editor process needs no permission to write profile
commits. A failed export stays queued. Inspect any partially completed local
Git operations before retrying. Git and SQLite cannot commit atomically.
Only the normal reviewed build and release can make a change visible.

Public projects are allow-listed grants, never typed claims. Contributions
count credited public commits for acceptance and comments, plus explicitly
credited public records. A batch accepted in one commit counts once per
contributor. Private comments, unassigned work, blind projects and WLF are
excluded. Public paper history resolves the stable `Account-credit` trailer
against the exported pen without looking up historical aliases.

Deletion requires the current password and an explicit credit choice. Revoke
access and remove credentials, sessions, codes, roles, email and bios
immediately. Retain the disabled grant stub, address and reservations to
prevent reassignment. Keeping credit retains a minimal named profile. With
anonymous credit the next export removes the file and the next build removes
its page and uses “a former contributor” in account-linked history. Earlier
Git commits, copies, review records, caches, backups and independent citations
can retain earlier names and text. This is not retroactive erasure.

## Offline rehearsal and configuration

With no `OSOS_EDITOR_DB`, the existing invitation store remains available
and account routes stay off, even if `signup` is set to `open`.
`OSOS_EDITOR_STRICT=1` requires a database or an explicit JSON fixture.
A missing configured database fails closed. Use a disposable private
directory and scratch checkout for
these examples. The default migration tests the actual mapper on a temporary
copy. For an existing SQLite snapshot omit `--source`. With no source and a
new destination the applied migration creates an empty store.

```sh
python3 -B tools/accounts.py migrate --source "$fixture/users.json" --db "$fixture/people.db"
python3 -B tools/accounts.py migrate --source "$fixture/users.json" --db "$fixture/people.db" --apply
export OSOS_EDITOR_DB="$fixture/people.db"
python3 -B tools/accounts.py create-author --origin https://test.invalid --out "$fixture/owner"
python3 -B tools/accounts.py invite --project "Open science paper" --role reviewer --out "$fixture/reviewer"
python3 -B tools/testusers.py create 2 --out "$fixture/passwords"
python3 -B tools/accounts.py export --repo "$clean_profile_checkout"
```

The first upgrade invalidates old sessions. Regular grants retain their
scope, expiry, revocation, stable ownership and test flags. Practice sandboxes
stay separate. Valid reusable JSON invitations and unused SQLite invitations
become single-use password setup through either original URL format. A spent
or revoked invitation cannot become a fresh login. Renew eligible unclaimed
spent grants only after checking ownership. Review bundled links separately
because their other authority is outside this account system. New invitations
and author setup expire after 24 hours. An invitation with no project only
creates an account with the same open-paper rights. Author setup defaults to
wildcard unless scoped with `--project`. No privileged role is automatic.
Repeat the platform migration on a stopped snapshot before upgrading an
existing platform database. The additive intake migration preserves sessions.

| Configuration | Default |
| --- | --- |
| `signup` in editor configuration | `invite`. Only `open` permits code-free accounts. An explicit `OSOS_SIGNUP` overrides the file. Other values fail startup. |
| `OSOS_PASSWORD_MIN`, `OSOS_SESSION_HOURS`, `OSOS_REMEMBER_DAYS` | 15, 168, 30 |
| `OSOS_ACCOUNT_TRIES`, `OSOS_ACCOUNT_WINDOW` | 5 attempts, 900 seconds |
| `OSOS_PUBLIC_PROJECTS` | JSON mapping of the civic paper and site root labels to public slugs |
| `OSOS_NOTIFICATION_EMAIL` | Off. Setting 1 permits private storage only. No outbound delivery code runs. |
| `OSOS_PASSKEYS` | Off. Enabling fails closed until WebAuthn registration and assertion verification are implemented. |
| `OSOS_MADE_BY` | No human decision authority unless explicitly set to `person` |

Before any cutover rehearse backup and restoration with the editor stopped.
Verify grant counts and both deletion choices. Revoke sessions and inspect
spent invitations after any restore. Never switch to a stale JSON snapshot
after writes. Check the proxy split, cache policy, real browser cookies,
Persian keyboard and screen-reader flow, multiple sessions, privacy gate,
profile links, stale generated files and WLF denial in isolated staging.

Run `python3 -B tests/test_open_signup.py` for in-memory HTTP and SQLite
checks with the Git and privacy boundaries simulated. Run
`python3 -B tests/test_platform.py` and
`python3 -B tests/test_account_pages.py` for disposable database, HTTP handler
and public build tests. Include `tests/test_editor_accounts.py`,
`tests/test_testusers.py`, `tests/test_paper_history.py` and
`tests/pw_collab_journey.py --offline` in integration checks. These tests do
not establish live TLS, proxy behavior or production readiness.

## Decisions for the author

* Approve the private migration, log policy, backup retention, human author
  scope, proxy routes, trusted checkout and reviewed release sequence before
  switching over. No automatic migration or export job is enabled.
* Confirm permanent public Git history for both biographies. This follows the
  requested public-field export. Fable recommends keeping biographies in the
  database to make withdrawal easier. Keep real exports off pending review.
* The open-signup decision is made. Keep the release switch at `invite` until
  the coordinator verifies the release pin and moderator coverage. Confirm
  retention and appeal handling for reports, the pilot limits and Persian copy.
  Keep paragraph comments, notifications, paid delivery, public copies,
  historical alias linking and assisted recovery off pending review.
* Keep passkeys off pending review of a maintained WebAuthn verifier,
  relying-party origin, challenge lifetime, user verification and enrollment
  and removal with reauthentication. No verifier was installed.
