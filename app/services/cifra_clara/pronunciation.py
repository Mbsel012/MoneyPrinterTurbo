"""Pronunciation fixes for Kokoro TTS (it uses espeak-ng to turn text into sounds).

Applied ONLY to the text the voice reads. Subtitles and on-screen text keep the
original spelling (IMSS stays IMSS on screen, the voice says "i eme ese ese").
Add your own words in config.toml:

    [app]
    kokoro_respell = { "SAT" = "sat", "CURP" = "curp" }
"""
import re

from app.config import config

# es-419 = Latin American Spanish (seseo: "gracias" = gra-S-ias, not gra-TH-ias).
DEFAULT_LANG = "es-419"

DEFAULT_RESPELL = {
    # Mexican / US institutions read letter by letter
    "IMSS": "i eme ese ese",
    "ISR": "i ese erre",
    "INPC": "i ene pe ce",
    "FDIC": "efe de i ce",
    "CPI": "ce pe i",
    "IVA": "iva",
    "CISA": "cisa",
    # English tech words
    "deepfakes": "dipfeiks",
    "deepfake": "dipfeik",
    "Claude": "Clod",
    "ChatGPT": "chat yi pi ti",
    "OpenAI": "open ei ai",
    "YouTube": "yutub",
    "TikTok": "tiktok",
}


def lang_for_voice(voice: str) -> str:
    """Kokoro voice ids start with a language letter: e=Spanish, a=US English, b=UK English."""
    prefix = (voice or "e")[0].lower()
    if prefix == "e":
        return config.app.get("kokoro_lang", DEFAULT_LANG) or DEFAULT_LANG
    return {"a": "en-us", "b": "en-gb", "f": "fr-fr", "i": "it", "p": "pt-br"}.get(
        prefix, "en-us"
    )


def respell_table() -> dict:
    table = dict(DEFAULT_RESPELL)
    extra = config.app.get("kokoro_respell", {}) or {}
    if isinstance(extra, dict):
        table.update({str(k): str(v) for k, v in extra.items()})
    return table


def fix(text: str, lang: str = DEFAULT_LANG) -> str:
    """Return the text the voice should read. Only Spanish voices get the respellings."""
    if not lang.startswith("es"):
        return text
    for word, spoken in respell_table().items():
        text = re.sub(rf"\b{re.escape(word)}\b", spoken, text)
    return fix_symbols(text)


def _money(m: re.Match) -> str:
    whole, cents, already = m.group(1).replace(",", ""), m.group(2), m.group(3)
    spoken = "un dólar" if whole == "1" else f"{whole} dólares"
    spoken = spoken + (f" con {cents}" if cents and cents != "00" else "")
    return spoken + (" " if already else "")


def fix_symbols(text: str) -> str:
    """espeak reads "$600" as "dólar seiscientos", "≈" in English, and skips "÷" "×"."""
    # $1,200.50 [dólares] -> "1200 dólares con 50"
    text = re.sub(r"\$\s?(\d[\d,]*)(?:\.(\d{1,2}))?(\s*d[oó]lares?\b)?", _money, text)
    for sym, word in (("≈", " aproximadamente "), ("÷", " entre "), ("×", " por "), ("=", " es igual a ")):
        text = text.replace(sym, word)
    return re.sub(r"\s{2,}", " ", text).strip()
