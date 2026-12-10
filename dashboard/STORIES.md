# AI dev workbench: user stories (coordinator, 2026-12-10)

People: **the lead** (the person in charge; little time, sometimes on a phone), **a collaborator** (for example a supervisor or a co-developer), **the coordinator agent** (plans and reviews), **builder agents** (do the work).

| # | Story | Done when | Today |
|---|---|---|---|
| S1 | As the lead, I return after hours away and see **what changed since my last visit**: what went live, decisions taken for me, results ready to review, failures | The home screen opens on "Since you were here": grouped and counted, each item opens its result | Fails: no last-visit memory; activity is empty |
| S2 | As the lead, I see **what the agents are doing right now**: which ticket, since when, last step, and I can redirect or stop one | A live "Working now" panel with one row per agent; "Redirect" sends an instruction to that agent's ticket | Fails |
| S3 | As the lead, I **review a result**: open its screenshots, live link and report; accept it or send it back with a comment | Each finished ticket has Accept / Send back; "Send back" reopens it with my comment, and the agent picks it up | Fails: results are only being linked now |
| S4 | As the lead, I **compare built options** and pick one, drop one or mix parts ("take A's reading, B's map") | Try & compare, with "mix: take this part" | Partial: no mix, few screenshots |
| S5 | As the lead, I **steer**: give an instruction about one area or ticket and see that the agent read it and what it did | An instruction targets an area or ticket; it shows "read by the agent at …" and links the work it caused | Partial: free text only, no acknowledgement |
| S6 | As the lead, I **trace** anything: idea → ticket → commits → what went live → screenshot → decision | From any ticket, decision or commit, one click to the others | Fails |
| S7 | As the lead, I **go back**: see the whole platform at an earlier version and what changed between two versions | Version list with a diff summary; open any version | In progress (version snapshots) |
| S8 | As the lead, I **see what decisions were made for me and change them** | Decisions tab with who, why and alternatives; changing one is one click | In progress |
| S9 | As the lead, I **ask why**: "why did you choose X?" and get the answer where X is shown | A "Why?" on each decision, ticket and option shows its reason and sources | Partial: reasons exist for Fable's decisions only |
| S10 | As the lead, I see **what the work costs**: AI subscription, server, hours, per ticket and per project | A cost line per project, linked to public finances | Fails (finances being built) |
| S11 | As the lead, I use it **on a phone** for quick answers and reviews | Since-you-were-here, review and decisions work one-handed | Partial |
| S12 | As a collaborator, I **see only what concerns me** (for example the paper) and comment on it | Per-person view filtered by project | Fails |
| S13 | As the coordinator agent, I **report automatically**: start, progress, finish and failure of every builder appear without manual writing | Activity written by a helper the agent always calls | Fails: the coordinator did not log |
| S14 | As the lead, the dashboard **never goes blank**: during restarts or errors it shows the last data and "reconnecting" | No blank page in a restart test | Fails |

## Priority
S13 + S2 (it must show what happens), S1, S3, S14, S5, S6, then S8, S9, S10, S12.

## Direction (author, 2026-12-10)
Open source. Single-user today; it must become **collaborative in design and usage** later: several people with roles (lead, collaborator, reviewer), shared decisions and reviews with names, per-person views (S12), notifications, and agents serving more than one person. Keep the data model ready for that now: every answer, review, instruction and option click records `by`.
