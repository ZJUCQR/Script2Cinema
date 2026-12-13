# Script2Cinema

> **Pure Python Scripts → Full HD 3D Sci-Fi Cinema.**  
> A 100% procedural 34-second 3D short film built end-to-end in Python, Blender 4.2 Cycles, OpenCV, and NumPy — **zero downloaded 3D models, zero stock footage, and a fully code-synthesized stereo soundtrack**.

[![Download Full HD Master MP4](https://img.shields.io/badge/Release-Download%20Full%20HD%20MP4%20(219%20MB)-0ea5e9?style=for-the-badge&logo=github)](https://github.com/ZJUCQR/Script2Cinema/releases/latest)
[![Blender 4.2 LTS](https://img.shields.io/badge/Blender-4.2%20LTS%20Cycles-f5792a?style=for-the-badge&logo=blender&logoColor=white)](https://www.blender.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)

![4x4 Film Contact Sheet](assets/gallery/contact_sheet.jpg)

---

## How the Video Is Generated (End-to-End Pipeline)

Every pixel, 3D mesh, shader transition, camera trajectory, lens flare, and audio waveform in the final `1920×1080 @ 30 fps` film is generated deterministically from Python source code across six modular stages:

```mermaid
flowchart TD
    P["assets/plates/<br/>Pre-baked nested plates<br/>(viewport.png, penthouse_window.png)"]

    subgraph S1["Stage 1 · Procedural Textures (src/core/textures.py)"]
        T["NumPy / OpenCV / Pillow<br/>bokeh.png · storm.png<br/>facade.png · hud.png"]
    end

    subgraph S2["Stage 2 · Procedural 3D World & Shaders (src/core/ + src/scenes/)"]
        G["geometry.py + shaders.py<br/>Meshes, Splines, Lights,<br/>3D World-Space Peel & Glitch Nodes"]
        A1["act1_impact.py<br/>F0001–F0270"]
        A2["act2_studio.py<br/>F0271–F0540"]
        A3["act3_metropolis.py<br/>F0541–F1020"]
        B["build.py → build/layer_n.blend<br/>(All 5 textures packed, AgX, Motion Blur)"]
        G --> A1 & A2 & A3 --> B
    end

    subgraph S3["Stage 3 · Cycles Path Tracing (src/rendering/)"]
        R["dispatcher.py + worker.py<br/>Headless Blender 4.2 Cycles<br/>AUTO: OptiX → CUDA → CPU<br/>→ build/raw/0001..1020.png"]
    end

    subgraph S4["Stage 4 · Optical Finishing (src/post/)"]
        O["optics.py + grade.py<br/>Multi-scale Bloom, Anamorphic Flares,<br/>Glass Breakthrough, Glitch, Titles<br/>→ build/graded/0001..1020.png"]
    end

    subgraph S5["Stage 5 · Procedural Audio (src/post/audio.py)"]
        AU["Pure NumPy 48 kHz Stereo Score<br/>Rain, Bubble Drops, Shepard Riser,<br/>F720–F734 Silence Gate, EMP Brass Drop<br/>→ output/layer_n.wav"]
    end

    subgraph S6["Stage 6 · Verification & Mastering (src/post/master.py)"]
        M["PNG & WAV Integrity Checks<br/>FFmpeg H.264 (CRF 17) + AAC 192k<br/>Full Decode Audit + Contact Sheet<br/>→ output/layer_n.mp4"]
    end

    P --> T
    P --> A3
    T --> B
    B --> R --> O --> M
    AU --> M
```

### Stage-by-Stage Technical Breakdown

1. **Procedural Texture Synthesis (`src/core/textures.py`)**
   - Generates four deterministic high-resolution textures with fixed RNG seeds (`build/textures/`): anamorphic nocturnal bokeh (`3072×1728`), fBm storm clouds (`3072×1728`), a warm/cool architectural facade window atlas (`1024×2048`), and the curved workstation telemetry HUD (`2400×1000`) composited over `assets/plates/viewport.png`.
2. **3D Scene Assembly & World-Space Reality Peeling (`src/core/`, `src/scenes/`)**
   - **Zero external 3D models**: `geometry.py` constructs `2,450` teardrop meshes, a beveled walnut/titanium workstation, volumetric convection steam, sculpted twisted/tapered obsidian skyscrapers, elevated spline traffic lanes with moving vehicles, feathered volumetric searchlights (`LayerWeight(Facing)^3.5`), an expanding 3D spherical EMP ion shell, a radially faded infinite coordinate lattice, and rotating nested cosmic cubes.
   - **True 3D World-Space Shader Peeling (`shaders.py`)**: Instead of flat 2D screen wipes, `peel()` computes real 3D Euclidean distance from each shockwave center (`Geometry.Position` → `VectorMath(DISTANCE)`) perturbed by 3D procedural `TexNoise`. Every mesh smoothly transitions across four bands: `[Photorealistic PBR / Glass] → [Cyan-Gold Energy Frontier] → [Shaded Alabaster Clay] → [Luminous Silver-Cyan CAD Wireframe]`.
   - **Nested Reality Plates (`assets/plates/`)**: Frame `270` (Act I wireframe finale) is baked into the Act II monitor HUD (`viewport.png`), and Frame `532` (Act II glass breakthrough) is mapped onto the Act III penthouse facade (`penthouse_window.png`), creating seamless recursive continuity across acts.
3. **Headless Multi-GPU / CPU Cycles Rendering (`src/rendering/`)**
   - `dispatcher.py` and `worker.py` execute headless Blender 4.2 Cycles rendering with `--backend AUTO` (`OptiX → CUDA → CPU` fallback), `AgX - Medium High Contrast` color management, motion blur (`shutter = 0.32`), and crash-resumable per-frame render journaling (`.render-<hash>`). Optional SSH multi-GPU cluster dispatch is also supported via CLI flags.
4. **Screen-Space Optical Finishing (`src/post/optics.py`, `src/post/grade.py`)**
   - Runs parallel per-frame optical compositing across all `1,020` frames: three-tier highlight bloom (`r = 7 / 32 / 104`), horizontal anamorphic lens streaks, radial speed-blur glass breakthrough (`F521–F540`), RGB scanline desync glitch (`F436–F466`), vignette, film grain, and swept luminous typography (`LAYER 04`, `LAYER N`).
5. **Pure-NumPy Stereo Score Synthesis (`src/post/audio.py`)**
   - Deterministically synthesizes a `48 kHz` 16-bit stereo soundtrack (`1,600 samples/frame`) synchronized directly to timeline cues: FFT-bandpassed rain, pitched water-drop resonances (`F70`), a continuous Shepard-tone pullback riser (`F271–F532`), glitch transients (`F437–F462`), dark beating brass chords, an exact **15-frame dead-silence gate (`F720–F734`)**, and a sub-bass + crystalline-shatter EMP drop at `F735`.
6. **Verification & Mastering (`src/post/master.py`)**
   - Validates dimensions and readability of all `1,020` raw and graded PNGs, verifies WAV duration, silence gate, and headroom (`peak ≈ 0.85`), encodes `output/layer_n.mp4` via FFmpeg (`libx264`, `CRF 17`, `slow`, `yuv420p`, `aac 192 kbps`, `+faststart`), runs a full null-decode integrity check, and extracts `assets/gallery/contact_sheet.jpg` directly from the final MP4 bitstream.

---

## Story & Three-Act Breakdown

An exploration of the Simulation Hypothesis told through continuous escalating reveals:

### Act I — Impact & Radial Peel (`00:00 – 00:09`, Frames `1–270`)
A macro camera tracks a hero raindrop plunging toward wet nocturnal glass against vibrant anamorphic bokeh before locking into bullet-time. A 3D radial shockwave erupts outward from the impact point, peeling refractive water into matte clay and suspended luminous wireframes while the camera orbits in 3D parallax.

| Bullet-Time Impact | 3D Radial Reality Peel |
|---|---|
| ![Act I Impact](assets/gallery/act1_impact.jpg) | ![Act I Radial Peel](assets/gallery/act1_radial_peel.jpg) |

### Act II — Recursive Studio & Reality Desync (`00:09 – 00:18`, Frames `271–540`)
A high-speed pullback reveals Act I running inside a curved ultrawide workstation flashing `LAYER 04 // RECURSIVE DESYNC DETECTED`, flanked by a holographic miniature city and a steaming ceramic mug. Mid-orbit, a desync pulse flashes the rising steam and tabletop hologram into glowing wireframe before the camera punches straight through the rain-streaked glass.

| Minimalist Dark Workstation | Desync Glitch Flash |
|---|---|
| ![Act II Studio](assets/gallery/act2_studio.jpg) | ![Act II Glitch](assets/gallery/act2_glitch.jpg) |

### Act III — Metropolis Ascension, 3D Spherical EMP & Nested Cosmos (`00:18 – 00:34`, Frames `541–1020`)
Emerging from the penthouse spire into a rain-lashed futuristic skyline of twisted obsidian towers, feathered volumetric searchlights, and elevated traffic light-trails, time freezes in dead silence for half a second before a 360-degree 3D spherical EMP dome erupts from the tower core. The peeled wireframe skyline dissolves upward into an infinite 3D lattice framed by nested holographic `LAYER` cubes.

| Rainy Metropolis FPV | 3D Spherical EMP Climax |
|---|---|
| ![Act III Metropolis](assets/gallery/act3_metropolis.jpg) | ![Act III EMP Climax](assets/gallery/act3_emp_climax.jpg) |

| Nested `LAYER 04` Cosmos | Title Reveal |
|---|---|
| ![Act III Nested Layers](assets/gallery/act3_nested_layers.jpg) | ![Act III Title](assets/gallery/act3_title.jpg) |

---

## Master Specifications

| Parameter | Specification |
|---|---|
| Master Video | [`layer_n.mp4`](https://github.com/ZJUCQR/Script2Cinema/releases/latest) (219 MiB via GitHub Release) |
| Resolution & Frame Rate | `1920 × 1080` · `30 fps` · `1,020` frames (`34.00s`) |
| Render Engine | Blender 4.2 LTS · Cycles (`AUTO`: OptiX → CUDA → CPU) · AgX Medium High Contrast |
| Video Encoding | H.264 (`libx264`, `yuv420p`, `CRF 17`, `slow`, `+faststart`) |
| Audio | Procedural `48 kHz` stereo PCM (`src/post/audio.py`) → AAC `192 kbps` |

---

## Project Structure

```text
Script2Cinema/
├── assets/
│   ├── gallery/                   # Decoded 1080p stills & 4x4 contact sheet
│   └── plates/                    # Pre-baked camera-matched plates (viewport, penthouse window)
├── src/
│   ├── config.py                  # Shared paths, timeline constants, and font/executable lookup
│   ├── core/                      # Procedural primitives & Cycles node graph engine
│   │   ├── geometry.py            # Meshes, curve filaments, lights, and camera choreography
│   │   ├── shaders.py             # 3D world-space radial/spherical reality-peel & glitch shaders
│   │   └── textures.py            # Procedural bokeh, storm sky, facade atlas, and studio HUD
│   ├── scenes/                    # Three-act narrative builders & Blender scene packer
│   │   ├── act1_impact.py         # Act I: raindrop bullet-time & radial peel
│   │   ├── act2_studio.py         # Act II: curved console, volumetric steam, and glitch
│   │   ├── act3_metropolis.py     # Act III: sculpted skyline, flying traffic, EMP dome, cosmos
│   │   └── build.py               # Assembles and packs build/layer_n.blend
│   ├── rendering/                 # Headless Cycles execution & dispatch
│   │   ├── worker.py              # Single-node Cycles AUTO / OptiX / CUDA / CPU frame worker
│   │   └── dispatcher.py          # Resumable local multi-GPU / CPU & optional SSH dispatcher
│   └── post/                      # Post-production & mastering
│       ├── optics.py              # Bloom, anamorphic streaks, glass breakthrough, glitch, titles
│       ├── grade.py               # Parallel optical grading, verification, and contact sheet
│       ├── audio.py               # Deterministic 48 kHz stereo score synthesizer
│       └── master.py              # Integrity verification, FFmpeg encode, and still extraction
├── requirements.txt
└── LICENSE
```

Runtime build caches (`build/`) and final binary masters (`output/`) are gitignored to keep the repository lightweight.

---

## Reproduction

### Prerequisites
- **Blender 4.2 LTS** (in `PATH`, or set `BLENDER_BIN=/path/to/blender`)
- **Python 3.10+** with packages from `requirements.txt`
- **FFmpeg** (`ffmpeg` and `ffprobe` in `PATH`, or set `FFMPEG_BIN` / `FFPROBE_BIN`)
- An NVIDIA RTX GPU (`OptiX` / `CUDA`) is recommended for full-sequence rendering; CPU rendering (`--backend CPU`) works out of the box.

```bash
pip install -r requirements.txt
```

### Run the Full Pipeline

```bash
# 1. Generate procedural textures into build/textures/
python3 -m src.core.textures

# 2. Assemble and pack build/layer_n.blend
blender -b --python-exit-code 1 -P src/scenes/build.py

# 3. Render preview keyframes (16 frames) or the full 1,020-frame sequence
python3 -m src.rendering.dispatcher                      # 16 keyframes (AUTO: OptiX -> CUDA -> CPU)
python3 -m src.rendering.dispatcher --full --gpus 0      # Full sequence on local GPU 0
# Optional CPU rendering:
# python3 -m src.rendering.dispatcher --backend CPU 74 391 810
# Optional remote SSH multi-GPU farm:
# python3 -m src.rendering.dispatcher --full --remote-host <host> --remote-blender <path>

# 4. Run parallel optical grading and verification
python3 -m src.post.grade --full

# 5. Synthesize the 48 kHz stereo soundtrack (output/layer_n.wav)
python3 -m src.post.audio

# 6. Verify all 1,020 frames + audio, encode output/layer_n.mp4, and refresh contact sheet
python3 -m src.post.master
```

### Re-baking the Nested Camera Plates (Optional)
Pre-baked plates are tracked under `assets/plates/` so step 2 runs in a single pass. To re-bake them from scratch:
1. Build Act I only (`blender -b --python-exit-code 1 -P src/scenes/build.py -- --macro`), render frame `270`, and copy `build/raw/0270.png` to `assets/plates/viewport.png`.
2. Re-run `python3 -m src.core.textures`, rebuild the full scene, render frame `532`, copy `build/raw/0532.png` to `assets/plates/penthouse_window.png`, and rebuild `build/layer_n.blend`.

---

## License

MIT License © 2026 [ZJUCQR](LICENSE)
