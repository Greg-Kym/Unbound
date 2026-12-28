# UNBOUND — Prompt Engineering Bible: 05 Blender 4.2 & Godot 4.7 Code Prompts

Reusable engineering prompt templates to ensure every procedural 3D asset and Godot script stays clean, mobile-optimized, and visually faithful to `00_style_lock.md`.

---

## 1. Headless Blender 4.2 `.glb` Generator Prompt Template

All environment and prop generators live in `tools/blender/` and execute via:
```powershell
blender --background --python tools/blender/gen_<asset>.py -- --out game/assets/models/<asset>.glb
```

### Mandatory Geometry Rules (No Boxy Prototypes!)
1. **Never emit raw sharp-edged cubes:** Every structural edge must receive a `BEVEL` modifier (`segments=2`, width `0.015–0.04 m`) plus subtle vertex displacement / slight crooked architectural warp (`1°–3°` organic skew) for *Little Nightmares* handcrafted silhouettes.
2. **Vertex Ambient Occlusion Baking:** Bake per-vertex cavity AO into a vertex color layer (`Color` / `Col`) or clean non-overlapping UV2 lightmap coordinates so corners darken naturally in Godot without expensive real-time SSAO.
3. **Mobile Polycount Budgets:**
   - Hero modular props (Giant Bed, Cast-Iron Stove, Colossal Gear Wheel): `1,500 – 4,500 tris`
   - Structural modules (Roof Bay, Dorm Wall, Brick Arch): `400 – 1,500 tris`
   - Small props (Tin Can, Crate, Hanging Lantern, Drawer): `150 – 600 tris`
   - Player Kids (Rigged): `2,200 – 3,500 tris` each
   - The Matron (Rigged Boss): `6,000 – 9,000 tris`
4. **Pivot & Collision Naming:**
   - Origin placed cleanly at floor contact center `(0, 0, 0)` with `+Z` facing camera or `-Z` forward consistent with Godot (`+Y` up).
   - Export Godot collision hint suffixes (`-col`, `-colonly`) where appropriate so level assembly is automatic.
5. **Material Slot Naming:** Always assign named PBR slots (`mat_worn_wood`, `mat_rusted_iron`, `mat_wet_slate`, etc.) so Godot automatically maps our shared Fresnel/ORM shaders on import.

---

## 2. Godot 4.7 Mobile Vulkan Shader & Script Prompt Template

When prompting new gameplay or rendering modules in `game/`:

- **Renderer:** Strictly `gl_compatibility` avoided — target **Vulkan `mobile`** rendering method (`rendering_method="mobile"`).
- **Multiplayer Discipline:**
  - All networked entities read authority from `NetworkManager` (never hardcode `ENet` inside player/puzzle scripts).
  - Shared physics props (crates, levers, gears, sluice gate) and **The Matron AI** are strictly **Host-authoritative** (`multiplayer.is_server()`), replicated cleanly via `MultiplayerSynchronizer` + reliable RPCs for discrete events (grab, boost, throw can, checkpoint trigger).
  - Solo mode runs with `OfflineMultiplayerPeer` / local authority so 100% of game logic executes identically offline and on LAN.
- **Mobile Input Discipline:**
  - Every action maps cleanly to both **Touch Controls** (`TouchHUD`) AND **Keyboard/Gamepad** (WASD/Arrows + Space/E/Ctrl/F) so we can test fast on Windows desktop *and* seamlessly on the **Infinix GT 30 Pro** via USB `adb`.
- **Clean Architecture:** Typed GDScript (`class_name`, strict static types, signals over tight coupling, exported tweakable `@export` parameters).
