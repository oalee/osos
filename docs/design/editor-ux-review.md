# First visit to the writing editor

20 December 2026 · English · AI draft, not reviewed by a person.

The most consequential ambiguity was the word **Live**. Two people could see the same sentence while the last write was still pending. A co-writer also had to work out whether that sentence was in the paper or in a private section draft.

## What each person can do

| Entry | Where typing goes | How to review |
| --- | --- | --- |
| Co-writer opening an invitation to a section | Into that private draft, shared with the people in the room. The heading identifies the paper and section. The role and names appear above the text. | No manuscript access comes with this invitation. The owner can open the same draft from Write together, under More on a phone. |
| Owner opening the paper | Rich text opens on a first visit. Editing changes the shared text directly. Suggesting tracks insertions and deletions. An explicit Source preference still opens Markdown. | Select words and use Comment or Ctrl+Alt+M. Review suggestions opens the cards. Accept keeps the wording. Reject opens a reason box for an inline suggestion. A proposal from a copy uses Decline and asks for a reason. |
| Invited reviewer or contributor with a copy | Reviewers suggest on the manuscript. A personal copy has its own editing controls. | A comment can quote a selection or use the current paragraph. The author decides what reaches the paper. |

## Confusions ranked by impact

| Rank | What happened | EDITOR-UX | Status after EDITOR-UX-2 |
| --- | --- | --- | --- |
| 1 | Reconnecting could announce a save just from syncing. A write already in progress could answer a later save request before the second snapshot reached storage. A failed flush could still lead to naming a version. | The client waits for the relay to confirm its own request. Later edits stay pending. Offline and retry messages say to keep the tab open. Leaving with outstanding edits triggers a warning. A failed save stops the named version. | Fixed. Naming a version checks the document and live session again after saving. History uses a newer save received while the writing view was hidden. |
| 2 | The section dialog said Live beside a large empty area. I could see neither my role nor the other writer without looking for a cursor. | The draft names the scope, the effect of typing and who is present. It distinguishes live connection, saving, saved and disconnected. Close is reachable at the top. The manuscript's initials open a list with names and sections. | Fixed. The invitation keeps the paper, section and role after a failed open. During a disconnect the writer still sees their own role and name. Peers reappear on sync. |
| 3 | The owner's first successful connection switched Rich text to Source. At 375 pixels there was no visible mode switch, and Comment came after a row of formatting commands. | Connecting preserves the view. Editing, Suggesting and Comment come first. The selected mode has a pressed state. On a phone More has Files and the alternative view. A reviewer sees the fixed Suggesting label. | Fixed. Only an explicit view choice changes the preference. A late connection respects a return to Rich text or History. A personal copy restores author controls. |
| 4 | On a phone I could accept everything before seeing individual suggestions. The reason dialog could appear behind the card sheet. | Review suggestions counts open suggestions and goes to the first card. Batch actions follow the cards on a phone when multiple changes qualify. The reason dialog sits above the sheet. Changes still opens the separate proposal review. | Fixed. Phone batch actions use the distinct eligible suggestions on the sheet. Submitting a reason rechecks eligibility. Close returns focus to the control that opened the sheet. |
| 5 | A comment on the first Source paragraph could lose its first letter. A failed send could report success. | The whole first paragraph is quoted. A detected disconnect keeps the draft open. An unconfirmed comment can be retried without inserting a second mark. | Fixed. A draft stays available while sending, after a moved selection or if the reply is lost. Retry recognizes a matching thread received by polling. Switching documents requires sending or cancelling the draft. |
| 6 | More could leave keyboard focus behind the menu. A failed History request removed Back to writing. Choosing another save quickly could show the wrong diff. | More focuses its first available command. Tab stays in the dialog and Escape returns to its opener. History keeps a way back while loading and on error. Only the latest selection fills the detail pane. | Fixed. History offers a retry and identifies the selected save. A restore checks for navigation, a different selection or intervening edits. It announces success only after saving. |

## Walk and evidence

This was a fixture walkthrough by an AI agent. No participant study or live service was involved. I used the local editor HTTP handler with temporary in-memory SQLite accounts, an owner and an invited co-writer. The section was writable by invitation. The paper stayed unchanged and direct manuscript saves and decisions were denied to the co-writer. The separate proposal exercise returned a round, accepted one paragraph and declined another with a reason.

The sandbox denied the requested scratch directory, loopback sockets and the native browser trial. I ran the real Yjs relay and client over an in-process transport and used DOM fixtures for controls. The layout check used disposable Qt WebKit screenshots in memory at **375 × 667** and **1366 × 768**, light and dark. Each pass covered the private section, first manuscript view, open suggestion and offline state. The captures used editor markup and styles with compatibility substitutions for newer CSS, sample content and simulated editor surfaces. They do not establish native Tiptap selection, mobile keyboard geometry or full browser interoperability.

1. In the baseline phone fixture, three people and the view switch left about 39 pixels for the title. In the first revision the title got about 189 pixels, the draft showed both names and the primary actions moved ahead of formatting. The toolbar still squeezed the labels.
2. The second revision kept the buttons at their content width, shortened the phone menu to Raise and moved the offline warning above the writing area. The title, mode, Comment and Raise were readable at 375. The formatting strip scrolls horizontally. The 1366 layout keeps Rich text and Source side by side in the header.

### Follow-up checks for EDITOR-UX-2

The first review described repairs in every row. The status column records the remaining cases found in a second fixture walk. “Fixed” means covered by local checks. A person still needs to try the editor on a real phone.

I checked the offline section, History comparison and manuscript review entry at both sizes in both themes. The sandbox denied the requested scratch directory and native browser startup. The baseline and two revisions used 12 in-memory Qt WebKit captures each, with sample text, simulated controls and CSS substitutions for grid and newer units. No screenshots were retained.

1. The first revision separated the offline warning from the text and left more room for comparing changes at 375 pixels.
2. The second centered the History heading between the controls, distinguished the selected save from other named versions and emphasized Review suggestions on the phone. The role and warning remained visible above the draft in both themes.

The offline tests exercise delayed responses, switches between views, a failed invitation, selection of an exact group of suggestions, repeated sends, and a restore interrupted by another edit. A draft kept in the tab can still be lost if the tab closes.

## Repeating the checks

Use the existing editor dependencies. The offline build accepts Node on PATH or via NODE and an existing dependency directory via NODE_PATH. Keep the static application and the relay from the same revision because save confirmations now carry a request number.

```sh
editor/build.sh --offline
python3 -B tests/test_editor_ux.py
python3 -B tests/test_c16.py Texts.test_fourteen_screens
python3 -B tests/test_cj1216.py
python3 -B tests/test_open_step1.py
python3 -B tests/test_journey_fix.py
node tests/writer_comments.mjs
```

The relay test deliberately fails one write and checks the retry. History uses fixture revisions, including two out-of-order replies. No on-disk recovery guarantee is implied by the offline warning. Closing a tab before confirmation can still lose work.

## Decisions for the author

No new decision or spending is required for these repairs. Section invitations and co-writing remain off by default. A route from private section drafts to the manuscript would need a separate decision about consent, credit and review. This change adds no such route. WLF remains excluded.
