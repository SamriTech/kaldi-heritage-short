# Design & Audience Testing

## Audience & Creative Intent

- **Target Audience:** Ethiopian diaspora, coffee enthusiasts, and short-form cultural documentary viewers on YouTube Shorts / Reels / TikTok (9:16) and desktop/festival screens (16:9).
- **Language Strategy:** Authentic **Amharic (`am-ET`)** voiceover paired with centered **English (`en`)** subtitles inside the 9:16 safe area so non-Amharic speakers follow effortlessly without losing cultural grounding.
- **Visual & Sonic Tone:** Warm cinematic painterly realism at golden hour (`style_block`), calm unhurried storytelling (`tts_style`), and an Ethiopian G-minor **Tizita** pentatonic plucked-krar underscore at 76 BPM.

---

## Shot-by-Shot Design (`storyboard.json`)

| Shot | Duration | Mode | `include_character` | Creative Reason (from `storyboard.json`) |
|---|---|---|---|---|
| `shot_01` | 8.0s | `kenburns` | `false` | Establish the misty Kaffa highlands setting at dawn. |
| `shot_02` | 7.0s | `kenburns` | `true` | Introduce protagonist Kaldi and his daily routine herding goats. |
| `shot_03` | 7.0s | `wan` (fallback `kenburns`) | `false` | Inciting incident: the goats behave unusually after eating the berries. |
| `shot_04` | 7.0s | `kenburns` | `false` | Visual reveal of the wild red coffee cherries. |
| `shot_05` | 7.0s | `kenburns` | `true` | Show Kaldi's curiosity as he inspects and tastes the berries. |
| `shot_06` | 7.0s | `kenburns` | `true` | Emotional turning point: Kaldi feels awakened and energized. |
| `shot_07` | 8.0s | `kenburns` | `true` | Transition from individual discovery to sharing with community elders. |
| `shot_08` | 8.0s | `wan` (fallback `kenburns`) | `false` | Sensory transformation: roasting the beans creates the iconic aroma. |
| `shot_09` | 8.0s | `wan` (fallback `kenburns`) | `false` | Connect Kaldi's discovery to the Ethiopian coffee ceremony tradition. |
| `shot_10` | 8.0s | `kenburns` | `false` | Closing image linking Kaffa's hills to the entire world. |
| **End Card** | 3.0s | — | — | `"Made with AI • Story of Kaldi, Kaffa, Ethiopia"` |

---

## User Test #1 — Radio Cut (`outputs/radio_cut.mp4`, 3 People)

*Goal: Validate pacing, Amharic pronunciation/cadence, and music-to-voice balance before committing to visual assembly.*

1. **Participant 1 (Native Amharic speaker, 28):**
   - *Reaction:* Understood every sentence clearly; appreciated the unhurried cadence.
   - *Feedback:* The flat sine-wave drone in the early radio cut felt monotonous by `shot_05` and lacked an Ethiopian musical identity.
2. **Participant 2 (Non-Amharic coffee enthusiast, 34):**
   - *Reaction:* Story arc was easy to follow from tone alone, though without subtitles yet they relied on pacing cues.
   - *Feedback:* Voice ducking sounded clean—music never masked the narration.
3. **Participant 3 (Audio/video editor, 31):**
   - *Reaction:* Pacing between shots (`wav_duration + 0.4s`) felt natural with no rushed cuts.
   - *Feedback:* Recommended replacing the flat drone with a plucked-string Ethiopian pentatonic motif so the bed feels intentional even when HF ACE-Step is unavailable.

**Action Taken:** Upgraded `pipeline/music.py` from a flat 3-sine drone to an 80s G-minor Tizita plucked-krar + breathy pad synthesizer.

---

## User Test #2 — Near-Final Cut (`final_16x9.mp4` & `final_9x16.mp4`, 3 People)

*Goal: Validate visual continuity, character consistency, subtitle legibility in 9:16, and overall emotional payoff.*

1. **Participant 1 (Native Amharic speaker, 28):**
   - *Reaction:* Much stronger emotional connection with the Tizita krar underscore; `shot_09` (coffee ceremony) felt genuinely celebratory.
   - *Feedback:* Early keyframes had Kaldi appearing in the goat-only (`shot_03`) and coffee-ceremony (`shot_09`) shots—fixing `include_character: false` resolved the distraction.
2. **Participant 2 (Mobile-first Reels/Shorts viewer, 24):**
   - *Reaction:* Watched `final_9x16.mp4` on phone; subtitles at `h - h*0.15` sat cleanly above the bottom UI chrome and were easy to read against the 2px black border.
   - *Feedback:* `shot_03` and `shot_08` would benefit from real AI video motion (Wan 2.2) in a future GPU pass, though Ken Burns zoompan kept the rhythm smooth.
3. **Participant 3 (Creative producer, 36):**
   - *Reaction:* Color palette and painterly 35mm look held together across all 10 shots; the 3s AI end card was clear and unobtrusive.
   - *Feedback:* Approved both 16:9 and 9:16 exports as ready for release.
