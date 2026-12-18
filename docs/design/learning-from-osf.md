# Learning from OSF

18 December 2026 · OSF-STUDY · Codex (GPT-6) · AI draft, not reviewed by a person.

**Keep collaboration in OSOS. Borrow OSF’s separation of access, credit and the research record.**
Let an invited reviewer correct a paper without becoming its author. Let a reader follow a result
back to the plan, the exact files and any departure from that plan, even if a provider disappears.

**Drop OSF Projects from the storage shortlist.** COS [closed creation of projects and components
on 16 November 2026](https://www.cos.io/osf-changes). On **19 February 2027** existing public and
private projects are scheduled to become read-only. COS expects public URLs, DOIs, downloads and
API reads to survive. It anticipates eventually removing private projects. Existing files need an
independent copy. The [API timetable](https://help.osf.io/article/744-osf-projects-api-impact)
and COS announcement agree on 2027 despite a stray 2026 in the API paragraph of the
[transition guide](https://help.osf.io/article/759-details-of-osf-projects-transition).
Older creation tutorials and writable fields in source do not establish service availability.

Use **OSF Registries** for a suitable research plan, **Zenodo** or a domain archive for released
files, and an existing community preprint service only where the paper fits. Start with reviewed
citations. Keep every new external connection and deposit OFF. No contributor needs an external
account to work here. WLF remains outside collaborative editing, copying and export.

## How to read the recommendations

The section numbers below refer to the designs on OSOS main at `0573122`.

| Short name | Design and boundary |
|---|---|
| Items | [items-at-scale.md](items-at-scale.md) §§2–6, 11. One list and durable item pages with Linked, People and History. |
| Collaboration | [collaboration-layer.md](collaboration-layer.md) §§3, 5–6, 8. Roles, For you, one Comment action and explicit switches. |
| Accounts | [accounts-ux.md](accounts-ux.md) §§3–10, 13–14. Invitation, pen name, recovery codes and credit. |
| Journeys | [contribution-journeys.md](contribution-journeys.md) §§1, 4, 8–10. A note, B new item, C proposed change, D reply, E private offer. |

Follow [infrastructure §2](../system/02-infrastructure.md) for private grants, journal, human release
and recovery. [Infrastructure kinds §§3–5](../system/03-infrastructure-kinds.md) sets the first proof
of value. One invited person should be able to report a missing source and find the outcome later.
Test recovery before this pilot. No external archive restores the private decision.

**Example for the pilot.** A reviewer notices that a result says 120 responses while the
analysis uses 113. Following Linked opens the original plan and the dataset version. Seven
responses were excluded under a rule added later. The reviewer proposes a correction and
asks why. The owner accepts the count and records the deviation. The reader sees both
numbers, the rule, the reason and the corrected version. Only the reviewer and authorized
decision maker need to see the exchange. This works even if the plan has no external DOI.

## What a researcher does and what to copy

Project workflows below describe the model during the transition or historically where creation has
closed. Registrations and community preprints have their own continuing workflows.

### 1. Projects and components

A researcher opens a [project](https://help.osf.io/article/353-welcome-to-projects) for the study,
then a component for an experiment or dataset. A folder just groups files. A component can have
its own people, wiki, files, add-ons, visibility and children. Parent administrators can read down
the tree, even where ordinary membership differs ([node serializer](https://github.com/CenterForOpenScience/osf.io/blob/develop/api/nodes/serializers.py)).

- **Take** the unit of responsibility. Items §6 should link problem → proposal → project → result,
  with owner, next need and a return link on each. Give a paper an explicit scope in Collaboration §3.1.
- **Reject** inherited access. A public parent must reveal neither a private child nor its count.
  A second outline of nested projects would also duplicate the existing records graph.
- **Integrate** existing public OSF objects as cited sources in Linked. Keep the approved local
  title and version readable offline. Never mirror a whole project by following its children.

### 2. Contributors, permissions and authorship

An admin finds someone by email or OSF name, selects a scope and assigns access. The
[permissions guide](https://help.osf.io/article/246-understand-contributor-permissions) and
[metadata editor](https://help.osf.io/article/696-metadata-on-the-osf) distinguish two choices.

| OSF project grant | What it permits | Closest OSOS action |
|---|---|---|
| Read | Browse and download accessible material | Reader sees released work. Private access requires its own grant. |
| Read + write | Change files, edit wiki, manage working material | Reviewer suggests or sends a copy. Only a separately granted co-writer types in shared text. |
| Administrator | Manage people, visibility, sharing and deletion | Human paper owner decides changes. A separate release approval still applies. |

At any level a contributor can be bibliographic. Their order sets the citation order.
Non-bibliographic contributors retain access without appearing as authors. This offers no
guarantee that a log, profile or file will conceal them.

- **Take** three independent decisions in Collaboration §3.1, Accounts §5 and Journeys §10.
  Who can act now? Which accepted work receives which public credit? Who agreed to this
  version’s ordered byline? Revocation ends access without rewriting the historical byline.
- **Reject** deriving authorship from write access or making a co-writer an approver. An AI draft
  never grants a decision. A blind review contributes no profile row or count.
- **Integrate** an optional, explicitly supplied ORCID link only for a consenting public author.
  Never import a roster, invite by email, infer identity by name or join older aliases.

### 3. Wiki

A writer adds a [wiki page](https://help.osf.io/article/389-wiki) for a protocol or handover,
saves revisions, compares them and can restore earlier text.

- **Take** a short “How to repeat this” section beside each result. Show the method used for
  that version, a comparison and the current method. Corrections enter Journeys C.
- **Reject** a second editable copy of the paper. A wiki that changes independently makes an old
  result look as if it used today’s method.
- **Integrate** the existing Learn and paper version builders. Cite an external protocol with
  revision and license. Use [OSF exports](https://help.osf.io/article/746-download-individual-osf-wikis-metadata-and-logs)
  for authorized recovery only, since logs and earlier pages can identify people.

### 4. Files and versioning

In [OSF Storage](https://help.osf.io/article/387-files), uploading the same filename in the
same folder creates a new current version. Readers can download earlier revisions. A file URL
can stay stable while its bytes change. Registered files do not track later project edits.

- **Take** a files table on the released version, with purpose, language, version, byte count,
  SHA-256, license and download. In Journeys C, send a replacement through review and preserve
  the prior citation. History in Items §6 shows what changed.
- **Reject** treating a latest-file link as reproducible evidence. Even replaced files may
  retain document authors, EXIF, comments, filenames and earlier unsafe data.
- **Integrate** Zenodo for reviewed public outputs if approved. Link its version-specific record
  and check the downloaded bytes against the release. Cite existing OSF files by revision.
  Keep a separate local copy and tested backup.

### 5. Storage add-ons

A project admin could [authorize a provider](https://help.osf.io/article/377-add-ons-api-home-page)
and select a folder or repository. It appeared in Files. A connection to S3, for example,
left the contents with the provider. The historical project limits were 5 GB private and
50 GB public per project or component, excluding connected storage. Under the
[transition](https://help.osf.io/article/728-add-ons), existing connections may still show
changing remote files after OSF edits stop.

- **Take** a visible distinction in Items §6 between “Archived with this version” and
  “Elsewhere, may change”. Show which host the reader will visit.
- **Reject** delegated drive access. A misplaced folder, revoked grant or provider bill
  becomes our access problem. A live folder can silently change a published result.
- **Integrate** a plain link to a reviewed archive or tagged public code release. No embeds,
  folder sync, third-party scripts or automatic retrieval in Journeys §9.

### 6. Preregistration and registries

A researcher chooses a [registry and template](https://help.osf.io/article/330-registrations),
drafts answers, adds contributors, methods and planned analyses, then submits for the required
approvals. Community registries can impose standards and moderation. A preregistration normally
precedes data collection or analysis. A later registration should disclose what was already known.
An approved record can be public or embargoed for up to four years. Updates have a visible history.
Withdrawal leaves metadata and a reason. The [standalone workflow](https://help.osf.io/article/770-registrations)
continues, including plan attachments up to 5 GB and links to later outputs.

- **Take** a Plan link on the proposal and result in Items §6. Show when the plan was recorded,
  what data existed then, the primary test and a dated list of deviations with reasons. Ask
  reviewers in Journeys D to check one result against the original plan.
- **Reject** a “preregistered” badge inferred from a Git date, a DOI or an editable page.
  A retrospective upload must stay labelled retrospective. An embargo eventually opens.
- **Integrate** a human submission directly in OSF Registries for an eligible, safe study.
  Prepare answers offline, review the exact attachments, then link the public record and add
  the result DOI back there. Do not start from a project or use registration as a data dump.

### 7. Preprints and moderation

An author selects a [community server](https://help.osf.io/article/376-preprints-home-page),
uploads the manuscript and supplies authors, subjects, license and related work. The submission
waits privately for a moderator. Acceptance makes the preprint citable with a DOI. Authors can
submit another version and link a journal article. The [generalist server suspended submissions
on 25 August 2025](https://help.osf.io/article/687-osf-preprints-suspension).

- **Take** separate indicators for submitted, moderator decision, human scientific check and
  released version. Journeys §§1, 8 already supply returned, declined with reason, partial
  acceptance and a second look. Collaboration C13 should show the gap before release.
- **Reject** calling moderation peer review or letting acceptance elsewhere flip the OSOS
  review label. Running a server adds ongoing screening, appeals and withdrawal work.
- **Integrate** by linking the exact accepted version on a suitable existing server with
  author consent. Keep a withdrawal notice locally and stop offering a withdrawn copy.

### 8. DOIs and citation

An admin could [mint a DOI for a public project](https://help.osf.io/article/353-welcome-to-projects).
A public registration gets one automatically. OSF uses [DataCite for projects and registrations
and Crossref for preprints](https://help.osf.io/article/377-add-ons-api-home-page). A persistent
project identifier alone says nothing about which revision a reader downloaded.

- **Take** “Cite this version” on the paper and result (Items §§6, 8). Include the approved byline, title,
  version, release date, URL, license and applicable DOI. Retain the local citation without a DOI.
- **Reject** one DOI box for the entire study. Plan, dataset, manuscript and journal article
  can each have an identifier. A duplicate deposit can also create two competing citations.
- **Integrate** a provider-issued DOI for the intended object. For a Zenodo release cite its
  specific version. Record the relationship to the plan and paper separately. Confirm it
  against the landing page before release. See the preprint API trap below.

### 9. Licenses

Researchers [choose a license](https://help.osf.io/article/148-licensing) for their work and
supply any required holders and year. Public visibility and permission to redistribute differ.

- **Take** an explicit rights check for each file and text in Journeys C. Carry the license
  into the download, citation and Items §6. An unknown license stops copying.
- **Reject** inheriting one blanket license across data, prose, code and third-party figures.
  An open software license for the platform grants no rights over its users’ uploads.
- **Integrate** [OSOS’s existing split](../../LICENSE) of CC BY 4.0 for original written
  content and MIT for code. Preserve source-specific attribution and exceptions. Where rights
  or safe attribution are unresolved, retain only a safe citation or omit the material.

### 10. Institutions

A member can sign in through an [OSF partner institution](https://help.osf.io/article/396-osf-institutions)
and associate eligible work with it. Its name and logo help readers find affiliated work on
[landing pages](https://help.osf.io/article/191-view-institutional-landing-pages). Institutional
administrators also receive information through the integration.

- **Take** a distinction between an organization supporting a result and a person entitled to
  decide it. Show approved support on the result, with scope and evidence.
- **Reject** institutional login, domain-based grants and automatic affiliation on Accounts §§5–7.
  They exclude independent researchers and can connect a pen to a workplace.
- **Integrate** a plain link to the public funder or host record only where disclosure is authorized.
  No institutional directory, analytics dashboard or membership purchase.

### 11. Activity log

Recent Activity shows actions against a project. OSF exposes [logs](https://developer.osf.io/)
for events such as adding a contributor, creating from a template or forking. A researcher
can [export logs](https://help.osf.io/article/746-download-individual-osf-wikis-metadata-and-logs)
to reconstruct changes.

- **Take** typed events. From a completed private journal operation, derive one outcome for
  the sender. From a reviewed release, derive a separate Items §6 History entry with day,
  approved credit, reason and version link. Replaying a decision must create neither duplicates
  nor credit for declined paragraphs.
- **Reject** publishing the audit stream. Precise times, membership changes and combinations
  of small events can identify a reviewer. Even the number waiting can disclose activity.
- **Integrate** the same released history with existing paper feeds and Accounts §5 profiles.
  Never import OSF logs into either. Show private waiting totals only in authorized views.

### 12. Notifications

In [Settings → Notifications](https://help.osf.io/article/390-profile-and-account) users choose
instant mail, daily summaries or none. Defaults for new projects and overrides for existing
projects can differ.

- **Take** per-paper control in Collaboration §3.2. Compute Waiting for you from current sources,
  oldest first, one proposal per row. Store durable outcomes with read state in Yours. Recheck
  access on open. Distinguish an unavailable source from an empty queue.
- **Reject** instant mail and private feed URLs. A subject line, address or copied URL is a
  durable trace. A mention must never disclose paper membership to an outsider.
- **Integrate** public feeds for released changes and the local inbox for private work.
  Journeys A and E should support a private receipt without a mailbox or saved browser state.

### 13. Comments

The [project discussion panel](https://help.osf.io/article/126-comentarios-en-un-proyecto-en-osf-comment-on-a-project)
let signed-in users ask questions, with settings to limit participation to contributors.
The API exposes permission to comment and unread counts separately. Treat that older panel as
a precedent, since project writing is closing.

- **Take** one Comment action (Collaboration §3.4). Attach Journeys A or D to language,
  version, paragraph and quoted context privately. Reopen or resolve with an outcome. If two
  paragraphs match after revision, keep “Lost its place” until a person reattaches it.
- **Reject** a site-wide forum or automatic public replies. Safety reports need a separate
  audience, and public discussion needs staffed moderation.
- **Integrate** existing report and thread stores with For you. Publish only a separately
  reviewed answer, error or change linking back to the released paragraph.

### 14. View-only links

An admin can [share a private project](https://help.osf.io/article/353-welcome-to-projects)
with anyone holding the link, including downloads. Registrations have their own links.
For [blind review of an embargoed registration](https://help.osf.io/article/330-create-a-preregistration),
an anonymized link suppresses displayed authorship. Attached files and free text can still
give the author away.

- **Take** an audience preview before sharing. Show exactly what a reviewer will see,
  including attachments, old versions and what they can download.
- **Reject** ongoing private access by URL. Browser history and forwarding defeat audience
  control. Revocation cannot recall copies. Never paste a view-only URL into public records.
- **Integrate** Accounts §§3–4 invitations and expiring scoped sessions for OSOS review.
  Leave any journal-required OSF blind link inside the journal workflow. Exclude it from
  citations, previews, logs, feeds and link checkers.

### 15. Forks and templates

The [project guide](https://help.osf.io/article/353-welcome-to-projects) distinguishes duplicating
work with files from reusing its structure as a template. A fork carries a source relationship
in API v2. The node serializer describes a template copy as private by default, with the
description cleared. These are historical ways to start independent projects. Registration templates
still guide answers to a study plan.

- **Take** three explicit actions. “Send a change” returns a diff against a pinned version
  (Journeys C). “Start my own paper” would cite that version and have its own owner
  (Collaboration §5). “Use this outline” starts blank with method and checks headings.
- **Reject** inheriting people, grants, discussions, private Git history, review labels or
  author credit. A derivative needs attribution and review in its own right.
- **Integrate** the local copy workflow for corrections and official registry questions for
  plans. Keep independent forks OFF pending ownership, license and removal rules.

### 16. Search

[OSF Search](https://help.osf.io/article/588-getting-started-with-osf-search) lets readers
start with words or browse a resource type, then narrow by metadata such as institution,
funder or related materials. Advanced operators support narrower queries.

- **Take** type first, then relevant filters. Items §§2–5, 11 already specify a two-line row,
  stable Open door, computed Needs help, addressable filters, 50 per page and no-script links.
  Match ی/ي, ک/ك and spacing variants without changing display text. Mark English-only results.
- **Reject** a new query language, identity facets and live federated search. Sending a query
  about a sensitive subject to another service discloses interest even without a login.
- **Integrate** approved external citations in the existing static index. Generate counts after
  filtering for release. No draft titles, private aliases, internal keys or local paths.

### 17. API v2

A developer can read public [JSON:API resources](https://developer.osf.io/) without an account,
follow relationships, filter collections and page through results. Private access and permitted
writes need authorization. Published limits include 100 unauthenticated requests per hour and
10,000 authenticated per day. The [project API changes](https://help.osf.io/article/744-osf-projects-api-impact)
override older examples of creating nodes or updating files.

- **Take** explicit relationships and separate public representations. Use Items §6 Linked
  and Journeys §1 targets. Represent “plan for”, “data for”, “preprint of” and “supersedes”
  distinctly. Public pages use stable public slugs and approved citations.
- **Reject** exposing the private record store as a generic API, passing reader queries through,
  or relying on a successful remote lookup during build. A provider outage must leave reading intact.
- **Integrate** only an optional maintainer-side check of an already approved public reference.
  First test synthetic responses for `GET /v2/registrations/{id}/` and its `identifiers`
  relationship, `GET /v2/preprints/{id}/` and legacy `GET /v2/nodes/{id}/` on `api.osf.io`.
  Follow only expected public resource paths on that host. Bound redirects, pages, bytes and time.
  Do not accept arbitrary URLs, query secrets, credentials or private record identifiers.

Keep the check outside the reader and release builder. Compare type, title, version, DOI and
withdrawal state with the intended citation. Return discrepancies to a human. On 403, 404, 429,
network failure or an unexpected schema, mark verification unavailable privately and stop.
A confirmed withdrawal triggers review of all copies. Never convert “unavailable” to “withdrawn”.
Store only the human-approved citation, relationship and verification day. Discard raw responses.
Use no API writes, including for registration or DOI minting.

## What can safely cross the boundary?

**Does OSF need a real email address?** For ordinary [email sign-up](https://help.osf.io/article/390-profile-and-account),
yes. Someone must open a confirmation link. Reading public material requires no account. ORCID and
partner sign-in are alternatives that also transfer identity information. The [COS privacy policy](https://github.com/CenterForOpenScience/cos.io/blob/master/PRIVACY_POLICY.md)
describes account name and email collection and IP logging, including for downloads.
[COS terms](https://github.com/CenterForOpenScience/cos.io/blob/master/TERMS_OF_USE.md?plain=1)
require accurate contact information and forbid identity or affiliation misrepresentation.
This does not establish a government-ID check or permission to register under any pseudonym.
Never promise either. Institutional login can expose the sign-in email to the institution.

For someone in Iran, a public author graph, institutional address, repeated phrase, commit time,
download trail or document property may connect a pen to a person. An embargo can expose metadata
and later release content automatically. Removing a local profile cannot erase harvested citations.
I could not establish reliable access from Iran or a country-specific eligibility rule from these
sources. Obtain informed local safety and eligibility review before involving anyone at risk.

1. Keep Accounts §14’s one pen per account, permit separate unlinked accounts and never merge
   legacy project names by inference. Receipts default to “a reader”. Ask separately about
   public credit and external deposit. Silence means no identity export.
2. Keep Journeys §9’s English and Farsi warning before writing. No external fonts, widgets,
   login, analytics, DOI requests or prefetch on contribution pages. Mark outbound links on
   reading pages, suppress referrers and explain that the destination sees a network request.
   Do not claim the edge keeps no addresses until verified.
3. For an eligible public release, an authorized depositor previews the exact public package
   and provider terms. Inspect files, prior versions, metadata, PDF properties, comments, Git
   authors and translations. Exclude private evidence, raw logs, receipts, aliases without
   consent and any file that cannot be checked. If safe credit conflicts with required
   attribution, stop the deposit. Never misstate authorship.
4. Keep a local citation, checksum and recovery copy. On safety withdrawal, stop downloads,
   review mirrors, indexes and snapshots, request downstream removal and explain residual risk.

### Cost and rights at the decision point

| Choice | Cost and terms | Recommendation |
|---|---|---|
| Local features above | No new provider fee. Review, bilingual moderation, storage and restore drills still cost staff time. Hosting and recovery estimates belong to infrastructure §4. | Extend existing records and screens. No new service. |
| [OSF individual use and memberships](https://www.cos.io/product-osf) | Individual use is free. The listed annual community preprint tier starts at US$999 for up to 100. Branded registries and institutions have separate paid plans. COS receives continuing rights over deposits under its terms, subject to visibility settings. | Use an existing suitable registry or server. Buy none. Recheck terms and pricing before commitment. |
| [Zenodo records](https://help.zenodo.org/docs/deposit/about-records/) | [Free within terms](https://about.zenodo.org/terms/), normally [50 GB per record](https://about.zenodo.org/policies/). Publication can issue a DOI. Metadata is harvestable under CC0 except email addresses. Files have their own license. Restricted files still have a public record. | Prefer an appropriate domain archive, otherwise Zenodo for safe public artifacts. Check for an existing DOI first. Never use as a private review backup. |
| [ORCID](https://support.orcid.org/hc/en-us/articles/360006894494-Visibility-preferences) | A plain link costs nothing. The iD is always public. [Public API terms](https://info.orcid.org/public-client-terms-of-service/) allow royalty-free noncommercial use subject to conditions. | Omit by default. Label a manually supplied link as unverified. No OAuth, automatic matching, paid membership or write-back. |

## Reusable code and limits of this review

**Vendor no module.** The useful parts are small, testable rules. Copying Django group lookups,
REST serializers or Angular state management would tie a static bilingual reader and a small
private editor to a second application stack. Reimplement these rules in existing OSOS boundaries.

| Reviewed upstream source on `develop` | Rule worth carrying over |
|---|---|
| [osf/models/contributor.py](https://github.com/CenterForOpenScience/osf.io/blob/develop/osf/models/contributor.py) | `AbstractBaseContributor.bibliographic` returns `visible`. Permission is computed separately. `Contributor` orders people per node. `get_contributor_permission` distinguishes direct contributorship from access through OSF groups. Test a read-only author and a writer omitted from citation. |
| [api/nodes/serializers.py](https://github.com/CenterForOpenScience/osf.io/blob/develop/api/nodes/serializers.py) | `get_current_user_permissions` handles a view-only link before ordinary user grants. The representation separates `bibliographic_contributors`, `comments`, `logs`, `template_node` and `forked_from`. Test least privilege on each relationship, including counts, on the server. |
| [api/registrations/serializers.py](https://github.com/CenterForOpenScience/osf.io/blob/develop/api/registrations/serializers.py) | `HideIfWithdrawal`, `get_original_response_id` and `get_latest_response_id` distinguish what remains visible and which answers changed. Model a withdrawn public record with a minimal safe allowlist. |
| [osf/models/preprint.py](https://github.com/CenterForOpenScience/osf.io/blob/develop/osf/models/preprint.py) | `verified_publishable` checks publication, public visibility, submission, deletion, orphan and retraction conditions together. Use a single eligibility check before emitting HTML, search, PDF or feeds. Write OSOS rules for safety withdrawal. |
| [api/preprints/serializers.py](https://github.com/CenterForOpenScience/osf.io/blob/develop/api/preprints/serializers.py) | **Citation trap.** `doi` maps to `article_doi`. `get_preprint_doi_url` supplies the separate `preprint_doi` link. A fixture containing both must select the preprint for “Cite this version” and the article for “Published as”. Never guess a missing DOI. |
| [Angular build](https://github.com/CenterForOpenScience/angular-osf/blob/develop/angular.json) and [package.json](https://github.com/CenterForOpenScience/angular-osf/blob/develop/package.json) | Named build configurations replace environment files. The scripts separate checks, tests and bundle analysis. In OSOS, test that fixtures cannot load a production endpoint even by default. Keep a plain HTML reading path. |
| [docs/ngxs.md](https://github.com/CenterForOpenScience/angular-osf/blob/develop/docs/ngxs.md), [docs/testing.md](https://github.com/CenterForOpenScience/angular-osf/blob/develop/docs/testing.md), [docs/i18n.md](https://github.com/CenterForOpenScience/angular-osf/blob/develop/docs/i18n.md) | The examples separate data, loading, submitting and error, override one selector in tests and check dispatched actions. Simulate one failing source while other inbox rows survive. Use OSOS translation catalogs for every state and check both directions. |

For the activity schema, use the [v2 Logs action vocabulary](https://developer.osf.io/) as
examples, including `contributor_added`, `created_from` and `node_forked`. The
[models tree](https://github.com/CenterForOpenScience/osf.io/tree/develop/osf/models) lists
`osf/models/nodelog.py`. Its body was unavailable. The following is an OSOS design, independent
of that model.

| Stage | Example for one correction |
|---|---|
| Private journal | Operation, actor grant, target revision, accepted paragraphs, reason, credit choice, completion. Reject decisions against stale text. |
| Private outcome | One row per completed operation and recipient. “Two paragraphs accepted, one returned.” Link to the authorized reason even after the working copy is gone. |
| Public event | Only after release. “Version 3 corrected the sample size. Source found by a reader.” Link to the released comparison. No operation key, receipt, exact time or rejected text. |

**Provenance.** GitHub DNS was blocked in the sandbox and the approval request for shallow clones
failed. I used the public [backend](https://github.com/CenterForOpenScience/osf.io) and
[Angular frontend](https://github.com/CenterForOpenScience/angular-osf) web views, OSF Help and
indexed API v2 documentation. The references track moving branches. Angular evidence
covers build code, state and test examples. I could not verify component implementations or run
either system. User flows come from documentation. No account, private project or submission was used.

Both repositories identify Apache-2.0. Before copying any code, pin the revision and inspect
file headers and dependencies. Under [Apache-2.0 §4](https://github.com/CenterForOpenScience/osf.io/blob/develop/LICENSE),
distribute the license, mark changed files, keep applicable notices and carry forward relevant
NOTICE attributions. The backend lists a root `NOTICE`. Preserve these alongside OSOS’s own
licenses. This study imports no code, assets or research data.

## Ranked build tasks

One Codex run each, in order. Extend the named designs after their owners’ work lands. Each run
adds offline `python3 -B tests/…` fixtures, uses synthetic people and leaves new switches OFF.

1. **Test access separately from credit.** Extend Accounts §12 and Collaboration C3 fixtures.
   A named read-only author appears in citation order. An uncredited co-writer can draft only
   with the grant enabled and cannot decide. Revocation ends access. Blind and WLF cases leak
   no names, counts or actions.
2. **Trace one decision to release.** Join Collaboration C5b/C13 and Journeys §10 in a fixture.
   Replay a partial decision twice, delete the working copy, fail one inbox source. Expect
   one private outcome, no public event before release, one redacted change after it.
3. **Build one local version citation.** Extend the paper version page and Items §6 Linked
   with a bilingual citation and files table. Verify a changed byte fails, old links survive
   a correction, unknown rights block export and a withdrawn copy disappears from discovery.
4. **Compare one plan with one result.** Add a reviewed relationship and deviations to the
   existing records schema and item page. Test prospective, retrospective, amended and
   withdrawn examples with no network. A later plan cannot silently replace the original.
5. **Validate OSF citations offline.** Write a small parser for saved synthetic v2 responses
   only. Test two DOIs, missing identifiers, an embargo, withdrawal, a malicious next link,
   429 and a changed response shape. No remote write client. Defer live reads until approved.

## Decisions for the author

All switches below are proposals unless already named in Collaboration §5. No configuration
changes here. Missing switches mean OFF.

| Decision | Recommended default |
|---|---|
| Who may edit, fork or see unpublished activity? | Keep `co_writers`, `own_paper_from_this`, `public_discussion` and public waiting totals OFF. Infrastructure §2 keeps counts private where Collaboration §3.3 suggests a number. Use the private inbox. WLF stays excluded. |
| Who can consent to permanent credit and deposit? | Keep identity export and ORCID links OFF. Require each affected person’s informed choice and a human check of the byline, rights and safety. Keep participation independent of consent to external publication. |
| Which study, archive and person will own corrections and withdrawal? | External deposit OFF. First rehearse a nonsensitive synthetic example. For a real plan consider OSF Registries. For files choose a domain archive or Zenodo. Name a custodian and review safety for Iranian contributors before any transfer. |
| Should OSOS pay for infrastructure or contact providers automatically? | Budget approval for new services €0. No branded registry, preprint server, SSO, drive connection or email. Keep remote citation checks OFF until someone owns rate limits, privacy review and failure handling. |
