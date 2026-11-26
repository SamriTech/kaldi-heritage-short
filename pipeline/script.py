"""Validate storyboard and emit a formatted shot summary table."""

from pathlib import Path

from pipeline.validate import validate

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs" / "script_check.txt"


def run() -> None:
    sb = validate()
    project = sb["project"]
    shots = sb["shots"]

    lines: list[str] = []
    lines.append(f"PROJECT : {project['title']}")
    lines.append(f"LANGUAGE: {project['language']}")
    lines.append(f"STYLE   : {project['style_block'][:80]}…")
    lines.append(f"TTS     : {project['tts_style']}")
    lines.append("")

    # Header
    hdr = (
        f"{'#':<8} {'Mode':<10} {'Dur':>5} {'Seed':>6}  "
        f"{'Narration (am)':<50} {'Subtitle (en)'}"
    )
    lines.append(hdr)
    lines.append("─" * len(hdr))

    total_dur = 0.0
    for s in shots:
        nar = s["narration_am"][:47] + "…" if len(s["narration_am"]) > 48 else s["narration_am"]
        sub = s["subtitle_en"].replace("\n", " | ")
        lines.append(
            f"{s['id']:<8} {s['video_mode']:<10} {s['duration_sec']:>5.1f} "
            f"{s['seed']:>6}  {nar:<50} {sub}"
        )
        total_dur += s["duration_sec"]

    lines.append("")
    lines.append(f"TOTAL SHOTS    : {len(shots)}")
    lines.append(f"TOTAL DURATION : {total_dur:.1f}s")
    lines.append(f"END CARD       : {project['end_card_duration_sec']}s")
    lines.append(f"GRAND TOTAL    : {total_dur + project['end_card_duration_sec']:.1f}s")
    lines.append("")
    lines.append("✓ Script check passed")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"✓ Script check → {OUT}")


if __name__ == "__main__":
    run()
