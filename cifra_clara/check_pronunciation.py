"""Round-trip pronunciation check (GitHub: SYSTRAN/faster-whisper, already a
MoneyPrinterTurbo dependency). Listens to each finished video, writes down what
it hears, and compares it with the Spanish subtitle lines. Words the voice said
wrong show up as differences.

    python cifra_clara/check_pronunciation.py video.mp4 video.srt [video2.mp4 video2.srt ...]

Word error rate under 8% = good. Exit code 1 if any video is above 15%.
"""
import difflib
import os
import re
import sys
import unicodedata


def srt_spanish(path):
    raw = open(path, encoding="utf-8").read()
    lines = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        rows = block.splitlines()
        if len(rows) >= 3:
            lines.append(rows[2])  # first text row = Spanish
    return " ".join(lines)


def _num(n):
    try:
        from num2words import num2words

        return num2words(int(n), lang="es")
    except Exception:
        return n


def norm(t):
    t = t.lower().replace("%", " por ciento ").replace("$", " ")
    t = re.sub(r"(\d+)[.,](\d+)", lambda m: f"{m[1]} punto {m[2]}", t)
    t = re.sub(r"\d+", lambda m: f" {_num(m[0])} ", t)
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^a-zñ ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def wer(ref, hyp):
    r, h = ref.split(), hyp.split()
    sm = difflib.SequenceMatcher(None, r, h, autojunk=False)
    errors = sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal")
    return errors / max(len(r), 1), sm, r, h


def run(pairs, report_path, model_size=None):
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size or os.environ.get("CC_WHISPER_MODEL", "small"), device="cpu", compute_type="int8")
    out, worst = ["# Pronunciation check (faster-whisper)\n"], 0.0
    for video, subs in pairs:
        segs, _ = model.transcribe(video, language="es", beam_size=5, vad_filter=True)
        heard = norm(" ".join(s.text for s in segs))
        want = norm(srt_spanish(subs))
        rate, sm, r, h = wer(want, heard)
        worst = max(worst, rate)
        verdict = "good" if rate < 0.08 else ("check" if rate < 0.15 else "FIX")
        out.append(f"## {os.path.basename(video)}\nWord error rate: **{rate:.1%}** ({verdict})\n")
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op != "equal":
                ctx = " ".join(r[max(0, i1 - 4):i1])
                out.append(f"- …{ctx} **[{' '.join(r[i1:i2]) or '—'}]** → heard **[{' '.join(h[j1:j2]) or '—'}]**")
        out.append("")
    open(report_path, "w", encoding="utf-8").write("\n".join(out))
    print("\n".join(out))
    return worst


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or len(a) % 2:
        sys.exit(__doc__)
    worst = run(list(zip(a[::2], a[1::2])), "pronunciation_report.md")
    sys.exit(1 if worst > 0.15 else 0)
