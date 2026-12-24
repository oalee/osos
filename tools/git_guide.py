"""Static bilingual vocabulary for contributors familiar with Git."""
if __package__:
    from . import brand
else:
    import brand
from html import escape

TITLE = {'en': 'For people who know Git', 'fa': 'برای کسانی که گیت را می‌شناسند'}
TERMS = (
    ('Sign up', f'Join {brand.EN}', f'پیوستن به {brand.FA}'),
    ('Fork', 'Make your copy', 'نسخهٔ خودتان را بسازید'),
    ('Fork into a new repository', 'Start your own paper from this', 'مقالهٔ خودتان را از این آغاز کنید'),
    ('Commit', 'Saved', 'ذخیره شد'),
    ('Pull request (PR)', 'Propose these changes', 'این تغییرها را پیشنهاد کنید'),
    ('Linked issue', 'What does it fix?', 'چه چیزی را درست می‌کند؟'),
    ('Diff', 'What changed', 'چه تغییر کرد'),
    ('Review comments', 'Discussion', 'گفت‌وگو'),
    ('Checks', 'Checks', 'بررسی‌ها'),
    ('Request changes', 'Ask for changes', 'درخواست تغییر'),
    ('Approve / merge', 'Accept all or part', 'پذیرفتن همه یا بخشی از پیشنهاد'),
    ('Close', 'Decline with a reason', 'نپذیرفتن با دلیل'),
    ('Close your PR', 'Take this proposal back', 'پس‌گرفتن این پیشنهاد'),
    ('Push more commits', 'Send another round', 'فرستادن دور بعد'),
    ('Sync fork', 'Update my copy', 'نسخه‌ام را به‌روز کن'),
    ('Merge conflict', 'Changed in both places', 'در هر دو جا تغییر کرده'),
    ('Compare', 'Compare with the original', 'مقایسه با متن اصلی'),
    ('Forks', 'Copies', 'نسخه‌ها'),
    ('Notifications', 'For you', 'برای شما'),
    ('Release', 'Publish this version', 'انتشار این نگارش'),
)


def page(lang):
    fa = lang == 'fa'
    other = 'en' if fa else 'fa'
    title = TITLE[lang]
    rows = ''.join(f'<tr><th scope="row" lang="en" dir="ltr">{escape(term)}</th>'
                   f'<td>{escape(persian if fa else english)}</td></tr>'
                   for term, english, persian in TERMS)
    intro = ('نسخهٔ شما جایی برای کار خصوصی است. با پیشنهاد، از نگه‌دار متن می‌خواهید تغییرها را بند به بند بررسی کند. '
             'پذیرش یک تغییر و انتشار نگارش تازه دو تصمیم جدا هستند.' if fa else
             'Your copy starts private. A proposal asks the author to review your changes one paragraph at a time. '
             'Accepting a change and publishing a new version are separate decisions.')
    note = ('این راهنما واژه‌ها را توضیح می‌دهد. دسترسی به هر کار به دعوت و باز بودن آن بخش بستگی دارد. '
            'مقاله‌ها انگلیسی‌اند. به فارسی می‌توانید روی پرسش‌ها، پاسخ‌ها و خلاصه‌های ساده کار کنید.' if fa else
            'This guide explains the labels. Sign-up is free. Sign in to make a private copy of an open paper and send a proposal. Co-writing requires an invitation. '
            'Papers are in English. Farsi contributions cover questions, answers, FAQs and plain summaries.')
    return f"""<!doctype html>
<html lang="{lang}" dir="{'rtl' if fa else 'ltr'}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><link rel="alternate" hreflang="{other}" href="/{other}/contribute/git/">
<link rel="stylesheet" href="/assets/vazirmatn.css"><link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/contribute.css"></head><body>
<main class="contribute"><a href="/{lang}/contribute/">{'مشارکت' if fa else 'Take part'}</a>
<h1>{title}</h1><p>{intro}</p><p>{note}</p>
<table class="git-guide"><thead><tr><th scope="col" lang="en">Git</th>
<th scope="col">{f'در {brand.FA}' if fa else 'On this site'}</th></tr></thead><tbody>{rows}</tbody></table>
<small data-ai-draft>{'پیش‌نویس هوش مصنوعی، بازبینی انسانی نشده' if fa else 'AI draft, not reviewed by a person.'}</small>
</main></body></html>"""
