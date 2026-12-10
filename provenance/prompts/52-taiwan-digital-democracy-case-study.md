---
timestamp: 2026-12-10T21:00:00
kind: task
description: Taiwan's digital democracy case study and vTaiwan for OSOS
worker_model: claude-opus-5-5
coordinator_model: claude-opus-5-5
redactions: local paths; personal names and identifying words
---

The author asks: research the vTaiwan 4-step process and "bring that here" (explore how OSOS's democratic layer could use it); research Taiwan's digital-democracy processes during COVID and now; and make Taiwan a big case-study project with many sub-projects.

Part 1, research (web search and primary sources; cite every claim with URL and access date 2026-12-10; prefer primary sources; note where sources disagree or are outdated): vTaiwan (four stages, tools, cases such as Uber, online alcohol sales, fintech sandbox, Airbnb, criticisms, decline and revival, current status); Join, the Presidential Hackathon, participation officers, g0v, Cofacts, "humour over rumour"; COVID (mask map and rationing with open data and the g0v build, 1922 SMS contact tracing, eMask, decisions and communication, what worked and what is disputed); 2024-2026 (Ministry of Digital Affairs, Alignment Assemblies on AI with CIP, deliberative polling on information integrity and AI, Audrey Tang after leaving office, Polis and Plurality developments). Write OSOS pages in plain English, simple first with depth below, labelled "AI draft, not reviewed". English only.

Part 2, case-study project: open "Taiwan's digital democracy" with tools/new_project.py, status "case study", and sub-projects (vTaiwan and its four stages; Pol.is and opinion mapping; Join platform; g0v civic tech; COVID mask map and open data; 1922 SMS tracing; Cofacts and humour over rumour; Alignment Assemblies on AI; what OSOS can learn), each part of the main one. Connect them in site/map/graph.yml with sourced claims and links to existing nodes (topic/democracy, proposal/digital-democracy-iran, bug/manipulation where honest). Add projects/repos.yml entries. Another builder is editing graph.yml and the shell: write pages first, edit shared files last with minimal insertions. idea_map.py --check must pass.

Part 3, "bring it here": docs/VTAIWAN-FOR-OSOS.md (at most 120 lines) mapping each vTaiwan stage to what OSOS has or lacks, what does not transfer (scale, government commitment, Iran context: participants may need anonymity), and 2-3 design options for an OSOS "problem → proposal" process with what to build first, cost, risks and "done when"; recommend one, keep the others; add them to dev/options.yml (no current pick).

Do not build or publish; do not commit. Log with dev/log.py.
