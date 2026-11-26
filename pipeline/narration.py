"""Synthesize Amharic narration per shot using the Gemini TTS API."""

import os
import struct
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from pipeline.utils import (
    ROOT, check_cache, input_hash, log_run, mark_cached, retry,
)

load_dotenv(ROOT / ".env")

OUT_DIR = ROOT / "outputs" / "narration"


def _wav_duration(path: Path) -> float:
    """Return duration in seconds of a PCM WAV file."""
    with open(path, "rb") as f:
        f.read(4)  # RIFF
        f.read(4)  # file size
        f.read(4)  # WAVE
        # Find 'fmt ' chunk
        while True:
            chunk_id = f.read(4)
            chunk_size = struct.unpack("<I", f.read(4))[0]
            if chunk_id == b"fmt ":
                fmt_data = f.read(chunk_size)
                channels = struct.unpack("<H", fmt_data[2:4])[0]
                sample_rate = struct.unpack("<I", fmt_data[4:8])[0]
                bits_per_sample = struct.unpack("<H", fmt_data[14:16])[0]
                break
            else:
                f.seek(chunk_size, 1)
        # Find 'data' chunk
        while True:
            chunk_id = f.read(4)
            if not chunk_id:
                return 0.0
            chunk_size = struct.unpack("<I", f.read(4))[0]
            if chunk_id == b"data":
                bytes_per_sample = bits_per_sample // 8
                num_samples = chunk_size // (channels * bytes_per_sample)
                return num_samples / sample_rate
            else:
                f.seek(chunk_size, 1)


@retry(max_retries=4, base_delay=2.0, retryable=(Exception,))
def _synthesize(client: genai.Client, text: str, tts_style: str, out_path: Path) -> float:
    """Call Gemini TTS and write WAV. Returns audio duration in seconds."""
    response = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=text,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name="Zephyr",
                    )
                )
            ),
        ),
    )

    audio_data = response.candidates[0].content.parts[0].inline_data.data

    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Write as WAV (Gemini returns raw PCM 24kHz 16-bit mono)
    sample_rate = 24000
    channels = 1
    bits = 16
    byte_rate = sample_rate * channels * (bits // 8)
    block_align = channels * (bits // 8)
    data_size = len(audio_data)

    with open(out_path, "wb") as f:
        f.write(b"RIFF")
        f.write(struct.pack("<I", 36 + data_size))
        f.write(b"WAVE")
        f.write(b"fmt ")
        f.write(struct.pack("<I", 16))
        f.write(struct.pack("<H", 1))  # PCM
        f.write(struct.pack("<H", channels))
        f.write(struct.pack("<I", sample_rate))
        f.write(struct.pack("<I", byte_rate))
        f.write(struct.pack("<H", block_align))
        f.write(struct.pack("<H", bits))
        f.write(b"data")
        f.write(struct.pack("<I", data_size))
        f.write(audio_data)

    return _wav_duration(out_path)


def run(storyboard: dict) -> None:
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY not set")

    client = genai.Client(api_key=api_key)
    tts_style = storyboard["project"]["tts_style"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for shot in storyboard["shots"]:
        sid = shot["id"]
        text = shot["narration_am"]
        out_path = OUT_DIR / f"{sid}.wav"

        h = input_hash(text, tts_style)
        cache_key = f"narration:{sid}"

        if check_cache(cache_key, h, out_path):
            dur = _wav_duration(out_path)
            print(f"  ⊘ {sid} cached ({dur:.1f}s)")
            continue

        print(f"  ▸ {sid} synthesizing …")
        t0 = time.time()
        audio_dur = _synthesize(client, text, tts_style, out_path)
        latency = time.time() - t0

        mark_cached(cache_key, h)
        log_run(
            stage="narration",
            shot_id=sid,
            model="gemini-2.5-flash-preview-tts",
            params={"tts_style": tts_style},
            latency_sec=latency,
            estimated_cost_usd=0.0,
            status="ok",
            audio_duration_sec=round(audio_dur, 2),
        )
        print(f"  ✓ {sid} → {out_path.name} ({audio_dur:.1f}s, {latency:.1f}s)")


if __name__ == "__main__":
    from pipeline.validate import validate

    sb = validate()
    run(sb)
