"""One offline print job. Only rendered HTML and the footer cross stdin."""
from html import escape
import json
import sys


def print_pdf(html, label):
    from playwright.sync_api import sync_playwright
    footer = ('<div style="font:7pt serif;width:100%;text-align:center;color:#444">' +
              (escape(label) + ' · ' if label else '') +
              'page <span class="pageNumber"></span> of <span class="totalPages"></span></div>')
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(java_script_enabled=False, offline=True)
            page.route("**/*", lambda route: route.abort())
            page.set_content(html)
            page.emulate_media(media="print")
            return page.pdf(format="A4", print_background=True, display_header_footer=True,
                            header_template="<span></span>", footer_template=footer,
                            margin=dict(top="20mm", bottom="22mm", left="20mm", right="20mm"))
        finally:
            browser.close()


if __name__ == "__main__":
    sys.stdout.buffer.write(print_pdf(*json.load(sys.stdin)))
