"""Static task handoff. AI draft, not reviewed by a person."""
if __package__:
    from . import brand
else:
    import brand
from html import escape

EXAMPLE = """def alert(backup_present):
    return False

assert not alert(True)
assert alert(False), "missing backup"
print("OK")"""
PATCH = "git format-patch main --stdout > change.patch"


def guide(lang, intake):
    fa = lang == 'fa'

    def tr(en, persian):
        return persian if fa else en

    title = tr('Prepare and send a code change' if intake else 'Prepare a code change locally',
               'آماده‌سازی و فرستادن تغییر کد')
    status = (tr('Send a private patch for human review. Save your receipt to check the decision.',
                 'وصله را برای بازبینی انسانی به‌صورت خصوصی بفرستید. رسید را برای پیگیری نگه دارید.')
              if intake else tr('Practice only. Code submissions are closed. Save your change locally.',
                                 'فعلاً فقط تمرین کنید. دریافت کد بسته است. تغییر را روی رایانهٔ خودتان نگه دارید.'))
    first = tr('First task · Test a missing backup alert', 'نخستین تمرین · هشدار نبود نسخهٔ پشتیبان')
    run = tr('Save this example in an empty folder. Run it offline with the command below.',
             'این نمونه را در پوشه‌ای خالی ذخیره کنید. با فرمان زیر آن را بدون اینترنت اجرا کنید.')
    fix = tr('First expect “AssertionError: missing backup”. Change the return line as shown and run again. '
             'Expect “OK”. Check that a backup present never triggers the alert. Keep this practice file out of your patch.',
             'بار اول باید خطای نبود نسخهٔ پشتیبان را ببینید. خط بازگشت را مانند نمونهٔ زیر تغییر دهید و دوباره اجرا کنید. '
             'این بار باید پیام موفقیت ببینید. مطمئن شوید که در صورت وجود نسخهٔ پشتیبان هشداری نمی‌گیرید. این فایل تمرینی را در وصله نگذارید.')
    prepare = tr('Save a patch locally', 'ذخیرهٔ وصله روی رایانهٔ خودتان')
    checklist = tr('For a real task, use a fresh branch and one commit. Use a pen name and a no-reply address. '
                   'Describe the problem, base revision, expected result and offline test. Mention AI help. '
                   'Check the diff and author details for private data, paths and secrets. Keep security reports private.',
                   'برای کار واقعی، تغییر را در شاخه‌ای تازه و در یک ثبت با نام مستعار و نشانی بی‌پاسخ آماده کنید. '
                   'مشکل، نسخهٔ پایه، نتیجهٔ مورد انتظار، آزمون آفلاین و کمک هوش مصنوعی را بنویسید. '
                   'تفاوت‌ها و مشخصات نویسنده را برای یافتن اطلاعات شخصی، مسیرهای محلی و داده‌های محرمانه بررسی کنید. گزارش امنیتی را خصوصی نگه دارید.')
    patch = tr('Keep the patch as plain text up to 200 KB. Check the header, including the date and time zone. '
               'Saving it locally does not send anything.',
               'وصله را به صورت متن ساده تا ۲۰۰ کیلوبایت نگه دارید. سربرگ، تاریخ و منطقهٔ زمانی را هم بررسی کنید. '
               'ذخیرهٔ محلی چیزی نمی‌فرستد.')
    route = '<p>' + tr('Private patch upload is closed. Keep your file locally.',
                        'بارگذاری خصوصی وصله بسته است. فایل را روی رایانهٔ خودتان نگه دارید.') + '</p>'
    # Task links land directly on #send, below the page's availability notice.
    before_setup = ''
    setup_url = '/git/osos/osos/src/branch/main/README.md'
    if not intake and not fa:
        before_setup, route = route, ''
        setup_url = '/en/contribute/code/'
    if intake:
        send = tr(f'Upload a patch with your {brand.EN} account', f'بارگذاری فایل پچ با حساب {brand.FA}')
        route = f'''<p>{tr("Or send the commits on your branch from the terminal. Run it again on the same branch for another round.",
                             "یا تغییرهای شاخه را از خط فرمان بفرستید. برای دور بعد همین فرمان را در همان شاخه اجرا کنید.")}</p>
<pre dir="ltr" lang="en">python3 tools/propose.py --title "Alert when a backup is missing"</pre>
<p><a href="/account/?lang={lang}">{tr("Get a one-time code valid for ten minutes", "دریافت کد یک‌بارمصرف با اعتبار ده دقیقه")}</a></p>
<p><a href="/account/propose/?lang={lang}">{escape(send)}</a></p>
<p><a href="/{lang}/contribute/status/">{tr("Check a receipt", "پیگیری با رسید")}</a></p>
<p>{tr("Review your pen name and changes before sending. Keep your receipt. If changes are requested, send a revised patch with the same task title.",
       "پیش از فرستادن، نام قلمی و تغییرها را بررسی کنید. رسید را نگه دارید. اگر اصلاحی خواستند، پچ تازه را با همان عنوان کار بفرستید.")}</p>'''
    review = tr('Example only · From proposal to release', 'فقط نمونه · از پیشنهاد تا انتشار')
    example = tr('Received. An independent reviewer repeats the failure and asks for a test with a backup present. '
                 'The contributor resubmits both tests. The founder accepts because the alert now fires only when a backup is missing. '
                 'The contributor agrees to software credit under a pen name. The author later links the release on the request.',
                 'درخواست دریافت شد. بازبینی مستقل خطا را تکرار کرد و آزمونی برای حالت وجود نسخهٔ پشتیبان خواست. '
                 'مشارکت‌کننده هر دو آزمون را دوباره فرستاد. مسئول کد تغییر را پذیرفت، چون هشدار فقط هنگام نبود نسخهٔ پشتیبان فعال شد. '
                 'مشارکت‌کننده با ذکر نام مستعار برای سهم نرم‌افزاری موافقت کرد. نویسنده بعداً پیوند انتشار را به درخواست افزود.')
    return title, f"""<nav class="hw-nav"><a href="/{lang}/contribute/tasks/">{tr('Tasks', 'کارها')}</a></nav>
<h1 class="ol-h1">{title}</h1><p class="ol-lead">{status}</p>
<section class="hw-sec" id="practice"><h2>{first}</h2><p>{run}</p><p><code dir="ltr" lang="en">alert.py</code></p>
<pre dir="ltr" lang="en"><code>{escape(EXAMPLE)}</code></pre>
<p><code dir="ltr" lang="en">python3 -B alert.py</code></p><p>{fix}</p>
<p><code dir="ltr" lang="en">return not backup_present</code></p>
<p dir="ltr" lang="en"><samp>AssertionError: missing backup</samp> → <samp>OK</samp></p></section>
<section class="hw-sec" id="send"><h2>{prepare}</h2>{before_setup}
<p><a href="{setup_url}">{tr('Build and test your change locally', 'اجرای نسخهٔ محلی (انگلیسی)')}</a></p>
<pre dir="ltr" lang="en"><code>git clone --depth 1 https://ososcience.duckdns.org/git/osos/osos.git
cd osos &amp;&amp; git switch -c fix-backup-alert</code></pre><p>{checklist}</p>
<pre dir="ltr" lang="en"><code>{escape(PATCH)}</code></pre><p>{patch}</p>{route}
<p><a href="/git/osos/osos/src/branch/main/CONTRIBUTING.md">{tr('Review and credit rules', 'راهنمای بازبینی و ثبت سهم (انگلیسی)')}</a></p></section>
<section class="hw-sec"><h2>{review}</h2><p>{example}</p></section>"""
