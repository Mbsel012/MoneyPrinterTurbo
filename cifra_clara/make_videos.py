"""Cifra Clara batch maker: turn your verified bilingual scripts into finished videos.

    python cifra_clara/make_videos.py cifra_clara/episodes/example-shorts.json
    python cifra_clara/make_videos.py episodes.json --only cafe-730 --check

The AI never writes the final words: every line comes from your JSON file.
Output: cifra_clara/output/<slug>.mp4 + <slug>.srt (+ pronunciation report with --check).
See cifra_clara/README.md for the JSON format.
"""
import argparse
import glob
import json
import math
import os
import shutil
import sys
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from loguru import logger  # noqa: E402

from app.models.schema import MaterialInfo, VideoParams  # noqa: E402
from app.services import task as tm  # noqa: E402
from app.utils import utils  # noqa: E402

MEDIA = (".mp4", ".mov", ".mkv", ".webm", ".jpg", ".jpeg", ".png")
DEFAULTS = {
    "aspect": "9:16",
    "voice": "kokoro:ef_dora-Female",
    "rate": 0.92,
    "bgm": "random",
    "bgm_volume": 0.12,
    "font": "MicrosoftYaHeiBold.ttc",
    "font_size": 54,
    "subtitle_position": "bottom",
    "clip_duration": 5,
    "concat": "sequential",
}


def expand_materials(items, base_dir):
    files = []
    for item in items or []:
        p = item if os.path.isabs(item) else os.path.join(base_dir, item)
        if os.path.isdir(p):
            files += sorted(f for f in glob.glob(os.path.join(p, "*")) if f.lower().endswith(MEDIA))
        elif os.path.isfile(p):
            files.append(p)
        else:
            logger.warning(f"material not found: {p}")
    return files


def stage_materials(slug, files):
    """MoneyPrinterTurbo only reads local media from storage/local_videos (security rule)."""
    dest = os.path.join(utils.storage_dir("local_videos", create=True), "cifra_clara", slug)
    os.makedirs(dest, exist_ok=True)
    staged = []
    for i, f in enumerate(files):
        target = os.path.join(dest, f"{i:02d}_{os.path.basename(f)}")
        if not os.path.exists(target) or os.path.getmtime(target) < os.path.getmtime(f):
            shutil.copy2(f, target)
        staged.append(MaterialInfo(provider="local", url=target, duration=0))
    return staged


def variation_warnings(videos):
    """YouTube demonetizes channels that look template-made. Flag obvious repeats."""
    warns, hooks, mats = [], {}, {}
    for v in videos:
        first = (v["lines"][0][0] if v.get("lines") else "").strip().lower()
        if first in hooks:
            warns.append(f"'{v['slug']}' opens with the same line as '{hooks[first]}'")
        hooks.setdefault(first, v["slug"])
        key = tuple(v.get("materials", []))
        if key and key in mats:
            warns.append(f"'{v['slug']}' uses exactly the same visuals as '{mats[key]}'")
        mats.setdefault(key, v["slug"])
    return warns


def media_duration(path):
    if not path.lower().endswith((".mp4", ".mov", ".mkv", ".webm")):
        return 0.0
    try:
        from moviepy import VideoFileClip

        with VideoFileClip(path) as clip:
            return float(clip.duration or 0)
    except Exception:
        return 0.0


def pick_clip_duration(v, d, files):
    """MoneyPrinterTurbo plays only `clip_duration` seconds of each visual (sequential mode).
    Spread images evenly over the narration, and let whiteboard clips play in full."""
    if "clip_duration" in v.get("settings", {}):
        return int(v["settings"]["clip_duration"])
    words = sum(len(ln[0].split()) for ln in v["lines"])
    est = words / (2.85 * float(d["rate"])) + 0.38 * len(v["lines"]) + 1.0  # Kokoro ef_dora pace
    longest = max((media_duration(f) for f in files), default=0.0)
    return max(3, math.ceil(est / max(len(files), 1)), math.ceil(longest))


def build_params(v, d, staged):
    es = [ln[0].strip() for ln in v["lines"]]
    en = [ln[1].strip() if len(ln) > 1 else "" for ln in v["lines"]]
    p = VideoParams(
        video_subject=v.get("title", v["slug"]),
        video_script="\n".join(es),
        video_script_translation="\n".join(en) if all(en) else "",
        video_aspect=d["aspect"],
        video_concat_mode=d["concat"],
        video_clip_duration=d["clip_duration"],
        video_count=1,
        video_source="local",
        video_materials=staged,
        video_language="es",
        voice_name=d["voice"],
        voice_rate=d["rate"],
        bgm_type="" if d["bgm"] == "none" else ("random" if d["bgm"] == "random" else ""),
        bgm_file="" if d["bgm"] in ("none", "random") else d["bgm"],
        bgm_volume=d["bgm_volume"],
        subtitle_enabled=True,
        subtitle_position=d["subtitle_position"],
        font_name=d["font"],
        font_size=d["font_size"],
    )
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_file")
    ap.add_argument("--only", help="comma-separated slugs to render")
    ap.add_argument("--check", action="store_true", help="run the faster-whisper pronunciation check")
    ap.add_argument("--out", default=os.path.join(ROOT, "cifra_clara", "output"))
    args = ap.parse_args()

    spec = json.load(open(args.episode_file, encoding="utf-8"))
    base_dir = os.path.dirname(os.path.abspath(args.episode_file))
    d = {**DEFAULTS, **spec.get("defaults", {})}
    videos = spec["videos"]
    if args.only:
        wanted = {s.strip() for s in args.only.split(",")}
        videos = [v for v in videos if v["slug"] in wanted]

    for w in variation_warnings(spec["videos"]):
        logger.warning(f"VARIATION: {w}")

    os.makedirs(args.out, exist_ok=True)
    results = []
    for v in videos:
        vd = {**d, **v.get("settings", {})}
        files = expand_materials(v.get("materials") or spec.get("defaults", {}).get("materials"), base_dir)
        if not files:
            logger.error(f"{v['slug']}: no materials (add whiteboard clips or images); skipped")
            continue
        vd["clip_duration"] = pick_clip_duration(v, vd, files)
        params = build_params(v, vd, stage_materials(v["slug"], files))
        task_id = f"cifra-{v['slug']}-{uuid.uuid4().hex[:6]}"
        logger.info(f"rendering {v['slug']} ({len(v['lines'])} lines, {len(files)} visuals)")
        res = tm.start(task_id, params)
        if not res or not res.get("videos"):
            logger.error(f"{v['slug']}: render failed, see log above")
            continue
        mp4 = os.path.join(args.out, f"{v['slug']}.mp4")
        srt = os.path.join(args.out, f"{v['slug']}.srt")
        shutil.copy2(res["videos"][0], mp4)
        if res.get("subtitle_path"):
            shutil.copy2(res["subtitle_path"], srt)
        results.append((v["slug"], mp4, srt))
        logger.success(f"{v['slug']}: {mp4}")

    if args.check and results:
        from cifra_clara import check_pronunciation

        check_pronunciation.run([(m, s) for _, m, s in results], os.path.join(args.out, "pronunciation_report.md"))


if __name__ == "__main__":
    main()
