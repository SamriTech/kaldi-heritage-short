# Experiments Log

10 structured **Hypothesis → Change → Result** iterations grounded in `runs.jsonl` and pipeline development.

1. **Radio Cut Before Visuals**
   - *Hypothesis:* Locking Amharic narration pacing and music ducking in an audio-first `radio_cut.mp4` before generating video clips will catch timing/cadence issues cheaply.
   - *Change:* Implemented `--radio-cut` in `pipeline/assemble.py` + `make radio`.
   - *Result:* Produced `outputs/radio_cut.mp4` (`78.3 s`, `32.42 s` mix) and immediately revealed that the flat 3-sine drone lacked Ethiopian character during User Test #1.

2. **Exponential-Backoff Retry for Gemini TTS 3-RPM Limit**
   - *Hypothesis:* Adding jittered exponential backoff (`@retry`) will recover automatically from Google AI Studio's 3-RPM `429 RESOURCE_EXHAUSTED` quota on sequential 10-shot runs.
   - *Change:* Wrapped `_synthesize()` in `@retry(max_retries=4, base_delay=2.0)` in `pipeline/narration.py`.
   - *Result:* `shot_06` hit `429` (`runs.jsonl` line 6), slept through backoff (`latency_sec: 43.692`), and completed all 10 shots (`55.86 s` total speech) in a single unattended run.

3. **Audio-Driven Shot Duration (`max(duration_sec, wav_duration + 0.4)`)**
   - *Hypothesis:* Clamping shot durations strictly to `storyboard.json` would truncate slower Amharic sentences, whereas `max(shot.duration_sec, wav_duration + 0.4)` guarantees breathing room.
   - *Change:* Added `_shot_duration()` in `pipeline/assemble.py`.
   - *Result:* Total film duration expanded cleanly from `78.0 s` (`75.0 s` + `3.0 s` end card) to `78.3 s` with zero clipped narration syllables.

4. **Minimal Cloudflare FLUX.1-schnell Payload**
   - *Hypothesis:* Removing `width`, `height`, and `seed` from the Cloudflare JSON body will eliminate `AiError 5006` schema rejections while preserving cache invalidation via `input_hash(prompt, seed)`.
   - *Change:* Updated `_generate_image()` payload in `pipeline/keyframes.py` to `{"prompt": prompt, "steps": 6}`.
   - *Result:* All 11 Pass-1 images (`kaldi_ref` + `shot_01..10`) succeeded in `28.340 s` total (`2.58 s/img`).

5. **Per-Shot `include_character` Flag**
   - *Hypothesis:* Suppressing `character_block` on non-Kaldi shots (`shot_01`, `shot_03`, `shot_04`, `shot_08`, `shot_09`, `shot_10`) will stop Kaldi from appearing in goat-only, berry close-up, and ceremony scenes.
   - *Change:* Added `include_character` (default `true`) to `storyboard.schema.json`, `storyboard.json`, and `keyframes.py` (including it in `input_hash()`).
   - *Result:* Re-generated 10 shots in `26.531 s` (`runs.jsonl` lines 24–33); `shot_03` rendered goats without Kaldi and `shot_09` rendered the full community coffee ceremony.

6. **FFmpeg `asplit=2` + `aformat` Stereo Filtergraph**
   - *Hypothesis:* Normalizing both narration and music to stereo 44.1 kHz (`aformat=sample_rates=44100:channel_layouts=stereo`) and splitting `[nar]` with `asplit=2[nar1][nar2]` will fix FFmpeg's filtergraph pad consumption error.
   - *Change:* Updated `filter_complex` in both `radio_cut()` and `_build_film()` in `pipeline/assemble.py`.
   - *Result:* Sidechain ducking (`threshold=0.02:ratio=6:attack=300:release=1500`) and EBU R128 `loudnorm=I=-14:TP=-1:LRA=11` succeeded cleanly on `radio_cut.mp4`, `final_16x9.mp4`, and `final_9x16.mp4`.

7. **Deterministic `outputs/tmp/` Paths Instead of `NamedTemporaryFile`**
   - *Hypothesis:* Replacing `tempfile.NamedTemporaryFile` with deterministic paths under `outputs/tmp/` and `try/except OSError: pass` cleanup will eliminate Windows `WinError 32` file-lock crashes.
   - *Change:* Removed `tempfile` from `pipeline/assemble.py` and wrote `outputs/tmp/radio_concat.txt` with normal `open()`/`close()`.
   - *Result:* Zero file-lock errors across all subsequent Windows assembly runs.

8. **Ken Burns Zoompan Fallback for Wan 2.2 Shots**
   - *Hypothesis:* When `outputs/wan/{shot_id}.mp4` is unavailable due to T4 queue limits, a 24 fps `zoompan` (`1.0×` → `1.15×` with gentle sinusoidal pan) preserves visual momentum.
   - *Change:* Implemented `_kenburns()` fallback in `pipeline/shots.py`.
   - *Result:* Rendered all 10 shots in `16.175 s` (`1.62 s/clip`, `runs.jsonl` lines 34–43) with smooth motion and zero pipeline blockage.

9. **9:16 Safe-Area Subtitle Placement**
   - *Hypothesis:* Placing centered English subtitles at `h - h*0.15` (`fontsize=28`, 2px black border) in `9:16` will keep text legible above mobile Shorts/Reels bottom UI chrome.
   - *Change:* Configured aspect-specific `sub_y` and `fontsize` in `_build_film()`.
   - *Result:* Confirmed readable in User Test #2 (`final_9x16.mp4`) without clipping or overlapping UI zones.

10. **Ethiopian G-Minor Tizita Plucked-Krar Synthesizer (`tizita-krar-v2`)**
    - *Hypothesis:* Replacing the flat 3-sine drone with a 76 BPM G-minor Tizita pentatonic (G, A, B♭, D, E♭) plucked-krar melody + breathy pad will give the film authentic Ethiopian musical warmth offline.
    - *Change:* Upgraded `pipeline/music.py` with harmonic pluck synthesis and `input_hash` cache versioning (`tizita-krar-v2`).
    - *Result:* Synthesized `outputs/music/temp_track.wav` in `13.038 s` (`runs.jsonl` line 46) and rebuilt both `final_16x9.mp4` (`7.543 s` mix) and `final_9x16.mp4` (`11.652 s` mix).
