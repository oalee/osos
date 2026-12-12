#!/usr/bin/env python3
"""The six drawings of the landing variants (docs/DESIGN-2026-12-12-LANDING-V3.md): one per school of open science and one for
transparency, each in two states, `open` and `closed`. Hand-written SVG, made for OSOS (CC BY 4.0 like the site, no outside source).
They follow the scenes of the layman video (video/common/visuals4_osos.py: the building, the gate, the houses that count birds,
the shared road, the scales), so the page and the video show the same pictures.

Colours are CSS classes (shell/landing-v3.css sets them for light and dark). No words inside a drawing: the text alternative is
given by the caller (site/landing.yml) as aria-label. FLIP names the drawings whose direction matters: the page mirrors them in
right-to-left languages; a group of class `nf` (a tick, a number) is turned back so it never reads mirrored."""

FLIP = {"see", "read", "tools"}


def person(x, y, c="soft", k=1.0):
    return '<g class="f-%s" transform="translate(%s,%s) scale(%s)"><circle cy="-21" r="7"/><path d="M-12,0v-2a12,11 0 0,1 24,0v2z"/></g>' % (c, x, y, k)


def page(x, y, w, h, n=5, c="soft", lw=3, cls="pg"):
    s = '<rect class="%s" x="%s" y="%s" width="%s" height="%s" rx="4"/>' % (cls, x, y, w, h)
    step = (h - 16) / max(n, 1)
    for i in range(n):
        yy = y + 10 + i * step
        s += '<path class="s-%s" stroke-width="%s" d="M%s,%.1fh%s"/>' % (c, lw, x + 8, yy, (w - 16) if i < n - 1 else (w - 16) * .6)
    return s


def house(x, y, c="blue", k=1.0):
    return ('<g transform="translate(%s,%s) scale(%s)"><path class="pg s-%s" stroke-width="3" d="M-15,0v-17l15,-13l15,13v17z"/>'
            '<rect class="f-%s" x="-5" y="-11" width="10" height="11"/></g>') % (x, y, k, c, c)


def plant(x, y, h=20):
    return ('<g transform="translate(%s,%s)"><path class="s-green" stroke-width="3" d="M0,0v-%s"/><path class="f-green" d="M0,-%sq9,-9 12,-2q-6,6 -12,2z"/>'
            '<path class="f-amber" d="M-6,0h12l-2,8h-8z"/></g>') % (x, y, h, h - 4)


def tick(x, y, c="green", k=1.0):
    return '<g transform="translate(%s,%s) scale(%s)"><g class="nf"><path class="s-%s" stroke-width="4" d="M-7,0l5,6l9,-12"/></g></g>' % (x, y, k, c)


def qmark(x, y, c="red", k=1.0):   # mirrored it is the Farsi question mark, so it is not turned back
    return ('<g transform="translate(%s,%s) scale(%s)"><path class="s-%s" stroke-width="4" d="M-5,-6a5.5,5.5 0 1,1 7,5q-2,1 -2,5"/>'
            '<circle class="f-%s" cy="10" r="2.6"/></g>') % (x, y, k, c, c)


def cross(x, y, r=5, c="red"):
    return '<path class="s-%s" stroke-width="3.5" d="M%s,%sl%s,%sm0,-%sl-%s,%s"/>' % (c, x - r, y - r, 2 * r, 2 * r, 2 * r, 2 * r, 2 * r)


def arrow(x1, y1, x2, y2, c="soft", w=3, h=5):
    """a straight arrow with a filled head (no markers: they do not take CSS colours everywhere)"""
    import math
    a = math.atan2(y2 - y1, x2 - x1); bx, by = x2 - h * math.cos(a), y2 - h * math.sin(a); px, py = -math.sin(a) * h * .8, math.cos(a) * h * .8
    return ('<path class="s-%s" stroke-width="%s" d="M%s,%sL%.1f,%.1f"/><path class="f-%s" d="M%.1f,%.1fL%.1f,%.1fL%.1f,%.1fz"/>'
            % (c, w, x1, y1, bx, by, c, x2 + 2 * math.cos(a), y2 + 2 * math.sin(a), bx + px, by + py, bx - px, by - py))


def lock(x, y, k=1.0):
    return ('<g transform="translate(%s,%s) scale(%s)"><path class="s-ink" stroke-width="3" d="M-6,-2v-6a6,6 0 0,1 12,0v6"/>'
            '<rect class="f-ink" x="-9" y="-2" width="18" height="14" rx="3"/></g>') % (x, y, k)


def coin(x, y, r=8):
    return '<circle class="f-amber" cx="%s" cy="%s" r="%s"/><circle class="s-paper" stroke-width="1.6" cx="%s" cy="%s" r="%.1f"/>' % (x, y, r, x, y, r * .55)


def cylinder(x, y, k=1.0):
    return ('<g transform="translate(%s,%s) scale(%s)"><path class="f-blue" d="M-9,-7v13a9,3.5 0 0,0 18,0v-13z"/>'
            '<ellipse class="f-tint s-blue" stroke-width="1.5" cy="-7" rx="9" ry="3.5"/></g>') % (x, y, k)


def book(x, y, k=1.0):
    return ('<g transform="translate(%s,%s) scale(%s)"><path class="pg s-green" stroke-width="2.5" d="M0,-7q-8,-5 -15,-1v15q7,-4 15,1q8,-5 15,-1v-15q-7,-4 -15,1z"/>'
            '<path class="s-green" stroke-width="2" d="M0,-7v15"/></g>') % (x, y, k)


def magnifier(x, y, k=1.0):
    return ('<g transform="translate(%s,%s) scale(%s)"><path class="s-red" stroke-width="4" d="M6,6l7,7"/><circle class="pg s-red" stroke-width="3" r="8"/>'
            '<path class="s-red" stroke-width="2.4" d="M-3.5,-3.5l7,7m0,-7l-7,7"/></g>') % (x, y, k)


def _see(o):
    # one study as a building: the question, the test, the measure and the result are inside. Open: you see them. Closed: only the result comes out.
    s = '<path class="f-tint s-blue" stroke-width="3" d="M14,50L104,14L194,50z"/><rect class="pg s-blue" stroke-width="3" x="24" y="50" width="160" height="88"/>'
    chain = ('<path class="pg s-ink" stroke-width="2.5" d="M34,66h30a5,5 0 0,1 5,5v16a5,5 0 0,1 -5,5h-18l-8,8v-8h-4a5,5 0 0,1 -5,-5v-16a5,5 0 0,1 5,-5z"/>'
             + qmark(49, 78, "ink", .8) + arrow(74, 80, 86, 80) + plant(100, 90, 20) + plant(114, 90, 13) + arrow(122, 80, 134, 80)
             + '<rect class="f-amberbg s-amber" stroke-width="1.5" x="140" y="62" width="9" height="36"/>' + arrow(153, 80, 163, 80)
             + '<rect class="pg s-ink" stroke-width="2" x="34" y="108" width="140" height="22" rx="3"/>'
             + "".join('<circle class="f-blue" cx="%s" cy="119" r="4"/>' % x for x in (48, 78, 108)) + '<circle class="f-green" cx="138" cy="119" r="5"/>'
             + '<path class="s-blue" stroke-width="2" d="M48,119h90"/>')
    s += chain
    if o:
        s += person(216, 138, "green") + '<path class="s-green" stroke-width="2.5" stroke-dasharray="2 6" d="M208,112L172,84"/>'
        s += '<rect class="pg s-green" stroke-width="2" x="164" y="70" width="17" height="18" rx="3"/>' + tick(172.5, 80, "green", .55)
    else:
        s += '<rect class="veil" x="27" y="53" width="154" height="82"/>' + "".join('<path class="s-tint" stroke-width="5" d="M%s,135l22,-82"/>' % x for x in range(30, 160, 18))
        s += '<rect class="pg s-ink" stroke-width="2.5" x="198" y="58" width="26" height="22" rx="3"/>' + tick(211, 70, "green", .8)
        s += person(216, 138, "soft") + qmark(200, 102, "red", .9)
    return s


def _read(o):
    # the same idea on a short page with a picture and on a long page. Closed: one dense page behind a paid gate.
    s = '<path class="s-tint" stroke-width="4" d="M10,138h220"/>'
    if o:
        s += person(34, 136, "green")
        s += '<rect class="pg s-ink" stroke-width="3" x="74" y="22" width="64" height="94" rx="5"/>' + plant(94, 62, 22)
        s += '<circle class="f-amber" cx="118" cy="44" r="8"/>' + "".join('<path class="s-ink" stroke-width="5" d="M84,%sh%s"/>' % (y, w) for y, w in ((80, 44), (92, 44), (104, 28)))
        s += page(162, 22, 64, 94, 11, "soft", 2.5, "pg s-ink sw3")
        s += arrow(141, 60, 157, 60, "green") + arrow(159, 76, 143, 76, "green")
        s += '<rect class="f-ink" x="58" y="96" width="5" height="42"/><rect class="f-green" x="58" y="62" width="6" height="46" rx="2" transform="rotate(8 61 106)"/>'
    else:
        s += person(34, 136, "soft")
        s += page(150, 22, 70, 94, 11, "soft", 2.5, "pg s-ink sw3") + lock(185, 66, 1.5)
        s += '<rect class="f-ink" x="88" y="96" width="5" height="42"/><rect class="f-red" x="52" y="103" width="48" height="7" rx="2"/>' + coin(74, 88, 10)
    return s


def _part(o):
    # many small counts from many homes add up to one study; a question goes back. Closed: one researcher, the homes are not asked.
    H = ((34, 46), (206, 46), (34, 134), (206, 134))
    s = ""
    if o:
        for x, y in H:
            s += '<path class="s-blue" stroke-width="2.5" opacity=".7" d="M%s,%sL%s,%s"/>' % (x + (17 if x < 120 else -17), y - 14, 96 if x < 120 else 144, 78 if y < 90 else 96)
    s += '<rect class="pg s-blue" stroke-width="3" x="92" y="56" width="56" height="50" rx="4"/>'
    for i, h in enumerate((12, 22, 17, 32)):
        s += '<rect class="f-%s" x="%s" y="%s" width="8" height="%s"/>' % ("blue" if o or i == 0 else "tint", 100 + i * 11, 98 - h, h)
    s += person(120, 50, "blue", .8)
    for i, (x, y) in enumerate(H):
        s += house(x, y, "blue" if o else "soft")
        if o:
            s += '<g class="f-green"><circle cx="%s" cy="%s" r="4.5"/></g>' % (x + (24 if x < 120 else -24), y - 34)
    if o:
        s += qmark(120, 128, "amber", .9) + arrow(120, 118, 120, 110, "amber", 2.5)
    return s


def _together(o):
    # many hands on one piece of work: one page, each person's lines in their own colour. Closed: a wall, two pages, the same mistake twice.
    if o:
        s = '<rect class="pg s-ink" stroke-width="3" x="84" y="16" width="72" height="118" rx="5"/>'
        rows = (("blue", 30, 52), ("green", 44, 40), ("blue", 58, 52), ("amber", 72, 46), ("green", 86, 52), ("red", 100, 34), ("amber", 114, 44))
        s += "".join('<path class="s-%s" stroke-width="5" d="M94,%sh%s"/>' % r for r in rows)
        for c, x, y, ty in (("blue", 36, 64, 30), ("green", 204, 70, 44), ("amber", 36, 140, 114), ("red", 204, 140, 100)):
            s += person(x, y, c) + '<path class="s-%s" stroke-width="2" stroke-dasharray="2 5" d="M%s,%sL%s,%s"/>' % (c, x + (14 if x < 120 else -14), y - 14, 84 if x < 120 else 156, ty)
        return s
    s = '<rect class="f-ink" x="116" y="8" width="8" height="134" rx="2"/>'
    for x in (30, 150):
        s += page(x, 20, 60, 80, 6, "soft", 3, "pg s-ink sw3") + cross(x + 40, 56, 6)
    return s + person(60, 140, "soft", .9) + person(180, 140, "soft", .9)


def _tools(o):
    # one shared road that every house is on, and a newcomer joins in one step. Closed: each house has its own dead end.
    X = (44, 120, 196); C = ("blue", "green", "amber")
    s = ""
    if o:
        s += '<path class="s-soft" stroke-width="18" stroke-linecap="butt" d="M8,88h224"/><path class="s-paper" stroke-width="2" stroke-dasharray="9 8" stroke-linecap="butt" d="M12,88h216"/>'
        s += "".join('<path class="s-soft" stroke-width="7" stroke-linecap="butt" d="M%s,46v34"/>' % x for x in X)
        s += '<path class="s-soft" stroke-width="7" stroke-linecap="butt" d="M120,96v20"/>' + house(120, 146, "green")
        s += '<rect class="pg s-blue" stroke-width="2.5" x="62" y="78" width="26" height="20" rx="4"/><path class="s-blue" stroke-width="2.5" d="M68,85h14m-14,6h9"/>'
        s += '<rect class="pg s-blue" stroke-width="2.5" x="152" y="78" width="26" height="20" rx="4"/>' + cylinder(165, 89, .7)
    else:
        s += "".join('<path class="s-soft" stroke-width="7" stroke-linecap="butt" d="M%s,46v30"/><path class="s-red" stroke-width="5" d="M%s,79h20"/>' % (x, x - 10) for x in X)
        s += house(120, 146, "soft") + qmark(150, 128, "red", .8)
        C = ("soft",) * 3
    return s + "".join(house(x, 46, c) for x, c in zip(X, C))


def _value(o):
    # scales: one counter on one pan; shared data, a found mistake and a lesson on the other pan weigh too. Closed: only the counter counts.
    import math
    a = math.radians(9 if o else -9); cx, cy, L = 120, 36, 82
    lx, ly = cx - L * math.cos(a), cy - L * math.sin(a); rx, ry = cx + L * math.cos(a), cy + L * math.sin(a)
    s = '<path class="s-ink" stroke-width="6" stroke-linecap="butt" d="M120,36v98"/><rect class="f-ink" x="90" y="132" width="60" height="8" rx="3"/>'
    s += '<path class="s-ink" stroke-width="6" d="M%.1f,%.1fL%.1f,%.1f"/><circle class="f-ink" cx="120" cy="36" r="7"/>' % (lx, ly, rx, ry)
    for x, y in ((lx, ly), (rx, ry)):
        s += '<path class="s-soft" stroke-width="2" d="M%.1f,%.1fl-28,44m28,-44l28,44"/><path class="s-ink" stroke-width="5" d="M%.1f,%.1fh68"/>' % (x, y, x - 34, y + 45)
    s += ('<g transform="translate(%.1f,%.1f)"><rect class="pg s-blue" stroke-width="3" x="-21" y="-16" width="42" height="27" rx="4"/>'
          '<path class="s-blue" stroke-width="3.2" d="M-11,-7l5,-3v16M3,6v-16l-8,11h12"/></g>') % (lx, ly + 31)
    if o:
        s += cylinder(rx - 20, ry + 34, 1.1) + magnifier(rx, ry + 32, .95) + book(rx + 21, ry + 36, .75)
    return s


ART = {"see": _see, "read": _read, "part": _part, "together": _together, "tools": _tools, "value": _value}


def art(key, state, label):
    """one drawing as inline SVG; `label` is its text alternative (already escaped by the caller)"""
    return ('<svg class="art%s" data-art="%s" viewBox="0 0 240 150" role="img" aria-label="%s" focusable="false">%s</svg>'
            % (" art-flip" if key in FLIP else "", key, label, ART[key](state == "open")))
