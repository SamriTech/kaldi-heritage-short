"""Ensure a music track exists for assembly.

Checks for outputs/music/score.wav first. If absent, synthesizes an 80-second
gentle Ethiopian G-minor pentatonic (Tizita-scale) plucked-krar melody + warm
breathy pad underscore into outputs/music/temp_track.wav so --radio-cut and
full assembly always work offline.
"""

import math
import struct
import time
from pathlib import Path

from pipeline.utils import ROOT, check_cache, input_hash, log_run, mark_cached

MUSIC_DIR = ROOT / "outputs" / "music"
SCORE = MUSIC_DIR / "score.wav"
TEMP_TRACK = MUSIC_DIR / "temp_track.wav"
GENERATOR_VERSION = "tizita-krar-v2"

# Ethiopian G-minor Tizita pentatonic scale (G, A, Bb, D, Eb) across octaves
TIZITA_HZ = {
    "G2": 98.00,
    "D3": 146.83,
    "G3": 196.00,
    "A3": 220.00,
    "Bb3": 233.08,
    "D4": 293.66,
    "Eb4": 311.13,
    "G4": 392.00,
    "A4": 440.00,
    "Bb4": 466.16,
    "D5": 587.33,
}

# 16-beat contemplative krar motif at 76 BPM (rests represented as None)
KRAR_PATTERN = [
    ("G3", 0.9), ("D4", 0.65), ("Bb3", 0.75), ("A3", 0.6),
    ("G3", 0.8), ("Eb4", 0.7), ("D4", 0.85), (None, 0.0),
    ("G4", 0.75), ("D4", 0.65), ("Eb4", 0.7), ("D4", 0.6),
    ("Bb3", 0.8), ("A3", 0.65), ("G3", 0.9), (None, 0.0),
]

BASS_PATTERN = [
    ("G2", 0.75), (None, 0.0), (None, 0.0), (None, 0.0),
    ("D3", 0.60), (None, 0.0), (None, 0.0), (None, 0.0),
    ("G2", 0.70), (None, 0.0), (None, 0.0), (None, 0.0),
    ("D3", 0.55), (None, 0.0), ("G2", 0.50), (None, 0.0),
]


def _generate_tizita_krar(out_path: Path, duration_sec: float = 80.0, bpm: int = 76) -> None:
    """Synthesize an 80s G-minor Tizita plucked-krar + warm breathy pad WAV."""
    sample_rate = 44100
    channels = 1
    bits = 16
    num_samples = int(sample_rate * duration_sec)
    two_pi = 2.0 * math.pi
    beat_sec = 60.0 / bpm

    # Precompute plucked note events: (start_sample, freq, velocity, decay_rate)
    events: list[tuple[int, float, float, float]] = []
    total_beats = int(duration_sec / beat_sec) + 1
    for b in range(total_beats):
        start_sample = int(b * beat_sec * sample_rate)
        note, vel = KRAR_PATTERN[b % len(KRAR_PATTERN)]
        if note is not None:
            events.append((start_sample, TIZITA_HZ[note], vel, 3.4))
        b_note, b_vel = BASS_PATTERN[b % len(BASS_PATTERN)]
        if b_note is not None:
            events.append((start_sample, TIZITA_HZ[b_note], b_vel, 2.0))

    # Accumulate into float buffer, then normalize/pack to 16-bit PCM
    buf = [0.0] * num_samples
    sin = math.sin
    exp = math.exp

    # 1. Warm breathy pad underscore (G3 + Bb3 + D4 + subtle washint-like G4 breath)
    pad_freqs = (
        (196.00, 0.45),
        (233.08, 0.30),
        (293.66, 0.25),
        (392.00, 0.10),
    )
    for i in range(num_samples):
        t = i / sample_rate
        # Smooth 2.5s fade-in / fade-out
        env = 1.0
        if t < 2.5:
            env = t / 2.5
        elif t > duration_sec - 2.5:
            env = max(0.0, (duration_sec - t) / 2.5)
        breath = 0.82 + 0.18 * sin(two_pi * 0.16 * t)
        pad = 0.0
        for freq, amp in pad_freqs:
            pad += amp * sin(two_pi * freq * t)
        buf[i] = pad * 0.18 * breath * env

    # 2. Plucked krar notes (fundamental + 2nd/3rd/4th harmonics with fast attack & exp decay)
    max_note_samples = int(2.2 * sample_rate)
    attack_samples = int(0.006 * sample_rate)
    for start, freq, vel, decay in events:
        end = min(num_samples, start + max_note_samples)
        w1 = two_pi * freq / sample_rate
        w2 = w1 * 2.0
        w3 = w1 * 3.0
        w4 = w1 * 4.0
        amp = 0.32 * vel
        for idx in range(start, end):
            age_samples = idx - start
            age = age_samples / sample_rate
            if age_samples < attack_samples:
                env = age_samples / attack_samples
            else:
                env = exp(-decay * age)
            bright = exp(-8.0 * age)
            pluck = (
                sin(w1 * age_samples)
                + 0.45 * bright * sin(w2 * age_samples)
                + 0.22 * bright * sin(w3 * age_samples)
                + 0.10 * bright * sin(w4 * age_samples)
            )
            buf[idx] += amp * env * pluck

    # 3. Pack to 16-bit PCM WAV with gentle headroom
    samples = bytearray(num_samples * 2)
    scale = 12000.0
    for i, val in enumerate(buf):
        t = i / sample_rate
        if t < 2.0:
            val *= t / 2.0
        elif t > duration_sec - 2.5:
            val *= max(0.0, (duration_sec - t) / 2.5)
        s = int(val * scale)
        if s > 32767:
            s = 32767
        elif s < -32768:
            s = -32768
        struct.pack_into("<h", samples, i * 2, s)

    byte_rate = sample_rate * channels * (bits // 8)
    block_align = channels * (bits // 8)
    data_size = len(samples)

    out_path.parent.mkdir(parents=True, exist_ok=True)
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
        f.write(bytes(samples))


def get_music_path(duration_sec: float = 80.0, bpm: int = 76) -> Path:
    """Return score.wav if present, otherwise synthesize/return Tizita temp_track.wav."""
    if SCORE.exists():
        return SCORE

    cache_key = "music:temp_track"
    h = input_hash(GENERATOR_VERSION, duration_sec, bpm, "G minor")
    if check_cache(cache_key, h, TEMP_TRACK):
        return TEMP_TRACK

    # Delete any old flat temp_track.wav before synthesizing the Tizita score
    if TEMP_TRACK.exists():
        TEMP_TRACK.unlink(missing_ok=True)

    print("  ▸ Synthesizing 80s G-minor Tizita plucked-krar + pad underscore …")
    t0 = time.time()
    _generate_tizita_krar(TEMP_TRACK, duration_sec=duration_sec, bpm=bpm)
    latency = time.time() - t0
    mark_cached(cache_key, h)
    log_run(
        stage="music",
        model=GENERATOR_VERSION,
        params={"duration": duration_sec, "bpm": bpm, "scale": "G minor Tizita"},
        latency_sec=latency,
        status="ok",
    )
    print(f"  ✓ Tizita krar underscore → {TEMP_TRACK.name} ({latency:.1f}s)")
    return TEMP_TRACK


def run(storyboard: dict | None = None) -> Path:
    dur = 80.0
    bpm = 76
    if storyboard and "music" in storyboard:
        dur = float(storyboard["music"].get("duration_sec", 80.0))
        bpm = int(storyboard["music"].get("bpm", 76))
    music = get_music_path(duration_sec=dur, bpm=bpm)
    print(f"  ✓ Music ready → {music.name}")
    return music


if __name__ == "__main__":
    run()
