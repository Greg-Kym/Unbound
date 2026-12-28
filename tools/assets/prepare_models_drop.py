"""
UNBOUND — Phase 4 Hero Sculpt Drop-Box Preparer
Crops crisp isolated portrait references of Ember, Moss, Rust, Ash, and The Matron
from docs/concept_art/ into models_drop/references/ so you can upload them straight
to Tripo3D / Meshy / Rodin / Hunyuan3D and drop resulting .glb sculpts into models_drop/!
"""
import os
from PIL import Image

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CONCEPT_DIR = os.path.join(REPO_ROOT, "docs", "concept_art")
DROP_DIR = os.path.join(REPO_ROOT, "models_drop")
REF_DIR = os.path.join(DROP_DIR, "references")
os.makedirs(REF_DIR, exist_ok=True)


def crop_squad_portraits():
    squad_img = os.path.join(CONCEPT_DIR, "squad_lineup.jpg")
    if not os.path.exists(squad_img):
        return
    im = Image.open(squad_img)
    w, h = im.size
    crops = {
        "ref_ember.png": (int(w * 0.03), int(h * 0.14), int(w * 0.28), int(h * 0.96)),
        "ref_moss.png":  (int(w * 0.27), int(h * 0.16), int(w * 0.51), int(h * 0.96)),
        "ref_rust.png":  (int(w * 0.49), int(h * 0.16), int(w * 0.72), int(h * 0.96)),
        "ref_ash.png":   (int(w * 0.71), int(h * 0.12), int(w * 0.96), int(h * 0.96)),
    }
    for fname, box in crops.items():
        im.crop(box).save(os.path.join(REF_DIR, fname))
        print(f"Saved reference crop: models_drop/references/{fname}")


def crop_matron_portrait():
    matron_img = os.path.join(CONCEPT_DIR, "the_matron_dormitory.jpg")
    if not os.path.exists(matron_img):
        return
    im = Image.open(matron_img)
    w, h = im.size
    im.crop((int(w * 0.52), int(h * 0.12), int(w * 0.96), int(h * 0.98))).save(
        os.path.join(REF_DIR, "ref_the_matron.png")
    )
    print("Saved reference crop: models_drop/references/ref_the_matron.png")


def write_guide():
    guide = """# UNBOUND — Hero AI 3D Sculpt Drop Folder (`models_drop/`)

Inside `models_drop/references/` are crisp pre-cropped concept images of all 5 hero characters:
- `ref_ember.png`
- `ref_moss.png`
- `ref_rust.png`
- `ref_ash.png`
- `ref_the_matron.png`

## Optional AAA Sculpt Upgrade (2 Minutes via Tripo3D / Meshy / Rodin)
1. Upload any reference PNG above to **Tripo3D**, **Meshy.ai**, or **Hyper3D Rodin** (free image-to-3D tiers work great — choose **A-pose / T-pose**, **PBR textures**, export `.glb`).
2. Optional: Auto-rig free on **Mixamo.com** (or drop unrigged `.glb` and let Blender normalize it).
3. Drop the exported `.glb` directly into **`Unbound\\models_drop\\`** named:
   - `kid_ember.glb`
   - `kid_moss.glb`
   - `kid_rust.glb`
   - `kid_ash.glb`
   - `the_matron.glb`
4. Tell me *"I dropped the 3D models"* — I'll automatically decimate for 60 FPS Android, normalize floor pivot & exact height (`0.88m` kids / `4.2m` Matron), wire them straight into Godot, and push a new APK to your Infinix GT 30 Pro!
"""
    with open(os.path.join(DROP_DIR, "HOW_TO_DROP_AI_SCULPTS.md"), "w", encoding="utf-8") as f:
        f.write(guide)


if __name__ == "__main__":
    crop_squad_portraits()
    crop_matron_portrait()
    write_guide()
    print("models_drop/ kit ready!")
