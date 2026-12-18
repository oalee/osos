"""Runs inside the osos-pw image: prints /out/in.html to /out/out.pdf (A4, print CSS, footer with the draft label and page numbers)."""
from html import escape
from pathlib import Path
from playwright.sync_api import sync_playwright

label = Path('/out/footer.txt').read_text(encoding='utf-8').strip()
footer = ('<div style="font:7pt serif;width:100%;text-align:center;color:#444">' +
          (escape(label, quote=False) + ' &middot; ' if label else '') +
          'page <span class="pageNumber"></span> of <span class="totalPages"></span></div>')
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto('file:///out/in.html')
    page.emulate_media(media='print')
    page.pdf(path='/out/out.pdf', format='A4', print_background=True, display_header_footer=True,
             header_template='<span></span>', footer_template=footer,
             margin=dict(top='20mm', bottom='22mm', left='20mm', right='20mm'))
    b.close()
