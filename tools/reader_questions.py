"""Add public explanations after the reader and paper pages exist."""
import brand
from html import escape
import json
from pathlib import Path
import re
import shutil
import sys

from papers import ROOT, DRAFT, FA_DRAFT, link, page, path, read


def ask(lang, project, enabled):
    fa = lang == 'fa'
    heading = 'پرسشی دارید؟' if fa else 'Ask a question'
    if enabled:
        label = 'پرسش شما' if fa else 'Your question'
        send = 'ارسال پرسش' if fa else 'Send question'
        note = ('پیام شما تا زمان تأیید خصوصی می‌ماند. اطلاعات شخصی ننویسید.' if fa else
                'Your message stays private until approved. Leave out personal details.')
        body = f"""<form hidden data-question="{escape(project)}">
<p>{note}</p><label>{label}<br><textarea required minlength="2" maxlength="2000"
rows="4" dir="auto"></textarea></label><button>{send}</button><p role="status"></p></form>
<script defer src="/en/_app/ask-question.js"></script>"""
    else:
        body = ('فعلاً نمی‌توانید از این صفحه پرسش بفرستید. پیوند صفحه و متن مورد نظرتان را نگه دارید. '
                'اگر با نویسنده در تماسید، پرسشتان را مستقیم با او در میان بگذارید.' if fa else
                'Sending questions here is closed. Save the page link and passage. '
                'If you’re in contact with the author, ask them directly.')
        body = f'<p>{body}</p>'
    more = link(f'/{lang}/questions/', 'پرسش‌های دیگر' if fa else 'Browse existing questions')
    return f'<section><h2>{heading}</h2>{body}<p>{more}</p></section>'


def answer(question, text, source, fa):
    return (f'<article class="faqitem rp-row"><h2>{escape(question)}</h2><p>{escape(text)}</p>'
            f'<p>{source}</p><small>{FA_DRAFT if fa else DRAFT}</small></article>')


def build(dist):
    data = read(ROOT/'site/reader-questions.yml')
    records = json.loads((dist/'api/papers.json').read_text())['papers']
    enabled = data['ask_enabled'] is True
    if enabled:
        shutil.copyfile(ROOT/'shell/ask-question.js', dist/'en/_app/ask-question.js')
    for lang, other in [('en', 'fa'), ('fa', 'en')]:
        fa = lang == 'fa'
        faq = f'/{lang}/faq/'
        faq_label = f'پرسش‌های رایج دربارهٔ {brand.FA}' if fa else f'Common questions about {brand.EN}'
        extra = []
        for entry in data['faq']:
            question, text, label = entry[lang]
            extra.append(answer(question, text, link(f'/{lang}/{entry["source"]}/', label), fa))
        extra.append(ask(lang, 'osos', enabled))
        file = path(dist, faq)
        html = file.read_text()
        marker = '<div id="reader-questions">'
        if marker not in html:
            raise ValueError(f'Missing FAQ slot in {faq}')
        html = re.sub(r'<!-- faq:start -->.*?<!-- faq:end -->', '', html, flags=re.S)
        file.write_text(html.replace(marker, marker+'<!-- faq:start -->'+''.join(extra)+'<!-- faq:end -->', 1))

        for slug, paper in records.items():
            route = f'/papers/{slug}/questions/'
            title = paper['title_fa' if fa else 'title']
            heading = 'پرسش و پاسخ' if fa else 'Questions and answers'
            twin = 'English' if fa else 'فارسی'
            back = paper['url'].replace('/en/', f'/{lang}/')
            body = [f'<nav>{link(back, title)} · {link(faq, faq_label)} · '
                    f'<a lang="{other}" hreflang="{other}" href="/{other}{route}">{twin}</a></nav>',
                    f'<h1>{heading}</h1>']
            article = path(dist, paper['url']).read_text()
            for item in paper['questions']:
                # Use only the curated public wording, never copy research data into answers.
                entry = data['papers'][slug][item['slug']]
                anchor = entry['paragraph']
                section = item.get('section', 'summary')
                if not re.fullmatch(fr'p-{section}-[1-9][0-9]*', anchor) or article.count(f'id="{anchor}"') != 1:
                    raise ValueError(f'Check citation for {slug} / {anchor}')
                label = 'بند مربوط در مقالهٔ انگلیسی' if fa else 'Read the paragraph in the paper'
                body.append(answer(*entry[lang], link(paper['url']+'#'+anchor, label), fa))
            body.append(ask(lang, slug, enabled))
            page(dist, f'/{lang}{route}', heading+' · '+title, ''.join(body))


if __name__ == '__main__':
    build(Path(sys.argv[1]))
