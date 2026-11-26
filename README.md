# Kaldi Heritage Short — AI Film Pipeline

An end-to-end, reproducible Python + FFmpeg pipeline that turns a declarative [`storyboard.json`](storyboard.json) into an Amharic-narrated, English-subtitled 78.3-second short film (*The Discovery of Coffee: Kaldi of Kaffa*), exported in both **16:9** (`outputs/final_16x9.mp4`) and **9:16** (`outputs/final_9x16.mp4`), plus an offline **radio cut** (`outputs/radio_cut.mp4`).

> **Project Report:** Read the full post-mortem and audience evaluation in [**REPORT.md**](REPORT.md).

---

## Quick Start (One-Command Run)

```bash
# 1. Install Python dependencies (requires FFmpeg on PATH)
pip install -r requirements.txt

# 2. Configure API keys in .env
cp .env.example .env   # or create .env with the keys below

# 3. Run the entire pipeline (validates, generates audio/images/clips/music, assembles 16:9 + 9:16)
python -m pipeline.run
```

Other handy commands:
- **Radio cut only** (black screen + Amharic narration + Tizita underscore): `python -m pipeline.run --radio-cut` (or `make radio`)
- **Single stage**: `python -m pipeline.run --stage <script|narration|keyframes|shots|music|assemble>`
- **Validate storyboard only**: `python -m pipeline.validate`

---

## `.env` Setup

Create a `.env` file in the repository root with:

```env
GEMINI_API_KEY=your_google_ai_studio_key
CLOUDFLARE_ACCOUNT_ID=your_cloudflare_account_id
CLOUDFLARE_API_TOKEN=your_cloudflare_workers_ai_token
```

- `GEMINI_API_KEY`: Used by `pipeline/narration.py` (`gemini-2.5-flash-preview-tts`, voice `Zephyr`) to synthesize Amharic (`am-ET`) narration.
- `CLOUDFLARE_ACCOUNT_ID` & `CLOUDFLARE_API_TOKEN`: Used by `pipeline/keyframes.py` (`@cf/black-forest-labs/flux-1-schnell`) to generate the Kaldi reference sheet and 10 per-shot keyframes.

---

## Cost Summary

- **Actual out-of-pocket spend:** **\$0.00** (all API calls ran on free tiers: Google AI Studio Gemini TTS free tier, Cloudflare Workers AI free daily neurons, and local CPU FFmpeg + pure-Python Tizita synthesizer).
- **List-price equivalent:** **~\$0.05 – \$0.08** per full 10-shot run (see [COSTS.md](COSTS.md) for the itemized breakdown from `runs.jsonl`).

---

## Documentation Index

| Document | Contents |
|---|---|
| [REPORT.md](REPORT.md) | Candid final report: goals, audience takeaways, hardest problem, practices, ceiling work, next steps |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 5-stage pipeline design, schema validation, SHA-256 caching, retries, and fallbacks |
| [DESIGN.md](DESIGN.md) | Audience, creative intent, shot-by-shot rationale, and User Tests #1 & #2 |
| [EXPERIMENTS.md](EXPERIMENTS.md) | 10 Hypothesis → Change → Result entries tied to `runs.jsonl` |
| [FAILURES.md](FAILURES.md) | Real blockers encountered and how each was resolved |
| [COSTS.md](COSTS.md) | Measured latencies from `runs.jsonl`, GPU minutes, and list-price equivalents |
| [ETHICS.md](ETHICS.md) | Consent record, synthetic voice disclosure, model licenses, and AI end-card plan |
