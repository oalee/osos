# Contribution journeys

The names in `CASES` follow the row order of CONTRIB-MATRIX. SCENARIOS-01 discovers them as `contrib.<name>`. Each module exposes `run(ctx)`. Run from the repository root with synthetic data only.

```sh
python3 -B tests/test_contrib_matrix.py
python3 -B tests/test_scenario_delivery.py
python3 -B tests/pw_collab_journey.py --offline
python3 -B tests/scenarios/run.py --case contrib.citation
python3 -B tests/scenarios/run.py --case contrib.ask-fa
```

The matrix checks all 33 registrations and renders 26 signed-out paths offline. The delivery tests use synthetic requests, an in-memory queue, SQLite and a draft repository fixture. The browser runner additionally needs cached dependencies, Chromium and loopback. Keep screenshots private.

## TESTFIX review

The 28 expected failures comprised 26 signed-out cases plus owner and assisted-access. Nineteen now require successful delivery checks. Nine still report an expected failure. The other five contribution cases and eleven core cases remain required, giving 35 required passes out of 44. These are expectations, not a browser run.

A gated case checks that the public route remains closed, then exercises the enabled capability in a separate fixture. This does not claim that a signed-out visitor can submit from that page today. The subprocess isolates the editor configuration cached on import. A skipped or failing delivery check fails the scenario.

| Scenarios | Required evidence |
|---|---|
| join, report | Private decision by receipt, paragraph error and reply |
| claim-check, verified | Disagreement carries the cited quote into review. Agreement counts without approving anything |
| ask-fa, unclear | Answer by receipt and one-tap agreement with an existing unclear report. A first report requires words |
| problem, idea, decision, me-too | Reviewed records and comments, duplicate support suppressed |
| project | Proposal reaches review and a request for a deadline returns to the sender. Creation remains manual |
| peer-review, reproduce | Version-specific findings and replies, public summary of a discrepancy |
| code, design | Private patch decision and a response to a layout fault |
| moderate, withdraw | Restricted safety review, removal, receipt withdrawal and independent appeal |
| owner, assisted-access | Scoped inbox across kinds and a model-labelled assistant draft sent only after human confirmation |

The nine remaining gaps are answer-fa (reader revision), translate-ui, translate-qa and translate-summary (paired translation review), data (analysis offer), organize (role offer), money (funding channel), resources (confidential support) and mediated (consent and credit for a relayed idea).

The three paragraph discussion paths also require the opener to resolve the thread. Passage then checks author reopening and resolution. A missing control fails immediately.

- The workload fixture specifies how many distinct items would need attention if an author grouped exact repeats. It does not measure a working inbox. A decision still belongs to each submission.
- When implementing a gap, update its module and the corresponding contract in `contrib/__init__.py`, `contrib/delivery.py` and `tests/test_contrib_matrix.py`. Exercise delivery and the return path using private fixtures before removing an expected failure. Keep public switches off pending approval.

AI draft, not reviewed by a person.
