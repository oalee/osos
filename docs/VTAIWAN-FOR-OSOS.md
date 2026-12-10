# vTaiwan for OSOS: a "problem → proposal" process (AI draft, not reviewed)

Written by claude-opus-5-5 on 2026-12-10 from the case study `site/projects/taiwan-*` (sources there, read 2026-12-10).
Asked by the author: "bring that here". Options are also in `dev/options.yml` as **O-015** (O-014 was already taken by another item). No option is picked.

## 1. vTaiwan in five lines

1. **Proposal:** an issue enters only if a government agency agrees to answer for it and a facilitator takes it on.
2. **Opinion:** at least one month online; Pol.is (agree / disagree / pass on short statements, opinion groups, common ground), plus a forum where the agency must reply within 7 days.
3. **Reflection:** a livestreamed meeting of officials, experts, companies and online participants, run with the ORID method; notes typed live.
4. **Legislation:** the agency turns agreement into a guideline, regulation or bill; everything is documented.
5. It worked when agencies committed (Uber, fintech sandbox), faded when they did not (after ~2018), and since 2024 runs on volunteers.

## 2. Each stage against what OSOS has

| vTaiwan stage | OSOS has | OSOS lacks |
|---|---|---|
| Proposal: issue + accountable authority + facilitator | Problem records (`P-`) and bugs in `site/decisions.md` and `site/map/graph.yml`; the planned problems page of the democratic layer (JOURNEY-WLF step 3, "j3"); "me too" is in the design, not built | A public way to raise a problem (write path is designed in docs/QA.md §6, not live); a named **owner who must answer** by a date; a facilitator role |
| Interpretation (jargon → plain statements) | Plain explanation first on every page; wiki topics | A step that writes **seed statements** for a problem |
| Opinion: Pol.is + forum with answer duty | Pol.is trial runs locally; Q&A (`site/qa/`) with drafted/checked answers; the Q&A flow "question → Pol.is → claims" (docs/QA.md §4.2); `osos/I-003`, `osos/I-012` | A live discussion attached to a problem; an answer deadline; vote storage and import (`tools/polis_import.py` is designed, not built) |
| Reflection: livestreamed meeting, live notes | History/versions in Git (every page has a history link); decisions record "how it was decided" | Any synchronous meeting format; a place for the meeting notes and video |
| Legislation: rule, bill or statement | **Proposals** (`site/proposals/`, overview → explanation → details, with cost and claims) linked to problems by `addresses` in the **idea map**; decisions with status | A rule that a proposal must cite the discussion it came from; the four answer outcomes (adopt, partly adopt, set aside, reject) |
| Documentation | Git history, provenance footers, explorations, **finances** per project (`/en/finances/`) | Public record of who answered and when |
| Change by anyone | "Suggest a change" button exists but sends nothing yet (REVIEW-2 item 2) | A working suggestion path (waits on the editor and the moderated queue) |

## 3. What does not transfer

- **Scale.** vTaiwan: ~200,000 people over its life; Join: millions. OSOS: tens. Opinion maps with under ~30 voters say little; the process must still be useful by hand.
- **Government commitment.** OSOS has no ministry. The only promise it can make: *a named person answers in public, by a date, with one of four outcomes.*
- **Context.** Taiwan's participants use phone numbers and appear on livestreams. **Iranians may need anonymity**: no real name, e-mail or phone; no IP addresses; pseudonyms; only aggregate results; self-hosted tools; nothing Iran-related goes live before the threat model in `proposal/digital-democracy-iran` (docs/QA.md §6 already says so). Livestreamed reflection meetings are unsafe for them; written, pseudonymous reflection is the substitute.
- **Anti-manipulation by identity** (verified phones, random SMS invitations) conflicts with anonymity. Expect coordinated voting (`bug/manipulation`; the WLF study saw coordinated groups). Mitigations: pre-moderation, rate limits, publishing vote-pattern checks, and treating any result as "what participants said", never "what people think".
- **One office.** Taiwan's model leaned on one minister's office; OSOS leans on one maintainer. Every option below must work with one person and a weekly slot.

## 4. Design options

### A. Four-stage page per problem, with a self-hosted Polis opinion map
Every problem gets one page with four visible stages: *Raised* (problem, owner, deadline), *Opinions* (an embedded self-hosted Polis conversation, seeded with 10–20 plain statements), *Reflection* (a written synthesis by the facilitator, comments open for two weeks), *Outcome* (adopt / partly adopt / set aside / reject, linking the proposal or decision).
- **Build first:** stage block on problem pages from graph.yml fields (`owner`, `due`, `stage`); self-hosted Polis on the OSOS server with no-login mode checked; `tools/polis_import.py` (CSV export → summary + opinion claims in Git).
- **Cost:** Polis server €9–17/month (Hetzner prices cited in the Iran proposal); ~3–5 days of AI build time; ~2 h per problem for seeding, moderation and synthesis.
- **Risks:** Polis needs care to run without identity and to resist ballot stuffing; empty maps at small numbers; another service to secure and update.
- **Done when:** one real OSOS problem went through all four stages, ≥20 participants voted, the outcome page cites the imported claims, and no participant data beyond anonymous IDs is stored.

### B. Lightweight agree/disagree statements stored in Git
No Polis. Each problem has a `statements.yml` in Git: plain statements, each with agree / disagree / pass counts collected by a small form (no account, pseudonym optional, pre-moderated new statements). A script computes shares and flags statements with broad agreement; groups are computed only when there are enough votes. Reflection and outcome as in A.
- **Build first:** statements file format + validator in `idea_map.py --check`; vote form on the problem page (counts only, no per-person vote records, or per-session random IDs deleted after close); summary in the page.
- **Cost:** no server cost beyond the current host; ~2–3 days of AI build time; same per-problem time as A.
- **Risks:** without per-person records there are no opinion groups, so no "common ground across groups", the most useful part of Polis; ballot stuffing is harder to detect; home-made code to maintain.
- **Done when:** one problem has ≥10 statements and ≥20 voters, shares are visible on the page and in Git history, and a reviewer can reproduce the summary from the file.

### C. Facilitated written rounds (no opinion tool at first)
vTaiwan's ORID method by hand, in the existing Q&A/discussion design: a facilitator posts the problem with facts (O), collects written reactions (R) and positions (I) through the moderated queue for two weeks, writes a synthesis, and the owner gives the decision (D). A Polis step is added later when a problem draws enough people.
- **Build first:** a page template with the four ORID sections; the moderated inbox (already designed in docs/QA.md §6); outcome fields in graph.yml.
- **Cost:** almost no build cost; ~4–6 h of facilitator time per problem.
- **Risks:** does not scale; the facilitator's synthesis can bias the result; less engaging than voting.
- **Done when:** two problems completed a round with a published synthesis and an owner's outcome, and participants could do it under a pseudonym over Tor.

### Recommendation
**Start with C, designed so that A slots in** (same four stages, same outcome fields). C needs no new service, works with tens of people and with anonymous Iranian participants, and tests the part that made vTaiwan work, the accountable answer, before building the part that made it famous, the map. Move to **A** for a problem once ~30 people want to take part and the self-hosted Polis has passed the Iran threat-model check. Keep **B** as the fallback if Polis cannot run safely without identity.

## 5. Shared rules for any option
- A problem enters the process only with a named owner and a due date for the answer (the vTaiwan accountability gate).
- Seed statements are written in plain language and reviewed by a second person (interpretation).
- Every result states who took part and how they were recruited (self-selected unless stated).
- Outcome is one of four words, with reasons, linked to the proposal or decision it produced.
- Nothing that could identify a participant is stored or published.
