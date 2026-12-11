# Cifra Clara mode for MoneyPrinterTurbo

MoneyPrinterTurbo is the **engine**; Cifra Clara is the **product**. This mode keeps
the parts that save time (batch rendering, local visuals, subtitles, API/WebUI)
and replaces the parts that make videos look mass-produced:

| MoneyPrinterTurbo default | Cifra Clara mode | Why |
|---|---|---|
| AI writes the script | **Your verified script** (JSON) | Original, sourced explanations = monetizable |
| Pexels stock clips | **Your whiteboard clips / images** (local) | Unique look per video |
| Edge TTS | **Kokoro** `kokoro:ef_dora-Female`, Latin American accent | Free, offline, consistent voice |
| Guessed subtitle timing | **Exact timing, Spanish + English** | Each line is voiced separately |
| — | **Pronunciation fixes** (IMSS, FDIC, $600, ≈, ÷…) | The voice reads them correctly |
| — | **Pronunciation check** (faster-whisper) | Lists every word the voice got wrong |
| — | **Variation warnings** | Flags Shorts with the same opening line or visuals |

## Setup (once, on your PC)

```bash
git clone -b cifra-clara-mode https://github.com/Mbsel012/MoneyPrinterTurbo
cd MoneyPrinterTurbo
pip install -r requirements.txt      # includes kokoro-onnx, soundfile, num2words
cp config.example.toml config.toml   # no API keys needed for this mode
```

The Kokoro model (~350 MB) downloads automatically the first time you render.
ffmpeg must be installed (Windows: the one-click package includes it).

## Make videos

1. Write or convert your scripts into an episode file
   (see `episodes/example-shorts.json`):

   ```json
   {
     "defaults": {"aspect": "9:16", "voice": "kokoro:ef_dora-Female", "rate": 0.92},
     "videos": [
       {"slug": "short1-cafe-730",
        "title": "Este café de $2 te cuesta $730",
        "lines": [["Este café de dos dólares te cuesta…", "This two-dollar coffee costs you…"]],
        "materials": ["media/short1-cafe-730"]}
     ]
   }
   ```
   One `[Spanish, English]` pair per subtitle. `materials` = files or folders
   (mp4/mov/png/jpg), played **in name order**: `01.png`, `02.mp4`…

2. Put your whiteboard clips or images in `episodes/media/<slug>/`.
   The 3 example Shorts already have theirs. To make a whiteboard clip from a
   drawing in `whiteboard/shorts.py` (timed to the same voice, so each doodle
   lands on its line):

   ```bash
   cd cifra_clara/whiteboard && npm install && cd ../..   # fonts, once
   pip install playwright && playwright install chromium   # once
   python cifra_clara/whiteboard/export_clips.py cifra_clara/episodes/example-shorts.json
   ```
   Change a line's words → export the clip again, so the timing still matches.

3. Render:

   ```bash
   python cifra_clara/make_videos.py cifra_clara/episodes/example-shorts.json
   python cifra_clara/make_videos.py cifra_clara/episodes/example-shorts.json --only short1-cafe-730
   python cifra_clara/make_videos.py cifra_clara/episodes/example-shorts.json --check
   ```

   Output: `cifra_clara/output/<slug>.mp4` + `<slug>.srt`.
   `--check` also writes `pronunciation_report.md` (word error rate per video:
   under 8% good, over 15% fix).

### Convert existing Python scripts

```bash
python cifra_clara/from_python_scripts.py s1_scripts.py --mode shorts > cifra_clara/episodes/s1-shorts.json
python cifra_clara/from_python_scripts.py s1_scripts.py --mode long   > cifra_clara/episodes/s1-long.json
```
`episodes/s1-shorts.json` is already converted: 21 Short candidates (one per scene of Episodes 1–3).

### WebUI

`webui.bat` / `webui.sh` → **Audio Settings → TTS Servers → Kokoro TTS**.
Write the script one sentence per line and the English in the new
*Subtitle translation* box (same number of lines). Choose **Local file** as
the video source and upload your whiteboard clips.

## Pronunciation

`app/services/cifra_clara/pronunciation.py` holds the fixes. Add words in
`config.toml` without touching code:

```toml
kokoro_respell = { "SAT" = "sat", "CURP" = "curp" }
```

Subtitles always keep the real spelling; only the voice reads the fixed version.

## Avoid "template" demonetization

YouTube does not monetize channels whose videos look template-made with little
variation. The batch tool warns when two videos open with the same line or use
identical visuals. Every Short should have its own hook, its own visuals and a
real explanation.
