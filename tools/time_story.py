"""Guided readings of the dated graph. AI draft, not reviewed by a person."""
from bisect import bisect_right
from html import escape
import os

WORDS = {
    "en": dict(
        name="Story", description="Follow a question from one discovery to the next.",
        choose="Choose a story", count="{n} steps", progress="Step {i} of {n}",
        back="Back", next="Next", restart="Replay", exit="Back to Tree",
        help="Swipe the chart or use ← and → to step through the story. Escape opens the map.",
        scale="Time gaps vary. Grey dots show some other moments.",
        evidence="Sources and connections", all_dates="All dates",
    )
}


def enabled(d, lang):
    return (os.environ.get("OSOS_TIME_STORY") == "1" and lang in WORDS
            and bool(d.get("stories", {}).get(lang)))


def check(d, languages):
    errors = []
    for lang, stories in d.get("stories", {}).items():
        moments = {m["id"]: m for m in d["moments"] if lang in languages(m)}
        pairs = {(l["from"], l["to"]) for l in d["links"] if lang in languages(l)}
        titles = set()
        for story in stories:
            title = story.get("title") or ""
            if not title.strip() or title in titles:
                errors.append(f"story: missing or duplicate title in {lang}")
            titles.add(title)
            steps = story.get("steps", [])
            if len(steps) < 2:
                errors.append(f"{title}: needs at least two steps")
            previous = None
            for step in steps:
                key = step.get("moment")
                moment = moments.get(key)
                if not moment or type(moment.get("year")) is not int:
                    errors.append(f"{title}: unknown or undated moment {key} in {lang}")
                    continue
                text = step.get("text") or ""
                if not (step.get("heading") or "").strip() or not text.strip() or "\n" in text:
                    errors.append(f"{title}: {key} needs a heading and one paragraph")
                if lang == "en" and len(text.split()) > 55:
                    errors.append(f"{title}: {key} exceeds 55 words")
                if previous:
                    if previous["year"] >= moment["year"]:
                        errors.append(f"{title}: dates must increase at {key}")
                    if (previous["id"], key) not in pairs:
                        errors.append(f"{title}: missing link to {key} in {lang}")
                previous = moment
    return errors


def path_map(lanes, moments, path, ui, labels):
    """Align the background graph to the stops, linearly within each interval."""
    years = [m["year"] for m in path]
    rows = {lane["id"]: i for i, lane in enumerate(lanes)}
    x = lambda i: (i + .5) * 100 / len(path)
    y = lambda m: (rows[m["lane"]] + .5) * 100 / len(lanes)
    marks = []
    for i in rows.values():
        level = (i + .5) * 100 / len(lanes)
        marks.append(f'<line x2="100%" y1="{level}%" y2="{level}%"/>')
    last = {}
    for m in sorted((m for m in moments if m["year"] is not None), key=lambda m: m["year"]):
        year = m["year"]
        if not years[0] <= year <= years[-1] or m in path:
            continue
        i = min(len(years) - 2, bisect_right(years, year) - 1)
        pos = x(i + (year - years[i]) / (years[i + 1] - years[i]))
        # Clear the active segment and separate context dots even on a phone.
        if m["lane"] in (path[i]["lane"], path[i + 1]["lane"]) or pos - last.get(m["lane"], -10) < 3:
            continue
        last[m["lane"]] = pos
        marks.append(f'<circle cx="{pos:.3f}%" cy="{y(m):.3f}%" r="2.5"/>')
    lines = "".join(
        f'<line class="ts-link" x1="{x(i)}%" x2="{x(i+1)}%" y1="{y(a)}%" y2="{y(b)}%"/>'
        for i, (a, b) in enumerate(zip(path, path[1:])))
    fields = "".join(f'<span>{escape(ui[lane])}</span>' for lane in rows)
    stops = "".join(
        f'<button type="button" class="ts-stop" aria-label="{escape(label)}">'
        f'<span class="ts-label" dir="auto">{escape(name)}</span><bdi>{escape(date)}</bdi>'
        f'<span class="ts-track"><span class="ts-point" style="top:{y(m)}%">{number}</span></span></button>'
        for m, (label, name, date, number) in zip(path, labels))
    return f"""<div class="ts-map" dir="ltr" hidden>
      <div class="ts-fields" aria-hidden="true">{fields}</div>
      <div class="ts-plot">
        <svg width="100%" height="100%" aria-hidden="true">{"".join(marks)}{lines}</svg>
        <div class="ts-stops">{stops}</div>
      </div>
    </div>"""


def render(d, lang, base, ui, when, digits):
    """Keep the entire reading and its evidence reachable without scripts."""
    w, words = WORDS[lang], d["words"][lang]
    by = {m["id"]: m for m in d["moments"]}
    edges = {(l["from"], l["to"]): l for l in d["links"]}
    lanes = base  # the default view (tree) also has the dated list
    choices, articles = [], []
    for index, story in enumerate(d["stories"][lang], 1):
        title = escape(story["title"])
        steps = story["steps"]
        path = [by[step["moment"]] for step in steps]
        count = digits(lang, len(path))
        choices.append(f'<a href="#story-{index}"><strong>{title}</strong>'
                       f'<span>{escape(w["count"].format(n=count))}</span></a>')
        items, labels = [], []
        for i, (step, m) in enumerate(zip(steps, path)):
            date = when(lang, words, m)
            number = digits(lang, i + 1)
            progress = w["progress"].format(i=number, n=count)
            name = m["short"][lang]
            labels.append((f'{progress} · {date} · {name}', name, date, number))
            place = (m.get("place") or {}).get(lang)
            location = " · " + escape(place) if place else ""
            refs = list(m["src"])
            connection = ""
            if i:
                link = edges[path[i-1]["id"], m["id"]]
                refs.extend(link["src"])
                dispute = f'<b>{escape(words["disputed"])}</b> ' if link.get("disputed") else ""
                connection = f'<div>{dispute}{escape(link["note"][lang])}</div>'
            sources = [d["sources"][key] for key in dict.fromkeys(refs)]
            links = "".join(f'<li><a href="{escape(s["url"])}">{escape(s["label"])}</a></li>' for s in sources)
            items.append(f"""<li class="ts-step">
              <div class="ts-actions">
                <a class="ts-exit" href="{lanes}#m-{escape(m["id"])}">{escape(w["exit"])}</a>
              </div>
              <div class="ts-meta"><strong>{escape(progress)}</strong> · <bdi>{escape(date)}</bdi>{location}</div>
              <h3>{escape(step["heading"])}</h3>
              <p>{escape(step["text"])}</p>
              <details><summary>{escape(w["evidence"] if i else words["sources"])}</summary>
                {connection}<ul lang="en" dir="ltr">{links}</ul>
              </details>
            </li>""")
        plot = path_map(d["lanes"], d["moments"], path, ui, labels)
        articles.append(f"""<article id="story-{index}" class="ts-story">
          <h2>{title}</h2>
          {plot}
          <div class="ts-scale" hidden>{escape(w["scale"])}</div>
          <ol class="ts-steps" role="list">{"".join(items)}</ol>
        </article>""")
    return f"""<header class="tv-hero">
      <h1>{escape(words["h1"])}</h1>
      <a class="ts-dates" href="{lanes}#list">{escape(w["all_dates"])}</a>
    </header>
    <div class="ts-reader" data-design="story">
      <button class="ts-toggle" type="button" aria-controls="ts-choices" aria-expanded="false"
              hidden><span><span class="ts-prompt">{escape(w["choose"])}</span>
                <span id="ts-title"></span></span></button>
      <nav class="ts-nav" id="ts-choices" aria-labelledby="ts-choose">
        <h2 id="ts-choose">{escape(w["choose"])}</h2>{"".join(choices)}
      </nav>
      <div class="ts-main">
        {"".join(articles)}
        <div class="ts-controls" dir="ltr" hidden>
          <button type="button" class="ts-prev">← {escape(w["back"])}</button>
          <button type="button" class="ts-next">{escape(w["next"])} →</button>
          <button type="button" class="ts-restart">{escape(w["restart"])}</button>
        </div>
        <div class="ts-status" role="status" aria-atomic="true"></div>
        <p class="ts-help" hidden>{escape(w["help"])}</p>
      </div>
    </div>
    <p class="tv-draft">{escape(words["draft"])}</p>
    <p class="tv-foot">{escape(words["foot"])}</p>"""
