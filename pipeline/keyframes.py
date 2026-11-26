"""Generate keyframe images via Cloudflare Workers AI (FLUX.1-schnell)."""

import base64
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

from pipeline.utils import (
    ROOT, check_cache, input_hash, log_run, mark_cached, retry,
)

load_dotenv(ROOT / ".env")

OUT_DIR = ROOT / "outputs" / "keyframes"
REF_DIR = ROOT / "outputs" / "refs"
MODEL_ID = "@cf/black-forest-labs/flux-1-schnell"


@retry(max_retries=4, base_delay=3.0, retryable=(requests.RequestException, ValueError))
def _generate_image(
    account_id: str,
    api_token: str,
    prompt: str,
    seed: int,
    out_path: Path,
) -> float:
    """Call Cloudflare Workers AI and save the image. Returns latency."""
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{MODEL_ID}"
    )
    headers = {"Authorization": f"Bearer {api_token}"}
    payload = {
        "prompt": prompt,
        "steps": 6,
    }

    t0 = time.time()
    resp = requests.post(url, headers=headers, json=payload, timeout=120)
    latency = time.time() - t0

    if resp.status_code != 200:
        raise ValueError(f"CF API {resp.status_code}: {resp.text[:300]}")

    content_type = resp.headers.get("content-type", "")
    if "image" in content_type:
        img_bytes = resp.content
    else:
        data = resp.json()
        if "result" in data and "image" in data["result"]:
            img_bytes = base64.b64decode(data["result"]["image"])
        else:
            raise ValueError(f"Unexpected response format: {list(data.keys())}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(img_bytes)
    return latency


def run(storyboard: dict) -> None:
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
    api_token = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not account_id or not api_token:
        raise EnvironmentError(
            "CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN must be set"
        )

    style = storyboard["project"]["style_block"]
    char_block = storyboard["project"]["character_block"]

    # ── Reference image of Kaldi ──────────────────────────────────────────
    ref_path = REF_DIR / "kaldi_ref.png"
    ref_prompt = f"{style}, {char_block}, character reference sheet, full body front view"
    ref_hash = input_hash(ref_prompt, 42)

    if not check_cache("ref:kaldi", ref_hash, ref_path):
        print("  ▸ Generating Kaldi reference …")
        lat = _generate_image(account_id, api_token, ref_prompt, 42, ref_path)
        mark_cached("ref:kaldi", ref_hash)
        log_run(
            stage="keyframes",
            shot_id="kaldi_ref",
            model=MODEL_ID,
            params={"prompt": ref_prompt[:120]},
            seed=42,
            latency_sec=lat,
            status="ok",
        )
        print(f"  ✓ kaldi_ref.png ({lat:.1f}s)")
    else:
        print("  ⊘ kaldi_ref.png cached")

    # ── Per-shot keyframes ────────────────────────────────────────────────
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for shot in storyboard["shots"]:
        sid = shot["id"]
        include_char = shot.get("include_character", True)
        if include_char:
            prompt = f"{style}, {char_block}, {shot['image_prompt']}"
        else:
            prompt = f"{style}, {shot['image_prompt']}"
        seed = shot["seed"]
        out_path = OUT_DIR / f"{sid}.png"

        h = input_hash(prompt, seed, include_char)
        cache_key = f"keyframe:{sid}"

        if check_cache(cache_key, h, out_path):
            print(f"  ⊘ {sid} cached")
            continue

        print(f"  ▸ {sid} generating …")
        lat = _generate_image(account_id, api_token, prompt, seed, out_path)
        mark_cached(cache_key, h)
        log_run(
            stage="keyframes",
            shot_id=sid,
            model=MODEL_ID,
            params={"prompt": prompt[:120]},
            seed=seed,
            latency_sec=lat,
            status="ok",
        )
        print(f"  ✓ {sid}.png ({lat:.1f}s)")


if __name__ == "__main__":
    from pipeline.validate import validate

    sb = validate()
    run(sb)
