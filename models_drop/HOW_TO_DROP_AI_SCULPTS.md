# UNBOUND — Hero AI 3D Sculpt Drop Folder (`models_drop/`)

Inside `models_drop/references/` are crisp pre-cropped concept images of all 5 hero characters:
- `ref_ember.png`
- `ref_moss.png`
- `ref_rust.png`
- `ref_ash.png`
- `ref_the_matron.png`

## 100% Free Unlimited Option: One-Click Google Colab T4 GPU (Zero Paywalls!)
Open our pre-built Colab notebook directly from GitHub:

**https://colab.research.google.com/github/Greg-Kym/Unbound/blob/main/tools/colab/UNBOUND_Free_3D_Sculptor.ipynb**

1. In Colab, go to **`Runtime` → `Change runtime type` → `T4 GPU` → `Save`**.
2. Run Cells **1 → 2 → 3A → 3B → 4** (Cell 1 automatically pulls all 5 cropped portraits from your GitHub repo!).
3. Cell 4 downloads **`UNBOUND_Sculpted_GLBs.zip`** — unzip the `.glb` files straight into **`Unbound\models_drop\`** and tell me *"Done"*!

## Alternative: Any External 3D Tool (Tripo3D / Meshy / Sketchfab / Mixamo)
1. Upload any reference PNG above to **Tripo3D**, **Meshy.ai**, or **Hyper3D Rodin** (free image-to-3D tiers work great — choose **A-pose / T-pose**, **PBR textures**, export `.glb`).
2. Optional: Auto-rig free on **Mixamo.com** (or drop unrigged `.glb` and let Blender normalize it).
3. Drop the exported `.glb` directly into **`Unbound\models_drop\`** named:
   - `kid_ember.glb`
   - `kid_moss.glb`
   - `kid_rust.glb`
   - `kid_ash.glb`
   - `the_matron.glb`
4. Tell me *"I dropped the 3D models"* — I'll automatically decimate for 60 FPS Android, normalize floor pivot & exact height (`0.88m` kids / `4.2m` Matron), wire them straight into Godot, and push a new APK to your Infinix GT 30 Pro!
