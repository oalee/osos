# Where people talk: Discord first, the record always

AI draft (claude-opus-5-5, 2026-12-22), not reviewed by a person.

## The author's idea
Start with a Discord server for early discussion; later post about OSOS on Reddit. People need to be able to work with each other.

## Analysis
- **Discord is right for the start.** People new to OSOS will try a chat sooner than they will make an account on a new site.
  Talking in real time builds trust faster than issue threads. It costs nothing, and the author can open it today.
- **Its weakness is the core of OSOS.** A chat is closed and search engines can't see it, and what's said there scrolls away.
  "An idea should outlive the person who brought it" fails if the idea lives only in a Discord channel. So one rule matters
  more than the server layout: **what is decided or proposed in chat goes into the record** (an issue on the board, or an idea or
  problem record) with a link back. Chat is for talking; the record is for keeping.
- **Reddit is a test, not an announcement.** Strangers will open the landing page, the problems and the one open paper. Post when
  the landing works for a newcomer (the cold-reader test in osos-coordination/analysis/classroom-lab-codex.md), and ask a question
  instead of advertising: Reddit communities remove self-promotion and reward real questions.
- **Matrix** is the open-source alternative to Discord (it can be bridged later). Start with Discord because that's where people
  are, and keep the "into the record" rule so nothing depends on it.

## Discord server layout (for the author to create)
Keep it small; add channels only when one gets crowded.

| Channel | For |
|---|---|
| #start-here | What OSOS is (the landing lead), the links (site, board, code), the three rules below. Read-only |
| #introduce-yourself | Who you are, what you'd like to learn or work on |
| #ideas-and-problems | Early ideas and problems; when one takes shape, someone files it on the board and posts the link |
| #the-open-paper | Questions and corrections on the open-science paper (the one open for proposals) |
| #building-osos | Development: link the board issue you're talking about |
| #learn-together | Questions anyone may ask about any science, at any level |
| #farsi | Persian-language discussion |

Rules (pinned in #start-here):
1. Be kind; argue with evidence, not with titles.
2. Anything decided or proposed here goes on the board or into a record, with a link back. If it isn't there, it wasn't decided.
3. Say when you used AI to write something.

Roles: author (admin), moderators (one or two trusted people, needed before paragraph comments open on the site too), members.
Bots can wait.

## Reddit post (draft for the author to post, after the newcomer test)
Where: r/openscience first (small, on-topic), then r/opensource. Read each subreddit's self-promotion rules first.

> **Title:** What if research worked like open-source software: anyone can read it, check it and propose a fix?
>
> I'm building OSOS (Open Source Open Science), an experiment in doing science in the open. You can learn how science works at your
> own level, check a claim against its evidence, and suggest a correction to a paper, with the whole history kept, like code on GitHub.
>
> It's early: one paper is open for proposals so far, much of the text is AI-drafted and marked as unreviewed, and the plan is public
> (board link). What I'd value most:
> - Does the idea make sense to you, or what would stop you from using it?
> - If you're a researcher: what would you need before you'd put a draft here?
> - If you'd like to help build or test it, the Discord is (link).
>
> Site: https://ososcience.duckdns.org · Board: https://ososcience.duckdns.org/git/osos/osos/projects/1 · Code: https://ososcience.duckdns.org/git/osos/osos

## Later
- Bridge chat to the record with a bot (a slash command that files a board issue from a message).
- When OSOS accounts can comment on records, move idea discussion onto the records themselves and keep Discord for chat.
