# UNBOUND — Prompt Engineering Bible: 03 PBR Materials & Shaders

This guide locks both our **seamless PBR texture generation prompts** and our **Godot 4.7 Mobile Vulkan shader specifications** so every surface in Chapter 1 delivers tactile grit and real roughness separation at 60 FPS on Android.

---

## 1. Seamless PBR Albedo Texture Prompts (1024×1024 Mobile Budget)

Use these prompts when generating base textures (then derive Normal, Roughness, and AO maps procedurally via Python/Pillow/OpenCV or Blender baking into packed `ORM` textures to save mobile VRAM!):

### A. Wet Slate Roof Shingles (`mat_wet_slate`)
> Seamless tileable top-down PBR albedo texture of aged crooked Victorian dark slate roof shingles (`#1C2733`), chipped beveled edges, faint damp moss tucked into horizontal overlap crevices, subtle rainwater streak darkening, flat even diffuse lighting with no directional shadows, matte stone body with damp slick patches, stylized painterly realism suitable for Little Nightmares. 1:1 square, seamless edges, no text.

### B. Peeling Damp Olive Wallpaper (`mat_dorm_wallpaper`)
> Seamless tileable PBR albedo texture of decaying Victorian damask wallpaper in faded muted olive-green (`#2E352B`), stained water-damage blotches near the bottom, curling peeled seams exposing dark damp plaster underneath, aged grime, flat diffuse lighting, zero baked directional shadows, stop-motion miniature tactile aesthetic. 1:1 square, seamless, no text.

### C. Creaking Splintered Floorboards (`mat_worn_wood`)
> Seamless tileable PBR albedo texture of wide aged dark oak wooden floorboards (`#3B281E`), deep dark plank seams, subtle wood grain splits, scuffed dusty center lanes and damp dark grime along plank gaps, flat diffuse lighting, tactile miniature PBR realism. 1:1 square, seamless, no text.

### D. Greasy Checkered Kitchen Tiles (`mat_kitchen_tile`)
> Seamless tileable PBR albedo texture of aged terracotta and dark slate-charcoal ceramic kitchen floor tiles, cracked corners, deep dark stained grout lines, subtle greasy sheen variation patches, flat diffuse lighting, tactile dark diorama aesthetic. 1:1 square, seamless, no text.

### E. Submerged Damp Cellar Brick (`mat_cellar_brick`)
> Seamless tileable PBR albedo texture of ancient subterranean weathered dark masonry bricks with deep recessed mortar joints, dark water-line algae staining, tiny hairline cracks, flat diffuse lighting, dark atmospheric horror aesthetic. 1:1 square, seamless, no text.

### F. Rusted Cast Iron & Clockwork Metal (`mat_rusted_iron`)
> Seamless tileable PBR albedo texture of heavy hammered dark cast iron with flaking burnt-umber rust patches, oily worn bolt edges, micro-pitted corrosion, flat diffuse lighting, dark industrial horror aesthetic. 1:1 square, seamless, no text.

---

## 2. Mobile Shader Specification Matrix (Godot 4.7 `.gdshader`)

| Shader File | Technique Mapped | Key Uniforms & Mobile Optimization |
|---|---|---|
| `fresnel_rim_pbr.gdshader` | PBR + Fresnel Rim Light + World Grime | `albedo_tex`, `normal_tex`, `orm_tex`, `rim_color`, `rim_power` (`3.5`), `wetness` (`0..1` lowers roughness & boosts specular) |
| `volumetric_shaft.gdshader` | Volumetric Light Beams ("see the air") | Additive unshaded mesh cone, view-angle Fresnel edge fade (kills hard cone borders), dual-layer scrolling 2D noise dust, depth-fade near solid geometry (`hint_depth_texture`) |
| `planar_water_caustics.gdshader` | Planar Reflections + Water Caustics + Rain Ripples | Samples half-res mirrored `SubViewportTexture`, perturbs UVs with scrolling dual normal waves + circular rain ripple rings, blends dark water absorption + edge foam |
| `caustic_projector.gdshader` | Sunken Wall Water Caustics | Scrolling dual-layer Voronoi caustic texture projected via `Decal` or additive wall shader masked by `world_pos.y < water_level` |
| `backlit_cloth_sss.gdshader` | Lightweight Subsurface Scattering | Standard PBR + cheap view-aligned wrap/back-light term (`pow(clamp(dot(-L, V), 0.0, 1.0), 3.0) * thickness_mask`) for tattered bedsheets, curtains, and paper lanterns |
| `contact_shadow_decal.gdshader` | Grounding Shadows (Zero Floating) | Soft radial falloff `Decal` projected directly beneath each character's feet, attenuating smoothly with jump height `y_dist` |
| `rain_streak_particle.gdshader` | Cinematic Rain | Camera-facing stretched translucent streaks tinted slightly by nearby lights + ground-impact splash ring emitters |

---

## 3. Quality Presets (Android Scaling)

| Setting | Ultra *(Infinix GT 30 Pro)* | Balanced *(Mid-Range)* | Battery *(Low-End)* |
|---|---|---|---|
| Render Scale | `1.0` (native) | `0.85` | `0.70` |
| Target FPS | `60` (optional `90/120` toggle) | `60` | `30 / 60` |
| Planar Water Resolution | `0.5×` viewport | `0.35×` viewport | Reflection probe + caustics only |
| Shadow Atlas Size | `2048` Soft Medium | `1024` Soft Low | `1024` Hard + Contact Decals |
| Emissive Glow / Bloom | High quality bicubic | Standard | Fast single-pass |
| Rain / Dust Particles | `100%` density | `60%` density | `35%` density |
