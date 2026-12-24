# Paper repository walk

The 72 main screenshots cover English and Persian, 390 and 1366 CSS pixels, signed out and signed in. Each set shows the six tabs, the paragraph picker, the account or sign-in page and Contribute. The two English issues-example images show a synthetic set of 12 public corrections, with ten on the first page.

The offline walk uses the tracked civic technology paper, its tagged history, a disposable account and a simulated empty corrections feed. PDFs are placeholders for navigation checks. No live reports or accounts appear here.

Run `tests/pw_paper_repo.py --build DIST` in the checkout and `tests/pw_paper_repo.py --walk DIST SHOTS` with the offline Chromium test image. The browser checks that the active tab is visible, the phone bar scrolls independently, the page fits, paragraph links keep their destination and search and paging work. `tests/test_paper_repo.py` covers approved public notes, two-way proposal links and withheld credits.
