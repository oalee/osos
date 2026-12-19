# Farsi plain texts and the Git guide

AI draft, not reviewed by a person.

## Review boundary

The invitation scope is `Farsi plain texts`. Its working document contains three sections with stable section numbers for paragraph comments. The first uses the Farsi question and full answer from nine explicitly selected Q&A records. The FAQ uses the selected records’ short answers in FAQ order. The last section uses the Farsi title and lay summary of the OSOS design and civic technology projects. English manuscripts, WLF, source metadata, citations’ internal keys, approval records and study data stay outside the workspace.

Run `python3 -B editor/plain_texts.py` to print the initial draft for review. The command writes nothing to the editor. After approval, a separate private Git repository named `osos-fa-plain` beside the review directory would hold only `farsi.md`. Start that repository with the reviewed draft. Never regenerate over edits. The editor uses a fixed path and rejects alternate paper mappings, aliases, symlinks, hard links and extra files. Keep this repository and its copy mirrors out of publication and public Git.

The switch `features.farsi_texts` is off. Both it and the exact entry in `proposals.allow` are required. Give an invited person a reviewer grant for that label. A human author or maintainer for that scope reviews proposals. The Farsi contribution page and account link open `/edit/?lang=fa&paper=farsi-texts`. A copy starts from the clean working text. New paragraphs and claims need a source. The sender confirms the answer stays within the original claim. Only the reviewer’s own copy is editable directly. The original uses the existing private marks and review history.

Use the existing separate gates for paragraph comments, inbox, invited inbox, numbered proposals, rounds and proposal outcomes. The private numbered page is `/fa/texts/changes/<number>/`. Public copies, automatic member access, paper lists and manuscript publication do not include this room. If the update feature is later approved, pin `proposals.farsi_released_version` to a positive integer matching the reviewed tag `paper/farsi-texts/vN` in the private repository. A paper release cannot supply this pin.

Acceptance changes only the private working document. A human compares the result with the original Q&A, short answers and summaries before any separate source edit or release. Check the source links, consistency between full and short answers, claim scope, privacy, credit and review status. Turning the room off leaves the document, copies, review data and decisions intact.

The independent `features.git_guide` switch is off. A clean static build with it on produces `/{en,fa}/contribute/git/` before indexing. The bilingual table maps Git vocabulary to contributor actions. Its links grant no access.

## Offline acceptance

Run `python3 -B tests/test_c16.py` and `python3 -B tests/test_editor_i18n.py` with Node available or set NODE to its executable. Run `python3 -B tests/test_prose_diff.py` with the existing editor dependencies. The fixtures simulate storage and HTTP. The startup check executes server.py with OSOS_EDITOR_DB and in-memory accounts, replacing the listener, background workers and file operations. Browser and deployment checks are separate.

## Decisions for the author

- Approve the Farsi wording, selection, private seed and reviewer assignments after a fluent reader checks them.
- Decide whether to enable the room, private proposal routing and supporting review features after a private rehearsal. Choose whether to pin reviewed versions for updates.
- Decide whether to expose the bilingual guide. Both new switches remain off. There is no paid dependency.
