# Sketchify — Local Text-to-Image Studio

A Flask web application that generates images locally using the Stable Diffusion 1.5 Diffusers pipeline. It includes a persistent SQLite gallery, image downloads, favorites, deletion, optional seeds, and CUDA/CPU device detection.

## Features

- Local text-to-image generation with Stable Diffusion 1.5
- NVIDIA CUDA acceleration when available; CPU fallback otherwise
- Square, portrait, and landscape output sizes
- Optional reproducible seed
- SQLite-backed creation history (survives app restarts)
- Favorite, download, preview, and delete gallery actions
- Prompt validation and GPU out-of-memory handling

## Setup (Windows PowerShell)

1. Create and activate a virtual environment:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install PyTorch for your machine. For an NVIDIA GPU, open the official PyTorch install selector and choose the Windows + Pip + Python + CUDA option that matches the installed NVIDIA driver: https://pytorch.org/get-started/locally/

3. Install the remaining packages:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. Start the application:

   ```powershell
   python app.py
   ```

5. Open `http://127.0.0.1:5000` in your browser. The first launch downloads the Stable Diffusion 1.5 weights and can take several minutes.

## Project structure

```text
SketchiFy/
├── app.py
├── database.py
├── requirements.txt
├── README.md
├── sketchify.db           # created automatically
├── templates/
│   └── index.html
└── static/
    ├── style.css
    ├── script.js
    └── generated/         # generated PNG files
```

## Notes

- The model is loaded once when Flask starts. Keep `debug=False` and do not enable the Flask reloader, or the model may be loaded more than once.
- Stable Diffusion 1.5 can follow prompts better than Tiny-SD, but text-to-image models can still misinterpret details and cannot guarantee 100% accuracy. CPU generation may be slow; NVIDIA CUDA is recommended.
- Higher image dimensions use more GPU memory. If CUDA runs out of memory, choose 512 × 512 and close other GPU-heavy applications.
- The optional seed helps reproduce a generation with the same model and settings, but exact output can still vary across hardware/software versions.
- The SQLite database and generated images are stored locally in this project directory. Back up both `sketchify.db` and `static/generated/` to preserve your gallery.
- This is a local single-user project; do not expose the development server directly to the public internet without adding authentication, rate limiting, and deployment hardening.
