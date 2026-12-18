# Step 9 release rehearsal

AI draft, not reviewed by a person.

The default publish workflow is unchanged. The new path uses a private
`site/_build/rehearsal/<id>/output/{html,variants}` and atomically switches
only `rehearsal/current`. Keep that directory outside all public routes.
It never switches production `live`, edits snapshots, freezes pages, prunes
releases or starts preview services. Preserve the existing snapshot store,
film assets, legacy readers and C1 fallback for a future cutover.

## Offline verification

Run `python3 -B tests/check_release.py` and `python3 -B tests/test_infra_check.py`
with Python 3.11+, PyYAML, Poppler pdftotext, OpenSSH ssh-keygen and Ghostscript
ps2pdf. The tests use temporary build, PDF and signing fixtures and intercept
Git calls. They require no production data, Docker, credentials or network.

## Operator workflow

Use a dedicated clean checkout on a trusted builder. Output isolation alone
does not sandbox code. The actual build still needs the project's external
sources, pinned assets, privacy checks, Docker and dependency access. It can
write intermediates in the checkout. Never give it signing keys. The full
build sets OSOS_STAGING to a fresh directory, skipping the server section.
The filter mirrors the live exclusions from tools/promote_staging.sh.
Keep both in sync. No shell-only builds qualify.

Provision a trusted read-only policy in `/etc/osos/release`. Its
`printed.json` maps each versioned PDF and any other non-alias PDF path
relative to output, e.g. `html/papers/open-science-civic-tech/v1.pdf`,
to the lowercase SHA-256 of exact UTF-8 bytes from
`pdftotext -layout -enc UTF-8 independently-reviewed.pdf -`. Include page
breaks. Review the reference against the tagged manuscript independently.
Never learn it from a candidate. Keep old entries for rollback. Latest must
match the newest numbered PDF byte for byte. Pin Poppler across machines.
The OpenSSH allowed_signers file binds principal `person` to the reviewer's
public key. Only the reviewer on a separate trusted machine should have
access to the matching encrypted person.key. An environment variable alone
cannot authenticate a person.

1. For a local rehearsal run `python3 -B tools/release.py prepare` at a
   clean committed revision. Inspect the printed ID and private manifest.json
   alongside output. Check all source history and tag objects, metadata,
   rendered pages, links, search, images, films, snapshots and PDF text for
   correctness and privacy. The automated checks cover file hashes, printed
   text, paper versions, feed commit and landing markup only.
2. Transfer the candidate to the same relative location on the review
   machine. After review the person runs
   `OSOS_MADE_BY=person python3 -B tools/release.py approve ID` using trusted
   code. Return only manifest.json.sig. The SSH signature covers the exact
   manifest including its predecessor and release ID in namespace osos-release-v1.
3. For an offline switch run `python3 -B tools/release.py promote ID`.
   Inspect current/output. Repeat with another approved build, then run
   `python3 -B tools/release.py rollback`. This follows the signed predecessor,
   rechecks its approval, all bytes, PDF text, RTL and local tag objects and
   commits before the atomic switch. Later tags can remain. No refs move.
   A missing predecessor, moved tag or damaged target stops the switch.
   Keep the store private with one trusted writer and retain both releases.

## Optional publish integration

**Leave OSOS_RELEASE_GATE unset.** With value 1 and no OSOS_RELEASE_ID,
publish.sh takes its normal lock, scans and commits, calls prepare and exits
before pushing. After human approval, a second locked invocation with the
same flag and OSOS_RELEASE_ID set to the reviewed ID repeats the privacy
gate and calls publish instead of local promote. This step **does push**
approved main and paper/&lt;slug&gt;/vN objects to named remotes forge and github,
excluding WLF, before switching only the rehearsal pointer. Use it instead
of step 3, never after switching to that ID. Do not invoke the internal
publish subcommand directly. It assumes the wrapper's privacy scan and lock.
Each remote must support atomic pushes. On a partial failure inspect both
remotes and retry the same signed ID after reconciliation. No force pushes.
Other mirrors and production deployment are outside this opt-in path.

## Decisions for the author

- Select an independent reviewer, signer custody, approved text baselines
  and protected remotes. Decide whether outgoing history is safe to mirror.
- Approve builder isolation, dependency pinning, external source revisions,
  storage retention and any costs. Keep WLF out of collaborative editing.
- Before a production switch, decide how to stage and sign final snapshot
  metadata and page freezes, migrate the previous release, and verify
  snapshot URLs, films, fallback readers and browser behavior on rollback.
