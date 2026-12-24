#!/usr/bin/env python3
"""Seed the OSOS wiki with Wikipedia lead summaries for the main scientific topics (scope A of proposal/wiki-import).

    python3 tools/wiki_seed.py fetch [--refresh] [slug ...]   fetch summaries into data/wiki/<slug>.json (sequential, polite)
    python3 tools/wiki_seed.py write                          write site/wiki/wiki-<slug>.md, site/wiki.md, and add
                                                              page/wikipedia fields to the topic nodes in site/map/graph.yml

Standard library only. Text from Wikipedia is CC BY-SA 4.0 (https://en.wikipedia.org/wiki/Wikipedia:Copyrights);
every generated page carries that licence, links the exact revision and says the text was not written by OSOS.
The plain-language drafts are in data/wiki/plain.json (AI drafts, human_reviewed false).

API etiquette (https://www.mediawiki.org/wiki/API:Etiquette and the Wikimedia User-Agent policy): one request at a time,
a delay between requests, a descriptive User-Agent with a project URL as contact, and no personal data.
"""
import brand
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import idea_map  # noqa: E402

DATA = os.path.join(ROOT, "data", "wiki")
SITE = os.path.join(ROOT, "site")
WIKI_DIR = os.path.join(SITE, "wiki")
GRAPH = os.path.join(SITE, "map", "graph.yml")
SITE_URL = "https://ososcience.duckdns.org"
EXPLORE = SITE_URL + "/explore/#/map?focus="
USER_AGENT = "OSOS-wiki-seed/0.1 (open science platform; +https://ososcience.duckdns.org)"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"
DELAY = 1.0          # seconds between requests
# Count used in proposal/wiki-import, claim C6 (run at https://query.wikidata.org/ on 2026-12-09: 4,639 and 2,028).
WIKIDATA_DISCIPLINES_QUERY = """SELECT (COUNT(DISTINCT ?d) AS ?n) (COUNT(DISTINCT ?a) AS ?en) WHERE {
  ?d wdt:P31 wd:Q11862829 .
  OPTIONAL { ?a schema:about ?d ; schema:isPartOf <https://en.wikipedia.org/> . } }"""
LICENCE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
PROMPT = "provenance/prompts/PENDING.md"
MODEL = "claude-opus-5-5"

# topic id in graph.yml -> English Wikipedia title. Chosen systematically (see site/proposals/wiki-import/):
# every existing graph topic that has a matching Wikipedia article, plus the branches and disciplines of
# Wikipedia's "Branches of science" and "Outline of academic disciplines". Topics without a clean match
# (the five schools of open science, research-methods, consensus-measurement) stay map-only.
TOPICS = {
    # branches and disciplines
    "science": "Science", "formal-sciences": "Formal_science", "natural-sciences": "Natural_science",
    "social-sciences": "Social_science", "applied-sciences": "Applied_science", "humanities": "Humanities",
    "philosophy": "Philosophy", "education": "Education",
    "mathematics": "Mathematics", "logic": "Logic", "statistics": "Statistics", "computer-science": "Computer_science",
    "physics": "Physics", "chemistry": "Chemistry", "biology": "Biology", "earth-sciences": "Earth_science",
    "astronomy": "Astronomy", "medicine": "Medicine", "engineering": "Engineering", "economics": "Economics",
    "anthropology": "Anthropology", "linguistics": "Linguistics", "history": "History", "geography": "Geography",
    "law": "Law", "epistemology": "Epistemology", "ethics": "Ethics", "neuroscience": "Neuroscience",
    "cognitive-science": "Cognitive_science", "public-health": "Public_health", "ecology": "Ecology",
    "genetics": "Genetics", "evolution": "Evolution", "climatology": "Climatology",
    "quantum-mechanics": "Quantum_mechanics",
    "sociology": "Sociology", "psychology": "Psychology", "political-science": "Political_science",
    "communication-studies": "Communication_studies", "educational-sciences": "Education_sciences",
    "philosophy-of-science": "Philosophy_of_science",
    # how science works
    "scientific-method": "Scientific_method", "hypothesis": "Hypothesis", "theory": "Scientific_theory",
    "evidence": "Evidence", "peer-review": "Peer_review", "replication": "Reproducibility",
    "research-ethics": "Research_ethics", "internet-research-ethics": "Internet_research_ethics", "privacy": "Privacy",
    "open-science": "Open_science", "open-access": "Open_access", "open-data": "Open_data",
    "citizen-science": "Citizen_science", "argumentation": "Argumentation_theory",
    # computing
    "open-source": "Open_source", "version-control": "Version_control", "knowledge-graphs": "Knowledge_graph",
    "information-retrieval": "Information_retrieval", "artificial-intelligence": "Artificial_intelligence",
    "machine-learning": "Machine_learning", "natural-language-processing": "Natural_language_processing",
    "large-language-models": "Large_language_model", "explainable-ai": "Explainable_artificial_intelligence",
    "data-annotation": "Data_annotation", "inter-annotator-agreement": "Inter-rater_reliability",
    # society
    "computational-social-science": "Computational_social_science",
    "social-network-analysis": "Social_network_analysis", "democracy": "Democracy",
    "deliberative-democracy": "Deliberative_democracy", "digital-democracy": "E-democracy",
    "civic-tech": "Civic_technology", "authoritarianism": "Authoritarianism",
    "digital-authoritarianism": "Digital_authoritarianism", "social-movements": "Social_movement",
    "feminism": "Feminism", "iranian-studies": "Iranian_studies", "woman-life-freedom": "Mahsa_Amini_protests",
    "persuasion": "Persuasion", "propaganda": "Propaganda", "computational-propaganda": "Computational_propaganda",
    "social-bots": "Social_bot", "disinformation": "Disinformation", "social-media": "Social_media",
    "science-communication": "Science_communication", "plain-language": "Plain_language",
    "media-literacy": "Media_literacy", "multimedia-learning": "E-learning_(theory)", "cognitive-load": "Cognitive_load",
    "critical-thinking": "Critical_thinking", "cognitive-biases": "Cognitive_bias", "logical-fallacies": "Fallacy",
    "civic-education": "Civics", "deliberative-polling": "Deliberative_opinion_poll", "polis": "Pol.is",
    "prebunking": "Inoculation_theory",
    # added 2026-12-16: topics the Problems pages need. Pages with a second source carry `also` in their data file.
    "edward-bernays": "Edward_Bernays", "manipulation": "Manipulation_(psychology)",
    "publication-bias": "Publication_bias", "preregistration": "Preregistration_(science)",
    "meta-analysis": "Meta-analysis", "effect-size": "Effect_size",
    "article-processing-charges": "Article_processing_charge", "shadow-libraries": "Shadow_library",
    "sanctions-and-science": "International_sanctions_against_Iran", "tutoring": "Tutoring",
    "intelligent-tutoring-systems": "Intelligent_tutoring_system", "personalised-learning": "Personalized_learning",
    "mother-tongue-education": "Multilingual_education", "citizens-assemblies": "Citizens'_assembly",
    "vtaiwan": "VTaiwan", "participation": "Public_participation", "research-methods": "Research",
}

# The showcase subjects get a longer plain version (up to 120 words); the others up to 60 words.
SHOWCASE = ["science", "scientific-method", "theory", "open-science", "democracy", "deliberative-democracy",
            "digital-democracy", "propaganda", "computational-propaganda", "critical-thinking", "cognitive-biases",
            "logical-fallacies", "multimedia-learning", "education",
            # 2026-12-16: topics the Problems pages link to
            "edward-bernays", "manipulation", "publication-bias", "preregistration", "meta-analysis", "effect-size",
            "article-processing-charges", "shadow-libraries", "sanctions-and-science", "tutoring",
            "intelligent-tutoring-systems", "personalised-learning", "mother-tongue-education", "citizens-assemblies",
            "vtaiwan", "participation", "research-methods"]

# Groups for the wiki index ("by discipline"): a page goes to the first group found on its broader chain.
GROUPS = [("formal-sciences", "Formal sciences and computing"), ("natural-sciences", "Natural sciences"),
          ("applied-sciences", "Applied sciences"), ("education", "Education"),
          ("social-sciences", "Social sciences"), ("humanities", "Humanities and philosophy"),
          ("science", "Science and how it works")]


def page_url(slug):
    return "%s/en/wiki-%s/" % (SITE_URL, slug)


def wikipedia_url(title):
    return "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title)


# ------------------------------------------------------------------------------------------------ fetch
def fetch_one(title):
    req = urllib.request.Request(API + urllib.parse.quote(title, safe=""),
                                 headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < 3:
                time.sleep(DELAY * 2 ** (attempt + 2))       # back off
                continue
            raise


def fetch(args):
    refresh = "--refresh" in args
    only = [a for a in args if not a.startswith("--")]
    os.makedirs(DATA, exist_ok=True)
    first = True
    for slug, title in TOPICS.items():
        if only and slug not in only:
            continue
        out = os.path.join(DATA, slug + ".json")
        if os.path.exists(out) and not refresh:
            continue
        if not first:
            time.sleep(DELAY)
        first = False
        d = fetch_one(title)
        if d.get("type") != "standard":
            print("skip %s: %s is %s" % (slug, title, d.get("type")), file=sys.stderr)
            continue
        rec = {"requested_title": title, "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "api": API + urllib.parse.quote(title, safe=""), "user_agent": USER_AGENT, "summary": d}
        with open(out, "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=1, ensure_ascii=False)
            f.write("\n")
        print("fetched %s <- %s (revision %s)" % (slug, d["titles"]["canonical"], d.get("revision")))


# ------------------------------------------------------------------------------------------------ write
def md_escape(text):
    """Keep quoted Wikipedia text literal in MyST: no math, roles, HTML or emphasis from stray characters."""
    text = text.replace("\\", "\\\\")
    for ch in "$*_`<>[]{}|":
        text = text.replace(ch, "\\" + ch)
    return text


def yq(s):
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"')


def load_summary(slug):
    p = os.path.join(DATA, slug + ".json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def connections(slug, nodes, links, pages):
    """Lines of the 'Connections in OSOS' section, from the current graph."""
    me = "topic/" + slug
    groups = {}

    def add(group, nid, rel):
        n = nodes.get(nid)
        if not n or n["kind"] == "work":
            return
        groups.setdefault(group, [])
        if any(x[0] == nid for x in groups[group]):
            return
        groups[group].append((nid, n, rel))
    for l in links:
        a, t, b = l["from"], l["type"], l["to"]
        if a == me and t == "broader":
            add("Broader topics", b, "")
        elif b == me and t == "broader":
            add("Narrower topics", a, "")
        elif b == me and t in ("about", "case-of", "supports", "affects", "addresses", "relates-to"):
            add(KIND_GROUP.get(nodes.get(a, {}).get("kind"), "Other"), a, idea_map.INVERSE.get(t, t))
        elif a == me and t in ("addresses", "relates-to"):
            add(KIND_GROUP.get(nodes.get(b, {}).get("kind"), "Other"), b, idea_map.OUTWORD.get(t, t))
    out = []
    order = ["Broader topics", "Narrower topics", "Projects", "Proposals", "Bugs", "Claims", "Case studies",
             "Ideas, questions and decisions", "Other"]
    for grp in order:
        items = groups.get(grp)
        if not items:
            continue
        parts = []
        for nid, n, rel in sorted(items, key=lambda x: x[1]["title"].lower()):
            title = n["title"]
            if n["kind"] == "topic" and nid[6:] in pages:
                parts.append("[%s](wiki-%s.md)" % (title, nid[6:]))
            else:
                label = nid if n["type"] == "record" else title
                if n["type"] == "record":
                    label = "%s %s" % (nid, title)
                parts.append("[%s](%s%s)" % (label, EXPLORE, nid))
        out.append("- **%s:** %s" % (grp, " · ".join(parts)))
    if not out:
        out.append(f"- Nothing in {brand.EN} links to this topic yet.")
    out.append(f"- [Show this topic and its neighbours in {brand.EN} Explorer](%s%s)" % (EXPLORE, me))
    return out


KIND_GROUP = {"project": "Projects", "proposal": "Proposals", "bug": "Bugs", "claim": "Claims",
              "case-study": "Case studies", "question": "Ideas, questions and decisions",
              "problem": "Ideas, questions and decisions", "idea": "Ideas, questions and decisions",
              "decision": "Ideas, questions and decisions", "topic": "Narrower topics"}


def deeper(slug, topic, summary, g, rec=None):
    title = summary["titles"]["canonical"]
    out = ["- [%s on Wikipedia](%s): the full article, its sources and its talk page" %
           (title.replace("_", " "), wikipedia_url(title))]
    for a in (rec or {}).get("also") or []:
        t2 = a["summary"]["titles"]["canonical"]
        out.append("- [%s on Wikipedia](%s): the full article, its sources and its talk page" % (t2.replace("_", " "), wikipedia_url(t2)))
    u = topic.get("url")
    if u and "wikipedia.org" not in u:
        out.append(f"- [Source for the {brand.EN} definition](%s)" % u)
    n = 0
    for w in g.get("works") or []:
        if slug in (w.get("about") or []) and n < 2:
            link = "https://doi.org/" + w["doi"] if w.get("doi") else w.get("url")
            if link == u:
                out = [x for x in out if not x.startswith(f"- [Source for the {brand.EN} definition]")]
            out.append("- %s (%s): [%s](%s)" % (w["authors"], w["year"], w["title"], link))
            n += 1
    return out


def also_blocks(rec):
    """Further quoted Wikipedia sources of a page (a topic that one article does not cover): same form as the first."""
    out = []
    for a in rec.get("also") or []:
        sm = a["summary"]
        c = sm["titles"]["canonical"]
        ru = "https://en.wikipedia.org/w/index.php?title=%s&oldid=%s" % (urllib.parse.quote(c), sm.get("revision"))
        hu = "https://en.wikipedia.org/w/index.php?title=%s&action=history" % urllib.parse.quote(c)
        q = re.sub(r"\s+", " ", sm.get("extract") or "").strip()
        if a.get("extra_quote"):
            q += " " + a["extra_quote"]
        out += ["> " + md_escape(q), "",
                "*Source:* \"%s\", Wikipedia, [revision %s](%s) (%s) by [Wikipedia contributors](%s). Quoted unchanged from "
                "Wikipedia (the summary%s); same licence as above." % (c.replace("_", " "), sm.get("revision"), ru,
                                                       (sm.get("timestamp") or "")[:10], hu,
                                                       " and further sentences from the opening of the article" if a.get("extra_quote") else ""), ""]
    return out


def write_page(slug, topic, rec, plain, nodes, links, pages, g):
    s = rec["summary"]
    canon = s["titles"]["canonical"]
    rev = s.get("revision")
    rev_url = "https://en.wikipedia.org/w/index.php?title=%s&oldid=%s" % (urllib.parse.quote(canon), rev)
    hist_url = "https://en.wikipedia.org/w/index.php?title=%s&action=history" % urllib.parse.quote(canon)
    when = (s.get("timestamp") or "")[:10]
    title = topic["title"]
    model = rec.get("model", MODEL)       # pages added later name the model that wrote them
    extract = re.sub(r"\s+", " ", s.get("extract") or "").strip()
    words = len(plain.split())
    limit = 120 if (slug in SHOWCASE or rec.get("also")) else 60
    if words > limit:
        sys.exit("plain version for %s has %d words (limit %d)" % (slug, words, limit))
    L = ["---",
         "title: %s" % yq(title),
         "license: CC-BY-SA-4.0",
         "options:",
         "  provenance:",
         "    made_by: %s" % yq("Wikipedia contributors (quoted lead summary); AI: %s (plain version, page assembly)" % model),
         "    prompt: %s" % PROMPT,
         "    human_reviewed: false",
         "  wiki:",
         "    source: %s" % yq(rev_url),
         "    source_licence: CC-BY-SA-4.0",
         "    fetched: %s" % yq(rec["fetched"]),
         "    data: %s" % yq("data/wiki/%s.json" % slug),
         "    topic: %s" % yq("topic/" + slug),
         "---",
         "",
         "# %s" % title,
         "",
         f"**%s** This page quotes Wikipedia's summary, gives a plain version and shows where the topic connects to {brand.EN}." %
         topic["definition"],
         "",
         "## From Wikipedia",
         "",
         "> " + md_escape(extract + (" " + rec["extra_quote"] if rec.get("extra_quote") else "")),
         "",
         "*Source:* \"%s\", Wikipedia, [revision %s](%s) (%s) by [Wikipedia contributors](%s). "
         f"Text from Wikipedia, not written by {brand.EN}; quoted unchanged from Wikipedia's page %s. "
         f"Licence: [CC BY-SA 4.0](%s). This page is therefore CC BY-SA 4.0 too, not CC-BY like the rest of {brand.EN}." %
         (canon.replace("_", " "), rev, rev_url, when, hist_url,
          "summary and further sentences from the opening of the article" if rec.get("extra_quote") else "summary", LICENCE_URL),
         "",
         ] + also_blocks(rec) + [
         "## In plain words",
         "",
         "*AI draft (%s) based on the summary above; not yet checked by a person ([osos/Q-011](../decisions.md#q-011)).*" % model,
         "",
         plain,
         "",
         f"## Connections in {brand.EN}",
         ""]
    L += connections(slug, nodes, links, pages)
    L += ["", "## Go deeper", ""]
    L += deeper(slug, topic, s, g, rec)
    L += ["", f"Next: [all wiki topics](../wiki.md) · [how {brand.EN} imports from Wikipedia](../proposals/wiki-import/wiki-import.md)", ""]
    with open(os.path.join(WIKI_DIR, "wiki-%s.md" % slug), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def group_of(slug, topics):
    seen, frontier = set(), [slug]
    keys = [k for k, _ in GROUPS]
    while frontier:                                 # breadth-first up the broader chain
        nxt = []
        for s in frontier:
            for k in keys:
                if s == k:
                    return k
            seen.add(s)
            nxt += [b for b in (topics.get(s, {}).get("broader") or []) if b not in seen]
        # prefer the nearest group: check the next layer in GROUPS order
        for k in keys:
            if k in nxt:
                return k
        frontier = nxt
    return "science"


def write_index(pages, topics):
    L = ["---",
         'title: "Wiki: main scientific topics"',
         "options:",
         "  provenance:",
         "    made_by: %s" % yq("AI: %s (index); page summaries quoted from Wikipedia" % MODEL),
         "    prompt: %s" % PROMPT,
         "    human_reviewed: false",
         "---",
         "",
         "# Wiki",
         "",
         "**Read about the main scientific topics: each page quotes Wikipedia's summary, adds a plain version and shows "
         f"how the topic connects to {brand.EN} projects, ideas, claims and proposals.**",
         "",
         "This is a first seed of %d topics (scope A of the [Wikipedia import proposal](proposals/wiki-import/wiki-import.md)). "
         "The quoted summaries are from Wikipedia under [CC BY-SA 4.0](%s); every page links the exact revision. "
         "The plain versions are AI drafts that no person has checked yet. The same topics are on the "
         f"[map in {brand.EN} Explorer](https://ososcience.duckdns.org/explore/#/map)." % (len(pages), LICENCE_URL),
         "",
         "## By discipline",
         ""]
    by = {}
    for s in pages:
        by.setdefault(group_of(s, topics), []).append(s)
    for k, name in GROUPS:
        items = sorted(by.get(k, []), key=lambda s: topics[s]["title"].lower())
        if not items:
            continue
        L.append("### %s" % name)
        L.append("")
        L.append(" · ".join("[%s](wiki/wiki-%s.md)" % (topics[s]["title"], s) for s in items))
        L.append("")
    L += ["## A to Z", ""]
    for s in sorted(pages, key=lambda s: topics[s]["title"].lower()):
        L.append("- [%s](wiki/wiki-%s.md): %s" % (topics[s]["title"], s, topics[s]["definition"]))
    L += ["", "Next: open a topic above, or see [how this wiki will grow](proposals/wiki-import/wiki-import.md).", ""]
    with open(os.path.join(SITE, "wiki.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def update_graph(pages, summaries):
    """Add or refresh `page:` and `wikipedia:` on each topic line that has a wiki page. Definitions are kept."""
    text = open(GRAPH, encoding="utf-8").read()
    out = []
    for line in text.splitlines():
        m = re.match(r"^  - \{id: ([a-z0-9-]+), level: \d", line)
        if m and m.group(1) in pages:
            slug = m.group(1)
            line = re.sub(r', page: "[^"]*"', "", line)
            line = re.sub(r', wikipedia: "[^"]*"', "", line)
            canon = summaries[slug]["summary"]["titles"]["canonical"]
            line = line[:-1] + ', page: "%s", wikipedia: "%s"}' % (page_url(slug), wikipedia_url(canon))
        out.append(line)
    with open(GRAPH, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def write(args):
    g = idea_map.load_graph()
    topics = {t["id"]: t for t in g.get("topics") or []}
    plain = json.load(open(os.path.join(DATA, "plain.json"), encoding="utf-8"))
    summaries = {s: load_summary(s) for s in TOPICS}
    pages = [s for s in TOPICS if summaries[s] and s in topics and plain.get(s)]
    missing = [s for s in TOPICS if s not in pages]
    if missing:
        print("not written (no summary, topic or plain version): %s" % ", ".join(missing), file=sys.stderr)
    nodes, links = idea_map.build_model(g)
    os.makedirs(WIKI_DIR, exist_ok=True)
    for s in pages:
        write_page(s, topics[s], summaries[s], plain[s], nodes, links, set(pages), g)
    write_index(pages, topics)
    update_graph(set(pages), summaries)
    print("wrote %d wiki pages, site/wiki.md, and page/wikipedia fields in graph.yml" % len(pages))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("fetch", "write"):
        sys.exit(__doc__)
    (fetch if sys.argv[1] == "fetch" else write)(sys.argv[2:])
