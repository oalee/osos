#!/usr/bin/env python3
"""Run inside mcr.microsoft.com/playwright/python:v1.49.0-noble.
  browser.py slides <scenes.json> <durations.json> <outdir>   -> slide{n}.png (1920x1080)
  browser.py record <scenes.json> <durations.json> <outdir>   -> clip{n}.webm (1280x720, real-time capture)"""
import json, sys, time, os, glob, shutil
sys.path.insert(0, os.path.dirname(__file__))
import importlib
scene_html = importlib.import_module(os.environ.get('VISUALS', 'visuals')).scene_html
from playwright.sync_api import sync_playwright
mode, sc, dj, out = sys.argv[1:5]
scenes = json.load(open(sc, encoding="utf-8"))["scenes"]
dur = json.load(open(dj))["durations"]
os.makedirs(out, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    if mode == "slides":
        ctx = b.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5)
        for s in scenes:
            pg = ctx.new_page(); pg.set_content(scene_html(s, dur[str(s["n"])], False)); pg.wait_for_timeout(200)
            pg.screenshot(path=f"{out}/slide{s['n']}.png"); pg.close()
    else:
        for s in scenes:
            d = dur[str(s["n"])] + 0.8
            ctx = b.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=f"{out}/raw", record_video_size={"width": 1280, "height": 720})
            pg = ctx.new_page(); t0 = time.time()
            pg.set_content("<body style='background:#f0f0f0'>")
            lead = time.time() - t0
            pg.set_content(scene_html(s, d, True)); t1 = time.time()
            pg.wait_for_timeout(int((d + 0.4) * 1000))
            path = pg.video.path(); ctx.close()
            shutil.move(path, f"{out}/clip{s['n']}.webm")
            json.dump({"lead": t1 - t0}, open(f"{out}/clip{s['n']}.json", "w"))
    b.close()
