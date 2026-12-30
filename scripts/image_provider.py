"""Reliable image generation with Gemini primary and Pollinations fallback."""
import base64
import os
import time
from pathlib import Path

import requests
from PIL import Image

GEMINI_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")
GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _save_and_check(data: bytes, destination: Path) -> bool:
    if not data or len(data) < 8_000:
        return False
    destination.write_bytes(data)
    try:
        with Image.open(destination) as im:
            im.verify()
        with Image.open(destination) as im:
            im.load()
            return im.width >= 512 and im.height >= 512
    except Exception:
        destination.unlink(missing_ok=True)
        return False


def _gemini(prompt: str, destination: Path, aspect: str) -> bool:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY not configured; using Pollinations fallback.")
        return False
    payload = {
        "contents": [{"parts": [{"text": "Generate exactly one high-quality image. " + prompt}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": aspect}
        }
    }
    for attempt in range(2):
        try:
            response = requests.post(
                GEMINI_ENDPOINT.format(model=GEMINI_MODEL),
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json=payload,
                timeout=(20, 240),
            )
            response.raise_for_status()
            body = response.json()
            for candidate in body.get("candidates", []):
                for part in candidate.get("content", {}).get("parts", []):
                    inline = part.get("inlineData") or part.get("inline_data") or {}
                    encoded = inline.get("data")
                    if encoded:
                        data = base64.b64decode(encoded, validate=True)
                        if _save_and_check(data, destination):
                            print(f"Image provider: Google Gemini ({GEMINI_MODEL})")
                            return True
            raise RuntimeError("Gemini returned no valid image bytes.")
        except Exception as exc:
            print(f"Gemini image attempt {attempt + 1}/2 failed: {exc}")
            time.sleep(3 * (attempt + 1))
    return False


def _pollinations(prompt: str, destination: Path, aspect: str, seed: int) -> bool:
    width, height = (768, 1365) if aspect == "9:16" else (1365, 768)
    url = (
        "https://image.pollinations.ai/prompt/"
        + requests.utils.quote(prompt, safe="")
        + f"?width={width}&height={height}&seed={seed}&nologo=true"
    )
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=(20, 180))
            response.raise_for_status()
            if _save_and_check(response.content, destination):
                print("Image provider: Pollinations fallback")
                return True
            raise RuntimeError("Provider returned an invalid or undersized image.")
        except Exception as exc:
            print(f"Pollinations image attempt {attempt + 1}/3 failed: {exc}")
            time.sleep(4 * (attempt + 1))
    return False


def generate_image(prompt: str, destination: Path, aspect: str = "9:16", seed: int = 1) -> bool:
    """Try Gemini first, then Pollinations; return False for the designed visual fallback."""
    destination = Path(destination)
    if _gemini(prompt, destination, aspect):
        return True
    return _pollinations(prompt, destination, aspect, seed)
