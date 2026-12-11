"""Export the whiteboard drawing of each Short as a silent clip for make_videos.py.

    python cifra_clara/whiteboard/export_clips.py cifra_clara/episodes/example-shorts.json
    python cifra_clara/whiteboard/export_clips.py episodes.json --only short1-cafe-730

The clip is timed with the SAME Kokoro voice, speed, pauses and pronunciation
fixes that MoneyPrinterTurbo uses, so every doodle lands on its spoken line.
Output: <episode folder>/media/<slug>/01-whiteboard.mp4 (1080x1920, 25 fps, no audio).
Needs: Playwright + Chrome/Chromium, ffmpeg, the @fontsource fonts (see engine.py).
"""
import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from app.config import config  # noqa: E402
from app.services.cifra_clara import kokoro_tts, pronunciation  # noqa: E402
from cifra_clara.whiteboard import engine as E  # noqa: E402
from cifra_clara.whiteboard import shorts  # noqa: E402

ANIM = re.compile(r"animation:\s*(\w+)\s+([\d.]+)s\s+(?:[\w-]+\s+|steps\(\d+\)\s+)?([\d.]+)s")


def line_starts(lines, voice, rate):
    """Start time of every line + total length, exactly as kokoro_tts lays out the audio."""
    engine = kokoro_tts._get_engine()
    kv = voice.split(":", 1)[1].split("-")[0]
    lang = pronunciation.lang_for_voice(kv)
    lead = float(config.app.get("kokoro_lead_silence", 0.25))
    gap = float(config.app.get("kokoro_gap_silence", 0.38))
    tail = float(config.app.get("kokoro_tail_silence", 0.6))
    t, starts = lead, []
    for i, es in enumerate(lines):
        samples, sr = engine.create(pronunciation.fix(es, lang), voice=kv, speed=float(rate), lang=lang)
        starts.append(t)
        t += len(samples) / sr + (gap if i < len(lines) - 1 else tail)
    return starts, t


async def film(page, html_text, total, workdir, out_mp4):
    # Register every CSS animation (drawn lines, fades, transitions) so those frames get filmed.
    for _name, dur, delay in ANIM.findall(html_text):
        E.ACT.append((float(delay), float(delay) + float(dur)))
    # Hold the last frame 1.5s longer than the voice: MP3 encoding pads the audio a little,
    # and a clip shorter than the audio would be looped by MoneyPrinterTurbo.
    total += 1.5
    lst, _last = await E.render_scene(page, html_text, total, workdir, "clip")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-vf", "fps=25,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-an", "-t", f"{total:.3f}", out_mp4], check=True)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode_file")
    ap.add_argument("--only")
    ap.add_argument("--chrome", default=os.environ.get("CC_CHROME", ""), help="path to Chrome (optional)")
    a = ap.parse_args()
    spec = json.load(open(a.episode_file, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(a.episode_file))
    d = spec.get("defaults", {})
    wanted = {s.strip() for s in a.only.split(",")} if a.only else None

    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        kw = {"args": ["--no-sandbox"]}
        if a.chrome:
            kw["executable_path"] = a.chrome
        browser = await p.chromium.launch(**kw)
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        for v in spec["videos"]:
            slug = v["slug"]
            if wanted and slug not in wanted:
                continue
            draw = shorts.DRAWINGS.get(slug)
            if not draw:
                print(f"skip {slug}: no drawing in whiteboard/shorts.py")
                continue
            s = {**d, **v.get("settings", {})}
            lines = [ln[0] for ln in v["lines"]]
            starts, total = line_starts(lines, s.get("voice", "kokoro:ef_dora-Female"), s.get("rate", 0.92))
            E.ACT.clear()
            html_text = shorts.vpage(draw(starts)).replace("@keyframes hl", "@keyframes outv{to{opacity:0}} @keyframes hl")
            out_dir = os.path.join(base, "media", slug)
            os.makedirs(out_dir, exist_ok=True)
            out = os.path.join(out_dir, "01-whiteboard.mp4")
            with tempfile.TemporaryDirectory() as wd:
                await film(page, html_text, total, wd, out)
            print(f"{slug}: {out} ({total:.1f}s, {len(lines)} lines)", flush=True)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
