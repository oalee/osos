# Try collaboration

## Try it yourself on one computer

Use a development checkout with Git, Python 3, PyYAML, Node and the editor’s existing dependencies in `editor/node_modules`. From the top of the checkout run

```sh
private=$(mktemp -d)
python3 -B tests/scenarios/manual.py --out "$private/links"
```

Leave this terminal open. Open the **links** file in the private folder with a text editor. It contains four personal links for this run. Keep it private. Each link signs in a browser. Nothing gets published. You will see a short English paper about a river in a temporary copy of the open-science workspace.

1. Open Mira’s link in one browser and Linden’s in another browser or a private window. Two private windows may share a login. Check the names and **Test account** badges. Confirm each pen name.
2. In Mira’s window select a few words. Choose **Comment**, check the quotation and send a question. In Linden’s window select the same paragraph, choose **Comment**, expand the thread and reply. Reopen it in Mira’s window to see the answer and choose **Resolve**. An author may resolve any paragraph thread and reopen a closed one.
3. Choose **More → Sign out** in Linden’s window, then open Ola’s link there. Ola is the scratch author. Mira can choose **Propose a change**, edit two paragraphs in her copy, then **Send for review**. Include a reason and a reference for each claim.
4. Ola opens **Changes** and checks the **TEST** label and highlighted words. Accept one paragraph and decline the other with a reason. Open the proposal status link in Mira’s copy to check both decisions. Ola can reopen the earlier discussion.
5. For simultaneous typing use Ola and Ari, the two scratch authors. Reviewers work through suggestions. Choose rich text and wait for **Live** in each window. Type different words in the same paragraph. Look for both names, position markers and both edits. Reload after saving to check again.

Close the windows and press Enter in the terminal. The temporary paper, review history and sessions disappear. Discard the private file. The links expire with this run.

## Run the automated checks

Run the offline checks first. These work without a browser or a network connection.

```sh
python3 -B tests/test_people_credit.py
python3 -B tests/test_writer_comments.py
python3 -B tests/test_editor_i18n.py
python3 -B tests/test_collab_p0b.py
python3 -B tests/test_testusers.py
python3 -B tests/test_editor_accounts.py
python3 -B tests/pw_collab_journey.py --offline
```

With the local `osos-pw` image and cached editor dependencies, run `bash tests/scenarios/docker.sh`. This uses the committed files at HEAD. The container needs Git and Node. It has only loopback networking. The first line tells you which host folder corresponds to `/shots`. Each scenario uses its own temporary Git repository, editor, relay ports and accounts.

With Playwright and Chromium already available locally, use the same runner directly.

```sh
python3 -B tests/scenarios/run.py
python3 -B tests/scenarios/run.py --case two-users-live-edit
```

A **fail** needs investigation. The runner exits unsuccessfully even if just one case fails. **xfail** names a missing feature after checking the steps that work. The core scenarios require opener resolution, Persian editor controls and exact individual suggestion credit. The contribution matrix uses expected failures for its own outstanding cases. The phone runs check suggestions and discussion separately. A failure before Chromium starts leaves an empty screenshot folder. Keep screenshots private.

For profile credit the build reads only public project history and records. An accepted change credits the public account in `Account-credit` or, for older invites, the unique listed project pen in `Suggested-by`. A fix credited to a commenter can use `Commented-by` or `Reported-by` on a manuscript change (`Change: edit`, `fix`, `correct` or `accept`). Repeated trailers in one commit count once per kind and pen. Closing a private thread alone does not establish that it caused an edit. Do not copy private text or identities into Git.

The editor reads the language from the reading link or proposal URL, falling back to the browser language. Check that the controls and messages are in Persian while the sample paper still reads left to right. To run the offline browser fixture, point `FIREFOX` and `ESBUILD` at local executables and `NODE_PATH` at the cached editor modules before running `test_collab_p0b.py`.

For the optional public reading check only, use `python3 -B tests/scenarios/run.py --live-readonly` outside the offline container. It loads the public English paper without JavaScript or sign-in. It skips every editing case.

## Manage extra fictional reviewers

The manual rehearsal above needs no setup. These separate commands are for an operator using **a disposable checkout configured for a scratch editor**. Set `OSOS_EDITOR_USERS` to that editor’s private JSON file, or `OSOS_EDITOR_DB` to its existing SQLite database. Set `OSOS_EDIT_URL` to its local editor address. Check the review and copy directories in your scratch configuration first. The normal project defaults can refer to real accounts and the real paper.

```sh
python3 -B tools/testusers.py create 2
python3 -B tools/testusers.py links --out "$private/reviewer-links"
python3 -B tools/testusers.py reset --out "$private/replacements"
python3 -B tools/testusers.py cleanup --config "$private/config.json"
```

Creation adds public profile source files under `site/people` in that checkout. Keep them out of a release unless you choose to include them. Existing scoped reviewer grants for Linden Dunmore and Mira Halloway are recognized too. A profile alone cannot sign anyone in.

Both link commands replace all active test invitations and end those sessions. Old links cannot be recovered from hashes. Choose a new file outside the checkout each time. It is readable and writable only by its owner. Revoked accounts stay revoked.

Cleanup lists pending test work. With exclusive access to the scratch data, review the list and repeat with `--apply` to decline outstanding suggestions and reports, close test discussions and discard test copies. Accepted text and other reviewers’ work stay in place. Older anonymous reports and paragraph comments without a test marker cannot safely be attributed to an account.

## Decisions for the author

Reader reports stay off by default. The report scenario turns them on only inside its fixture. Decide separately whether to open reporting or include additional fictional profiles on a public site.
