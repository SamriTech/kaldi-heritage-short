"""Main pipeline runner.

Usage:
    python -m pipeline.run                   # full pipeline
    python -m pipeline.run --radio-cut       # radio cut only
    python -m pipeline.run --stage script    # single stage
"""

import argparse
import sys
import time

from dotenv import load_dotenv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

from pipeline.validate import validate
from pipeline import script, narration, keyframes, shots, music, assemble


STAGES_FULL = ["script", "narration", "keyframes", "shots", "music", "assemble"]
STAGES_RADIO = ["script", "narration", "music", "assemble-radio"]


def run_stage(name: str, storyboard: dict) -> None:
    """Run a single named stage."""
    t0 = time.time()
    print(f"\n{'━' * 60}")
    print(f"  STAGE: {name}")
    print(f"{'━' * 60}")

    if name == "script":
        script.run()
    elif name == "narration":
        narration.run(storyboard)
    elif name == "keyframes":
        keyframes.run(storyboard)
    elif name == "shots":
        shots.run(storyboard)
    elif name == "music":
        music.run(storyboard)
    elif name == "assemble":
        assemble.full_assembly(storyboard)
    elif name == "assemble-radio":
        assemble.radio_cut(storyboard)
    else:
        print(f"  ✗ Unknown stage: {name}")
        sys.exit(1)

    elapsed = time.time() - t0
    print(f"  ⏱  {name} completed in {elapsed:.1f}s")


def main() -> None:
    parser = argparse.ArgumentParser(description="Kaldi Heritage Short — Pipeline Runner")
    parser.add_argument(
        "--radio-cut", action="store_true",
        help="Build radio cut only (black screen + narration + music)",
    )
    parser.add_argument(
        "--stage", type=str, default=None,
        help=f"Run a single stage: {', '.join(STAGES_FULL)}",
    )
    args = parser.parse_args()

    print("╔══════════════════════════════════════════════════════════╗")
    print("║   Kaldi Heritage Short — AI Pipeline                    ║")
    print("╚══════════════════════════════════════════════════════════╝")

    storyboard = validate()
    print(f"✓ Storyboard validated — {len(storyboard['shots'])} shots")

    if args.stage:
        run_stage(args.stage, storyboard)
    elif args.radio_cut:
        for stage in STAGES_RADIO:
            run_stage(stage, storyboard)
    else:
        for stage in STAGES_FULL:
            run_stage(stage, storyboard)

    print("\n✓ Pipeline complete.")


if __name__ == "__main__":
    main()
