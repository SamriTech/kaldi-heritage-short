# Final Project Report — Kaldi Heritage Short

## 1. What We Set Out to Make

We set out to build a reproducible, end-to-end AI short-film pipeline that transforms a single declarative [`storyboard.json`](storyboard.json) into a ~78-second cultural micro-documentary: *The Discovery of Coffee: Kaldi of Kaffa*. The film pairs **Amharic (`am-ET`) narration** with **centered English subtitles**, warm painterly Ethiopian highland visuals, and an Ethiopian underscore, exported simultaneously for desktop (**16:9**, 1920×1080) and mobile (**9:16**, 1080×1920) alongside an audio-first **radio cut**.

---

## 2. What We Learned from Audience Tests

- **User Test #1 (Radio Cut, 3 participants):** Testing audio before visuals paid off immediately. Native Amharic feedback confirmed the `Zephyr` TTS pacing and `wav_duration + 0.4s` breathing room felt natural, while all three listeners flagged that the initial flat 3-sine drone felt monotonous and lacked Ethiopian musical character—directly motivating the Tizita krar upgrade.
- **User Test #2 (Near-Final 16:9 & 9:16 Cuts, 3 participants):** Viewers praised the warm golden-hour palette and 9:16 subtitle legibility (`h - h*0.15` safe area). Early keyframes had Kaldi's character description bleeding into non-Kaldi scenes (`shot_03` goats, `shot_09` coffee ceremony); adding `include_character: false` fixed visual storytelling clarity. Mobile viewers noted that real I2V motion on `shot_03` and `shot_08` would elevate the film further when GPU queues allow.

---

## 3. Hardest Problem & Solution

The hardest engineering problem was **Windows + FFmpeg filtergraph & file-lock fragility** during multi-stream audio/video assembly:
1. FFmpeg rejected our initial `filter_complex` because `[nar]` was consumed twice (by both `sidechaincompress` and `amix`) and because 24 kHz mono narration clashed with stereo music. We solved this by normalizing both streams with `aformat=sample_rates=44100:channel_layouts=stereo` and splitting narration with `asplit=2[nar1][nar2]`.
2. `tempfile.NamedTemporaryFile` triggered `WinError 32` on Windows when FFmpeg tried to read/unlink the open descriptor. Replacing it with deterministic paths under `outputs/tmp/` and `try / except OSError: pass` cleanup made assembly rock-solid.

---

## 4. One Suggested Practice That Beat Instinct — and One That Didn't

- **Beat instinct:** **Building the `--radio-cut` first and caching every stage by SHA-256 input hash (`outputs/.cache.json`).** My instinct was to rush straight to full video assembly, but the radio cut surfaced our music problem in 32 seconds, and per-shot SHA-256 caching meant iterating on `include_character` or `music.py` never re-paid Gemini TTS rate-limit penalties.
- **Didn't beat instinct:** **Relying on hosted ZeroGPU Spaces (Wan 2.2 I2V and ACE-Step 1.5) in the critical path.** In practice, T4 queue limits and disabled Space buttons blocked external video/music generation. Keeping local deterministic fallbacks (Ken Burns `zoompan` and pure-Python Tizita krar synthesis) in the pipeline was what actually guaranteed a working, reproducible build.

---

## 5. Ceiling Work (What Pushing Quality Looks Like)

Even with cloud video/music Spaces unavailable, we refused to ship a bare placeholder:
- Replaced the flat drone with an **80-second G-minor Tizita pentatonic (G, A, B♭, D, E♭) plucked-krar + breathy pad** synthesizer (`tizita-krar-v2`, 76 BPM) tuned to `storyboard.json`.
- Built **automatic aspect-aware framing and safe-area subtitling** for both 16:9 and 9:16 with EBU R128 loudness normalization (`I=-14:TP=-1:LRA=11`) and sidechain music ducking.
- Added schema-enforced `include_character` control so protagonist continuity (`kaldi_ref.png` + `character_block`) never pollutes environment or ceremony shots.

---

## 6. What We'd Build Next

1. **Batch Wan 2.2 I2V integration** for `shot_03` (dancing goats), `shot_08` (roasting smoke), and `shot_09` (pouring jebena) via a dedicated GPU endpoint or local ComfyUI worker, dropping clips straight into `outputs/wan/{shot_id}.mp4`.
2. **Real acoustic krar & washint score** via `ACE-Step 1.5` (or a local audio-gen worker) dropped into `outputs/music/score.wav`—the pipeline will pick it up automatically without code changes.
3. **Bilingual/Amharic subtitle toggle** using a Ge'ez-capable font (`NotoSansEthiopic`) in FFmpeg `drawtext` for native-script accessibility.
