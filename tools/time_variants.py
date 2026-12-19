"""Named views over the same timeline document, list, relationships and sources."""
from html import escape as E

if __package__:
    from . import design_variants
else:
    import design_variants


DESIGNS = {
    "en": {
        "tree": ("Tree", "Trace the branches of an idea as they split and meet."),
        "lanes": ("Lanes", "Compare fields side by side on a time scale."),
        "metro": ("Metro", "Follow a field and change lines at shared discoveries."),
    },
    "fa": {
        "tree": ("درخت", "شاخه‌های یک ایده را از جدا شدن تا به هم رسیدن دنبال کنید."),
        "lanes": ("مسیرها", "رشته‌ها را در طول زمان کنار هم مقایسه کنید."),
        "metro": ("مترو", "یک رشته را دنبال کنید و در ایستگاه مشترک خط عوض کنید."),
    },
}
GUIDE = {
    "en": {
        "tree": "Follow a branch with ← and →. Zoom in to reveal more connections.",
        "metro": "Choose a line and use ← and → to ride it. Double rings mark interchanges.",
        "legend": "Each colour follows a field. Open a moment to see the evidence for its links, including disputed ones. Busy periods take more space.",
        "tree_key": "Curved branches show connections between moments. Dotted branches mark disputed links.",
        "metro_key": "A station is a moment. An interchange connects two fields in the historical record.",
    },
    "fa": {
        "tree": "با کلیدهای چپ و راست شاخه‌ای را دنبال کنید. برای دیدن پیوندهای بیشتر بزرگ‌نمایی کنید.",
        "metro": "خطی را انتخاب کنید و با کلیدهای چپ و راست پیش بروید. دو حلقه نشانهٔ ایستگاه مشترک است.",
        "legend": "هر رنگ یک رشته است. برای دیدن شواهد پیوندها و موارد اختلاف، یک لحظه را باز کنید. دوره‌های پررویداد جای بیشتری دارند.",
        "tree_key": "شاخه‌های خمیده پیوند میان لحظه‌ها را نشان می‌دهند. نقطه‌چین نشانهٔ پیوند مورد اختلاف است.",
        "metro_key": "هر ایستگاه یک لحظه است. ایستگاه مشترک پیوندی ثبت‌شده میان دو رشته را نشان می‌دهد.",
    },
}


def explorer(d, lang, name, ui):
    w, guide = d["words"][lang], GUIDE[lang]
    # Use the same public destinations as the dated list.
    def frontier(kind):
        url = next(t["href"][lang] for t in d["today"] if t["kind"] == kind)
        return f'<a href="{E(url)}">{E(w["kind_" + kind])}</a>'

    return f'''<section id="tx" class="tx-{name}" hidden aria-label="{E(w["view_label"])}">
  <p class="tv-hint" id="tx-help">{guide[name]}</p>
  <div class="tx-fields" role="group" aria-label="{E(ui["subject"])}"></div>
  <div class="tx-frame">
    <div class="tx-controls" dir="ltr">
      <button data-act="prev" aria-label="{E(w["prev"])}">←</button>
      <button data-act="next" aria-label="{E(w["next"])}">→</button>
      <button data-act="out" aria-label="{E(w["zoom_out"])}">−</button>
      <output></output>
      <button data-act="in" aria-label="{E(w["zoom_in"])}">+</button>
      <button data-act="fit"><bdi>{E(w["fit"])}</bdi></button>
    </div>
    <div class="tx-plot" dir="ltr" role="group" aria-label="{E(w["view_label"])}" aria-describedby="tx-help" tabindex="0">
      <svg aria-hidden="true"></svg><div class="tx-stops"></div>
    </div>
    <div class="tx-base" dir="ltr">
      <input type="range" min="0" step="1" aria-label="{E(w["scrub"])}">
      <div class="tx-today"><a href="#tv-today-h"><bdi>{E(w["today"])}</bdi></a>
        {frontier("problem")} {frontier("paper")}</div>
    </div>
  </div>
  <div class="tx-read" aria-live="polite"></div>
  <details class="tv-legend"><summary>{E(w["legend"])}</summary>
    <p>{guide[name + "_key"]} {guide["legend"]}</p></details>
</section>
'''


def pages(d, lang, slug, ui, page):
    """Only the interactive section and its client change between views."""
    base = f"/{lang}/{slug}/"

    def render(name, url):
        view = None if name == "lanes" else explorer(d, lang, name, ui)
        return page(d, lang, suffix=url[len(base):], explorer=view)

    return design_variants.pages(base, lang, DESIGNS[lang], render, default="lanes")
