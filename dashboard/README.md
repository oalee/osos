# Dev dashboard

A small local web page for working with an AI agent on a software project. The human sees the plan, tickets, architecture, roadmap and activity, answers the agent's questions by clicking, and writes standing instructions. The agent reads the same files each cycle. Python standard library plus PyYAML; one HTML file; binds to 127.0.0.1 only.

## Run

    cp config.example.json config.json   # then edit paths, title, port
    python3 server.py [path/to/config.json]

Open http://127.0.0.1:8090 (or your port). Tabs: Overview, Try & compare, Instructions, Tickets, Roadmap, Architecture, Activity. Questions that truly need the human (account, money) show on the Overview and open at `#ask`. Light and dark themes follow the system; the toggle is stored in localStorage (`osos.theme`).

## Configuration (`config.json`)

All project-specific names and paths are here. Paths are relative to `repo_root`, which is relative to the config file.

| key | meaning |
|---|---|
| title, port, site_link, site_label | header title, port, live site link |
| repo_root | project root; `git log` runs here |
| plan, questions, instructions, activity, architecture, options | data file paths |
| shots_dir | folder of screenshots served at `/shots/<name>` (png, jpg, webp, svg) |
| git_log_count | commits shown |
| new_project (optional) | `command`: argv list with `{title} {summary} {topics} {status}` placeholders, run from repo_root without a shell; `statuses`; `note`. Omit to hide the "Open a project" button. The command must print the new slug on its last stdout line. |

Keep the data files separate from this code (for example in `dev/`).

## How the human uses it

- **Try & compare**: options side by side with screenshots; one click per option (Use this, More like this, Drop) plus an Other idea box. Nothing blocks on you.
- **Needs you** (`#ask`): the few questions that need an account or money; pick an option, optionally add a note, Save.
- **Instructions**: write a standing instruction; mark entries done or reopen them.
- **Tickets**: change a status with the select on a card, add tickets, filter and search.

## How the agent uses it

Read these files at the start of every cycle, and write to them as described.

- `questions.yml` (YAML list). Agent adds entries: `id, asked, area, question, context, options [{label, detail, recommended}], multi, status: open`. The dashboard sets `status: answered` and `answer: {choice: [labels], note, date}`. Act on answered items; the header comment of the file is preserved.
- `instructions.md`: entries `## YYYY-MM-DD HH:MM`, a line `Status: active|done`, then free text. Follow every active entry.
- `plan.csv`: `id,phase,step,status,note`. Status is one of To do, In progress, Paused, Blocked, Done. Phases are ordered by their leading number. New ticket ids are `t<number>`.
- `activity.json`: JSON list `[{time, who, what, status: running|done|failed, link?}]`. Append what you are doing; newest is shown first.
- `architecture.yml`: `layers: [{id: platform|tech|infra, name, desc}]`; `nodes: [{id, layer, name, status: live|trial|planned|idea, desc, keywords, uses: [ids one layer down], for (platforms only), url?, url_label?}]`; `crosscutting: [{name, desc}]` (rules for every layer); `flows: [[from, to, label]]` (between platforms, shown with "Show data flow"). Layout is automatic. Keywords find related tickets; `url` adds an "Open" button.
- `options.yml`: items `{id, area, title, goal, status: exploring|picked|dropped, current: {option, by: agent|fable|author}, options: [{id, name, summary, pros, cons, state: idea|building|ready|picked|dropped, url?, screenshot? (file in shots_dir)}], feedback: []}`. The dashboard appends to `feedback` (`{date, action: use|more|drop|other, option?, note?}`); "use" also sets `current` (by author) and `status: picked`. Never wait for the human: keep working on `current`; read `feedback` each cycle ("more" = make variations, "drop" = retire, "other" = a free idea).

- `activity.json`: written by the logging helper (`time` ISO, `who`, `status: running|done|failed|review|closed`, `ticket`, `what`, `link`, `ended`). Open `running` entries without `ended` show as "Working now".
- `reviews.yml` (config `reviews`): `{ticket, verdict: accept|sendback, comment, date}`, written by Accept / Send back. Send back sets the ticket to To do with `Author: <comment>` in its note.
- `costs.yml` (config `costs`, optional): a file with `tasks: [{ticket, author_minutes, author_eur, tokens_total, requests, cost_usd, cost_eur, agents, paid_by}]`; shows a Cost badge on ticket cards and a Cost section in the ticket detail. OSOS writes it with `tools/finances.py tasks` (site/finances/tasks.yml).
- `instructions.md` entries may have `Target: area:<name>|ticket:<id>` and a `Read: <time>` line (added by the agent to acknowledge) under the heading.
- `questions.yml` items may have `decision {choice, by, reason, sources, date}`; answering from the Decisions tab sets `answer {..., by: author}` and moves the earlier decision into `history`.
- `results.yml`: `{ticket_id: [{label, url}]}`; the Results tab also lists screenshots in `shots_dir`, built options, docs and activity links.

The page keeps the last data (also in localStorage) and shows a "Reconnecting" bar while the server is away; it retries every 2 s.

## HTTP API

GET `/api/status`, GET `/api/questions`; POST `/api/answer`, `/api/instruction`, `/api/instruction/status`, `/api/ticket`, `/api/ticket/new`, `/api/project/new`, `/api/option` (`{item, option, action, note}`), `/api/review` (`{ticket, verdict, comment}`); GET `/api/doc?path=`, `/api/trace?ticket=`, `/shots/<name>`. Input is validated (ids must exist, choices must be listed options, text up to 5000 characters). Files are written atomically (temp file and rename).
