# UNBOUND — Prompt Engineering Bible: 01 Characters & Chapter 1 Boss

Inherits all rules from `00_style_lock.md`.

---

## 1. The Four Unbound — Squad Concept Lineup Prompt

### Design Intent
- Instant player separation on a 6.7" mobile screen even in near-total darkness.
- Every character shares the same fragile miniature proportions (`0.85 m` scale), **pure dark-shadowed face beneath their hood/hair with two tiny glowing white *Limbo*-style pinprick eyes**, weathered matte fabric folds, and a subtle colored rim light + tiny dangling lantern/charm matching their signature hue.

### Engineered Master Prompt (`squad_lineup.png`)
> **Prompt:**
> Stylized dark indie horror game character design lineup sheet showing four tiny fragile child protagonists standing side-by-side on damp, creaking dark wooden floorboards in front of a moody misty slate-grey studio wall with subtle vertical lighting. All four children share miniature stop-motion proportions (slightly oversized heads, slender limbs, bare or mud-speckled tiny feet) and completely shadowed pitch-black faces with only two small glowing white pinprick eyes peeking out (Limbo style). From left to right:
> 1. **Ember:** wearing a vibrant saffron-yellow pointed hooded raincoat (`#F2B705`), slightly damp with specular rainwater sheen on the shoulders, holding a tiny warm amber flickering brass lantern.
> 2. **Moss:** wearing a storm cyan-teal oversized buttoned rain poncho (`#19B5B8`) with frayed hem and heavy hood, carrying a small glass jar glowing with cool teal bioluminescent light.
> 3. **Rust:** wearing a signal crimson tattered scarf-cloak (`#D93829`) wrapped snugly over dark patched trousers, holding a tiny glowing hearth-orange ember tin.
> 4. **Ash:** wearing a pale moonlight-lavender crooked tall pointed hood and layered tattered cape (`#B8A9E6`), holding a dim pale violet candle-charm.
>
> Tactile miniature clay and weathered fabric PBR textures, crisp Fresnel rim lighting separating each character from the foggy dark background, grounded soft contact shadows directly under their feet, subtle dust motes drifting in a single overhead volumetric light shaft, ACES filmic color grading, subtle emissive bloom on lanterns and glowing eyes. 16:9 widescreen composition. No text, no labels, no UI, no logos, no realistic facial features, no anime style.

---

## 2. Chapter 1 Boss — *The Matron* (Caretaker of the Dormitory)

### Design Intent
- Unforgettable silhouette instantly readable even when half-hidden in fog.
- Combines *Little Nightmares*' unsettling anatomical exaggeration (hunched colossal torso, rubbery wrinkled pale skin, oversized thick dusty spectacles hiding hollow dark eyes, grotesquely long reaching fingers) with a **colossal swinging iron lantern** that serves as her core gameplay stealth mechanic (sweeping volumetric light cone!).

### Engineered Master Prompt (`the_matron_boss.png`)
> **Prompt:**
> Cinematic 2.5D side-scrolling dark horror game key art inside an oversized, crooked, dimly lit Victorian orphanage dormitory. Towering at nearly six times the height of a child, a terrifying grotesque caretaker monster ("The Matron") hunches forward in the mid-ground: a massive heavy hunched body draped in a filthy stained grey-olive linen apron and rusted iron keyring belt, wrinkled pale clay-like stop-motion skin, huge thick tortoiseshell spectacles catching eerie cold moonlight reflections across the lenses, and unnaturally long gnarled arms and spindly fingers reaching down toward the floorboards. In one giant hand she swings a rusted wrought-iron storm lantern projecting a blinding, dust-filled volumetric brass-green light beam across the room. In the dark foreground beneath a colossal creaking wooden bed draped with a moonlit backlit tattered sheet, two tiny fragile children — one in a vibrant saffron-yellow pointed raincoat and one in a storm cyan-teal hooded poncho, both with pitch-black shadowed faces and tiny glowing white pinprick eyes — crouch silently in shadow, anchored by tight contact shadows on worn floorboards. Peeling damp olive patterned wallpaper, tilted towering chests of drawers, floating dust motes, deep ambient occlusion in every crevice, Fresnel rim light tracing the giant fingers and wooden bedframe, ACES filmic grading, emissive bloom on the lantern core. 16:9 widescreen. No text, no HUD, no watermark.

---

## 3. Individual Character Turnaround Template (For Blender Modeling Reference)

Reuse this prompt per character when generating front/side/back ortho sheets for Blender sculpting:

```text
Orthographic front, side, and three-quarter turnaround character model sheet of [CHARACTER_NAME: Ember / Moss / Rust / Ash] in neutral A-pose, wearing [GARMENT_SPEC & HEX], miniature 1:3.5 head-to-body stop-motion proportions, pitch-black shadowed face with two glowing white pinprick eyes, weathered matte cloth folds with subtle damp shoulder sheen, neutral dark slate-grey backdrop (`#1C2733`), even rim-lit studio lighting to clearly read garment seams and silhouette. No text, no perspective distortion.
```
