# Failures & Resolutions

Every major blocker encountered during development and how it was diagnosed and fixed.

| # | Blocker | Root Cause | Fix Implemented |
|---|---|---|---|
| 1 | **`400 API_KEY_INVALID` on Gemini TTS** | Initial `.env` contained a placeholder/invalid `GEMINI_API_KEY`. | Replaced with a valid Google AI Studio key in `.env` and documented `.env` setup in `README.md`. |
| 2 | **`429 RESOURCE_EXHAUSTED` on `shot_06` (3 RPM limit)** | Gemini TTS free tier enforces 3 requests/minute; sequential calls hit the limit on `shot_06`. | `@retry(max_retries=4, base_delay=2.0)` with exponential backoff + jitter in `pipeline/utils.py` waited ~40s and succeeded (`runs.jsonl` line 6: `latency_sec: 43.692`). |
| 3 | **FFmpeg `filter_complex` pad & format errors** | `[nar]` was consumed twice (by `sidechaincompress` and `amix`), and mono 24 kHz narration mismatched stereo music. | Added `aformat=sample_rates=44100:channel_layouts=stereo` to both `[nar]` and `[mus]`, and split `[nar]` via `asplit=2[nar1][nar2]` in `pipeline/assemble.py`. |
| 4 | **Windows `WinError 32` temp-file lock** | `tempfile.NamedTemporaryFile(delete=False)` left the file descriptor open on Windows when FFmpeg tried to read/unlink it. | Removed `NamedTemporaryFile`; wrote deterministic concat files under `outputs/tmp/` with standard `open()`/`close()` and `try / except OSError: pass` on cleanup. |
| 5 | **Cloudflare `AiError 5006`** | `@cf/black-forest-labs/flux-1-schnell` rejected `width`, `height`, and `seed` in the JSON request body. | Stripped payload in `pipeline/keyframes.py` to `{"prompt": prompt, "steps": 6}` while keeping `seed` in `input_hash()` so seed edits still bust the cache. |
| 6 | **`character_block` bleeding into non-Kaldi shots** | Prepending `character_block` to every shot forced Kaldi's face/tunic into landscape (`shot_01`), goat (`shot_03`), berry (`shot_04`), and ceremony (`shot_09`) shots. | Added optional `include_character` (default `true`) to `storyboard.schema.json` & `storyboard.json`, set `false` on `shot_01/03/04/08/09/10`, and updated `keyframes.py` + cache hash. |
| 7 | **Wan 2.2 T4 queue constraint** | Hugging Face ZeroGPU / T4 queues for Wan 2.2 I2V timed out or were unavailable for `shot_03`, `shot_08`, and `shot_09`. | `pipeline/shots.py` automatically falls back to smooth FFmpeg `zoompan` Ken Burns clips (`1.0×` → `1.15×`, 24 fps) whenever `outputs/wan/{shot_id}.mp4` is absent. |
| 8 | **HF `ACE-Step-v1.5` ZeroGPU disabled button** | The hosted Hugging Face Space for `ACE-Step-v1.5` had its generate button disabled/queued, blocking `outputs/music/score.wav`. | Upgraded `pipeline/music.py` from a flat drone to an offline 80s G-minor **Tizita** pentatonic plucked-krar + warm breathy pad synthesizer (`outputs/music/temp_track.wav`). |
