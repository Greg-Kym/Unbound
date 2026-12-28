# UNBOUND — Game Design & Technical Architecture Document (GDD)

## 1. High Concept
**UNBOUND** is a **2.5D atmospheric co-op horror platformer** for **2–4 players** (with full Solo support) designed for mobile first (**Android** → **iOS**). Inspired by the silhouette purity and towering dread of ***Limbo*** and the tactile 2.5D dollhouse suspense and selective vibrancy of ***Little Nightmares***, friends must work together to escape colossal, warped worlds haunted by grotesque oversized caretakers.

## 2. Pillars
1. **Chiaroscuro Vibrancy:** Deep charcoal, storm-blue, and damp olive worlds brought to life by saturated focal light anchors — glowing lanterns, furnace embers, distant beacons, and vibrant player cloaks.
2. **Tactile Mobile Graphics (60 FPS Vulkan):** Beveled Blender geometry, PBR roughness separation, volumetric light shafts, contact shadows, Fresnel rim lighting, ACES Filmic grading, emissive bloom, and hero planar water reflections + caustics.
3. **Wordless Mobile Co-op:** Minimalist diegetic touch controls, boost-and-pull traversal, sound/light distractions, dynamic player-count puzzle scaling (`1–4` players), and visual "Hey!" ping waves requiring zero voice chat.
4. **LAN Today, Online Room Codes Tomorrow:** Seamless zero-config local Wi-Fi LAN auto-discovery via a transport-agnostic `NetworkManager` engineered to drop in 4-letter online room codes in Phase 5 without touching gameplay scripts.

## 3. Core Gameplay Loop
1. **Explore & Read the Room:** Use lanterns and volumetric shadows to spot climbable paths, hiding spots (under beds/tables), and environmental hazards.
2. **Coordinate as a Squad:** Boost teammates to upper ledges, pull each other up, share light, hold hands during chases, or split roles to operate counterweights/valves.
3. **Outsmart the Giant Threat:** Evade **The Matron's** sweeping volumetric lantern cone and sound-reactive hearing by sneaking, hiding in Z-depth cover, or tossing metal cans to lure her away.
4. **Escape & Advance:** Trigger multi-player set-piece escapes (e.g., cranking the flooded sluice gate and dashing across a colossal turning gear wheel) to reach the next chapter.

## 4. Chapter Roadmap
- **Chapter 1 — *The Dormitory of Still Water*** *(Vertical Slice & First Release)*
  - **Zone 1A:** Stormy Slate Rooftops *(Rain, wet slate roughness, rooftop puddles, Signal Beacon bloom)*
  - **Zone 1B:** The Crooked Dormitory *(Backlit bedsheets, volumetric window shafts, The Matron stealth)*
  - **Zone 1C:** The Furnace Kitchen *(Vibrant oven ember bloom, greasy tile speculars, steam, dumbwaiter puzzle)*
  - **Zone 1D:** The Flooded Cellar & Sluice Escape *(Planar reflections, projected water caustics, colossal Limbo gear wheel chase)*
- **Chapter 2 — *The Flooded Clockwork Factory*** *(Post-Ch.1 Expansion)*
- **Chapter 3 — *The Signal City Rooftops*** *(Post-Ch.1 Expansion)*

## 5. Technical Stack
- **Engine:** Godot `4.7.2` (`Mobile` Vulkan renderer, typed GDScript + custom `.gdshader`)
- **3D Asset Pipeline:** Blender `4.2` headless Python procedural/modular generators (`tools/blender/`) exporting `.glb` + PBR ORM texture sets
- **Networking:** `NetworkManager` abstraction → Phase 1 `ENetMultiplayerPeer` + UDP LAN broadcast discovery (`7777`/`7778`) → Phase 5 WebRTC/Relay Room Codes
- **Target Hardware:** Android API 35/36 (`arm64-v8a`), live USB testing via `adb` on **Infinix GT 30 Pro** (with `Ultra` / `Balanced` / `Battery` presets for friends' phones)
