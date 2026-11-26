"""Validate storyboard.json against the JSON Schema."""

import json
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schema" / "storyboard.schema.json"
STORYBOARD_PATH = ROOT / "storyboard.json"


def load_storyboard(path: Path | None = None) -> dict:
    """Load and return storyboard.json as a dict."""
    p = path or STORYBOARD_PATH
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_schema(path: Path | None = None) -> dict:
    """Load and return the JSON Schema."""
    p = path or SCHEMA_PATH
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def validate(storyboard: dict | None = None, schema: dict | None = None) -> dict:
    """Validate the storyboard against the schema.

    Returns the validated storyboard dict.
    Raises jsonschema.ValidationError on failure.
    """
    sb = storyboard or load_storyboard()
    sc = schema or load_schema()
    jsonschema.validate(instance=sb, schema=sc)
    return sb


if __name__ == "__main__":
    sb = validate()
    print(f"✓ storyboard.json is valid — {len(sb['shots'])} shots")
