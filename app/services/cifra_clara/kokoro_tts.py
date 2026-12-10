"""Kokoro TTS provider (GitHub: hexgrad/kokoro via thewh1teagle/kokoro-onnx).

Free, runs offline on CPU, no API key. Voice names in MoneyPrinterTurbo format:
    kokoro:ef_dora-Female   (Spanish, the Cifra Clara voice)

Each script line is synthesized on its own, so the subtitle timing is exact
(no guessing, no Whisper needed) and English translations line up 1:1.
"""
import os
import re
import subprocess
import tempfile
import threading
import urllib.request

from loguru import logger

from app.config import config
from app.services.cifra_clara import pronunciation
from app.utils import utils

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"

KOKORO_VOICES = [
    ("ef_dora", "Female"),  # Spanish
    ("em_alex", "Male"),  # Spanish
    ("em_santa", "Male"),  # Spanish
    ("af_heart", "Female"),  # US English
    ("am_michael", "Male"),  # US English
    ("bf_emma", "Female"),  # UK English
]

_lock = threading.Lock()
_engine = None


def get_kokoro_voices() -> list[str]:
    return [f"kokoro:{v}-{g}" for v, g in KOKORO_VOICES]


def _model_paths():
    base = os.path.join(utils.root_dir(), "resource", "kokoro")
    model = config.app.get("kokoro_model_path", "") or os.path.join(base, "kokoro-v1.0.onnx")
    voices = config.app.get("kokoro_voices_path", "") or os.path.join(base, "voices-v1.0.bin")
    return model, voices


def _ensure_file(path: str, url: str):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    logger.info(f"downloading kokoro model file (one time): {url}")
    tmp = path + ".part"
    urllib.request.urlretrieve(url, tmp)
    os.replace(tmp, path)


def _get_engine():
    global _engine
    with _lock:
        if _engine is None:
            from kokoro_onnx import Kokoro

            model, voices = _model_paths()
            _ensure_file(model, MODEL_URL)
            _ensure_file(voices, VOICES_URL)
            _engine = Kokoro(model, voices)
        return _engine


def split_segments(text: str) -> list[str]:
    """One subtitle per script line. A single paragraph is split into sentences."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    if len(lines) > 1:
        return lines
    one = lines[0] if lines else ""
    parts = re.split(r"(?<=[.!?…])\s+", one)
    return [p.strip() for p in parts if p.strip()]


def kokoro_tts(text: str, voice_name: str, voice_rate: float, voice_file: str):
    """Synthesize `text` to `voice_file`. Returns a SubMaker with legacy subs/offset
    fields plus `cifra_cues` = [(start_s, end_s, line)] for exact subtitles."""
    import numpy as np
    import soundfile as sf
    from edge_tts import SubMaker

    from app.services import voice as voice_service

    segments = split_segments(text)
    if not segments:
        logger.error("kokoro tts: empty text")
        return None

    lang = pronunciation.lang_for_voice(voice_name)
    speed = float(voice_rate or 1.0)
    lead = float(config.app.get("kokoro_lead_silence", 0.25))
    gap = float(config.app.get("kokoro_gap_silence", 0.38))
    tail = float(config.app.get("kokoro_tail_silence", 0.6))

    try:
        engine = _get_engine()
        sr = 24000
        chunks = [np.zeros(int(lead * sr), dtype=np.float32)]
        t = lead
        cues = []
        for i, seg in enumerate(segments):
            spoken = pronunciation.fix(seg, lang)
            samples, sr = engine.create(spoken, voice=voice_name, speed=speed, lang=lang)
            samples = np.asarray(samples, dtype=np.float32)
            dur = len(samples) / sr
            cues.append((t, t + dur, seg))
            chunks.append(samples)
            t += dur
            pause = gap if i < len(segments) - 1 else tail
            chunks.append(np.zeros(int(pause * sr), dtype=np.float32))
            t += pause
        audio = np.concatenate(chunks)

        voice_service.ensure_file_path_exists(voice_file)
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "kokoro.wav")
            sf.write(wav, audio, sr)
            if voice_file.lower().endswith(".wav"):
                os.replace(wav, voice_file)
            else:
                cmd = [utils.get_ffmpeg_binary(), "-y", "-loglevel", "error", "-i", wav,
                       "-codec:a", "libmp3lame", "-b:a", "192k", voice_file]
                subprocess.run(cmd, check=True)

        sub_maker = voice_service.ensure_legacy_submaker_fields(SubMaker())
        sub_maker.subs = [c[2] for c in cues]
        sub_maker.offset = [(int(a * 1e7), int(b * 1e7)) for a, b, _ in cues]
        # last offset ends at the true end of the audio so duration is exact
        a, _ = sub_maker.offset[-1]
        sub_maker.offset[-1] = (a, int(len(audio) / sr * 1e7))
        sub_maker.cifra_cues = cues
        logger.success(f"kokoro tts succeeded: {voice_file} ({len(audio) / sr:.1f}s, lang {lang})")
        return sub_maker
    except Exception as e:
        logger.error(f"kokoro tts failed: {e}")
        return None
