# UX-NAV review · 24 December 2026

Each filename starts with the requested language and route. The last two fields give the viewport width and the build. Compare the before and after images at the same width. The 390 × 844 and 1366 × 850 images show the first screen in light mode with public sign-up open.

The captures use the public staging inputs from the starting revision. They isolate the shared navigation and styles. UX-LISTS supplies the Research tabs and Ideas redirect. UX-DETAIL, UX-WORDS and STATUS-PAGE supply their own page changes.

- Start with papers, papers-open-science-civic-tech, projects, projects-osos and roadmap. On phones all five sections and Contribute appear along the bottom. On desktop they share the header.
- The Farsi project overview address redirects to the English original in this build. The Farsi switch on that original opens the Farsi projects list. When a translated overview exists, it takes precedence.
- Project work, plan and issues, the research question and print are English-only views in this build. The Farsi projects list uses the kind view at its root. The Farsi problem view is included as a second list example.
- The browser suite also checks 360 px, active sections, label bounds, tap targets, theme colours, keyboard dismissal, language switching and the Contribute destination. Run `node tests/nav_browser.cjs DIST` with local Playwright and optional `CHROME`. Set `NAV_THEME=dark` for the dark run.
- Run `python3 -B tests/test_navigation.py DIST` on a complete build to check each public HTML document, including the late dashboard and version pages. Redirects and embedded reader fragments have no separate menu.
