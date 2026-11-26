# Architecture

The pipeline is built around a single declarative source of truth — [`storyboard.json`](storyboard.json) — validated against [`schema/storyboard.schema.json`](schema/storyboard.schema.json) before any stage executes.

## 5-Stage Pipeline

```
storyboard.json ──► [validate.py] ──► Stage 1: script.py      (outputs/script_check.txt)
                                  ├──► Stage 2: narration.py   (outputs/narration/*.wav)
                                  ├──► Stage 3: keyframes.py   (outputs/refs/kaldi_ref.png, outputs/keyframes/*.png)
                                  ├──► Stage 4: shots.py       (outputs/shots/*.mp4)
                                  ├──► Stage 5: music.py       (outputs/music/score.wav or temp_track.wav)
                                  └──► Final:   assemble.py    (outputs/radio_cut.mp4, final_16x9.mp4, final_9x16.mp4)
```

1. **Script & Validation (`pipeline/validate.py`, `pipeline/script.py`)**
   Validates `storyboard.json` against JSON Schema Draft 2020-12 (`jsonschema.validate`), enforcing required project metadata, music parameters, `video_mode` enum (`kenburns` | `wan`), optional `include_character` boolean, and shot IDs (`^shot_\d+$`). Emits a formatted shot summary table to `outputs/script_check.txt`.

2. **Narration (`pipeline/narration.py`)**
   Calls Google's `gemini-2.5-flash-preview-tts` (`google-genai`) with `response_modalities=["AUDIO"]` and prebuilt voice `Zephyr`, writing 24 kHz 16-bit mono PCM WAV files to `outputs/narration/{shot_id}.wav`. Measures exact WAV duration from the RIFF `data` chunk and logs latency + `audio_duration_sec` to `runs.jsonl`.

3. **Keyframes (`pipeline/keyframes.py`)**
   Calls Cloudflare Workers AI (`@cf/black-forest-labs/flux-1-schnell`) with `{"prompt": prompt, "steps": 6}` to generate `outputs/refs/kaldi_ref.png` first, then each shot's keyframe into `outputs/keyframes/{shot_id}.png`. Only prepends `character_block` when `shot.get("include_character", True)` is `True`, preventing Kaldi from bleeding into landscape, goat, or coffee-ceremony shots.

4. **Shots (`pipeline/shots.py`)**
   For each shot, checks if `video_mode == "wan"` AND `outputs/wan/{shot_id}.mp4` exists; if so, trims and normalizes it to 24 fps 1024×1024. Otherwise, falls back cleanly to a smooth FFmpeg `zoompan` Ken Burns clip (`1.0×` → `1.15×` with gentle sinusoidal pan) at 24 fps, 1024×1024 (`libx264`, `crf 18`, `yuv420p`).

5. **Music (`pipeline/music.py`) & Assembly (`pipeline/assemble.py`)**
   - `music.py` checks for `outputs/music/score.wav`. When absent, it synthesizes an 80-second Ethiopian G-minor pentatonic (**Tizita** scale: G, A, B♭, D, E♭) plucked-krar melody + warm breathy pad underscore at 76 BPM into `outputs/music/temp_track.wav`.
   - `assemble.py` computes each clip's duration as `max(shot.duration_sec, wav_duration + 0.4)`, pads narration, burns centered English subtitles (`subtitle_en`) inside the 9:16 safe area (`h - h*0.15`), appends a 3-second AI disclosure end card (`end_card_text`), ducks music under narration using `asplit=2` + `aformat=sample_rates=44100:channel_layouts=stereo` + `sidechaincompress=threshold=0.02:ratio=6:attack=300:release=1500`, and normalizes loudness with `loudnorm=I=-14:TP=-1:LRA=11`. Exports both `outputs/final_16x9.mp4` (1920×1080) and `outputs/final_9x16.mp4` (1080×1920), or `outputs/radio_cut.mp4` with `--radio-cut`.

---

## Reliability & Reproducibility

- **SHA-256 Input-Hash Cache (`outputs/.cache.json`)**: `pipeline/utils.py` computes `input_hash(*parts)` using SHA-256 over canonicalized JSON. Re-running `python -m pipeline.run` only regenerates a stage or single shot if its inputs (prompt, seed, `include_character`, narration text, TTS style, duration, or generator version) changed or its output file is missing.
- **Exponential-Backoff Retries**: `@retry(max_retries=4, base_delay=..., max_delay=60.0)` with 0–50% random jitter wraps external API calls (`narration.py`, `keyframes.py`), automatically recovering from transient `429 RESOURCE_EXHAUSTED` rate limits.
- **Structured Run Logging (`runs.jsonl`)**: Every generation and FFmpeg assembly step appends a JSON line (`timestamp`, `stage`, `shot_id`, `model`, `params`, `seed`, `latency_sec`, `estimated_cost_usd`, `status`) to `runs.jsonl`.
- **Safe Temp-File Handling**: All FFmpeg concatenation/intermediate files live deterministically under `outputs/tmp/` and are cleaned up with `try / except OSError: pass` to avoid Windows `WinError 32` descriptor locks.
