"""Assemble final videos: radio-cut and full film in 16:9 + 9:16."""

import struct
import subprocess
import time
from pathlib import Path

from pipeline.music import get_music_path
from pipeline.utils import ROOT, log_run


def _ffrun(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    """Run an FFmpeg command; on failure print stderr before re-raising."""
    try:
        return subprocess.run(cmd, check=True, capture_output=True, **kwargs)
    except subprocess.CalledProcessError as e:
        print(f"  ✗ FFmpeg failed (exit {e.returncode}):")
        print(e.stderr.decode(errors="ignore"))
        raise

OUT = ROOT / "outputs"
SHOTS_DIR = OUT / "shots"
NAR_DIR = OUT / "narration"


def _wav_duration(path: Path) -> float:
    """Return duration in seconds of a PCM WAV file."""
    with open(path, "rb") as f:
        f.read(4)  # RIFF
        f.read(4)  # file size
        f.read(4)  # WAVE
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


def _shot_duration(shot: dict) -> float:
    """Compute clip duration: max(shot.duration_sec, wav_duration + 0.4)."""
    wav = NAR_DIR / f"{shot['id']}.wav"
    wav_dur = _wav_duration(wav) if wav.exists() else 0.0
    return max(shot["duration_sec"], wav_dur + 0.4)


def _escape_subtitle(text: str) -> str:
    """Escape text for FFmpeg drawtext filter."""
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("\n", "\\n")
    )


def radio_cut(storyboard: dict) -> None:
    """Build radio cut: black screen + narration + music."""
    print("═══ RADIO CUT ═══")
    music_path = get_music_path()
    shots = storyboard["shots"]

    # Compute total duration
    total = sum(_shot_duration(s) for s in shots)
    total += storyboard["project"]["end_card_duration_sec"]

    # Build concat list of narration with correct timing
    nar_parts: list[str] = []
    offset = 0.0
    for shot in shots:
        wav = NAR_DIR / f"{shot['id']}.wav"
        dur = _shot_duration(shot)
        if wav.exists():
            nar_parts.append(f"file '{wav}'")
        offset += dur

    # Concat file lives in outputs/tmp/ (deterministic, no leaked fd)
    tmp_dir = OUT / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    concat_path = tmp_dir / "radio_concat.txt"

    # Build individual narration segments with silence padding
    segment_files: list[Path] = []
    for shot in shots:
        wav = NAR_DIR / f"{shot['id']}.wav"
        dur = _shot_duration(shot)
        seg_path = OUT / "tmp" / f"seg_{shot['id']}.wav"
        seg_path.parent.mkdir(parents=True, exist_ok=True)

        if wav.exists():
            # Pad narration to fill the shot duration
            _ffrun([
                "ffmpeg", "-y",
                "-i", str(wav),
                "-af", f"apad=whole_dur={dur}",
                "-ar", "24000", "-ac", "1",
                str(seg_path),
            ])
        else:
            # Generate silence
            _ffrun([
                "ffmpeg", "-y",
                "-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono",
                "-t", str(dur),
                str(seg_path),
            ])
        segment_files.append(seg_path)

    # Add end card silence
    end_seg = OUT / "tmp" / "seg_endcard.wav"
    _ffrun([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
        "-t", str(storyboard["project"]["end_card_duration_sec"]),
        str(end_seg),
    ])
    segment_files.append(end_seg)

    # Write concat file
    with open(concat_path, "w", encoding="utf-8") as f:
        for seg in segment_files:
            f.write(f"file '{seg}'\n")

    # Concatenate all narration segments
    full_nar = OUT / "tmp" / "full_narration.wav"
    _ffrun([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_path),
        "-c", "copy",
        str(full_nar),
    ])

    # Final mix: black video + narration + ducked music
    out_path = OUT / "radio_cut.mp4"
    t0 = time.time()
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=c=black:s=1920x1080:d={total}:r=24",
        "-i", str(full_nar),
        "-i", str(music_path),
        "-filter_complex",
        (
            "[1:a]aformat=sample_rates=44100:channel_layouts=stereo[nar];"
            "[2:a]atrim=0:" + str(total) + ",asetpts=PTS-STARTPTS,"
            "aformat=sample_rates=44100:channel_layouts=stereo[mus];"
            "[nar]asplit=2[nar1][nar2];"
            "[mus][nar1]sidechaincompress=threshold=0.02:ratio=6:attack=300:release=1500[ducked];"
            "[nar2][ducked]amix=inputs=2:duration=first:weights=1 0.3[mix];"
            "[mix]loudnorm=I=-14:TP=-1:LRA=11[out]"
        ),
        "-map", "0:v",
        "-map", "[out]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        str(out_path),
    ]
    _ffrun(cmd)
    latency = time.time() - t0

    log_run(
        stage="assemble-radio",
        model="ffmpeg",
        params={"total_duration": round(total, 1)},
        latency_sec=latency,
        status="ok",
    )
    print(f"  ✓ Radio cut → {out_path} ({latency:.1f}s)")

    # Cleanup temp
    for seg in segment_files:
        try:
            seg.unlink(missing_ok=True)
        except OSError:
            pass
    for tmp_path in (end_seg, full_nar, concat_path):
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass


def _build_film(storyboard: dict, aspect: str) -> None:
    """Build full film assembly for a given aspect ratio.

    aspect: '16x9' → 1920×1080 or '9x16' → 1080×1920
    """
    if aspect == "16x9":
        w, h = 1920, 1080
        out_name = "final_16x9.mp4"
    else:
        w, h = 1080, 1920
        out_name = "final_9x16.mp4"

    print(f"\n═══ FULL ASSEMBLY ({aspect}) ═══")
    music_path = get_music_path()
    shots = storyboard["shots"]
    project = storyboard["project"]

    # Build per-shot segments with video + narration
    concat_entries: list[str] = []
    tmp_dir = OUT / "tmp" / aspect
    tmp_dir.mkdir(parents=True, exist_ok=True)

    for shot in shots:
        sid = shot["id"]
        dur = _shot_duration(shot)
        video = SHOTS_DIR / f"{sid}.mp4"
        wav = NAR_DIR / f"{sid}.wav"
        subtitle = shot["subtitle_en"]
        seg_path = tmp_dir / f"{sid}.mp4"

        if not video.exists():
            raise FileNotFoundError(f"Shot video {video} not found — run shots stage first")

        # Build filter: scale/crop to target, add subtitle
        escaped_sub = _escape_subtitle(subtitle)

        # Subtitle positioning: for 9:16 keep inside safe area (centered, lower third)
        if aspect == "9x16":
            sub_y = f"h-h*0.15"
            fontsize = 28
        else:
            sub_y = f"h-h*0.12"
            fontsize = 32

        vf = (
            f"scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},"
            f"fps=24,"
            f"drawtext=text='{escaped_sub}':"
            f"fontsize={fontsize}:fontcolor=white:"
            f"borderw=2:bordercolor=black:"
            f"x=(w-text_w)/2:y={sub_y}:"
            f"line_spacing=8"
        )

        cmd = ["ffmpeg", "-y", "-i", str(video)]

        if wav.exists():
            cmd += ["-i", str(wav)]
            cmd += [
                "-filter_complex",
                f"[0:v]{vf}[v];[1:a]apad=whole_dur={dur}[a]",
                "-map", "[v]", "-map", "[a]",
            ]
        else:
            cmd += ["-vf", vf, "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono"]
            cmd += ["-map", "0:v", "-map", "1:a"]

        cmd += [
            "-t", str(dur),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-c:a", "aac", "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            str(seg_path),
        ]
        _ffrun(cmd)
        concat_entries.append(f"file '{seg_path}'")

    # End card
    end_dur = project["end_card_duration_sec"]
    end_text = _escape_subtitle(project["end_card_text"])
    endcard_path = tmp_dir / "endcard.mp4"

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=c=black:s={w}x{h}:d={end_dur}:r=24",
        "-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono",
        "-vf",
        (
            f"drawtext=text='{end_text}':"
            f"fontsize=36:fontcolor=white:"
            f"x=(w-text_w)/2:y=(h-text_h)/2"
        ),
        "-t", str(end_dur),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        str(endcard_path),
    ]
    _ffrun(cmd)
    concat_entries.append(f"file '{endcard_path}'")

    # Concat all segments
    concat_file = tmp_dir / "concat.txt"
    concat_file.write_text("\n".join(concat_entries), encoding="utf-8")

    concat_raw = tmp_dir / "concat_raw.mp4"
    _ffrun([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy",
        str(concat_raw),
    ])

    # Final pass: mix in ducked music + loudnorm
    total_dur = sum(_shot_duration(s) for s in shots) + end_dur
    out_path = OUT / out_name
    t0 = time.time()

    cmd = [
        "ffmpeg", "-y",
        "-i", str(concat_raw),
        "-i", str(music_path),
        "-filter_complex",
        (
            "[0:a]aformat=sample_rates=44100:channel_layouts=stereo[nar];"
            "[1:a]atrim=0:" + str(total_dur) + ",asetpts=PTS-STARTPTS,"
            "aformat=sample_rates=44100:channel_layouts=stereo[mus];"
            "[nar]asplit=2[nar1][nar2];"
            "[mus][nar1]sidechaincompress=threshold=0.02:ratio=6:attack=300:release=1500[ducked];"
            "[nar2][ducked]amix=inputs=2:duration=first:weights=1 0.3[mix];"
            "[mix]loudnorm=I=-14:TP=-1:LRA=11[out]"
        ),
        "-map", "0:v",
        "-map", "[out]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        str(out_path),
    ]
    _ffrun(cmd)
    latency = time.time() - t0

    log_run(
        stage=f"assemble-{aspect}",
        model="ffmpeg",
        params={"total_duration": round(total_dur, 1), "resolution": f"{w}x{h}"},
        latency_sec=latency,
        status="ok",
    )
    print(f"  ✓ {out_name} → {out_path} ({latency:.1f}s)")

    # Cleanup segment temps (keep finals)
    for shot in shots:
        try:
            (tmp_dir / f"{shot['id']}.mp4").unlink(missing_ok=True)
        except OSError:
            pass
    for tmp_path in (endcard_path, concat_raw, concat_file):
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass


def full_assembly(storyboard: dict) -> None:
    """Build both 16:9 and 9:16 final outputs."""
    _build_film(storyboard, "16x9")
    _build_film(storyboard, "9x16")


def run(storyboard: dict, radio: bool = False) -> None:
    if radio:
        radio_cut(storyboard)
    else:
        full_assembly(storyboard)


if __name__ == "__main__":
    import sys
    from pipeline.validate import validate

    sb = validate()
    if "--radio-cut" in sys.argv:
        radio_cut(sb)
    else:
        full_assembly(sb)
