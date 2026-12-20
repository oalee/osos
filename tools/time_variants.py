"""Named views over the same timeline document, list, relationships and sources."""

if __package__:
    from . import design_variants, time_story
else:
    import design_variants, time_story


DESIGNS = {
    "en": {
        "tree": ("Tree", "Tree is the chosen view. Follow an idea as it branches."),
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
        "chosen": {"tree": "Chosen view · Tree", "story": "Guided Story"},
        "legend": "Each colour follows a subject. Only the highlighted links describe historical relationships. Open a moment for the evidence and any disagreement.",
        "tree_key": "Follow a branch from the earliest records on the left towards today on the right.",
        "metro_key": "A station is a moment. Double rings mark connections across subjects.",
    },
    "fa": {
        "tree": "با کلیدهای چپ و راست شاخه‌ای را دنبال کنید. برای دیدن پیوندهای بیشتر بزرگ‌نمایی کنید.",
        "metro": "خطی را انتخاب کنید و با کلیدهای چپ و راست پیش بروید. دو حلقه نشانهٔ ایستگاه مشترک است.",
        "legend": "هر رنگ یک رشته است. برای دیدن شواهد پیوندها و موارد اختلاف، یک لحظه را باز کنید. دوره‌های پررویداد جای بیشتری دارند.",
        "tree_key": "شاخه‌های خمیده پیوند میان لحظه‌ها را نشان می‌دهند. نقطه‌چین نشانهٔ پیوند مورد اختلاف است.",
        "metro_key": "هر ایستگاه یک لحظه است. ایستگاه مشترک پیوندی ثبت‌شده میان دو رشته را نشان می‌دهد.",
    },
}


def pages(d, lang, slug, page):
    """Offer Story only where both the readings and controls are available."""
    base = f"/{lang}/{slug}/"
    designs = DESIGNS[lang].copy()
    if time_story.enabled(d, lang):
        words = time_story.WORDS[lang]
        designs["story"] = (words["name"], words["description"])

    def render(name, url):
        guide = GUIDE[lang]
        key = "" if name in ("lanes", "story") else guide[name + "_key"] + " " + guide["legend"]
        return page(d, lang, suffix=url[len(base):], design=name, guide=key)

    return design_variants.pages(base, lang, designs, render, default="tree",
                                 chosen_labels=GUIDE[lang].get("chosen"))
