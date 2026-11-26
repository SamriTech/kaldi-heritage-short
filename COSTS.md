# Costs, Latencies & Compute Accounting

All latencies below are measured directly from [`runs.jsonl`](runs.jsonl) (48 logged events across narration, keyframes, shots, music, and assembly).

## Measured Latencies by Stage

| Stage | Model / Tool | Runs Logged | Total Measured Latency | Notes |
|---|---|---|---|---|
| **Narration** | `gemini-2.5-flash-preview-tts` | 10 (`shot_01`–`shot_10`) | **85.640 s** | Includes 1 × `429` backoff retry on `shot_06` (`43.692 s`); other 9 shots avg `4.661 s`. Total speech: `55.86 s`. |
| **Keyframes (Pass 1)** | `@cf/black-forest-labs/flux-1-schnell` | 11 (`kaldi_ref` + 10 shots) | **28.340 s** | Avg `2.576 s/image`. |
| **Keyframes (Pass 2)** | `@cf/black-forest-labs/flux-1-schnell` | 10 (`shot_01`–`shot_10`) | **26.531 s** | Re-run after `include_character` & prompt updates; avg `2.653 s/image`. |
| **Shots** | `ffmpeg` (`zoompan` 24 fps) | 10 (`shot_01`–`shot_10`) | **16.175 s** | Local CPU; avg `1.618 s/clip`. |
| **Music (v1)** | `fallback-drone` | 1 | **0.000 s** | Replaced by `tizita-krar-v2`. |
| **Music (v2)** | `tizita-krar-v2` | 1 (80.0 s @ 76 BPM) | **13.038 s** | Pure-Python PCM synthesis on local CPU. |
| **Assemble (Radio)** | `ffmpeg` | 1 (`78.3 s`) | **32.420 s** | Final mix pass (`sidechaincompress` + `loudnorm`). |
| **Assemble (16:9, Pass 1 & 2)** | `ffmpeg` | 2 (`1920×1080`) | **7.004 s** / **7.543 s** | Final mix pass logged; full segment + subtitle encode + mix for both 16:9 and 9:16 took `430.1 s` wall-clock on Pass 2. |
| **Assemble (9:16, Pass 1 & 2)** | `ffmpeg` | 2 (`1080×1920`) | **7.641 s** / **11.652 s** | Final mix pass logged. |

---

## GPU Minutes & Out-of-Pocket Spend

- **Actual out-of-pocket spend:** **\$0.00** (`estimated_cost_usd: 0.0` across all 48 entries in `runs.jsonl`).
  - Gemini TTS ran within the Google AI Studio free tier.
  - Cloudflare Workers AI `flux-1-schnell` ran within the 10,000 free daily neurons allocation.
  - FFmpeg (`shots`, `assemble`) and `tizita-krar-v2` (`music`) ran locally on CPU.
- **Estimated Cloud GPU Minutes Consumed:**
  - `flux-1-schnell` (21 images total across Pass 1 + Pass 2): `54.871 s` ≈ **0.91 GPU-minutes** on Cloudflare inference GPUs.
  - Gemini TTS (10 requests, `55.86 s` output audio): **~0.70 TPU/GPU-minutes** (excluding the 429 sleep wait).
  - Wan 2.2 / ACE-Step 1.5 cloud GPU minutes: **0.00** (ZeroGPU/T4 queues blocked; local CPU fallbacks used instead).

---

## List-Price Equivalent (Commercial API Rates)

If executed on standard pay-as-you-go commercial endpoints without free tiers:

| Resource | Volume | Reference List Rate | List-Price Equivalent |
|---|---|---|---|
| Gemini 2.5 Flash TTS | ~650 Amharic chars / ~56s audio | ~\$0.015 / 1k chars (or ~\$0.01–\$0.02 / min audio) | **~\$0.01 – \$0.02** |
| FLUX.1-schnell (21 images, 1024×1024) | 21 images (11 + 10 re-gen) | ~\$0.003 / megapixel image | **~\$0.063** (or **\$0.033** for a single 11-image clean run) |
| Local CPU FFmpeg + Python Audio | ~8 min local CPU | Negligible (\$0.00) | **\$0.00** |
| **Total List-Price Equivalent** | **All logged runs** | — | **~\$0.07 – \$0.08** (~\$0.05 for a single clean pass) |
