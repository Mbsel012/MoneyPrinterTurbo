"""Exact bilingual subtitles from Kokoro cues: Spanish line, English line below."""
from loguru import logger


def _ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def translation_lines(translation: str) -> list[str]:
    return [ln.strip() for ln in (translation or "").splitlines() if ln.strip()]


def write_srt(cues, subtitle_file: str, translation: str = "") -> str:
    en = translation_lines(translation)
    if en and len(en) != len(cues):
        logger.warning(
            f"translation has {len(en)} lines but script has {len(cues)}; "
            "writing Spanish-only subtitles. Give one English line per Spanish line."
        )
        en = []
    out = []
    for i, (a, b, es) in enumerate(cues, 1):
        text = es if not en else f"{es}\n{en[i - 1]}"
        out.append(f"{i}\n{_ts(a)} --> {_ts(b)}\n{text}\n")
    with open(subtitle_file, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    return subtitle_file
