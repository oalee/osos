# Dev dashboard

A small local web page for working with an AI agent on a software project. The human sees the plan, tickets, architecture, roadmap and activity, answers the agent's questions by clicking, and writes standing instructions. The agent reads the same files each cycle. Python standard library plus PyYAML; one HTML file; binds to 127.0.0.1 only.

## Run

    cp config.example.json config.json   # then edit paths, title, port
    python3 server.py [path/to/config.json]

Open http://127.0.0.1:8090 (or your port). Tabs: Overview, Ask me, Instructions, Tickets, Roadmap, Architecture, Activity. Light and dark themes follow the system; the toggle is stored in localStorage (`osos.theme`).

## Configuration (`config.json`)

All project-specific names and paths are here. Paths are relative to `repo_root`, which is relative to the config file.

| key | meaning |
|---|---|
| title, port, site_link, site_label | header title, port, live site link |
| repo_root | project root; `git log` runs here |
| plan, questions, instructions, activity, architecture | data file paths |
| git_log_count | commits shown |
| new_project (optional) | `command`: argv list with `{title} {summary} {topics} {status}` placeholders, run from repo_root without a shell; `statuses`; `note`. Omit to hide the "Open a project" button. The command must print the new slug on its last stdout line. |

Keep the data files separate from this code (for example in `dev/`).

## How the human uses it

- **Ask me**: pick an option (checkboxes when the question allows several), optionally add a note, Save. Answered questions collapse; Edit answer reopens them.
- **Instructions**: write a standing instruction; mark entries done or reopen them.
- **Tickets**: change a status with the select on a card, add tickets, filter and search.

## How the agent uses it

Read these files at the start of every cycle, and write to them as described.

- `questions.yml` (YAML list). Agent adds entries: `id, asked, area, question, context, options [{label, detail, recommended}], multi, status: open`. The dashboard sets `status: answered` and `answer: {choice: [labels], note, date}`. Act on answered items; the header comment of the file is preserved.
- `instructions.md`: entries `## YYYY-MM-DD HH:MM`, a line `Status: active|done`, then free text. Follow every active entry.
- `plan.csv`: `id,phase,step,status,note`. Status is one of To do, In progress, Paused, Blocked, Done. Phases are ordered by their leading number. New ticket ids are `t<number>`.
- `activity.json`: JSON list `[{time, who, what, status: running|done|failed, link?}]`. Append what you are doing; newest is shown first.
- `architecture.yml`: `nodes: [{id, name, status: live|trial|planned, desc, keywords, x, y, center}]` and `edges: [[from, to, label]]`. Keywords find related tickets; x, y place a box on a 1200-wide canvas.

## HTTP API

GET `/api/status`, GET `/api/questions`; POST `/api/answer`, `/api/instruction`, `/api/instruction/status`, `/api/ticket`, `/api/ticket/new`, `/api/project/new`. Input is validated (ids must exist, choices must be listed options, text up to 5000 characters). Files are written atomically (temp file and rename).
