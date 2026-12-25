"""Offline advisory checks for one private submission. Only privacy gates sending."""
import re
from collections import Counter
import wlf
from typing import NamedTuple
from urllib.parse import unquote

import features
import proposals


# Both surfaces use the same fixed vocabulary. No diagnostics, source excerpts,
# bibliography, exception text or scanner results beyond the pass bit.
WORDS = {
    "privacy": (("Nothing private found", "چیز خصوصی‌ای پیدا نشد"),
                ("Remove private details before sending. If the scan is unavailable, try later.",
                 "پیش از ارسال اطلاعات خصوصی را حذف کنید. اگر بررسی در دسترس نیست بعداً تلاش کنید.")),
    "build": (("Paper preview builds", "پیش‌نمایش مقاله ساخته می‌شود"),
              ("Check the manuscript formatting.", "قالب متن مقاله را بررسی کنید.")),
    "links": (("Local anchors and web addresses look valid", "نشانی‌ها و پیوندهای درون متن درست به نظر می‌رسند"),
              ("Check the web addresses and section links.", "نشانی‌ها و پیوندهای بخش‌ها را بررسی کنید.")),
    "citations": (("Every citation resolves", "همهٔ ارجاع‌ها پیدا می‌شوند"),
                  ("Match each citation to a reference.", "هر ارجاع را با منبع آن تطبیق دهید.")),
    "claims": (("Each claim has evidence or a test", "هر ادعا شاهد یا آزمون دارد"),
               ("Add a source, a result or what would show the claim.",
                "منبع، نتیجه یا راه آزمودن ادعا را بنویسید.")),
    "version": (("Up to date", "به‌روز است"),
                ("Compare your copy with the latest release.", "رونوشت خود را با آخرین نگارش مقایسه کنید.")),
    "english": (("Text looks English", "متن انگلیسی به نظر می‌رسد"),
                ("Check that the paper is in English.", "بررسی کنید که مقاله به انگلیسی باشد.")),
}


def lines(results, lang, version=None):
    output = []
    for key, passed in results.items():
        success, remedy = WORDS[key]
        text = (success if passed else remedy)[lang == "fa"]
        if passed is None:
            text = "Privacy check unavailable. Try again later."
        if key == "version" and type(version) is int:
            text += (" · نگارش " if lang == "fa" else " · Version ") + str(version)
        output.append(dict(check=key, passed=bool(passed), text=text))
        if passed is None:
            output[-1]["unavailable"] = True
    return output


def evidence(c):
    kind = c.get("evidence")
    value = c.get("settle") if kind == "needs" else c.get("source") or (
        c.get("source_url") if kind == "source" else "")
    return bool(kind in proposals.EVIDENCE and (c.get("statement") or "").strip()
                and (value or "").strip())


def manuscript_warning(store, fid, text):
    label = fid.partition("/")[0]
    if label not in wlf.SECTIONS:
        return store.privacy_warn(text)
    # Always scan the entire candidate. Apply additional handle heuristics
    # to new lines only, so existing citation keys cannot block other edits.
    try:
        proposals.checked(text)
        base = proposals.released_text(store.review_papers[label])
    except proposals.Refused:
        return True
    added = Counter(text.splitlines()) - Counter(base.splitlines())
    delta = "\n".join(added)
    if fid.endswith("/references.bib"):
        delta = re.sub(r"(?im)^@[a-z]+(?=\s*[{(])", "", delta)
    return store.privacy_warn(delta)


def evaluate(store, fid, text, form, base_version, *, extra_fields=()):
    """Render the restricted paper format in memory. Never follow a supplied URL."""
    paper = store.review_papers[fid.partition("/")[0]]
    claims = form.get("claims") or []
    fields = [form.get("summary"), form.get("title"), form.get("ai_model"), *extra_fields]
    fields.extend(form.get("paragraph_reasons", {}).values())
    fields.extend(c.get(k) for c in claims for k in ("statement", "source", "source_url", "settle"))
    try:
        private_ok = (not manuscript_warning(store, fid, text)
                      and not any(store.privacy_warn(v) for v in fields if v)) if store.privacy_ready() else None
    except Exception:
        private_ok = None
    try:
        from papers import manuscript
        html = manuscript(text)
        build = bool(html.strip() and "\0" not in text and len(re.findall(r"^[ \t]*```", text, re.M)) % 2 == 0)
    except Exception:
        html, build = "", False
    anchors = set(re.findall(r' id="([^"]+)"', html))
    body = re.sub(r"```.*?```|`[^`\n]*`", "", text, flags=re.S)
    destinations = re.findall(r"\]\(([^()\n]*)\)", body)
    complete = len(destinations) == body.count("](")
    destinations.extend(re.findall(r'href="(https?://[^"]*)"', html))
    for claim in claims:
        source = (claim.get("source") or "").strip()
        if claim.get("source_url"):
            destinations.append(claim["source_url"])
        elif re.match(r"(?:https?:|www\.|//|[a-z][\w+.-]*://)", source, re.I):
            destinations.append(source)
    links = complete and all(
        (url.startswith("#") and unquote(url[1:]) in anchors) or proposals.valid_link(url)
        for url in destinations)
    numbered = re.findall(r'href="#(ref-\d+)"', html)
    keys = [key for group in re.findall(r"\[([^\[\]]+)\]", body)
            for key in re.findall(r"@([\w:.+/-]+)", group)]
    try:
        citations = all(ref in anchors for ref in numbered) and (
            not keys or set(keys) <= store.bib(fid)["entries"].keys())
    except Exception:
        citations = False
    # Script heuristic only. A person still reviews the language and evidence.
    prose = re.sub(r"https?://\S+|\[[^\]]*\]", "", body)
    english = bool(re.search("[a-zA-Z]", prose)) and not re.search(
        r"[\u0400-\u052f\u0600-\u06ff\u4e00-\u9fff]{3,}", prose)
    return dict(privacy=private_ok, build=build, links=links, citations=citations,
                claims=all(map(evidence, claims)) if claims else bool(form.get("wording_only")),
                version=type(base_version) is int and base_version > 0 and base_version == paper.get("released_version"),
                english=english)


def _passages(rows):
    return "\n\n".join(row.get("new_plain", "") + "".join(
        " [link](" + url + ")" for url in row.get("links_after", [])) for row in rows)


def submitted(store, fid, change, rows, *, extra_fields=()):
    snapshot = change.get("check_input")
    if snapshot and snapshot["head"] == change.get("head"):
        return evaluate(store, fid, snapshot["text"], snapshot["form"], snapshot.get("base_version"),
                        extra_fields=extra_fields)
    # Before rollout only the changed passages and their links were preserved.
    results = evaluate(store, fid, _passages(rows), change, change.get("base_version"),
                       extra_fields=extra_fields)
    return {key: results[key] for key in ("privacy", "citations", "claims")}


class RoundChecks(NamedTuple):
    submission: dict
    results: dict
    full_text: bool


def by_round(store, fid, threads, change, *, history=False):
    """Newest first. Read only the authorized thread, never the working copy."""
    snapshot = change.get("check_input") or {}
    claims = change.get("claims", [])
    end = len(claims)
    version = store.review_papers[fid.partition("/")[0]].get("released_version")
    for sub in reversed(change["submissions"] if history else change["submissions"][-1:]):
        # _share_proposal appends evidence in submission order. A repeated
        # statement can have different evidence even on the same paragraph.
        statements = sub.get("claims", [])
        start = max(0, end - len(statements))
        evidence_rows = claims[start:end]
        end = start
        latest = sub["n"] == change["sent"]
        rows = list(proposals.round_parts(threads, sub).values())
        extra = [sub.get("reply"), *(row.get("proposer_reason") for row in rows)]
        full = (latest and bool(snapshot.get("head"))
                and snapshot["head"] == change.get("head") == sub.get("head"))
        if full:
            results = submitted(store, fid, change, rows, extra_fields=extra)
            base = snapshot.get("base_version")
        else:
            if not rows or len(rows) != len(sub.get("parts", sub["suggestions"])):
                # Never report a pass for an incomplete set of saved passages,
                # or let an earlier result stand in for the latest round.
                if latest:
                    return
                continue
            # Only the latest round retains a full manuscript. Include carried
            # edits and since-replaced suggestions, but only this round's claims.
            if [c["statement"] for c in evidence_rows] != statements:
                evidence_rows = [dict(statement=s) for s in statements]
            form = dict(sub, claims=evidence_rows, title=change.get("title") if latest else None)
            base = sub.get("base_version")
            checks = evaluate(store, fid, _passages(rows), form, base, extra_fields=extra)
            results = {key: checks[key] for key in ("privacy", "citations", "claims", "version")}
        if not all(type(v) is int and v > 0 for v in (base, version)):
            results.pop("version", None)
        if results:
            yield RoundChecks(sub, results, full)
        elif latest:
            return


def intake(store, label, data, lang):
    """Use only the sender's already-authorized intake snapshot."""
    if not features.enabled(store.cfg, "proposal_checks"):
        return []
    paper = store.review_papers.get(label)
    if (not paper or paper.get("wlf_text") or label in store.private | store.blind
            or (paper["doc"], paper["slug"]) != (data.get("doc"), data.get("slug"))
            or proposals.forbidden(label, paper["doc"], paper["slug"], store.roots[label], store.projects.get(label))):
        return []
    results = evaluate(store, label + "/" + paper["doc"], data["after"], data["form"], data.get("base_version"))
    return lines(results, lang, paper.get("released_version"))
