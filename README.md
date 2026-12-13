<div align="center">

# Script2Cinema

**Pure Python Scripts → Full HD 3D Sci-Fi Cinema**

*A 100% procedural 34-second 3D short film engineered end-to-end in Python, Blender 4.2 Cycles, OpenCV, and NumPy — zero downloaded 3D models, zero stock footage, and a deterministic code-synthesized stereo soundtrack.*

[![Download Master MP4](https://img.shields.io/badge/Release-Download%20Full%20HD%20MP4%20(219%20MiB)-0ea5e9?style=for-the-badge&logo=github)](https://github.com/ZJUCQR/Script2Cinema/releases/latest)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)](requirements.txt)
[![Blender 4.2 LTS](https://img.shields.io/badge/Blender-4.2%20LTS%20Cycles-f5792a?style=for-the-badge&logo=blender&logoColor=white)](https://www.blender.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)

[Watch / Download](#watch-the-film) · [Pipeline](#how-the-video-is-generated) · [Core Techniques](#core-procedural-techniques) · [Visual Gallery](#three-act-visual-breakdown) · [Quick Start](#quick-start) · [Architecture](#repository-structure)

<br/>

<img src="assets/gallery/contact_sheet.jpg" alt="Script2Cinema 4x4 Film Contact Sheet" width="100%"/>

<sub>4×4 contact sheet extracted directly from the encoded <code>1920×1080 @ 30 fps</code> master bitstream (frames <code>0030</code> through <code>1005</code>).</sub>

</div>

---

## Watch the Film

Download the full-resolution master directly from the [GitHub Release](https://github.com/ZJUCQR/Script2Cinema/releases/latest):

> **Direct Master Download:** [`layer_n.mp4`](https://github.com/ZJUCQR/Script2Cinema/releases/download/release/layer_n.mp4) (`1920×1080`, `30 fps`, `34.00s`, H.264 `CRF 17` + `48 kHz` Stereo AAC, `219 MiB`)

### Highlights
- **Zero External Assets** — Every droplet (`2,450+` meshes), workstation surface, volumetric steam plume, twisted obsidian skyscraper, flying light-trail vehicle, searchlight cone, and starfield is procedurally built via `bpy` scripts.
- **True 3D World-Space Shader Peeling** — Both reality-peel climaxes evaluate genuine 3D Euclidean distance perturbed by 3D procedural noise inside Cycles shader node graphs, rather than flat 2D screen wipes.
- **Deterministic End-to-End Pipeline** — Procedural textures (`src/core/textures.py`) and the `48 kHz` stereo cinema score (`src/post/audio.py`) reproduce bit-for-bit across runs with fixed seeds.
- **Portable & Resumable Rendering** — Headless Cycles workers automatically select `OptiX → CUDA → CPU (OpenImageDenoise)` and support per-frame crash-resumable journaling locally or over SSH.

---

## How the Video Is Generated

<div align="center">
  <img src="assets/diagrams/pipeline.jpg" alt="Script2Cinema End-to-End Procedural Pipeline" width="100%"/>
</div>

<br/>

| Stage | Module(s) | What It Generates | Key Output |
|---|---|---|---|
| **01 · Procedural Textures** | [`src/core/textures.py`](src/core/textures.py) | Deterministic nocturnal bokeh (`3072×1728`), fBm storm clouds, architectural facade atlas (`1024×2048`), and curved monitor telemetry HUD (`2400×1000`). | `build/textures/*.png` |
| **02 · 3D Scene & Shaders** | [`src/core/`](src/core), [`src/scenes/build.py`](src/scenes/build.py) | Assembles all three acts (`335` objects, `97` materials, `3` timeline cameras), wires world-space peel & glitch node graphs, configures `AgX` + motion blur (`0.32`), and packs all textures. | `build/layer_n.blend` |
| **03 · Cycles Raytracing** | [`src/rendering/dispatcher.py`](src/rendering/dispatcher.py), [`worker.py`](src/rendering/worker.py) | Dispatches headless Blender 4.2 Cycles rendering across GPUs (`OptiX`/`CUDA`) or CPU (`OpenImageDenoise`) with crash-resumable journaling. | `build/raw/0001..1020.png` |
| **04 · Optical Finishing** | [`src/post/optics.py`](src/post/optics.py), [`grade.py`](src/post/grade.py) | Parallel multi-scale highlight bloom (`r = 7/32/104`), horizontal anamorphic lens streaks, radial glass-breakthrough blur (`F521–F540`), chromatic glitch (`F436–F466`), grain, and typography. | `build/graded/0001..1020.png` |
| **05 · Stereo Audio Score** | [`src/post/audio.py`](src/post/audio.py) | Pure NumPy `48 kHz` 16-bit stereo soundtrack (`1,600 samples/frame`): FFT-filtered rain, water-drop bubble resonances, Shepard riser, dark brass swells, exact `F720–F734` silence gate, and `F735` EMP sub-drop. | `output/layer_n.wav` |
| **06 · Mastering & Audit** | [`src/post/master.py`](src/post/master.py) | Verifies all `1,020` raw/graded PNGs and WAV headroom (`peak ≈ 0.85`), encodes `H.264 (CRF 17, slow, yuv420p, +faststart)` + `AAC 192k`, validates full decode, and extracts the contact sheet. | `output/layer_n.mp4` |

---

## Core Procedural Techniques

<div align="center">
  <img src="assets/diagrams/techniques.jpg" alt="Core Procedural Techniques: 3D World-Space Shader Peel and Nested Camera Plates" width="100%"/>
</div>

<br/>

1. **3D World-Space Shader Peeling ([`src/core/shaders.py`](src/core/shaders.py))**  
   Each surface evaluates `d = R(t) - ||Pos - Origin|| + 3D Noise(Pos)` in world coordinates inside Cycles. As the animated radius `R(t)` expands—radially from the raindrop impact in Act I and spherically from the penthouse core in Act III—every building, droplet, and street transitions through four bands: **Photoreal PBR → Glowing Cyan-Gold Ion Front → Shaded Alabaster Clay → Luminous CAD Wireframe**.
2. **Recursive Camera-Plate Nesting ([`assets/plates/`](assets/plates))**  
   To bridge three disparate spatial scales seamlessly without render-layer artifacts, Frame `270` (Act I terminal wireframe) is baked into `viewport.png` for Act II's curved workstation display, and Frame `532` (Act II glass breakthrough) is baked into `penthouse_window.png` for Act III's backlit skyscraper penthouse.

---

## Three-Act Visual Breakdown

### Act I — Impact & Radial Peel (`00:00 – 00:09` · Frames `1–270`)
A macro camera tracks a hero raindrop plunging toward nocturnal glass against vibrant anamorphic bokeh before locking into bullet-time (`F0070`). A 3D radial shockwave erupts from the impact point, peeling refractive droplets into alabaster clay and suspended luminous wireframes under orbital parallax.

| Bullet-Time Impact (`F0074`) | 3D Radial Reality Peel (`F0143`) |
|---|---|
| ![Act I Impact](assets/gallery/act1_impact.jpg) | ![Act I Radial Peel](assets/gallery/act1_radial_peel.jpg) |

### Act II — Recursive Studio & Reality Desync (`00:09 – 00:18` · Frames `271–540`)
A rapid pullback reveals Act I running inside a curved ultrawide workstation flashing `LAYER 04 // RECURSIVE DESYNC DETECTED`, alongside a holographic miniature city and a steaming ceramic mug. Mid-orbit (`F0444`), a desync pulse flashes the rising steam and tabletop hologram into wireframe before the camera punches straight through the rain-streaked glass (`F0532`).

| Minimalist Dark Workstation (`F0391`) | Desync Glitch Flash (`F0444`) |
|---|---|
| ![Act II Studio](assets/gallery/act2_studio.jpg) | ![Act II Glitch](assets/gallery/act2_glitch.jpg) |

### Act III — Metropolis Ascension, 3D Spherical EMP & Nested Cosmos (`00:18 – 00:34` · Frames `541–1020`)
Soaring out from the penthouse tower into a rain-lashed futuristic skyline of sculpted obsidian towers, feathered volumetric searchlights, and elevated neon traffic streams, motion and audio cut to dead silence for `15` frames (`F720–F734`) before a 360° spherical EMP dome erupts from the tower core (`F735`). The peeled wireframe metropolis dissolves into an infinite 3D lattice framed by nested holographic `LAYER` cubes.

| Rainy Metropolis FPV (`F0652`) | 3D Spherical EMP Climax (`F0810`) |
|---|---|
| ![Act III Metropolis](assets/gallery/act3_metropolis.jpg) | ![Act III EMP Climax](assets/gallery/act3_emp_climax.jpg) |

| Nested `LAYER 04` Cosmos (`F0952`) | Title Reveal (`F1005`) |
|---|---|
| ![Act III Nested Layers](assets/gallery/act3_nested_layers.jpg) | ![Act III Title](assets/gallery/act3_title.jpg) |

---

## Quick Start

### Prerequisites
- **Python 3.10+**
- **Blender 4.2 LTS** (available in `PATH`, or export `BLENDER_BIN=/path/to/blender`)
- **FFmpeg & FFprobe** (available in `PATH`, or export `FFMPEG_BIN` / `FFPROBE_BIN`)
- NVIDIA RTX GPU recommended for full-sequence rendering (`OptiX`/`CUDA`); CPU fallback (`--backend CPU`) works without a GPU.

```bash
git clone https://github.com/ZJUCQR/Script2Cinema.git
cd Script2Cinema
pip install -r requirements.txt
```

### Reproduce the Entire Film

```bash
# 1. Generate procedural textures (build/textures/)
python3 -m src.core.textures

# 2. Assemble and pack the complete 3-act scene (build/layer_n.blend)
blender -b --python-exit-code 1 -P src/scenes/build.py

# 3. Render preview keyframes (16 frames) or the full 1,020-frame sequence
python3 -m src.rendering.dispatcher                      # 16 keyframes (AUTO: OptiX -> CUDA -> CPU)
python3 -m src.rendering.dispatcher --full --gpus 0      # Full sequence on local GPU 0

# 4. Run parallel optical finishing and PNG integrity verification
python3 -m src.post.grade --full

# 5. Synthesize the deterministic 48 kHz stereo soundtrack (output/layer_n.wav)
python3 -m src.post.audio

# 6. Verify all 1,020 frames + audio, encode output/layer_n.mp4, and rebuild contact sheet
python3 -m src.post.master
```

<details>
<summary><strong>Advanced: CPU Rendering, Multi-GPU SSH Dispatch & Re-baking Nested Plates</strong></summary>

#### CPU-Only Single-Frame Smoke Test
```bash
python3 -m src.rendering.dispatcher --backend CPU 74 391 810
python3 -m src.post.grade 74 391 810
```

#### Optional Remote Multi-GPU SSH Farm
```bash
python3 -m src.rendering.dispatcher --full \
  --remote-host <ssh-host> \
  --remote-blender /path/to/blender \
  --exclude-gpus 0
```

#### Re-baking Nested Camera Plates from Scratch
Pre-baked plates are tracked under `assets/plates/` so `src/scenes/build.py` works in a single pass. To re-bake them:
1. Build Act I only (`blender -b --python-exit-code 1 -P src/scenes/build.py -- --macro`), render frame `270`, and copy `build/raw/0270.png` to `assets/plates/viewport.png`.
2. Re-run `python3 -m src.core.textures`, rebuild the full scene, render frame `532`, copy `build/raw/0532.png` to `assets/plates/penthouse_window.png`, and rebuild `build/layer_n.blend`.

</details>

---

## Repository Structure

```text
Script2Cinema/
├── assets/
│   ├── diagrams/                  # Architecture & technique schematics (pipeline.jpg, techniques.jpg)
│   ├── gallery/                   # Decoded 1080p stills & 4x4 contact sheet
│   └── plates/                    # Pre-baked camera-matched plates (viewport.png, penthouse_window.png)
├── src/
│   ├── config.py                  # Centralized paths, timeline specs, and font/executable lookup
│   ├── core/                      # Procedural engine primitives
│   │   ├── geometry.py            # Meshes, curve filaments, lights, and camera choreography
│   │   ├── shaders.py             # 3D world-space radial/spherical reality-peel & glitch graphs
│   │   └── textures.py            # Procedural bokeh, storm sky, facade atlas, and studio HUD
│   ├── scenes/                    # Three-act builders & scene assembler
│   │   ├── act1_impact.py         # Act I (F0001–F0270): bullet-time impact & radial peel
│   │   ├── act2_studio.py         # Act II (F0271–F0540): curved console, steam & desync glitch
│   │   ├── act3_metropolis.py     # Act III (F0541–F1020): skyline, EMP dome & nested cosmos
│   │   └── build.py               # Packs build/layer_n.blend
│   ├── rendering/                 # Headless Cycles execution & dispatch
│   │   ├── worker.py              # Single-node AUTO / OptiX / CUDA / CPU render worker
│   │   └── dispatcher.py          # Resumable local multi-GPU / CPU & optional SSH dispatcher
│   └── post/                      # Post-production & mastering
│       ├── optics.py              # Bloom, anamorphic streaks, glass breakthrough, glitch, titles
│       ├── grade.py               # Parallel grading, verification, and contact sheet assembly
│       ├── audio.py               # Deterministic 48 kHz stereo score synthesizer
│       └── master.py              # Full verification, FFmpeg encode, and bitstream still extraction
├── requirements.txt
└── LICENSE
```

Runtime build caches (`build/`) and binary masters (`output/`) are gitignored.

---

## Master Specifications

| Parameter | Specification |
|---|---|
| Resolution & Frame Rate | `1920 × 1080` · `30 fps` · `1,020` frames (`34.00s`) |
| Render Engine | Blender 4.2 LTS · Cycles (`AUTO`: OptiX → CUDA → CPU) · `AgX - Medium High Contrast` |
| Video Bitstream | H.264 (`libx264`, `yuv420p`, `CRF 17`, `slow`, `+faststart`, `~54 Mbps`) |
| Audio Stream | Procedural `48 kHz` 16-bit stereo PCM → AAC `192 kbps` (peak `0.85`, zero clipping) |
| Release Asset | [`layer_n.mp4`](https://github.com/ZJUCQR/Script2Cinema/releases/download/release/layer_n.mp4) (`219 MiB`) |

---

## License

Released under the [MIT License](LICENSE) © 2026 **ZJUCQR**.
