"""Generate per-shot video clips: Ken Burns from keyframe or trim existing Wan output."""

import subprocess
import time
from pathlib import Path

from pipeline.utils import (
    ROOT, check_cache, input_hash, log_run, mark_cached,
)

OUT_DIR = ROOT / "outputs" / "shots"
KF_DIR = ROOT / "outputs" / "keyframes"
WAN_DIR = ROOT / "outputs" / "wan"


def _probe_duration(path: Path) -> float:
    """Get media duration in seconds via ffprobe."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True, text=True,
    )
    return float(result.stdout.strip())


def _kenburns(keyframe: Path, duration: float, out_path: Path) -> None:
    """Create a smooth zoom-pan clip from a still keyframe.

    Uses a slow zoom-in with a slight drift to create a cinematic
    Ken Burns effect.  Output: 24fps, 1024×1024.
    """
    total_frames = int(duration * 24)
    # zoompan: start at 1.0×, end at ~1.15× zoom, panning centre slowly
    zp_filter = (
        f"zoompan=z='1+0.15*in/{total_frames}':"
        f"x='iw/2-(iw/zoom/2)+10*sin(in/{total_frames}*PI)':"
        f"y='ih/2-(ih/zoom/2)+6*cos(in/{total_frames}*PI)':"
        f"d={total_frames}:s=1024x1024:fps=24,"
        f"format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", str(keyframe),
        "-vf", zp_filter,
        "-c:v", "libx264", "-preset", "medium",
        "-crf", "18", "-pix_fmt", "yuv420p",
        "-t", str(duration),
        str(out_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def _trim_wan(wan_path: Path, duration: float, out_path: Path) -> None:
    """Trim & normalize a Wan AI clip to 24fps 1024×1024."""
    cmd = [
        "ffmpeg", "-y",
        "-i", str(wan_path),
        "-t", str(duration),
        "-vf", "scale=1024:1024:force_original_aspect_ratio=increase,"
               "crop=1024:1024,fps=24,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium",
        "-crf", "18", "-an",
        str(out_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def run(storyboard: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for shot in storyboard["shots"]:
        sid = shot["id"]
        dur = shot["duration_sec"]
        mode = shot["video_mode"]
        out_path = OUT_DIR / f"{sid}.mp4"

        # Cache key includes mode, seed, and duration
        h = input_hash(mode, shot["seed"], dur, shot["image_prompt"])
        cache_key = f"shot:{sid}"

        if check_cache(cache_key, h, out_path):
            print(f"  ⊘ {sid} cached")
            continue

        wan_path = WAN_DIR / f"{sid}.mp4"
        kf_path = KF_DIR / f"{sid}.png"

        t0 = time.time()
        if mode == "wan" and wan_path.exists():
            print(f"  ▸ {sid} trimming Wan clip …")
            _trim_wan(wan_path, dur, out_path)
        else:
            if mode == "wan":
                print(f"  ⚠ {sid} Wan file missing — falling back to Ken Burns")
            else:
                print(f"  ▸ {sid} Ken Burns …")
            if not kf_path.exists():
                raise FileNotFoundError(
                    f"Keyframe {kf_path} not found — run keyframes stage first"
                )
            _kenburns(kf_path, dur, out_path)

        latency = time.time() - t0
        mark_cached(cache_key, h)
        log_run(
            stage="shots",
            shot_id=sid,
            model="ffmpeg",
            params={"mode": mode, "duration": dur},
            seed=shot["seed"],
            latency_sec=latency,
            status="ok",
        )
        print(f"  ✓ {sid}.mp4 ({latency:.1f}s)")


if __name__ == "__main__":
    from pipeline.validate import validate

    sb = validate()
    run(sb)
