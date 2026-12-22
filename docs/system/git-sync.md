# Work on a private paper copy with Git

AI draft, not reviewed by a person.

The English copy page offers **Work on this outside OSOS** only when
`features.git_sync` is literally true and the signed-in member owns a
configured copy of an eligible released paper. WLF is always excluded.

1. Clone the private repository shown in the panel.
2. Edit `paper.md` and push to main with the displayed pen name and email.
3. Choose **Check my Git copy** or enter the HTTPS clone URL of a verified
   mirror. Compare overlapping paragraphs with the latest release. Bring
   the wording into the private copy and use the ordinary proposal form.

Checking is manual. No webhook, network fetch or background worker runs.
Each check reads the whole series since the pinned base, up to 32 linear
commits. The forge receiver validates identities and text patches. Only
the resulting wording goes to the ordinary copy writer. Commit messages
and Git identities stay outside review. The existing proposal form handles
the reason, claims, moderation, credit and owner decision. Closing the
form leaves a private save. A changed preview requires another check.
Private unpublished edits remain subject to the existing owner review.

## Private adapter contract

Use a separate `forge_host` serving private repositories at
`https://<host>/<account>/<paper-slug>.git`. A trusted operator supplies
`git_copies` in private editor configuration keyed by the copy record's
`id`. Each entry binds its `uid` and `slug` to an absolute, operator-controlled
bare `repo` and a pinned full commit `base`. Seed a clean history with only
a regular non-executable `paper.md` matching the released copy base.
Never expose editor worktrees or manuscript history. Refresh or remove the
binding on copy deletion, base update, account change or loss of access.

Optional `verified_external` contains an independently verified owner’s
HTTPS `url` and local bare mirror `repo` sharing that seed. Only the exact
configured URL selects the mirror. Keep mirror configuration, hooks and
filesystem under operator control. Contributors can supply Git objects
only. No credentials or remote access are needed by the editor.

Run `python3 -B tests/test_git_sync.py` with a writable sibling directory
named `osos-scratch-gitsync` for the bare repository test. Set `NODE` if
Node is outside PATH.

## Decisions for the author

Keep the switch off pending approval of private repository provisioning,
access revocation, storage limits and who verifies external ownership and
maintains the mirrors. No host or account was provisioned.
