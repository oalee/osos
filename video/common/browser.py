#!/usr/bin/env python3
"""Run inside mcr.microsoft.com/playwright/python:v1.49.0-noble.
  browser.py slides <scenes.json> <durations.json> <outdir>   -> slide{n}.png (1920x1080)
  browser.py record <scenes.json> <durations.json> <outdir>   -> clip{n}.webm (1280x720, real-time capture)
  browser.py frames <scenes.json> <durations.json> <outdir>   -> clip{n}/00000.jpg ... (1920x1080, 25 per second, exact: the CSS animations are
      paused and set to the time of each frame, so the picture cannot run late against the voice; measured on 2026-12-11, the real-time
      capture ran up to 1.4 s late by the end of a 16 s scene. Frames in which nothing moves are hard links to the frame before.)"""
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
    elif mode == "frames":
        FPS = 25; PADS = float(os.environ.get("VIDEO_PAD", 0.8))
        STEP = """t => { let act = false; for (const a of document.getAnimations()) { a.pause(); a.currentTime = t;
                   const m = a.effect.getComputedTiming(); if (t >= m.delay - 60 && t <= m.endTime + 60) act = true; } return act; }"""
        ctx = b.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1.5)
        for s in scenes:
            d = dur[str(s["n"])] + PADS; fd = f"{out}/clip{s['n']}"; shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd)
            pg = ctx.new_page(); pg.set_content(scene_html(s, d, True)); pg.evaluate("document.fonts.ready"); prev, was, shots = None, True, 0
            for i in range(int(round(d * FPS))):
                act = pg.evaluate(STEP, i * 1000 / FPS); p = f"{fd}/{i:05d}.jpg"
                if act or was or prev is None: pg.screenshot(path=p, type="jpeg", quality=94); prev = p; shots += 1
                else: os.link(prev, p)
                was = act
            pg.close(); json.dump({"lead": 0, "fps": FPS, "frames": int(round(d * FPS)), "drawn": shots}, open(f"{out}/clip{s['n']}.json", "w"))
            print("scene %d: %d frames, %d drawn" % (s["n"], int(round(d * FPS)), shots), flush=True)
    else:
        for s in scenes:
            d = dur[str(s["n"])] + float(os.environ.get("VIDEO_PAD", 0.8))   # pause after the voice, same value as assemble.py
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
