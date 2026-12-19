# OSOS accounts and collaboration

ACCOUNTS-01 · 18 December 2026 · Codex (GPT-6) · AI draft, not reviewed by a person.

One person signs in to the site and editor with the same account. A public
pen name cannot prove someone's identity. Only a separate project
grant authorizes collaboration. The initial setting is invitation only. No
service, proxy, release job or mail provider is changed by this patch.

## Trust boundaries and stored data

| Location | Data and access |
| --- | --- |
| Private SQLite store selected by `OSOS_EDITOR_DB` | `accounts` uses the existing grant key, creation time, permanent public address, editable pen name, language-specific bios, directory preference, optional private email, test/AI/disabled flags and setup/export state. `grants` keeps compatible editor metadata. `roles` holds a role per root. Agents and draft submissions stay separate. |
| Same private database | `credentials` stores a salted password verifier. `invites`, `recovery` and `sessions` use SHA-256 digests of random secrets. Sessions carry expiry and persistence. `attempts` holds short-lived counters. `reservations` keeps hashed name skeletons, including retired names. Low-entropy name hashes can be guessed. |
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

* A reader has public access only. A reviewer can work within granted roots.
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

This supersedes the JSON default described in the earlier editor rehearsal.
JSON works only with an explicit test fixture. A missing configured database
fails closed. Use a disposable private directory and scratch checkout for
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
creates an account. Author setup defaults to wildcard unless scoped with
`--project`. No author or project role is automatically granted on registration.

| Configuration | Default |
| --- | --- |
| `OSOS_SIGNUP` | `invite`. Only `open` permits code-free accounts. |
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

Run `python3 -B tests/test_platform.py` and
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
* Keep public signup, notifications, paid delivery, historical alias linking
  and assisted recovery off. Separate invitations allow separate pens.
* Keep passkeys off pending review of a maintained WebAuthn verifier,
  relying-party origin, challenge lifetime, user verification and enrollment
  and removal with reauthentication. No verifier was installed.
