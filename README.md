# UNBOUND

> **A 2.5D atmospheric co-op horror platformer for mobile (2–4 players + Solo), fusing the silhouetted scale and dread of *Limbo* with the tactile dollhouse tension and selective vibrancy of *Little Nightmares*.**

![UNBOUND — Zone 1A Stormy Slate Rooftops](docs/concept_art/zone_1a_rooftops.jpg)

---

## Visual Concept Gallery (Phase 0 Art Bible)

### The Four Unbound — Squad Lineup
*Ember (Saffron Raincoat) · Moss (Storm Cyan Poncho) · Rust (Signal Crimson Scarf-Cloak) · Ash (Moonlight Lavender Cape)*

![The Four Unbound Squad Lineup](docs/concept_art/squad_lineup.jpg)

### Chapter 1: *The Dormitory of Still Water*
| Zone 1B — The Crooked Dormitory & *The Matron* | Zone 1C — The Furnace Kitchen |
| :---: | :---: |
| ![The Matron in the Crooked Dormitory](docs/concept_art/the_matron_dormitory.jpg) | ![The Furnace Kitchen Co-op Puzzle](docs/concept_art/zone_1c_furnace_kitchen.jpg) |

---

## Core Pillars & Engineering Architecture

- **Engine:** **Godot 4.7.2 (`Mobile` Vulkan Renderer)** — native Android (`arm64-v8a`) first, iOS planned post-Chapter 1.
- **3D Pipeline:** **Blender 4.2** headless Python modular/beveled `.glb` generators (`tools/blender/`) + packed ORM PBR material maps (`AO`, `Roughness`, `Metallic`, `Normal`) — zero flat primitive boxes.
- **60 FPS Mobile Cinematic Shaders:**
  - **ACES Filmic Tone Mapping** + tuned **Emissive Bloom** (glowing eyes, lanterns, oven fire, storm beacon)
  - **Fresnel Rim Lighting** for instant silhouette separation on mobile AMOLED screens
  - **Fake Volumetric Light Shafts** (Fresnel-faded dust-noise cones) + exponential depth fog
  - **Contact Shadow Decals** + soft directional PCF shadows + baked vertex/lightmap AO so tiny characters never float
  - **Half-Res Planar Reflections** & projected **Voronoi Water Caustics** on hero puddles and the Flooded Cellar
  - **Lightweight Backlit Cloth Translucency** for tattered bedsheets, curtains, and paper lanterns
  - **Adaptive Mobile Presets:** `Ultra` (tested live on Infinix GT 30 Pro) · `Balanced` · `Battery`
- **Multiplayer (`NetworkManager` Transport Abstraction):**
  - **Phase 1:** Zero-config **Local Wi-Fi LAN** (`ENetMultiplayerPeer` + UDP LAN broadcast room discovery) for 2–4 players, with dynamic puzzle scaling (`1–4` players) and Solo mode.
  - **Phase 2:** Drop-in **Online 4-Letter Room Codes** (WebRTC/Relay) without rewriting gameplay sync.
- **Organic Audio Pipeline:** Hybrid player-recorded voice/Foley (processed for miniature kids & towering monster reverb) layered over seamless procedural horror soundscapes.

---

## Repository Structure

```text
Unbound/
├── README.md
├── docs/
│   ├── GDD.md                    # Game Design & Technical Architecture Document
│   └── concept_art/              # Locked Phase 0 visual concept anchors
├── prompts/                      # Reusable Prompt Engineering Bible
│   ├── 00_style_lock.md          # Master visual DNA, hex palette, scale ratios
│   ├── 01_characters_and_boss.md # Squad & Matron design prompts
│   ├── 02_chapter1_environments.md # Chapter 1 Zones 1A–1D environment prompts
│   ├── 03_pbr_materials_and_shaders.md # Seamless PBR & Godot shader specs
│   ├── 04_audio_and_sfx.md       # Foley, voices & horror ambience specs
│   └── 05_blender_and_code_prompts.md # Blender 4.2 & Godot 4.7 standards
├── tools/                        # Headless Blender 4.2 & audio processing scripts
└── game/                         # Godot 4.7.2 Mobile Vulkan project (Phase 1+)
```

---

## Development Roadmap

- [x] **Phase 0 — Game Plan, Prompt Engineering Bible & Concept Art Anchors**
- [x] **Phase 1 — Godot 4.7 Mobile Vulkan Bootstrap, Shader Suite & USB Playable Build (Infinix GT 30 Pro)**
- [ ] **Phase 2 — Squad Character Controller, Co-op Interactions & 2–4 Player LAN Discovery**
- [ ] **Phase 3 — Chapter 1 Production (*The Dormitory of Still Water*: Zones 1A–1D + *The Matron* AI + Audio)**
- [ ] **Phase 4 — Profiling, Quality Tiers & Chapter 1 Android Release (`v0.1.0`)**
- [ ] **Phase 5 — Online Room Codes, Chapter 2 (*Clockwork Factory*), Chapter 3 (*Signal City*) & iOS Port**
