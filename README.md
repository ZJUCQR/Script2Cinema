<div align="center">

# Script2Cinema

**Pure Python Framework for Full HD 3D Cinema**

A unified code-driven video generation framework. Every 3D mesh, material graph, camera curve, optical pass, stereo soundscape compiles directly from Python scripts. Zero external 3D models. Zero stock footage. Zero audio samples.

[![Download Videos](https://img.shields.io/badge/Release-Download%20Full%20HD%20Videos-0ea5e9?style=for-the-badge&logo=github)](https://github.com/ZJUCQR/Script2Cinema/releases/tag/release)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)](requirements.txt)
[![Blender 4.2 LTS](https://img.shields.io/badge/Blender-4.2%20LTS%20Cycles-f5792a?style=for-the-badge&logo=blender&logoColor=white)](https://www.blender.org/)

[How It Works](#how-it-works) · [Videos](#videos) · [Quick Start](#quick-start) · [Architecture](#architecture)

</div>

---

## How It Works

Script2Cinema organizes procedural filmmaking into a single six-stage pipeline shared across every video.

<div align="center">
  <img src="assets/architecture.png" alt="Script2Cinema Unified Procedural Video Generation Framework" width="100%"/>
</div>

<br/>

| Stage | Module | Role | Output |
|---|---|---|---|
| **01 Maps** | `src/core/textures.py` | Bakes seeded procedural textures, skies, flow fields, screen plates | `build/*/maps` · `textures` |
| **02 World** | `src/core/` · `src/scenes/` | Constructs 3D geometry, Cycles shader graphs, lighting, camera curves | `build/*/*.blend` |
| **03 Render** | `src/rendering/` | Dispatches headless Blender 4.2 Cycles across OptiX, CUDA, CPU with frame journals | `build/*/raw/*.png` |
| **04 Optics** | `src/post/grade.py` | Runs float32 bloom, atmosphere, HUD overlays, film grain, round-trip PNG checks | `build/*/graded/*.png` |
| **05 Audio** | `src/post/audio.py` | Synthesizes 48 kHz 16-bit stereo foley, ambience, musical score in pure NumPy | `output/*.wav` |
| **06 Master** | `src/post/master.py` | Audits frame sequence, encodes H.264 with 192 kbps AAC, validates full decode | `output/*.mp4` |

### Framework Design

- **Zero external assets.** Python code builds every mesh, shader node, optical filter, audio waveform from scratch.
- **Coupled temporal kernel.** One shared configuration module drives camera trajectories, shader transitions, HUD telemetry, stereo sound cues on identical frame clocks.
- **Hardware portable dispatch.** Workers select OptiX, CUDA, CPU automatically. Crash-resumable journals scale cleanly from one workstation to multi-GPU SSH farms.

---

## Videos

Full HD renders produced by this pipeline live in the [GitHub Release](https://github.com/ZJUCQR/Script2Cinema/releases/tag/release).

| Video | Theme | Runtime | Download |
|---|---|---|---|
| **Video 01** | Simulation hypothesis, 3D world-space shader peel, nested cosmos | 34.00 s · 1020 frames | [`video_01.mp4`](https://github.com/ZJUCQR/Script2Cinema/releases/download/release/video_01.mp4) · 219 MiB |
| **Video 02** | Alien ocean world, 1000 m tsunami escape, first-person visor HUD | 36.00 s · 1080 frames | [`video_02.mp4`](https://github.com/ZJUCQR/Script2Cinema/releases/download/release/video_02.mp4) · 127 MiB |

### Video 01

Macro raindrop refraction peels into CAD wireframe, pulls back into a studio monitor, breaks out through glass into a rainy metropolis, dissolves into nested geometric layers.

<div align="center">
  <img src="videos/video_01/assets/gallery/contact_sheet.jpg" alt="Video 01 4x4 Contact Sheet" width="100%"/>
</div>

| F0074 | F0143 | F0391 | F0444 |
|---|---|---|---|
| ![Video 01 F0074](videos/video_01/assets/gallery/act1_impact.jpg) | ![Video 01 F0143](videos/video_01/assets/gallery/act1_radial_peel.jpg) | ![Video 01 F0391](videos/video_01/assets/gallery/act2_studio.jpg) | ![Video 01 F0444](videos/video_01/assets/gallery/act2_glitch.jpg) |

| F0652 | F0810 | F0952 | F1005 |
|---|---|---|---|
| ![Video 01 F0652](videos/video_01/assets/gallery/act3_metropolis.jpg) | ![Video 01 F0810](videos/video_01/assets/gallery/act3_emp_climax.jpg) | ![Video 01 F0952](videos/video_01/assets/gallery/act3_nested_layers.jpg) | ![Video 01 F1005](videos/video_01/assets/gallery/act3_title.jpg) |

### Video 02

An astronaut wades across a shallow alien ocean toward wreckage, recovers a flight recorder ahead of a kilometer-tall tsunami wall, seals the rear airlock, launches into orbit.

<div align="center">
  <img src="videos/video_02/assets/gallery/contact_sheet.jpg" alt="Video 02 4x4 Contact Sheet" width="100%"/>
</div>

| F0012 | F0223 | F0365 | F0506 |
|---|---|---|---|
| ![Video 02 F0012](videos/video_02/assets/gallery/act1_ramp.jpg) | ![Video 02 F0223](videos/video_02/assets/gallery/act1_wave.jpg) | ![Video 02 F0365](videos/video_02/assets/gallery/act2_blackbox.jpg) | ![Video 02 F0506](videos/video_02/assets/gallery/act2_sprint.jpg) |

| F0723 | F0781 | F0804 | F0968 |
|---|---|---|---|
| ![Video 02 F0723](videos/video_02/assets/gallery/act3_sealing.jpg) | ![Video 02 F0781](videos/video_02/assets/gallery/act3_cockpit.jpg) | ![Video 02 F0804](videos/video_02/assets/gallery/act3_ignition.jpg) | ![Video 02 F0968](videos/video_02/assets/gallery/act3_ascent.jpg) |

---

## Quick Start

### Requirements

- Python 3.10 or newer
- Blender 4.2 LTS in `PATH` or via `BLENDER_BIN`
- FFmpeg with FFprobe in `PATH` or via `FFMPEG_BIN` and `FFPROBE_BIN`
- NVIDIA RTX GPU recommended for full-sequence rendering

### Run Pipeline

Every video exposes the same six commands.

```bash
git clone https://github.com/ZJUCQR/Script2Cinema.git
cd Script2Cinema
pip install -r requirements.txt

# Enter any video directory: videos/video_01 or videos/video_02
cd videos/video_01

python3 -m src.core.textures
blender -b --python-exit-code 1 -P src/scenes/build.py
python3 -m src.rendering.dispatcher --full --gpus 0
python3 -m src.post.grade --full
python3 -m src.post.audio
python3 -m src.post.master
```

<details>
<summary><strong>Execution Options · Keyframe Preview, CPU Mode, Remote SSH Farm</strong></summary>

```bash
# Render 16 preview keyframes locally with automatic backend detection
python3 -m src.rendering.dispatcher

# Render selected frames on CPU without a GPU
python3 -m src.rendering.dispatcher --backend CPU 74 391 810
python3 -m src.post.grade 74 391 810

# Distribute full rendering across an SSH multi-GPU host
python3 -m src.rendering.dispatcher --full \
  --remote-host <ssh-host> \
  --remote-blender /path/to/blender \
  --exclude-gpus 0
```

</details>

---

## Architecture

Every video follows one standardized four-layer layout under `videos/<video_id>/`. Adding a new short film requires implementing these same four layers with zero changes to the execution flow.

```text
Script2Cinema/
├── assets/
│   └── architecture.png       # Unified framework architecture diagram
├── videos/
│   └── <video_id>/
│       ├── assets/            # Gallery stills, contact sheet, optional nested plates
│       └── src/
│           ├── config.py      # Centralized paths, timeline specs, font and binary lookup
│           ├── core/          # Procedural textures, geometry builders, Cycles shader graphs
│           ├── scenes/        # Multi-act choreography and headless Blender scene assembly
│           ├── rendering/     # Single-node Cycles worker and resumable multi-GPU dispatcher
│           └── post/          # Optical compositing, stereo audio synthesis, MP4 mastering
├── requirements.txt
└── README.md
```

Runtime caches under `build/` and rendered masters under `output/` stay gitignored.
