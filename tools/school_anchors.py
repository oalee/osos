#!/usr/bin/env python3
"""Give each of the five schools on /en/open-source-open-science/ an id (democratic, pragmatic, infrastructure, public, measurement),
so videos and the home can link to one school. Works on the built page; safe to run twice. Usage: school_anchors.py <built html folder>"""
import re, sys, os
p = os.path.join(sys.argv[1], "en/open-source-open-science/index.html")
if os.path.exists(p):
    h = open(p, encoding="utf-8").read()
    h2 = re.sub(r'<li>(<p><strong>(Democratic|Pragmatic|Infrastructure|Public|Measurement)\.</strong>)',
                lambda m: f'<li id="{m.group(2).lower()}">{m.group(1)}', h)
    if h2 != h: open(p, "w", encoding="utf-8").write(h2)
    print("school_anchors:", len(re.findall(r'<li id="(?:democratic|pragmatic|infrastructure|public|measurement)"', h2)), "of 5")
