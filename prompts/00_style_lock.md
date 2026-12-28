# UNBOUND — Prompt Engineering Bible: 00 Master Style Lock

This document defines the **single source of truth** for all visual, shader, material, and 3D asset prompts in **UNBOUND**. Every downstream prompt (characters, boss, environments, PBR maps, Blender generators) must inherit these tokens so the entire game reads as one cohesive studio title.

---

## 1. Visual Pillar Formula ("Chiaroscuro Diorama")

```text
[STYLE CORE] = 2.5D side-scrolling atmospheric horror diorama blending Limbo's razor-sharp dark silhouettes, layered fog, glowing pinprick eyes, and monumental scale with Little Nightmares' tactile miniature clay/stop-motion PBR realism, warped domestic architecture, heavy rain, and selective vibrant light anchors.
```

### Mandatory Visual DNA Tokens
- **Camera & Framing:** `2.5D side-view dollhouse diorama perspective, slight wide-angle architectural tilt, shallow Z-depth play lane, foreground silhouette framing elements out of focus, vast ominous background depth`
- **Lighting & Atmosphere:** `chiaroscuro high-contrast lighting, dramatic volumetric god rays cutting through dusty air, dense exponential background mist, cool slate-blue shadows contrasting warm saturated practical light sources, subtle Fresnel rim lighting outlining silhouettes, grounded soft contact shadows`
- **Material & Surface Realism:** `tactile PBR surfaces, pronounced roughness contrast between wet glistening surfaces (rain-slick slate, oil-stained tiles, puddles, glass lenses) and dry matte decay (splintered wood, rusted iron, peeling damp wallpaper, dusty cloth), rich ambient occlusion in every crevice`
- **Post-Processing Look:** `ACES filmic color grading, lush controlled emissive bloom on flames, lanterns, beacons and glowing eyes, subtle dark vignette, fine photographic film grain, stop-motion miniature cinematic quality`

### Strict Negative Constraints (Always Exclude)
```text
NO UI HUD elements, NO text, NO logos, NO watermarks, NO anime or cartoon cel-shading, NO clean modern glossy sci-fi plastic, NO flat evenly-lit ambient lighting, NO realistic detailed human faces on children, NO cluttered bright rainbow backgrounds, NO floating ungrounded objects
```

---

## 2. Official Color Palette & Hex Anchor Table

Keep **80–85% of every frame** in the Moody Base Palette so the **15–20% Vibrant Light Anchors** punch vibrantly on AMOLED mobile displays without destroying horror tension.

| Role | Name | Hex | Linear / Shader Usage |
|---|---|---|---|
| **Base Shadow** | Abyss Ink | `#0A0D12` | Deep foreground silhouettes, vignette edges |
| **Base Midtone** | Storm Slate | `#1C2733` | Night rain sky, misty rooftops, steel rafters |
| **Base Interior** | Damp Olive Wall | `#2E352B` | Dormitory peeling wallpaper, mossy stone |
| **Base Wood/Rust** | Aged Timber | `#3B281E` | Creaking floorboards, bedframes, rusted gears |
| **Fog Highlight** | Pale Mist | `#8DA3B5` | Moonlit window beams, distant chasm haze |
| **Accent P1 (Ember)** | Saffron Raincoat | `#F2B705` | P1 cloak albedo & warm amber lantern `#FF9E2C` |
| **Accent P2 (Moss)** | Storm Cyan Poncho | `#19B5B8` | P2 cloak albedo & eerie cyan lantern `#3CE8E8` |
| **Accent P3 (Rust)** | Signal Crimson | `#D93829` | P3 scarf-cloak albedo & hearth glow `#FF5A36` |
| **Accent P4 (Ash)** | Moonlight Lavender | `#B8A9E6` | P4 cloak albedo & pale moonlight glow `#D4C8FF` |
| **Hazard / Fire** | Furnace Ember | `#FF6B1A` | Oven core, sparks, emissive bloom peaks |
| **Boss Beam** | Sickly Brass-Green | `#C9D97E` | The Matron's sweeping volumetric lantern cone |

---

## 3. Scale Ratio Standard (Critical for Blender & Godot)

To nail the terrifying *Little Nightmares* / *Limbo* vulnerability:
- **Player Kids Height:** `0.85 m` (compact miniature proportion: slightly oversized hooded head ~1:3.5 head-to-body ratio, slender limbs, bare/booted tiny feet).
- **Standard Furniture (Bed / Table / Dresser):** `2.4 m – 4.5 m` tall (players can walk comfortably *under* beds and climb dresser drawers like stairs).
- **The Matron (Chapter 1 Boss):** `4.8 m` hunched (`~5.6x` player height) with disproportionately long arms (`2.6 m` reach) so her hands can sweep deep under beds and through ceiling grates.
- **Colossal Set-Pieces (Cellar Gear Wheel / Tower):** `10 m – 35 m+` for monumental *Limbo* silhouette scale.

---

## 4. Prompt Assembly Template

When generating any new concept art or texture reference, assemble prompts in this exact slot order:

```text
[SUBJECT & ACTION] + [SCALE & SILHOUETTE SPEC] + [ENVIRONMENT & PROPS] + [STYLE CORE] + [LIGHTING & ATMOSPHERE] + [PALETTE ANCHORS] + [CAMERA & ASPECT] + [NEGATIVE CONSTRAINTS]
```
