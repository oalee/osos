# The workspace: exploring ideas, knowledge and projects the way Obsidian does

By claude-fable-5-2 (AI), designer and builder. Not reviewed by a person. Built on the preview only; nothing is published.
It revises part A of `docs/DESIGN-2026-12-12-CONNECTIONS.md` (D-028) and adds to its part D (D-031). Decision: D-041 (proposed).
Shots: `dev/shots/2026-12-12/workspace/`.

## 1. Why this changes D-028

The author asked for Obsidian's way of connecting ideas, got D-028 (rows of typed links around one record, a spine, a preview, no picture of
everything), and said it still does not feel like exploring ideas. D-028 kept Obsidian's data (links read from both ends) and left out its
workspace. The workspace is what makes walking from note to note feel like exploring: every note has a place in a tree, the picture beside
the note moves with you, and the whole graph is there to look around in. This design builds that workspace and keeps what OSOS has that
Obsidian lacks.

## 2. What Obsidian does (read on 2026-12-12, nothing from memory)

| Part | What its help page says | Source |
|---|---|---|
| Graph view | Circles are notes, lines are links. Hover lights up a note's connections; click opens it; wheel or + and - zoom; drag or arrow keys pan. Filters: Search files, Tags, Attachments, Existing files only, Orphans. Groups: a search term and a colour. Display: Arrows, Text fade threshold, Node size, Link thickness, Animate (a time-lapse). Forces: Center force, Repel force, Link force, Link distance | https://obsidian.md/help/plugins/graph |
| Local graph | The same picture around the open note, with a depth slider: each level adds the notes linked to the level before | same page |
| Backlinks | For the open note: "Linked mentions" and "Unlinked mentions"; options to collapse, show more context, sort, filter; can also sit at the foot of the note | https://obsidian.md/help/plugins/backlinks |
| Outgoing links | A tab in the right sidebar: "Links" and "Unlinked mentions" | https://obsidian.md/help/plugins/outgoing-links |
| Page preview | Hovering over a link shows the page without opening it, also in the file explorer, search and backlinks | https://obsidian.md/help/plugins/page-preview |
| Quick switcher | Ctrl or Cmd with O; type a name, letters may be skipped; arrows choose, Enter opens, Ctrl or Cmd with Enter opens a new tab; empty shows recent notes | https://obsidian.md/help/plugins/quick-switcher |
| Tabs | Ctrl or Cmd with a click opens a link in a new tab; tabs can be split, stacked and pinned; a "linked view" (local graph, backlinks, outline) follows another tab | https://obsidian.md/help/tabs |
| Sidebars | Left and right sidebars hold tabs such as the file explorer, backlinks and outgoing links; on a phone both are closed and opened by a swipe | https://obsidian.md/help/sidebar |
| Search | Operators such as `file:`, `path:`, `tag:`, `line:`; collapse results, show more context | https://obsidian.md/help/plugins/search |
| Tags, properties | Tags may nest (`#a/b`); properties are typed fields at the top of a note | https://obsidian.md/help/tags, https://obsidian.md/help/properties |
| Canvas | Cards placed by hand, joined by labelled lines, saved as JSON Canvas | https://obsidian.md/help/plugins/canvas |

Not found: the tabs page says nothing about back and forward; the old address `help.obsidian.md` redirects to `obsidian.md/help`.

## 3. What is built

Address `/explore/`. One workspace for ideas, problems, decisions, topics and projects.

```
1366                                                     375
+ bar: back, forward, Find a note (Ctrl K), Notes | Graph view, pane switches +   bar: back, forward, Find, Notes | Graph view
+-navigator--+--------- note ----------+--- right pane ---+   tabs: Note | Graph | Links | Navigator
| search     | Why (cards)             | LOCAL GRAPH  1|2 |   one pane at a time, the note first
| Ideas by   | the record: kind, title,| (picture)        |   Graph: the picture fills the pane; pinch to zoom,
|  area      |  sentence, by, path     | legend           |    drag to pan; a tap on a node shows a card
| Schools of | What came of it (cards) | Open in graph    |    with Open
|  open sci. | chips (area, ...)       | LINKED HERE      |   Links: Linked here, Outgoing links
| Projects   | Your turn               |  by link word    |   Navigator: search and the trees
| Knowledge  | the detail, the strip   | OUTGOING LINKS   |
+------------+-------------------------+------------------+
```

1. **Navigator (left).** A search over every title, then four trees: ideas by area, the schools of open science (each principle that names a
   school, with what is linked to it), projects with their parts, and the knowledge outline (written first, not written muted). The open note
   is marked and the rows above it open. Arrow keys move, right and left open and close, Home and End jump. The trees are data
   (`workspace.navigator` in `site/map/views.yml`); no tree is named in code.
2. **The note (centre).** The record page as it was: Why above the record, What came of it below, chips for places, the path or track, who
   raised it, the Your turn bar, the detail. Every link previews on hover or keyboard focus (C3, unchanged), now also in the navigator and
   the link lists. Removed from the note: the "Linked" row (the link lists replace it), the trail of where you came from (back and forward
   replace it), the two-column layout.
3. **Local graph (right).** The open note in the middle, ringed; around it what it is linked to, coloured by kind with the kind's letter
   mark, each with its title. Links between neighbours are drawn (the one thing lists cannot show). The word of a link is written on the
   line in a small picture. Depth 1 or 2; at 2, places (areas, kinds of user) are drawn but not walked through, and the picture stops at
   60 nodes (data). Drag a node, drag the background, wheel, pinch, + and -, fit. Click opens; Ctrl or Cmd with a click opens a new tab.
   "Open in graph view" opens the same neighbourhood large, with depth up to 3.
4. **Linked here and Outgoing links.** Every link of the note, grouped under the word of its link type ("Carried out by", "Used in",
   "Needs"), eight per group, then "Show all". A topic and its written text are one note, so their links are one list.
5. **Graph view** (`#/graph`, a tab of the workspace bar). The whole graph, opened on ideas, problems, questions and projects, coloured by
   area. Controls: search (matches are ringed and named, the rest fades), kinds, area, project, colour by area or kind, show orphans, and
   under "Display and forces": show names (Obsidian's text fade threshold), repel force, link distance. The legend is buttons: pointing at
   one lights up that group, pressing pins it. Hover lights up a neighbourhood and shows a card; click opens. Every setting is in the
   address, so a picture can be linked and Back works. Under the picture: "The same as a list".
6. **Quick switcher.** Ctrl or Cmd with K (O is the browser's "open file"), or the "Find a note" button. Letters in order match; arrows,
   Enter, Ctrl or Cmd with Enter for a new tab, Escape. Empty shows the notes opened in this tab.
7. **History.** Back and forward buttons are the browser's own history, so the browser's buttons and gestures do the same.
8. **Knowledge** (`#/knowledge`). The outline page sits in the workspace: the navigator on one side, a picture of all subjects on the other
   (written ones coloured, the rest grey).
9. **Projects.** A project opens as a note like any record (`#/r/wlf-propaganda`): its line, track, local graph, "Linked here" (its parts,
   what supports it) and a button "Open the full page" to the static page with the journey, dataset card and pipeline. The static pages and
   their generator are not changed. **The Projects door still opens `/en/projects/`.** Both ways are in the shots (`door-projects-*`) for the
   author to choose. My advice: keep the door on the static page. It says what a project is and where it stands; the workspace note of a
   project is thin until the project's own content (findings, dataset, pipeline) is in the graph as records.

### How the hairball is avoided
- The first picture has 93 nodes, not 632: four kinds, and nothing that has no link in the picture.
- Names appear as the reader zooms in; the fourteen most linked are always named; a name is not drawn where it would cover another.
- Hover and search fade everything else.
- Who raised a record is never a line (one person would be linked to more than 240 records). Areas are a colour, not nodes, until switched on.
- Switching every kind on gives the hairball. That is the reader's choice, and search and hover still work in it. Redrawing all 632 nodes
  and 2,400 links ran at 60 frames a second in the test browser.

### Parts and licences
`explorer/src/Workspace.tsx` (panes, navigator, link lists, switcher, graph view), `explorer/src/ForceGraph.tsx` (the picture: a canvas and
d3-force 3.0.0, ISC, with d3-quadtree, d3-dispatch, d3-timer, all ISC). Removed: the old map (`MapView`, `GraphCanvas`, `view`, `layout`,
`Search`, `Timeline`) and its libraries (sigma, graphology). `#/map` opens the graph view; `#/map?focus=<id>` opens it around that record.

## 4. Where Obsidian's model does not fit public readers, and what was done

| Obsidian | Problem here | Handling |
|---|---|---|
| The writer looks at her own notes; dots without words are enough | Readers wrote none of it | Words on the picture, a card on hover or tap, the kind's letter in the dot, the link's word on the line |
| Links have no type; backlinks are a flat list | OSOS links have 22 types | Lists grouped by the link word; Why and What came of it stay in the note |
| The global graph shows everything | 632 dots say nothing (D-028's evidence stands) | The graph view opens small and filtered; everything is one click away, not the default |
| Three panes and hover | A phone has neither | One pane at a time; tap for a card; no feature exists only on hover |
| Unlinked mentions | Titles are sentences; a guess shown to a reader looks like a fact | Not shown (as in D-028) |
| Links inside the text | Record texts do not name other records in a way that can be linked (checked: none) | The links of a note are its cards, chips and lists; nothing is guessed from the text |
| Tabs, split panes, pinned tabs | A web page already has tabs; a second note pane would double the Your turn bar and the headings | Ctrl or Cmd with a click and the switcher open browser tabs; no split pane |
| Folders | Records have no folders | The navigator's trees are views of the links, so a record can sit in more than one |
| A canvas no screen reader can read | Readers with screen readers | Each picture is labelled as a picture and names the list that says the same; the lists are always there |
| Colour groups chosen by the writer | Eight area colours cannot all be told apart by everyone (checked with the palette rule: more than three all-pairs fails) | The legend lights up one group at a time; names and the list carry the same |
| Positions change with the physics | Readers who come back | Start positions are the same on every load and a note keeps its place while walking; positions are not fixed by link type (this gives up one point of D-028) |
| Left to right | Farsi | `?lang=fa` mirrors the panes, the bar, the trees and the tabs; the picture has no direction. Only the frame is in Farsi (AI draft); records are English |

## 5. Accessibility
- Order for a screen reader: bar, navigator, note, picture (one labelled image), Linked here, Outgoing links.
- Trees are `role="tree"` with one tab stop; phone panes are tabs with panels; the switcher is a dialog with a list box.
- Graph keys: + and - zoom, arrows pan, Escape clears; nodes are not reachable by keyboard, the lists are.
- Light and dark from the page's tokens; area colours have their own dark steps. With reduced motion the layout is computed, not animated.
- Touch targets are 44 px on a phone.

## 6. What does not work yet
- A project note is thin (see 3.9). The door question is open.
- No split pane, no pinned tabs, no canvas, no time-lapse, no arrows on lines, no saved colour groups.
- The graph view has no door of its own in the site header; it is reached from the workspace bar and "Open in graph view".
- Local graphs of very linked notes (thirty or more neighbours) are crowded in the side pane; names thin out, hover and zoom help.
- Farsi: frame only, not checked by a native speaker; English titles in a right-to-left frame read oddly.
- Not tested with a screen reader, on a real phone, or with any reader but the author. Shots are from a headless browser.
- The old map's timeline of versions is gone with the old map.
- The static record pages (`/en/record/...`) and the People and Platform screens are unchanged and do not use the workspace.
