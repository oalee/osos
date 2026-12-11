# The first session with your supervisor: one page

Written by Claude (AI), 2026-12-11, after rehearsing every step below with two browsers on a practice copy (never the real paper). Pictures of each step: `dev/shots/2026-12-11/n3/`. Not yet reviewed by a person.

## Before the day
1. Make her invite with the role **author** (reviewers cannot type together). Send her the link and one line: "Open it. You land in **Source**; that is where we see each other type."
2. Tell her the name she will carry. The paper is double-blind, so you both appear as animal names (for example "Steady Beaver"), also in History. Tell her hers before you start.
3. Open the paper yourself, click **Save version**, give it a name ("Before the session"). It is your way back. Know the way: **History**, pick the line "Version: Before the session", **Restore this version**. The line shows in History even when nothing had changed since the last save (then it says "No text changes in this save"; Restore brings back the text as it was then).
4. Check the little round "Live" badge next to the people circles in Source. If it says "Not live: saving normally", ask for help before she joins.
5. Do not restart the editor service or run scripts on the paper while she is in it.

## During the session (say this out loud, step by step)
1. **Open the chapter.** She lands in **Source** on her first visit (when live typing works for the document; check the green "Live" badge); you click **Source** if you are in Rich text. Rich text does not show each other's typing; a grey line at the bottom says so ("Typing together works in Source") if you switch to it.
2. **Type together.** You will see the other person's cursor with her animal name. Two people in one paragraph is fine. Nothing needs a Save button: the bottom line says "All changes saved".
3. **Comment.** Select words in Source, click **Comment** (or the small chip), type, press Enter. The other person sees the card at the right within seconds.
4. **Reply.** Type in the reply box on the card, press Enter.
5. **Resolve.** Click **Resolve** on the card. The comment moves to "Resolved" and can be reopened. The words stay.
6. **Suggest.** Suggestions are made in **Rich text**: click **Suggesting** (top right), select words, type the new words. In Source use "Suggest replacement" in the bar.
7. **Accept.** The author clicks **Accept** on the card. The words change; no marks are left.
8. **Save a named version.** Click **Save version**, name it, press Enter. A green message confirms it.
9. **If the connection drops.** The badge turns orange ("Offline: kept, will be sent"). Keep typing: your text stays in this window and is sent when the network returns, and both texts join without doubling. Do not reload the page while offline.
10. **History.** Click **History**. Each line has an animal name and a time; click one to see exactly what changed.

## After the session
- Bottom line says "All changes saved". Open History and read the newest entry.
- Nothing is public until you publish; the editor never publishes by itself.
- Your real names are shown only after you decide to reveal them (a separate step; do not do it without her agreement).

## What may surprise her (seen in the rehearsal)
- On a phone the top bar is one row: the file name (tap it to see the list of files), the people circles, Rich text / Source, and **More**. Comments, Resolved, History, Save version and Invite a guest are under **More**. The Comment strip appears at the bottom when she touches the text; the Suggest buttons only while words are selected.
- If live typing cannot start for the document she opens, she lands in Rich text (the grey line at the bottom points to Source).
- After the other person saves, a blue line "Changed by <animal name> at <time>. Dismiss" stays at the top until you click **Dismiss**. It is only information.
- A brown message can say "This file already had changes in Git that are not committed. They are included in the next save." That is only information; nothing to do.
- Switching Rich text to Source used to add one empty line at the very top of a file after a Rich edit (found on a plain file with no front matter; tested on practice files with and without front matter). That is fixed and covered by `editor/test/live/rich-source.js`; if you still see an empty first line, delete it and tell us.
- Old entries in History made before the double-blind setting show as "Earlier author".
