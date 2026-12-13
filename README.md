<div align="center">

# Script2Cinema

**Pure Python Scripts to Full HD 3D Sci-Fi Cinema**

Pure code builds complete 3D short films. Every mesh, shader, ocean surface, camera track, optical pass, stereo soundscape comes from Python scripts. Zero downloaded 3D models. Zero stock footage. Zero audio samples.

[![Download Masters](https://img.shields.io/badge/Release-Download%20Full%20HD%20MP4s-0ea5e9?style=for-the-badge&logo=github)](https://github.com/ZJUCQR/Script2Cinema/releases/tag/release)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)](requirements.txt)
[![Blender 4.2 LTS](https://img.shields.io/badge/Blender-4.2%20LTS%20Cycles-f5792a?style=for-the-badge&logo=blender&logoColor=white)](https://www.blender.org/)
[![License MIT](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)

[Examples](#examples) · [Example 1](#example-1) · [Example 2](#example-2) · [Quick Start](#quick-start) · [Structure](#repository-structure) · [Specs](#master-specifications)

</div>

---

## Examples

Two finished Full HD masters live in the [GitHub Release](https://github.com/ZJUCQR/Script2Cinema/releases/tag/release).

| Example | Theme | Runtime | Resolution | Size | Direct Download |
|---|---|---|---|---|---|
| **Example 1** | Simulation hypothesis, radial reality peel, nested cosmos | 34.00 s · 1020 frames | 1920x1080 · 30 fps | 219 MiB | [`example_1.mp4`](https://github.com/ZJUCQR/Script2Cinema/releases/download/release/example_1.mp4) |
| **Example 2** | Alien ocean world, 1000 m tsunami escape, first-person visor HUD | 36.00 s · 1080 frames | 1920x1080 · 30 fps | 127 MiB | [`example_2.mp4`](https://github.com/ZJUCQR/Script2Cinema/releases/download/release/example_2.mp4) |

### Core Properties

- **Zero external assets.** Python scripts build every mesh, texture map, Cycles shader graph, optical pass, audio waveform.
- **Deterministic generation.** Fixed random seeds reproduce procedural textures, 48 kHz stereo soundtracks bit for bit.
- **Portable rendering.** Headless Cycles workers pick OptiX, CUDA, CPU automatically. Local multi-GPU machines, SSH farms resume from frame journals.

---

## Example 1

A 34-second three-act short on nested simulated realities. Macro raindrop refraction peels into CAD wireframe. The camera pulls back into a midnight studio monitor, breaks out through rain-streaked glass into a cyber metropolis, dissolves into an infinite geometric lattice.

<div align="center">
  <img src="examples/example_1/assets/gallery/contact_sheet.jpg" alt="Example 1 4x4 Contact Sheet" width="100%"/>
</div>

### Generation Pipeline

<div align="center">
  <img src="examples/example_1/assets/diagrams/pipeline.png" alt="Example 1 End to End Procedural Pipeline" width="100%"/>
</div>

<br/>

| Stage | Module | Role | Output |
|---|---|---|---|
| **01 Textures** | [`src/core/textures.py`](examples/example_1/src/core/textures.py) | Generates bokeh plates, storm clouds, building facades, studio monitor telemetry | `build/example_1/textures/*.png` |
| **02 Scene Build** | [`src/core/`](examples/example_1/src/core) · [`src/scenes/build.py`](examples/example_1/src/scenes/build.py) | Assembles 335 objects, 97 materials, 3 cameras, AgX color management, motion blur | `build/example_1/example_1.blend` |
| **03 Cycles Render** | [`src/rendering/dispatcher.py`](examples/example_1/src/rendering/dispatcher.py) · [`worker.py`](examples/example_1/src/rendering/worker.py) | Renders 1020 Full HD frames on GPU or CPU with resumable journaling | `build/example_1/raw/0001..1020.png` |
| **04 Optical Grade** | [`src/post/optics.py`](examples/example_1/src/post/optics.py) · [`grade.py`](examples/example_1/src/post/grade.py) | Adds multi-scale bloom, anamorphic streaks, radial burst blur, chromatic glitch, titles | `build/example_1/graded/0001..1020.png` |
| **05 Audio Score** | [`src/post/audio.py`](examples/example_1/src/post/audio.py) | Synthesizes rain, water bubble drops, Shepard riser, brass swells, silence gate, EMP sub-drop | `output/example_1.wav` |
| **06 Mastering** | [`src/post/master.py`](examples/example_1/src/post/master.py) | Audits all 1020 frames, encodes H.264 CRF 17 with 192 kbps AAC, validates decode, builds contact sheet | `output/example_1.mp4` |

### Key Techniques

<div align="center">
  <img src="examples/example_1/assets/diagrams/techniques.png" alt="Example 1 Core Procedural Techniques" width="100%"/>
</div>

<br/>

- **World-space 3D shader peel.** Every material in [`src/core/shaders.py`](examples/example_1/src/core/shaders.py) evaluates 3D Euclidean distance perturbed by 3D noise inside Cycles. Expanding wavefronts shift every surface across photoreal PBR, glowing cyan-gold ion front, alabaster clay, luminous CAD wireframe.
- **Recursive camera plates.** Pre-baked plates in [`examples/example_1/assets/plates/`](examples/example_1/assets/plates) bridge three spatial scales cleanly. Frame 270 feeds the curved studio display. Frame 532 feeds the backlit penthouse glass.

### Visual Gallery

#### Act I · Impact and Radial Peel · 00:00 to 00:09 · Frames 1 to 270

A macro camera tracks a raindrop falling toward wet nocturnal glass, locks into bullet-time, triggers a radial shockwave from impact, orbits suspended wireframes.

| Bullet-Time Impact · F0074 | 3D Radial Reality Peel · F0143 |
|---|---|
| ![Example 1 Act I Impact](examples/example_1/assets/gallery/act1_impact.jpg) | ![Example 1 Act I Radial Peel](examples/example_1/assets/gallery/act1_radial_peel.jpg) |

#### Act II · Recursive Studio and Desync · 00:09 to 00:18 · Frames 271 to 540

The camera pulls back out of a curved ultrawide workstation displaying Act I. Steam rising from a ceramic mug and a holographic miniature city glitch into wireframe. Camera acceleration breaks through rain-streaked glass.

| Minimalist Dark Workstation · F0391 | Desync Glitch Flash · F0444 |
|---|---|
| ![Example 1 Act II Studio](examples/example_1/assets/gallery/act2_studio.jpg) | ![Example 1 Act II Glitch](examples/example_1/assets/gallery/act2_glitch.jpg) |

#### Act III · Metropolis EMP and Nested Cosmos · 00:18 to 00:34 · Frames 541 to 1020

An aerial climb reveals obsidian towers, volumetric searchlights, neon traffic lanes. Motion and sound drop to total silence for 15 frames. A spherical EMP dome erupts from the penthouse core, strips the skyline to glowing lattice, reveals nested holographic cosmos cubes.

| Rainy Metropolis FPV · F0652 | 3D Spherical EMP Climax · F0810 |
|---|---|
| ![Example 1 Act III Metropolis](examples/example_1/assets/gallery/act3_metropolis.jpg) | ![Example 1 Act III EMP Climax](examples/example_1/assets/gallery/act3_emp_climax.jpg) |

| Nested Cosmos · F0952 | Final Reveal · F1005 |
|---|---|
| ![Example 1 Act III Nested Layers](examples/example_1/assets/gallery/act3_nested_layers.jpg) | ![Example 1 Act III Title](examples/example_1/assets/gallery/act3_title.jpg) |

---

## Example 2

A 36-second survival escape across a shallow alien ocean under extreme time dilation. One hour equals seven years. An astronaut wades through knee-deep surf toward wreckage, recovers a flight recorder, sprints back ahead of a kilometer-tall tsunami wall, seals the rear airlock, ignites vertical thrusters into orbit.

<div align="center">
  <img src="examples/example_2/assets/gallery/contact_sheet.jpg" alt="Example 2 4x4 Contact Sheet" width="100%"/>
</div>

### Generation Pipeline

<div align="center">
  <img src="examples/example_2/assets/diagrams/pipeline.png" alt="Example 2 End to End Procedural Pipeline" width="100%"/>
</div>

<br/>

| Stage | Module | Role | Output |
|---|---|---|---|
| **01 Flow Maps** | [`src/core/textures.py`](examples/example_2/src/core/textures.py) | Bakes 6144x2048 turbulent tsunami spindrift sheets, overcast alien sky maps | `build/example_2/maps/*.jpg` |
| **02 Per-Frame World** | [`src/core/stage.py`](examples/example_2/src/core/stage.py) · [`shaders.py`](examples/example_2/src/core/shaders.py) · [`scenes/`](examples/example_2/src/scenes) | Rebuilds hyperbolic ocean grids, curling wave wall, lander hull, wreckage, EVA glove each frame | `build/example_2/example_2.blend` |
| **03 Cycles Render** | [`src/rendering/dispatcher.py`](examples/example_2/src/rendering/dispatcher.py) · [`worker.py`](examples/example_2/src/rendering/worker.py) | Renders 1080 Full HD frames with adaptive AgX shading, cut-aware shutter blur | `build/example_2/raw/0001..1080.png` |
| **04 Visor Optics** | [`src/post/optics_hud.py`](examples/example_2/src/post/optics_hud.py) · [`grade.py`](examples/example_2/src/post/grade.py) | Composites fog, beacon smoke, splashing spray, refractive visor droplets, live ECG HUD, titles | `build/example_2/graded/0001..1080.png` |
| **05 Audio Score** | [`src/post/audio.py`](examples/example_2/src/post/audio.py) | Synthesizes 1.25 s clock ticks, rising heartbeats, breathing, foot splashes, thruster roar, pipe organ | `output/example_2.wav` |
| **06 Mastering** | [`src/post/master.py`](examples/example_2/src/post/master.py) | Audits all 1080 frames, verifies 0.4 s ignition silence drop, encodes H.264 CRF 17 with 192 kbps AAC | `output/example_2.mp4` |

### Key Procedural Systems

- **Dynamic per-frame tsunami geometry.** A hyperbolic sinh grid concentrates mesh density near camera footsteps. A 1561x451 animated wave mesh curls overhead up to 1000 m high with shader-driven spindrift veins.
- **First-person helmet optics and telemetry.** Display-referred float compositing layers sea mist, flashing beacon halos, refractive glass droplets along the visor rim, live countdown clock, dynamic distance targets, rising 84 to 178 BPM ECG trace.
- **Physics-synced stereo audio.** Every foot splash locks to camera stride troughs. Heartbeat audio shares the exact cardiac phase curve driving the visor ECG. A complete 0.4 s audio vacuum precedes vertical rocket ignition and pipe organ climax.

### Visual Gallery

#### Act I · Wading Toward the Wall · 00:00 to 00:10 · Frames 1 to 300

The astronaut steps off the lander ramp into knee-deep alien water. Distant clouds resolve into an advancing kilometer-high wall of ocean.

| Stepping Off the Ramp · F0012 | Rising Tsunami Horizon · F0223 |
|---|---|
| ![Example 2 Act I Ramp](examples/example_2/assets/gallery/act1_ramp.jpg) | ![Example 2 Act I Wave](examples/example_2/assets/gallery/act1_wave.jpg) |

#### Act II · Data Core Recovery and Sprint · 00:10 to 00:23 · Frames 301 to 690

An EVA glove grabs the weathered orange flight recorder at the smoking wreckage. A 180-degree spin launches a desperate sprint back toward the lander under darkening surf.

| Recovering the Data Core · F0365 | Sprint Back to Lander · F0506 |
|---|---|
| ![Example 2 Act II Black Box](examples/example_2/assets/gallery/act2_blackbox.jpg) | ![Example 2 Act II Sprint](examples/example_2/assets/gallery/act2_sprint.jpg) |

#### Act III · Airlock Seal and Orbital Escape · 00:23 to 00:36 · Frames 691 to 1080

The rear ramp slams shut against the towering dark wall. Canopy view locks onto overhead clouds. Four-tenths of a second of silence precedes twin blue ion plumes blasting clear over the crest into orbit.

| Sealing Rear Airlock · F0723 | Cockpit Ignition Lock · F0781 |
|---|---|
| ![Example 2 Act III Sealing](examples/example_2/assets/gallery/act3_sealing.jpg) | ![Example 2 Act III Cockpit](examples/example_2/assets/gallery/act3_cockpit.jpg) |

| Vertical Ion Liftoff · F0804 | Crest Clearance Ascent · F0968 |
|---|---|
| ![Example 2 Act III Ignition](examples/example_2/assets/gallery/act3_ignition.jpg) | ![Example 2 Act III Ascent](examples/example_2/assets/gallery/act3_ascent.jpg) |

---

## Quick Start

### Prerequisites

- Python 3.10 or newer
- Blender 4.2 LTS in `PATH` or via `BLENDER_BIN`
- FFmpeg and FFprobe in `PATH` or via `FFMPEG_BIN` and `FFPROBE_BIN`
- NVIDIA RTX GPU recommended for full-sequence OptiX or CUDA rendering
- CPU fallback via `--backend CPU` works with zero GPU

```bash
git clone https://github.com/ZJUCQR/Script2Cinema.git
cd Script2Cinema
pip install -r requirements.txt
```

### Reproduce Example 1

```bash
cd examples/example_1

# 1. Generate procedural textures
python3 -m src.core.textures

# 2. Assemble and pack the 3-act Cycles scene
blender -b --python-exit-code 1 -P src/scenes/build.py

# 3. Render 16 preview keyframes or all 1020 frames
python3 -m src.rendering.dispatcher
python3 -m src.rendering.dispatcher --full --gpus 0

# 4. Run parallel optical finishing and PNG verification
python3 -m src.post.grade --full

# 5. Synthesize the 48 kHz stereo soundtrack
python3 -m src.post.audio

# 6. Audit all frames and encode output/example_1.mp4
python3 -m src.post.master
```

### Reproduce Example 2

```bash
cd examples/example_2

# 1. Bake procedural tsunami and sky flow maps
python3 -m src.core.textures

# 2. Optional: save packed hero snapshot build/example_2/example_2.blend
blender -b --python-exit-code 1 -P src/scenes/build.py

# 3. Render 16 preview keyframes or all 1080 frames
python3 -m src.rendering.dispatcher
python3 -m src.rendering.dispatcher --full --gpus 0

# 4. Scan neighbor exposure continuity on raw frames
python3 -m src.post.grade --scan

# 5. Run parallel visor optics grading and HUD compositing
python3 -m src.post.grade --full

# 6. Synthesize the 48 kHz stereo soundtrack
python3 -m src.post.audio

# 7. Audit all frames and encode output/example_2.mp4
python3 -m src.post.master
```

<details>
<summary><strong>Advanced Options · CPU Smoke Tests, Remote SSH Rendering, Plate Re-Bake</strong></summary>

#### CPU Single-Frame Smoke Test

```bash
# Example 1
cd examples/example_1
python3 -m src.rendering.dispatcher --backend CPU 74 391 810
python3 -m src.post.grade 74 391 810

# Example 2
cd examples/example_2
python3 -m src.rendering.dispatcher --backend CPU 12 223 804
python3 -m src.post.grade 12 223 804
```

#### Remote Multi-GPU SSH Farm

```bash
python3 -m src.rendering.dispatcher --full \
  --remote-host <ssh-host> \
  --remote-blender /path/to/blender \
  --exclude-gpus 0
```

#### Re-Bake Example 1 Nested Plates

Tracked plates in `examples/example_1/assets/plates/` allow single-pass builds. Fresh plate generation uses two steps.

1. Run `blender -b --python-exit-code 1 -P src/scenes/build.py -- --macro`, render frame 270, copy `build/example_1/raw/0270.png` to `assets/plates/viewport.png`.
2. Run `python3 -m src.core.textures`, rebuild the full scene, render frame 532, copy `build/example_1/raw/0532.png` to `assets/plates/penthouse_window.png`, rebuild `build/example_1/example_1.blend`.

</details>

---

## Repository Structure

```text
Script2Cinema/
├── examples/
│   ├── example_1/
│   │   ├── assets/
│   │   │   ├── diagrams/              # pipeline.png, techniques.png
│   │   │   ├── gallery/               # Decoded 1080p stills and 4x4 contact sheet
│   │   │   └── plates/                # Pre-baked nested camera plates
│   │   └── src/
│   │       ├── config.py              # Paths, timeline constants, font and binary lookup
│   │       ├── core/                  # geometry.py, shaders.py, textures.py
│   │       ├── scenes/                # act1_impact.py, act2_studio.py, act3_metropolis.py, build.py
│   │       ├── rendering/             # worker.py, dispatcher.py
│   │       └── post/                  # optics.py, grade.py, audio.py, master.py
│   └── example_2/
│       ├── assets/
│       │   ├── diagrams/              # pipeline.png
│       │   └── gallery/               # Decoded 1080p stills and 4x4 contact sheet
│       └── src/
│           ├── config.py              # Paths, timeline constants, font and binary lookup
│           ├── core/                  # timeline.py, textures.py, shaders.py, stage.py
│           ├── scenes/                # act1_wade.py, act2_sprint.py, act3_launch.py, build.py
│           ├── rendering/             # worker.py, dispatcher.py
│           └── post/                  # optics_hud.py, grade.py, audio.py, master.py
├── requirements.txt
├── LICENSE
└── README.md
```

Build caches in `build/` and rendered masters in `output/` stay gitignored.

---

## Master Specifications

| Parameter | Example 1 | Example 2 |
|---|---|---|
| Resolution and Rate | 1920x1080 · 30 fps · 1020 frames · 34.00 s | 1920x1080 · 30 fps · 1080 frames · 36.00 s |
| Render Engine | Blender 4.2 LTS · Cycles · AgX Medium High Contrast | Blender 4.2 LTS · Cycles · AgX Medium High Contrast |
| Video Bitstream | H.264 · yuv420p · CRF 17 · slow · faststart | H.264 · yuv420p · CRF 17 · slow · faststart |
| Audio Stream | 48 kHz Stereo PCM to AAC 192 kbps · peak 0.85 | 48 kHz Stereo PCM to AAC 192 kbps · peak 0.85 |
| Release Asset | [`example_1.mp4`](https://github.com/ZJUCQR/Script2Cinema/releases/download/release/example_1.mp4) · 219 MiB | [`example_2.mp4`](https://github.com/ZJUCQR/Script2Cinema/releases/download/release/example_2.mp4) · 127 MiB |

---

## License

MIT License © 2026 **ZJUCQR**. See [LICENSE](LICENSE).
