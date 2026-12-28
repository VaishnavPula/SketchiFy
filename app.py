"""Sketchify image app."""
from __future__ import annotations

import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import torch
from diffusers import DiffusionPipeline
from flask import Flask, Response, jsonify, render_template, request
from PIL import Image

import database

BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "static" / "generated"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

MODEL_ID = os.getenv("SKETCHIFY_MODEL", "sd-legacy/stable-diffusion-v1-5")
MAX_PROMPT_LENGTH = 2000
ALLOWED_SIZES = {
    "512x512": (512, 512),
    "512x768": (512, 768),
    "768x512": (768, 512),
}
ALLOWED_STYLES = {"none", "photorealistic", "digital art", "anime", "fantasy art"}
SEED_ERROR = "Seed must be an integer between 0 and 4294967295."

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
app.logger.setLevel(logging.INFO)


database.initialise_database()

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
MODEL_DTYPE = torch.float16 if DEVICE == "cuda" else torch.float32
app.logger.info("Loading %s on %s", MODEL_ID, DEVICE)
image_model = DiffusionPipeline.from_pretrained(
    MODEL_ID, torch_dtype=MODEL_DTYPE
).to(DEVICE)
if DEVICE == "cuda":
    app.logger.info("GPU: %s", torch.cuda.get_device_name(0))
else:
    app.logger.warning("CUDA is unavailable. Image generation will run on CPU and may be slow.")


def error_response(message: str, status_code: int = 400) -> tuple[Response, int]:
    return jsonify({"error": message}), status_code


@app.get("/")
def home():
    device_name = torch.cuda.get_device_name(0) if DEVICE == "cuda" else "CPU mode"
    return render_template(
        "index.html", device_name=device_name, device=DEVICE
    )


@app.get("/api/status")
def status():
    device_name = torch.cuda.get_device_name(0) if DEVICE == "cuda" else "CPU"
    return jsonify({
        "device": DEVICE,
        "deviceName": device_name,
        "model": MODEL_ID,
    })


@app.get("/api/history")
def history():
    return jsonify({"creations": database.get_creations()})


def create_image(
    prompt: str, width: int, height: int, seed: int | None
) -> Image.Image:
    generator = None
    if seed is not None:
        generator = torch.Generator(device=DEVICE)
        generator.manual_seed(seed)

    with torch.inference_mode():
        result = image_model(
            prompt=prompt,
            width=width,
            height=height,
            num_inference_steps=20,
            guidance_scale=7.5,
            generator=generator,
        )
    return result.images[0]


@app.post("/generate")
def generate():
    request_data = request.get_json(silent=True) or {}
    prompt = str(request_data.get("prompt", "")).strip()
    style = str(request_data.get("style", "none"))
    image_size = str(request_data.get("imageSize", "512x512"))

    if not prompt:
        return error_response("Please enter an image description.")
    if len(prompt) > MAX_PROMPT_LENGTH:
        return error_response(
            f"Prompt must be {MAX_PROMPT_LENGTH} characters or fewer."
        )
    if style not in ALLOWED_STYLES:
        return error_response("Please choose a valid art style.")
    if image_size not in ALLOWED_SIZES:
        return error_response("Please choose a supported image size.")

    width, height = ALLOWED_SIZES[image_size]
    styled_prompt = prompt if style == "none" else f"{prompt}, {style} style"
    seed_value = request_data.get("seed")
    try:
        seed = int(seed_value) if seed_value not in (None, "") else None
    except (TypeError, ValueError):
        return error_response(SEED_ERROR)
    if seed is not None and not 0 <= seed <= 2**32 - 1:
        return error_response(SEED_ERROR)

    try:
        image = create_image(styled_prompt, width, height, seed)
        if not isinstance(image, Image.Image):
            return error_response(
                "The model returned an unsupported image format.", 500
            )

        creation_id = uuid.uuid4().hex
        filename = f"{creation_id}.png"
        image.save(IMAGE_DIR / filename, format="PNG")
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        creation = database.save_creation(
            creation_id, prompt, style, width, height, seed, filename, created_at
        )
        return jsonify({"success": True, **creation, "images": [creation]})
    except torch.cuda.OutOfMemoryError:
        if DEVICE == "cuda":
            torch.cuda.empty_cache()
        app.logger.exception("GPU ran out of memory")
        return error_response(
            "GPU memory ran out. Try the 512 × 512 size and close other GPU-heavy applications.",
            500,
        )
    except Exception:
        app.logger.exception("Image generation failed")
        return error_response(
            "Image generation failed. Check the Flask terminal for the detailed error.",
            500,
        )


@app.patch("/api/creations/<creation_id>/favorite")
def toggle_favorite(creation_id: str):
    favorite = database.toggle_favorite(creation_id)
    if favorite is None:
        return error_response("Creation not found.", 404)
    return jsonify({"success": True, "favorite": favorite})


@app.delete("/api/creations/<creation_id>")
def delete_creation(creation_id: str):
    filename = database.delete_creation(creation_id)
    if filename is None:
        return error_response("Creation not found.", 404)
    # Only remove the saved filename.
    safe_name = Path(filename).name
    if safe_name == filename:
        (IMAGE_DIR / safe_name).unlink(missing_ok=True)
    return jsonify({"success": True})


@app.get("/health")
def health():
    return jsonify({"status": "ok", "device": DEVICE})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
