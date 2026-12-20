# Research UX

AI draft, not reviewed by a person.

## Finding a project

On the English Projects page, **Project type** groups research and work on
OSOS separately. A topic can still keep its smaller projects and proposals
together. **Problem** groups projects by the problem pages they address. A
project can appear under more than one problem. Projects without a recorded
link have their own group. Proposals stay with their topic.

**Requests** filters individual projects within either grouping. A match in a
smaller project no longer brings in the other parts. Search includes the
question and problem titles and keeps the selected request. Clearing search
restores the groups. Both groupings and all request filters have static URLs.

## Reading a project

Every project home opens with its title and question, then status, public
credits, repository, papers, related problems and help needed. Empty fields
say what is missing. A case leads to the same project home even if scripts
are unavailable. The study also links directly to the findings, video and
story. Its 2023 thesis is complete. The paper remains under revision. The
chapter list retains reading and history links and withholds the appendix.

The build uses these sources.

- Case questions come from the case script. Other English questions in
  `site/map/projects-view.yml` are drafts based on project goals. A short
  study question serves as a fallback in checkouts without the case package.
- Project status comes from the graph and deliverables. The study has a
  separate status line in the view file. Update it when the paper advances.
- Credits and repository links come from the public project doors. Blind
  projects suppress credit, repository, history and paper links. The papers
  hook retains code and revision links below the common summary.
- The problem's case and explicit direct or indirect problem references
  produce reciprocal links. Goals and platform requirements stay outside
  the problem grouping. A link does not establish that a problem is solved.
- Ready work, requested changes, open consultations, the study's method
  check and an explicit request for money determine the filters. An
  estimated cost alone does not establish a funding request. Feedback still
  depends on the existing message controls.

## Offline review

Run `python3 -B tests/test_research_ux.py` with Node on PATH for the search
interaction. The fixtures cover all project homes, both case fallbacks,
problem links, the later paper build, request filters and WLF editing
exclusion. Rebuild the static pages and their shared assets together.

Compared 375 and 1366 pixel views in light and dark for the finder, the
study, the civic technology project and the propaganda problem. The first
revision separated the controls and aligned project facts. The second moved
the findings link up, shortened paper links and fixed wrapping and the
width of a visually hidden rail label. The sandbox denied the sibling
scratch directory. Screenshots stayed in memory using Qt WebKit with
compatibility CSS, fixture navigation and no remote assets. This checks
text and layout only. A modern browser and full site build remain untested.

## Decisions for the author

No new service, expense or permission is needed. No switch was enabled.
WLF stays closed to collaborative editing. The English question drafts
remain unreviewed. Translation work remains paused.
