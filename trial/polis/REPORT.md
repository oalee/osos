# Trial: self-hosted Pol.is and an OSOS connector (local only)

Date: 2026-12-10. Status: working locally on 127.0.0.1. **Nothing published; no Caddy, site/, explorer/, provenance/ or dashboard/ touched; graph.yml not edited.**
All votes and the three participant-written statements in the trial conversation are **simulated** (scripts). Nothing is a real opinion.

## 1. Install

- Source: https://github.com/compdemocracy/polis, shallow clone in `src/` (git-ignored). Commit `440111bf0919eb7a2abc1cea8eb002fe38a2cf4a` (2026-12-09), `VERSION` 2.53.2. Licence: **AGPL-3.0** (file `LICENSE`).
- Method: the README's Docker route (`docker-compose.yml` + dev overlay + self-hosted overlay). Our files: `docker-compose.osos.yml` (binds only to 127.0.0.1, container names `osos-trial-polis-*`), `up.sh` (compose wrapper), `math-slim/Dockerfile`.
- Ports: 8103 web, API, report, embed (nginx); 8104 OIDC login simulator; 8105 DynamoDB-local (bound, unused by the web); 8106 reserved. All 127.0.0.1.
- Containers: server (Node/Express), client-participation-alpha, file-server (static report/admin/embed), nginx, postgres, math poller, OIDC simulator, MinIO, DynamoDB-local, SES-local. LocalStack exits (55), not needed.
- Deviations from upstream, each forced by this host:
  1. **Math poller uses a slim image** (`math-slim`, python 3.12 + numpy/scipy/sklearn/psycopg2, SQLAlchemy pinned 2.0.44 like upstream's lock). The official `delphi` image pulls torch + CUDA and filled the disk during the first build (disk hit 0 free). Groups and consensus still work; the LLM/topic-map ("Polis 2 / Delphi") features are not installed.
  2. Admin login is the **OIDC simulator** with a self-made local CA (openssl, since mkcert is absent). The server reaches it at `https://oidc-simulator:8104`. A real deployment needs a real OIDC provider (Auth0, Keycloak, ...), see section 5.
  3. `.env` points `INTERNAL_SERVICE_URL`, DynamoDB and S3 endpoints to compose service names, not `host.docker.internal`.
- Footprint (running): about 1.5 GB RAM in total (server 680 MB, math 130 MB, OIDC simulator 270 MB, DynamoDB 230 MB, postgres 90 MB, others small); images about 3.5 GB (incl. LocalStack 1.1 GB and DynamoDB 0.5 GB that a lean production would not need). With the full delphi image expect +5 to 10 GB disk and the poller set to 16 GB memory cap by default.
- Known rough edges found: the **report app is built with `localhost:5000` as API host** (dev port) so it fails on any other port; for screenshots Playwright rewrites that host (`pw/shots.js`). `embed.js` hard-codes `protocol//localhost` with no port, so the script embed only works on a standard port; the iframe URL works anywhere. The conversation URL in exports is `http://127.0.0.1/<id>` (no port): needs `SERVICE_URL`/domain config in production.

## 2. The conversation

- Conversation id `9tmfwkvs2p`, title "[SIMULATED TEST DATA] People can be manipulated: propaganda works" (OSOS item `bug/manipulation`). Open at http://localhost:8103/9tmfwkvs2p. Report id `r3jvzfw9jkychxzjmmxdf` (http://localhost:8103/report/r3jvzfw9jkychxzjmmxdf).
- 9 seed statements from `site/map/graph.yml` (the bug, six claims, two topics' ideas), mapping in `connector/seeds.json` (each seed has its `graph` id, e.g. `claim/prebunking-works`). Plus 3 participant-written statements.
- `connector/simulate_participants.py`: 20 scripted participants in three opinion blocks with 10% noise, deterministic seed. The count shows 22 voters because two throwaway browser probes also voted.
- Result (math engine): 22 voters, 20 grouped, **3 opinion groups (6, 8, 6)**, 12 statements, 243 votes. Common ground: "organised campaigns use propaganda..." (95% agree), "anonymous participation must stay possible" (90%), "mental shortcuts make everyone easier to manipulate" (75%). Divides: state fact-checking as propaganda; teaching critical thinking; open deliberation; balanced-information discussion.

## 3. Connector prototype (`connector/`)

**(a) Embed / mapping.** Proposal, not applied: add to the item in graph.yml
`discussion: {engine: polis, site: polis-osos, conversation: 9tmfwkvs2p, status: open}`.
Site base URL lives in configuration, not in the item. `discussions.example.yml` shows the same mapping as a standalone file for now. On the item page "Discuss" shows the results card (c) and a **link** to `<base>/<conversation>`; an `<iframe src="<base>/<conversation>?ui_lang=fa">` embed is possible (the Pol.is `embed.js` script needs a proper domain, see section 1). Link first, embed optional: a link avoids third-party script on OSOS pages and keeps participation on the discussion host.

**(b) Export.** `export_polis.py --base ... --report ... --conversation ... --item bug/manipulation --seeds seeds.json` reads the report export CSVs (`summary`, `comments`, `comment-groups`, `participant-votes`; format `polis-export/1`) and writes `results/<item>/<date>.json` (schema `osos-discussion/1`: participants, group sizes, per-statement per-group agree/disagree/pass, common-ground and divides lists with stated thresholds, link to graph item) and a short `.md`. Only aggregates are written to Git; per-participant vote rows are not. Stdlib only. Examples: `results/bug-manipulation/2026-12-10.{json,md}`. Next step (not built): a `record` generator that turns a common-ground statement into a claim candidate with the JSON as source, marked "from deliberation, not peer reviewed".

**(c) Show.** `render_item_mock.py` renders `item-page-mock.html` from the JSON: "Where people agree", "Where they differ" (per-group bars), participants and groups, date, link, simulated-data banner, RTL toggle.

## 4. Screenshots (`shots/`, Playwright v1.49.0-noble, host network)

- Voting view: `vote-1280.png`, `vote-375.png`; Farsi voting view (RTL strings): `vote-fa-375.png`.
- Report with groups: `report-1280.png` (top), `report-groups-1280.png`, `report-graph-1280.png`, `report-full-1280.png`, `report-375.png`.
- Item-page mock: `item-mock-1280.png`, `item-mock-375.png`.
Scripts in `pw/` (git-ignored: node_modules, credentials come from the git-ignored `.env`).

## 5. Assessment

**Privacy and safety (critical for Iran-related topics).**
- Participation is anonymous with no sign-up: first vote creates a pseudonymous participant (`pid`) with a signed token. Conversation owners/admins sign in via OIDC.
- Stored (schema, `server/postgres/migrations`): votes and statements by `pid`/`uid`; `participants_extended` (referrer, parent URL, optional subscribe email, origin, permanent cookie); a participant location table exists in the initial schema. Migration 000007 **drops IP address, X-Forwarded-For and geolocation columns**, so the application no longer stores IP in the DB (older versions did). **IPs still reach nginx and server logs**; in this trial logs hold container-network addresses only. Production must disable or truncate access logs and not put the app behind a log-everything CDN. Verify on the real stack before any claim.
- Export files identify participants only by integer pid, but `reportExport/<report_id>/...` is **unauthenticated: the report id is the secret**. Anyone with the id can fetch per-participant vote rows (small groups can be re-identified by someone who knows how a person votes). OSOS should never publish `participant-votes.csv`; the connector stores aggregates only.
- Conversation setting `is_anon` only hides a social list; it does not make identity or content private (upstream `docs/conversation-setup.md`). Do not rely on it.
- Third-party loads: the OIDC login page loads CSS/JS from unpkg and cdn.auth0.com (simulator only); a production login provider is a further data holder. Optional features (Google Analytics id, Simple Analytics, translation API, LLM keys) must stay off.
- Threats not covered by Pol.is: network-level identification (use Tor-friendly hosting/HTTPS, no external scripts), hostile accounts and bots (a vote-flooding or sybil attack skews groups; Pol.is has no strong identity check), and cookie/device seizure. Need a written participant notice. Public statement text is visible to moderators, so "pseudonym is enough" holds only if statements are written carefully; moderators should be told not to retain screenshots.
- A privacy statement from the operator (retention, who is moderator) is required. Other self-hosters document IP retention of days to a month (Sitra's Polis notice, https://arkisto.sitra.fi/en/privacy-policy-concerning-the-polis-service/); upstream's own policy page could not be fetched in this trial (compdemocracy.org/privacy returned 404).

**Moderation.** Per-conversation `strict_moderation` (hold statements until approved), moderator view in the admin app, statements can be rejected or marked meta; profanity filter only for pro-tier-style branch per upstream docs; `ADMIN_UIDS` give site-wide moderation. There is no reply thread, which removes most harassment surface. Seed-only plus approval mode is advisable for sensitive topics. Not tested here: the moderator UI flow itself.

**Farsi/RTL.** Strings exist for `fa` (and `ar`, `he`, `ps`) in both participation clients; the screenshot `vote-fa-375.png` shows the voting UI in Farsi with RTL layout of UI strings. Statements keep their own text direction; page `dir` stays `ltr` (title block mixes English). Not tested: Farsi statements in the report app and group-labelling text; machine translation of statements needs an API key (off here). Needs a native-speaker review before use.

**Maintenance.** Active upstream (commits to 2026-12-09, v2.53.2) and a Digital Public Good listing, but the stack has grown heavy: 10+ services, AWS-oriented pieces (DynamoDB, S3, SES, SQS), a Rust job layer and an LLM pipeline. Self-hosting upgrades and database migrations are documented (`docs/self-hosting-upgrades.md`) with nightly backups; a PostgreSQL major upgrade recipe exists. Expect a part-time operator. The slim math image is our own and must be re-checked at every upgrade. AGPL-3.0 requires publishing modifications that are served to users.

**Alternatives (reuse first), from general knowledge, not tested here and to be re-checked before deciding:**
- **Decidim** (AGPL, Ruby; participatory processes, proposals, budgets, accounts and verification) and **Consul Democracy** (AGPL, Ruby; proposals, debates, voting): full civic-participation suites, account-based, heavier; they do not do Pol.is-style opinion-group mapping and real-name or verified accounts conflict with the pseudonymity need.
- **Loomio** (AGPL): threaded group decision-making; good for small teams (governance of OSOS itself, Q-012), not for mass anonymous input.
- **Talk to the City** (AI Objectives Institute, open source): analyses and clusters existing free-text input with an LLM; could sit **after** Pol.is or a message form as a summariser. It needs an LLM and gives no voting.
- **Pol.is itself** remains the only one built for "vote on short statements, see groups, no threads, pseudonymous", which is exactly US-60 to US-62 in docs/UX.md, so it is the best fit for the deliberation layer.
- Cheaper option: use the hosted pol.is (free for non-profit and government per the README) for first conversations. It avoids self-hosting but gives up control over data location and logs, which matters for Iran topics.

## 6. Data flow

1. OSOS item (`bug/manipulation`) has a `discussion:` field in graph.yml (proposed).
2. Item page "Discuss" links to `<polis>/<conversation>`; participant votes there (anonymous token, statements and votes in Pol.is postgres).
3. Math poller computes groups and consensus into the DB; the report app shows them.
4. Scheduled `export_polis.py` (report id kept as a secret in config, not in Git) pulls CSVs, writes aggregate JSON and Markdown, commits to Git (versioned by date).
5. The static site build renders the results card from the JSON (mock in `item-page-mock.html`), and records or claims can cite the JSON.
Nothing flows from OSOS to Pol.is except the seed statements (`seeds.json`), which are claims already in Git.

## 7. Risks

Participant re-identification (unauthenticated exports, logs, small groups); sybil/bot flooding of an open anonymous poll, which is the very bug being discussed; moderator capture and trust; heavy stack with AWS-flavoured parts; dev-only login simulator (must be replaced); report app host/port assumptions; slim math image drift; groups from few voters are unstable (needs a minimum participation rule before showing "where people agree"); results can be mistaken for a representative poll (the card must say self-selected participants).

## 8. Recommendation

Keep Pol.is as the deliberation layer candidate (idea stage, osos/I-003, osos/I-012) and keep it **local until the author approves a public write path**. Proposed next steps: (1) test moderation and a Farsi statement end to end with a native speaker; (2) decide hosted pol.is versus self-hosting with a real OIDC provider and no-IP logging; (3) agree the `discussion:` field and the minimum-participation display rule; (4) show "Discussion is not open yet" with the message form (US-63) until then.

## 9. What going public would require (needs the author's approval)

- A **public write path**: anonymous visitors writing votes and statements into a server we run. Decision recorded in docs (privacy gate, moderation team, retention).
- Real domain, HTTPS (Caddy), OIDC provider for moderators, correct `SERVICE_URL`/embed host, rebuilt report app with the real API host, secrets (`.env`) rotated and kept outside Git, access logs without IP, backups, rate limiting at the proxy, strict moderation on, participant notice and code of conduct (US-70), Farsi review, minimum-participation rule, Opus review of the item-page change and `graph.yml` schema change (`discussion:`), and a decision on hosted versus self-hosted.

## Files

`docker-compose.osos.yml`, `up.sh`, `math-slim/Dockerfile`, `connector/{seeds.json,simulate_participants.py,export_polis.py,render_item_mock.py,discussions.example.yml,item-page-mock.html,results/}`, `shots/*.png`, `pw/*.js` (git-ignored). Git-ignored: `src/`, `certs/`, `.env`, `pw/`, logs, `connector/.cache/` (token). Account note appended to `/home/al/claude/osos/test-accounts.txt` (mode 600). Operate: `./up.sh up -d`, `./up.sh down` (volumes kept; add `-v` to wipe).
