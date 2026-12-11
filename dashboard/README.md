# Dev workbench

A small local web page for working with AI agents on a software or research project. You see the plan, tickets, architecture, options to compare and what the agents are doing; you answer their questions by clicking and write standing instructions. The agents read and write the same plain files (YAML, JSON, CSV, Markdown) every cycle, so any agent tool can take part. Python standard library plus PyYAML; one HTML file; binds to 127.0.0.1 only. Licence: MIT (`LICENSE`).

Safety: it is a local tool. Never expose its port to a network. POSTs are checked against the Host and Origin headers, which stops other web pages in your browser from writing to it, but there is no sign-in.

## Try it in 5 minutes (demo data)

    pip install pyyaml
    python3 server.py demo/config.json        # run from this folder
    # open http://127.0.0.1:8137

`demo/` holds a complete small data set (tickets, two questions, one option set, architecture, activity). Copy it as the start of your own project: `cp -r demo ../workbench-data`, then edit `config.json` in the copy.

Check your data files at any time (needs only PyYAML; run from the repo root where `tools/check_workbench.py` lives):

    python3 tools/check_workbench.py --data-dir dashboard/demo
    python3 tools/check_workbench.py --config dashboard/config.json

It prints `file:line: path: message` for each problem and exits 1 on errors. The schemas are in `schemas/*.schema.json` (JSON Schema draft 7).

## Run on your project

    cp config.example.json config.json   # then edit title, port and paths
    python3 server.py [path/to/config.json]

Open http://127.0.0.1:8090 (or your port). Questions that truly need the human (account, money) show on the Overview and open at `#ask`. Light and dark themes follow the system; the toggle is stored in localStorage.

## Configuration (`config.json`)

Every path is relative to `repo_root`, which is relative to the config file. Keep data files separate from this code (for example in `dev/`). Keys marked optional switch a feature off when omitted.

| key | default | meaning |
|---|---|---|
| title | "Dev dashboard" | header title |
| port | 8090 | port on 127.0.0.1 |
| repo_root | "." | project root; `git log` runs here; base for all paths |
| plan | required | tickets CSV (`id,phase,step,status,note`) |
| questions | required | questions YAML |
| instructions | required | standing instructions Markdown |
| activity | required | activity JSON written by `log.py` |
| architecture | required | architecture YAML |
| options | optional | options YAML ("Try & compare") |
| results | optional | ticket id to result links YAML |
| reviews | optional | where Accept / Send back verdicts are written |
| costs | optional | per-ticket cost file (see below) |
| shots_dir | optional | folder of screenshots served at `/shots/<name>` (png, jpg, webp, svg) |
| docs_allow | built-in list | globs of Markdown files the document viewer may open |
| git_log_count | 15 | commits shown |
| site_link, site_label | none, "Live site" | link to the live site in the header |
| new_project | optional | `command` (argv list with `{title} {summary} {topics} {status}`, run from repo_root without a shell; last stdout line = new slug), `statuses`, `note`. Omit to hide "Open a project". |
| say_pending | see note | optional reader-messages queue (JSON lines). Leave out unless you run a message form. |

More keys (all optional): `user {id,name,role,aliases}` (who you are; every write records `by`; an alias maps an older name to you), `people`, `events` (append-only log, one event per write, with `prev`), `seen` (per-person last visit, stored on the server), `stories` (stories.yml, shown in Plan > Stories), `deliverables` (declared results), `problems_dir`, `projects_dir`.

Messages plugin: it is on only when both `say_pending` (JSON lines queue) and `messages_dir` (where approved messages are written) are set. Opening a project is on when `new_project` is set. `/api/status` lists them under `plugins`.

Startup check: the server reads every data file once at start and stops with `file:line` for a broken one.

## Data model

One file per concern. All are plain text, so Git shows every change. Schemas: `schemas/`.

| file | schema | written by | read by |
|---|---|---|---|
| questions.yml | questions | agent adds; dashboard answers | agent each cycle |
| options.yml | options | agent adds; dashboard adds `feedback` and `current` | agent each cycle |
| instructions.md | (Markdown) | human via dashboard | agent each cycle |
| plan.csv | plan | both | both |
| activity.json | activity | `log.py` (agents) | dashboard |
| architecture.yml | architecture | agent or human | dashboard |
| results.yml | results | agent | dashboard |
| reviews.yml | (`{ticket, verdict: accept|sendback, comment, date}`) | dashboard | agent |
| costs.yml | (`tasks: [{ticket, author_minutes, author_eur, tokens_total, requests, cost_usd, cost_eur, agents, paid_by}]`) | a finance tool | dashboard |

## How the agent uses it

At the start of every cycle: read `instructions.md` (follow every `Status: active` entry), `questions.yml` (act on answered items), `options.yml` (read `feedback`), and `plan.csv`. During work: report with `log.py`, update `plan.csv` statuses, add `questions` only for things that truly need the human, add `results.yml` links for finished work.

Report activity with the logging helper (copy `log.py` next to your data, or call it by path):

    python3 log.py <who> running|done|failed|review <ticket or -> "<what>" [link]
    python3 log.py --sweep [hours]

- A new entry from the same `who` closes that agent's earlier `running` rows (same ticket; with ticket `-`, all of that agent's open rows).
- Open `running` rows older than 2 hours (env `WORKBENCH_STALE_HOURS`, `0` turns it off) are closed as `stale`, so "Working now" does not fill up with crashed runs.
- Writes use an exclusive `fcntl` lock on `activity.json.lock`, so parallel agents lose nothing. Env `WORKBENCH_ACTIVITY` points at another file.

Block to paste into an agent's instructions file:

    Workbench: before each cycle read instructions.md, questions.yml, options.yml, plan.csv.
    Log your work: python3 log.py <your-name> running <ticket|-> "<what>" at start, then done|failed|review.
    Never wait for the human: keep working on the current option and ask only what needs an account or money.

### File formats

- `questions.yml` (YAML list). Agent adds entries: `id, asked, area, question, context, options [{label, detail, recommended}], multi, status: open`. The dashboard sets `status: answered` and `answer: {choice: [labels], note, date, by}`. An item may have `decision {choice, by, reason, sources, date}` (made by an agent for the human; an answer overrides it and the earlier decision moves into `history`).
- `instructions.md`: entries `## YYYY-MM-DD HH:MM`, a line `Status: active|done`, optional `Target: area:<name>|ticket:<id>`, free text, and a `Read: <time>` line added by the agent to acknowledge.
- `plan.csv`: `id,phase,step,status,note`. Status is one of To do, In progress, Paused, Blocked, Done. Phases are ordered by their leading number. New ticket ids are `t<number>`.
- `activity.json`: `[{time, who, status: running|done|failed|review|closed, ticket?, what, link?, ended?, stale?}]`. Open `running` rows without `ended` show as "Working now".
- `architecture.yml`: `layers: [{id, name, desc}]`; `nodes: [{id, layer, name, status: live|trial|planned|idea, desc, keywords, uses: [ids one layer down], for, url?, url_label?, links?}]`; `crosscutting: [{name, desc}]`; `flows: [[from, to, label]]`. Layout is automatic.
- `options.yml`: items `{id, area, title, goal, status: exploring|picked|dropped, current: {option, by}, options: [{id, name, summary, pros, cons, state: idea|building|ready|picked|dropped, url?, screenshot?}], feedback: []}`. The dashboard appends `feedback` (`{date, action: use|more|drop|other, option?, note?}`); "use" also sets `current` and `status: picked`.
- `results.yml`: `{ticket_id: [{label, url}]}`; url is `doc:<path>.md`, a screenshot path, or http(s).

## Areas

Five areas with addresses you can bookmark: Now (`#now`), Decisions (`#decisions`, `#decisions/<id>`), Results (`#results`, `#results/R-nnnn`), Plan (`#plan`, `#plan/<ticket>`, `#plan/stories`, `#plan/S-nn`) and System (`#system/<node>`). The header count is open questions plus unreviewed results. A service worker keeps the shell, and localStorage keeps the last data, so a reload without the server still shows something.

Every write is one event in `events.jsonl` (`id, at, by, kind, target, prev, next`); the Full history on Now lists them. Picking in a decision card writes nothing; Save is the only write, and Take back restores the earlier decision. Status changes, verdicts and clears all have Undo.

`stories.yml`: `[{id: S-01, as, want, done_when, status: working|partial|planned, tickets, run: {at, result}, steps: [{text, shot, result: pass|fail}]}]`. `shot` is relative to `shots_dir`.

## Tracing: from an instruction or a commit to the work

- **Instruction to work.** `/api/status` adds `work` to each instruction: the reports, results and commits that name its id (`I-nnn`), plus, for an instruction aimed at `ticket:<id>` or `agent:<name>`, the later reports, results and commits of that ticket or agent. Everyone-instructions and area instructions link only what names their id, so an agent should write the id in its log line or commit message. The instruction card and the ticket page show the list ("Work it caused").
- **Commit to ticket.** `/api/status` adds `commit_info` (`hash, date, subject, body, tickets`). A commit belongs to a ticket when its message names the ticket id, or when a ticket's note or report names the commit's hash. Otherwise the list says "no ticket named"; nothing is guessed. Habit for agents: put the ticket id in the commit message.
- **Declared results.** `deliverables.yml` (next to `questions.yml`, or the `deliverables` key) declares results that show under "To review": `[{id?, title, by, ticket?, at, links, shots}]`. A `shots` entry may be a glob relative to `shots_dir` (`2026-12-11/**/w-*.png`), matched when the page loads, so a result can be declared before its screenshots exist.

## How the human uses it

- **Try & compare**: options side by side with screenshots; one click per option (Use this, More like this, Drop) plus an Other idea box. Nothing blocks on you.
- **Needs you** (`#ask`): the few questions that need an account or money; pick an option, optionally add a note, Save.
- **Instructions**: write a standing instruction; mark entries done or reopen them.
- **Tickets**: change a status with the select on a card, add tickets, filter and search.

The page keeps the last data (also in localStorage) and shows a "Reconnecting" bar while the server is away; it retries every 2 s.

## HTTP API

GET `/api/status`, GET `/api/questions`; POST `/api/answer`, `/api/answer/undo`, `/api/option/save`, `/api/option/takeback`, `/api/review/undo`, `/api/activity/clear`, `/api/seen`, `/api/message/approve|discard|approve-metoo`, `/api/instruction`, `/api/instruction/status`, `/api/ticket`, `/api/ticket/new`, `/api/project/new`, `/api/option` (`{item, option, action, note}`), `/api/review` (`{ticket, verdict, comment}`); GET `/api/doc?path=`, `/api/trace?ticket=`, `/shots/<name>`. Input is validated (ids must exist, choices must be listed options, text up to 5000 characters). Files are written atomically (temp file and rename).
