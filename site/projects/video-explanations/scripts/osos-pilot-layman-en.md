---
title: "Video script: What is OSOS and why (layman pilot)"
lang: en
audience: "regular people, no background needed"
length: "11 scenes, 608 words; the rendered length is in video/out/osos-pilot-layman-en.check.json (about 3 minutes 40 seconds at the slower voice speed)"
status: "ai-draft"
made_by: "AI: claude-fable-5-2 (second draft, 2026-12-11; it replaces the first draft by claude-sonnet-5-5, which the author rejected)"
built_from:
  - site/what-is-science.md (a claim needs evidence; the basil example)
  - site/what-is-open-science.md (what is closed, the short answer, the cook and the recipe, the five schools in plain words)
  - site/open-source-open-science.md (what OSOS is; everything has a public history in Git)
  - shell/index.html (the "honest" line; writing in the editor is invite only for now)
  - site/references-openscience.bib, key fecher2014open (Fecher and Friesike 2014, "Open Science: One Term, Five Schools of Thought", doi 10.1007/978-3-319-00026-8_2)
  - site/decisions.md, D-025 (two video levels; this is the layman one)
  - dev/handoff/evidence-check-2026-12-11.md (rows 2, 5 and 9: the evidence behind the length and the shape)
---

# What is OSOS and why?

**AI draft, not checked by a person, not heard by a person.** Rendered on 2026-12-11 in English and Farsi (the Farsi text is `osos-pilot-layman-fa.md`, an AI translation). This page is the text the video is made from. The author can rewrite it word by word, and others can propose changes to it in the editor; the voice is generated from the lines marked Narration.

**What changed and why.** The first draft (59 seconds, 4 scenes) was hung on one study of ours, "8% in a camp". The author rejected it on 2026-12-11: "start with the OSOS platform, not the paper; it's stupid that you tell about the project! Tell about open science, transparency, collaboration, education, the measurement etc. I don't think that's enough even for a layman; it needs to be longer." The product lead's critique had advised to lead with the case; the author overruled that for this video. This draft has no project of ours in it. Every example is an everyday one (basil, a library, counting birds, cooks, roads, a recipe) and is an illustration, not a reported fact.

**Length: about 3 minutes 20 seconds, 11 scenes, 608 words.** Why: the content the author asked for is eleven ideas (what science is for, what is closed, open science, its five schools, transparency, OSOS, what you can do), and the rule here is one idea per scene, so the count of ideas sets the length. The first draft ran at about 3 words per second (179 words in 59 seconds), which gives about 200 seconds; each scene is 14 to 25 seconds (the two longest are scene 10, what OSOS is, and scene 11, what you can do). This is longer than the 60 to 90 seconds in the video-quality plan, on the author's word. What the checked evidence says, and does not say: shorter videos held attention more in online courses, measured as watch time, not learning (Guo, Kim and Rubin 2014); breaking a lesson into short parts helped (Fiorella and Mayer 2018, a commentary); words on screen that repeat the voice lowered learning (Mayer, Heiser and Lonn 2001). None of it was tested on a platform explainer, so this length is a judgement to be tested with real viewers, not a finding. The decision behind it is D-026 in site/decisions.md: a video is as long as its content needs, cut into segments the viewer starts and repeats herself, and judged by a test with real people, not by its length.

**Facts used, and their source.** One: that people mean five different things by "open science" (democratic, public, pragmatic, infrastructure, measurement), and that the measurement school looks for other ways to value research than counting citations: Fecher and Friesike 2014. The statements about OSOS come from the OSOS pages listed above. Nothing else is a claim of fact.

Voice: Kokoro `af_heart`. Pipeline: `video/p4-best/run-osos.sh`; the scene pictures in `video/common/visuals4_osos.py` were redrawn from the Visual idea lines below on 2026-12-11 (they are still hand-coded per scene: a rewritten sentence changes the voice and captions, and moves the parts of the picture to their new moment, but does not redraw the picture). The labels drawn on the diagrams are single words on the parts; the On-screen lines below are summaries and are not shown as text. Captions are a WebVTT track, not burned in. Principles: one diagram per scene that shows a relation or process and builds in step with the voice; labels on the diagram of seven words or fewer; no title repeating the voice; "you" and everyday words.

## Scene 1: What science is for
- **Narration:** Your neighbour says: basil grows better if you water it in the morning. Is that true? You can test it. Three pots watered in the morning, three in the evening, and you measure them after a month. That is what science is for. You do not believe a claim because someone says it. You check it.
- **On-screen:** Claim, test, answer
- **Visual idea:** A process, left to right. A speech bubble (the claim) points to six pots in two rows of three, one row under a morning sun, one under an evening moon. The plants grow at different speeds while the voice says "a month". A ruler measures both rows, and an arrow carries the measured difference back to the bubble, which gets a tick or a cross. Labels: claim, test, measure.
- **Source:** site/what-is-science.md ("A claim needs evidence", the basil example).

## Scene 2: What is closed today
- **Narration:** But what if you cannot see the work? You get only the result: a headline, or a number. If the data are locked away, nobody can check the claim. If the paper costs money to read, most people cannot read it. And if it is written only for experts, most people cannot follow it. Then you can only trust it, or not.
- **On-screen:** Result out, work locked in
- **Visual idea:** The same chain as scene 1 (claim, test, measure, answer), but now inside a building. Only the last link, the answer, comes out through a small window to you. Three barriers drop in front of the rest as each is named: a lock on the data, a price tag on the paper, a wall of tiny dense text. Your question arrow hits the wall and bounces back.
- **Source:** site/what-is-open-science.md ("Why it matters": data locked away, paper behind a paywall).

## Scene 3: Open science
- **Narration:** Open science is the idea to open that building. Show the work, not only the result, so that everyone can see it, read it, use it, and join in. But people mean five different things when they say open science. Here they are, one at a time.
- **On-screen:** Open science: five meanings
- **Visual idea:** The three barriers of scene 2 lift one by one and the whole chain becomes visible from outside. Then the building's front splits into five doors in a row, numbered 1 to 5, still shut. The same five doors return as a small strip in scenes 4 to 8, with the current one open, so the viewer always knows where they are.
- **Source:** site/what-is-open-science.md ("The short answer"); Fecher and Friesike 2014 (five schools of thought).

## Scene 4: One, knowledge is for everyone
- **Narration:** First: knowledge is for everyone. Think of a public library. The door is open, and you pay nothing. But an open door is not enough if the book is written in words you do not know. So it has to be free to read, and explained so that you can follow it.
- **On-screen:** Free to read, and understandable
- **Visual idea:** Two gates in a row between you and a book. Gate one is a pay barrier; it lifts ("free"). You walk through and reach the book, but its page is grey scribble: gate two is still shut. Then the scribble turns into clear lines with a small picture ("plain words"), and a line finally connects the book to your head. The point shown: access alone stops halfway.
- **Source:** Fecher and Friesike 2014 (democratic school: access to knowledge); site/what-is-open-science.md ("Accessible: anyone can read it, free of charge, and understand it").

## Scene 5: Two, people outside science take part
- **Narration:** Second: science is not only for scientists. Think of people who count the birds in their own garden and send in the numbers. Many small counts can add up to one large study that no single researcher could do alone. People outside science can ask questions, bring what they see, and take part.
- **On-screen:** Many small counts, one study
- **Visual idea:** A map dotted with small houses. At each house a bird appears and a small number rises from it. The numbers flow along thin lines into one growing chart in the middle. Then one arrow goes the other way, from a house to the researcher, carrying a question mark: the flow is in both directions.
- **Source:** Fecher and Friesike 2014 (public school: citizens taking part in research, and research made understandable to them). The bird count is an illustration.

## Scene 6: Three, researchers work together
- **Narration:** Third: research goes better when people work together. Think of two cooks. If each one hides her recipe, both make the same mistakes. If they share while they cook, one sees what the other missed, and the dish gets better, faster.
- **On-screen:** Hidden: twice the mistakes. Shared: fewer.
- **Visual idea:** A split screen, two timelines running at the same speed. Top: two cooks with a wall between them; each hits the same red cross (the same mistake) and each has to fix it alone. Bottom: no wall; the first cook hits the cross, an arrow passes the fix to the second, who skips it, and their line reaches the finished dish sooner. The gap between the two finish points is the picture.
- **Source:** Fecher and Friesike 2014 (pragmatic school: opening the process makes research more efficient). The cooks are an illustration.

## Scene 7: Four, shared tools and data
- **Narration:** Fourth: working together needs shared tools. Think of roads. Nobody builds a private road to every house. We build roads that everyone can use. In the same way, researchers need open tools and open data: things anyone can use, and build on.
- **On-screen:** Open tools carry everyone's work
- **Visual idea:** Three research groups as three houses, each with its own short dead-end path that reaches nobody. One shared road is drawn underneath and the paths join it; parcels labelled data, tools and text start to travel between the houses. A fourth, new house connects to the road in one step: the road is what lets a newcomer build on the others.
- **Source:** Fecher and Friesike 2014 (infrastructure school: openly available platforms, tools and services). The roads are an illustration.

## Scene 8: Five, new ways to value research
- **Narration:** Fifth: how do we say that research is good? One common way is to count how often other papers mention it. But that count does not show everything. It does not show the data someone shared, the mistake someone found, or the lesson that helped a class. So open science looks for fairer ways to value all of that work.
- **On-screen:** One counter, or the whole work
- **Visual idea:** A set of scales. On one pan, a single counter ticking up, labelled "mentions". Around the scales, three pieces of work float without weight: shared data, a found mistake, a lesson. One by one they gain weight and land on the other pan, and the scales move. The point shown: what is counted decides what is seen as valuable.
- **Source:** Fecher and Friesike 2014 (measurement school: alternative ways to measure the impact of research, beyond citation counts). The three examples are illustrations.

## Scene 9: Transparency
- **Narration:** One word ties these together: transparency. It means you can see three things. The work itself. Every change made to it. And who decided what, and why. Like a recipe that keeps its crossed-out lines. You see not only the dish, but how it got there.
- **On-screen:** The work, the changes, who decided
- **Visual idea:** A recipe card with a timeline under it. As the voice names each of the three things, a layer appears: first the card itself (the work); then two older versions slide out behind it with a line crossed out and a new line written in (the changes); then a small name and a short "why" note attach to each change (who decided). Scrubbing along the timeline moves between versions.
- **Source:** site/what-is-open-science.md ("Transparent: you can see the whole process, not only the result. Think of a cook who shows the full recipe, including the failed tries").

## Scene 10: What OSOS is
- **Narration:** OSOS is a place that tries to do all of this. The name means open source, open science. People who write software already have a tool that keeps every version of a text and shows who changed what. It is called Git. OSOS keeps everything there: every page, every change, every decision. Anyone can say what is wrong and propose a better text. And things are explained twice: once in plain words, once in full for experts.
- **On-screen:** Open source + open science
- **Visual idea:** Two streams meet. From the left, "open source": a line of version dots, each with a small name (Git). From the right, "open science": the open building of scene 3. They join into one page with three working parts that light up as named: a history rail down its side (every change), a margin where a second person writes "this is wrong, try this" and the page updates to a new version dot (criticise and propose), and a switch at the top that flips the same page between a short plain version and a long full one (two levels).
- **Source:** site/open-source-open-science.md ("Every page, paper, decision, design choice and cost has a public history in Git"; "anyone can see every change, and anyone can suggest a fix"); site/decisions.md D-025 (two levels).

## Scene 11: What you can do
- **Narration:** So what can you do? Read, for free. Ask a question. Say where something is wrong. Propose a change, even to the words of this video: its text is a page on the platform. One honest note. OSOS is early. One researcher builds it with AI. Writing in the editor is by invitation for now. And a page is an AI draft until a person has reviewed it. Every page says so.
- **On-screen:** Read, ask, correct, propose
- **Visual idea:** A loop, not a list. You read a page; a question goes from you to the page; a correction goes in; the page gets a new version dot; you read again. On the last turn the page in the loop is this video's own script, and one changed word in it changes the caption under the picture. Then an amber note joins the loop: early, one researcher with AI, drafts say so.
- **Source:** shell/index.html (the "honest" line: "Built by one researcher with AI. Every page is an AI draft until a person has reviewed it."; the shared editor is invite only for now); site/open-source-open-science.md (the public school: "Anyone can ask a question, report a problem or suggest an idea").
