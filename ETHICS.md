# Ethics, Consent & Licensing

## Subject Consent & Likeness Record

- **Historical Legend:** **Kaldi** is a 9th-century Ethiopian folkloric figure from Kaffa. No real living person's likeness, name, or personal story was used.
- **No Voice Cloning:** Narration uses Google's synthetic prebuilt Gemini TTS voice (`Zephyr`), not a cloned voice of any living or deceased individual.
- **No Real-Person Faces:** All imagery (`kaldi_ref.png` and `shot_01`–`shot_10`) was synthetically generated via text-to-image prompts without reference photos of real individuals.

---

## Model & Tool Licenses

| Component | Model / Tool | License | Usage in Pipeline |
|---|---|---|---|
| Narration TTS | Google `gemini-2.5-flash-preview-tts` | Google Gemini API Terms of Service | Synthesizes Amharic (`am-ET`) voiceover per shot |
| Keyframe Images | Black Forest Labs `FLUX.1-schnell` (`@cf/black-forest-labs/flux-1-schnell`) | **Apache 2.0** | Generates `kaldi_ref.png` and 10 keyframes |
| Video Motion (Optional) | Alibaba `Wan 2.2` (I2V) | **Apache 2.0** | Supported in `pipeline/shots.py` via `outputs/wan/` |
| Music Score (Optional) | `ACE-Step 1.5` | **MIT** | Supported in `pipeline/music.py` via `outputs/music/score.wav` |
| Offline Music Fallback | Custom Python PCM Synthesizer (`tizita-krar-v2`) | Repository License | Generates G-minor Tizita krar + pad underscore |
| Video/Audio Assembly | FFmpeg (`libx264`, `aac`, `drawtext`, `loudnorm`) | LGPL / GPL (system binary) | Ken Burns, subtitles, ducking, 16:9 & 9:16 export |

---

## AI Disclosure Plan

- **In-Video End Card:** Both `outputs/final_16x9.mp4` and `outputs/final_9x16.mp4` append a mandatory **3.0-second AI disclosure end card** defined in `storyboard.json`:
  > `"Made with AI • Story of Kaldi, Kaffa, Ethiopia"`
- **Platform Metadata:** Any public upload (YouTube Shorts, Instagram Reels, TikTok) should enable the platform's **"Altered or synthetic content"** disclosure toggle and credit Gemini TTS + FLUX.1 schnell in the description.
