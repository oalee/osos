# Contribution journeys

The names in `CASES` follow the row order of CONTRIB-MATRIX. SCENARIOS-01 discovers them as `contrib.<name>`. Each module exposes `run(ctx)`. Run from the repository root with synthetic data only.

```sh
python3 -B tests/test_contrib_matrix.py
python3 -B tests/pw_collab_journey.py --offline
python3 -B tests/scenarios/run.py --case contrib.citation
python3 -B tests/scenarios/run.py --case contrib.ask-fa
```

The first command exercises 26 signed-out paths through the actual renderers, closed open-writing kinds, the author workload fixture and a private citation with AI disclosure. It asserts the exact expected gap for each public case. The second exercises the shared Store fixture. Neither needs a socket. A browser run also needs the shared runner's cached dependencies, Chromium and loopback. The runner captures screenshots in a new temporary directory.

- Public pages use the local guide, tasks, about groups, paper hub, curated FAQ components and problems. Results use a synthetic claim with evidence. Wrappers isolate the components from navigation. Requests outside the fixture are blocked. A missing entry, a wrong destination, an unexpected form or a changed switch fails the case. Only a known gap reached after the positive checks produces an expected failure via `ctx.gaps`.
- Invited cases exercise wording, citation, passage discussion, co-writing, human AI disclosure, the owner decision and missing draft-only agent access. No autonomous sign-in or live service is used. THREAD records the shared runner's reviewer-resolution gap while also testing author resolution. INBOX checks beyond the single-paper decision. AGENT probes the optional model field.
- The workload fixture specifies how many distinct items would need attention if an author grouped exact repeats. It does not measure a working inbox. A decision still belongs to each submission.
- When implementing a gap, update its module and the corresponding contract in `tests/test_contrib_matrix.py`. Exercise delivery and the return path using private fixtures before removing an expected failure. Keep public switches off pending approval.

AI draft, not reviewed by a person.
