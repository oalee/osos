# Prompt 57: the page "How OSOS works" and the landing's "How it works" block

Given to claude-fable-5-2 (writer and UX designer) by the coordinating Claude session on 2026-12-17, from the author's direction of the same day. The author's words are put into plain English.

The author: "What is open science? Science that is open. It is not closed science that only a few can access or that sits behind a paywall. It is also open if everyone can understand it (the democratic school), if it is collaborative and done in the open, and if everything is transparent: history, changes, arguments. With digital infrastructure we can tackle these things and innovate, combining open-source methods with science, such as open-sourcing a paper so it can be updated when mistakes are found. Practically we can do some of this, but we collaborate to work towards the vision. The platform itself is open, so we can make it better together. The landing page needs to explain how the system works: the current design, and the nature of recursive design, that we can make it better together; the design of the system is open too."

The task:

1. A public page "How OSOS works" at /en/how-it-works/ and /fa/how-it-works/, replacing the older page at that address and following docs/PAGE-MAP.md. Plain first, with a deeper layer on request: (a) what open science means, in the author's definition, credited to the author; (b) how OSOS tries to do it today: the current design in one simple diagram (the places, the life of an idea: Brought, Evidence, Doubted, Carried on, Git and the record underneath, people decide and AI is labelled), honest about what is built and what is planned; (c) recursive design: the platform's own design, code and decisions are open to the same process; where to read the design documents in Git, the decisions and the code, and how to raise an issue or propose a change today (writing is by invitation; say so honestly); (d) "make it better together". English and Farsi (the Farsi an AI draft, marked). The diagram as inline SVG with a text equivalent, mirrored correctly for right-to-left. No internal ids on the page.
2. On the landing, a short "How it works" section after the four cards: two or three sentences, a small version of the diagram, and the links "How OSOS works" and "Read the design". Nothing said twice that the vision story above it already says.
3. Checks: a full build on staging, ux-lint, the browser check of the top bar, and screenshots at 375 and 1366 pixels in English and Farsi.

AI draft, not reviewed by a person.
