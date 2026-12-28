"""
UNBOUND — Phase 4 Real CC0 Photoscanned PBR & 3D Prop Fetcher (Poly Haven Public API)
Downloads 100% free CC0 public-domain photoscanned 1K PBR textures (Albedo, OpenGL Normal,
and packed ARM=AO/Roughness/Metallic) + hand-sculpted CC0 3D props directly from Poly Haven!
"""
import os
import json
import urllib.request
from PIL import Image
import numpy as np

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX_DIR = os.path.join(REPO_ROOT, "game", "assets", "textures")
CACHE_DIR = os.path.join(REPO_ROOT, "tools", "assets", "_polyhaven_cache")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)

HEADERS = {"User-Agent": "UnboundGameDev/1.0"}

# Target surface -> preferred Poly Haven CC0 texture asset ID + optional post-tint / desaturate
PBR_TARGETS = {
    "wet_slate":      {"id": "roof_slates_03",          "tint": (0.72, 0.80, 0.88), "desat": 0.25},
    "worn_wood":      {"id": "old_wood_floor",          "tint": (0.72, 0.64, 0.58), "desat": 0.15},
    "dorm_wallpaper": {"id": "damaged_plaster",         "tint": (0.48, 0.56, 0.44), "desat": 0.30},
    "rusted_iron":    {"id": "rust_coarse_01",          "tint": (0.68, 0.62, 0.60), "desat": 0.20},
    "cellar_brick":   {"id": "brick_wall_001",          "fallback": "brick_floor_02", "tint": (0.74, 0.64, 0.60), "desat": 0.18},
    "kitchen_tile":   {"id": "checkered_pavement_tiles","tint": (0.82, 0.72, 0.64), "desat": 0.12},
    "fabric_cloak":   {"id": "denim_fabric_03",         "tint": (1.00, 1.00, 1.00), "desat": 1.00, "brighten": 1.45},
}

# Real AAA sculpted CC0 3D props from Poly Haven (1K glTF -> repacked cleanly to GLB in Blender!)
MODEL_TARGETS = {
    "ph_lantern":        "Lantern_01",
    "ph_gothic_bed":     "GothicBed_01",
    "ph_gothic_cabinet": "GothicCabinet_01",
    "ph_vintage_drawer": "vintage_wooden_drawer_01",
    "ph_wooden_crate":   "wooden_crate_01",
    "ph_wooden_table":   "WoodenTable_01",
    "ph_enamel_pot":     "pot_enamel_01",
    "ph_wooden_bucket":  "wooden_bucket_01",
}


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def download_file(url: str, dest: str):
    if os.path.exists(dest) and os.path.getsize(dest) > 100:
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=45) as r, open(dest, "wb") as f:
        f.write(r.read())


def pick_url(files_dict: dict, channel_names: list, res: str = "1k"):
    for ch in channel_names:
        if ch in files_dict and res in files_dict[ch]:
            entry = files_dict[ch][res]
            for fmt in ["png", "jpg"]:
                if fmt in entry and "url" in entry[fmt]:
                    return entry[fmt]["url"], fmt
    return None, None


def process_and_save_albedo(src_path: str, dst_path: str, cfg: dict):
    img = Image.open(src_path).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    desat = cfg.get("desat", 0.0)
    if desat > 0.0:
        lum = (arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114)[:, :, None]
        arr = arr * (1.0 - desat) + lum * desat
    if "brighten" in cfg:
        arr = np.clip(arr * cfg["brighten"], 0.0, 1.0)
    tint = np.array(cfg.get("tint", (1.0, 1.0, 1.0)), dtype=np.float32)
    arr = np.clip(arr * tint[None, None, :], 0.0, 1.0)
    Image.fromarray((arr * 255.0).astype(np.uint8)).save(dst_path, optimize=True)


def fetch_pbr_textures():
    print("=== Fetching Real CC0 Photoscanned PBR Textures from Poly Haven ===")
    for target_name, cfg in PBR_TARGETS.items():
        asset_id = cfg["id"]
        try:
            data = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
        except Exception:
            if "fallback" in cfg:
                asset_id = cfg["fallback"]
                data = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
            else:
                raise

        diff_url, diff_ext = pick_url(data, ["Diffuse", "col", "albedo"])
        nor_url, nor_ext = pick_url(data, ["nor_gl", "Normal"])
        arm_url, arm_ext = pick_url(data, ["arm"])

        if not diff_url or not nor_url:
            print(f"  [WARN] Missing channels for {asset_id}, skipping.")
            continue

        cdir = os.path.join(CACHE_DIR, "tex", asset_id)
        diff_tmp = os.path.join(cdir, f"diff.{diff_ext}")
        nor_tmp = os.path.join(cdir, f"nor.{nor_ext}")
        download_file(diff_url, diff_tmp)
        download_file(nor_url, nor_tmp)

        process_and_save_albedo(diff_tmp, os.path.join(TEX_DIR, f"{target_name}_albedo.png"), cfg)
        Image.open(nor_tmp).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS).save(
            os.path.join(TEX_DIR, f"{target_name}_normal.png"), optimize=True
        )

        if arm_url:
            arm_tmp = os.path.join(cdir, f"arm.{arm_ext}")
            download_file(arm_url, arm_tmp)
            Image.open(arm_tmp).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS).save(
                os.path.join(TEX_DIR, f"{target_name}_orm.png"), optimize=True
            )
        else:
            # Pack AO + Roughness + Metallic manually if ARM isn't pre-packed
            ao_url, ao_ext = pick_url(data, ["AO", "ao"])
            r_url, r_ext = pick_url(data, ["Rough", "rough"])
            ao_arr = np.full((1024, 1024), 220, dtype=np.uint8)
            r_arr = np.full((1024, 1024), 185, dtype=np.uint8)
            m_arr = np.full((1024, 1024), 180 if target_name == "rusted_iron" else 0, dtype=np.uint8)
            if ao_url:
                ao_tmp = os.path.join(cdir, f"ao.{ao_ext}")
                download_file(ao_url, ao_tmp)
                ao_arr = np.asarray(Image.open(ao_tmp).convert("L").resize((1024, 1024), Image.Resampling.LANCZOS))
            if r_url:
                r_tmp = os.path.join(cdir, f"rough.{r_ext}")
                download_file(r_url, r_tmp)
                r_arr = np.asarray(Image.open(r_tmp).convert("L").resize((1024, 1024), Image.Resampling.LANCZOS))
            orm = np.stack([ao_arr, r_arr, m_arr], axis=-1)
            Image.fromarray(orm).save(os.path.join(TEX_DIR, f"{target_name}_orm.png"), optimize=True)

        print(f"  [OK] {target_name} <- Poly Haven CC0 '{asset_id}' (1024x1024 Real PBR)")


def fetch_cc0_models():
    print("=== Fetching Real AAA Sculpted CC0 3D Props from Poly Haven ===")
    manifest = {}
    for out_key, asset_id in MODEL_TARGETS.items():
        try:
            data = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
            gltf_block = data.get("gltf", {}).get("1k", {}).get("gltf", {})
            main_url = gltf_block.get("url")
            if not main_url:
                print(f"  [WARN] No 1k gltf for {asset_id}")
                continue
            mdir = os.path.join(CACHE_DIR, "models", asset_id)
            main_gltf = os.path.join(mdir, f"{asset_id}.gltf")
            download_file(main_url, main_gltf)

            # Download companion .bin and texture files listed in Poly Haven 'include' map!
            includes = gltf_block.get("include", {})
            for rel_path, info in includes.items():
                inc_url = info.get("url")
                if inc_url:
                    dest = os.path.join(mdir, rel_path.replace("/", os.sep))
                    download_file(inc_url, dest)

            manifest[out_key] = main_gltf
            print(f"  [OK] Downloaded CC0 model '{asset_id}' ({len(includes)} linked assets)")
        except Exception as e:
            print(f"  [ERR] Failed {asset_id}: {e}")

    manifest_path = os.path.join(CACHE_DIR, "models_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"Saved model manifest: {manifest_path}")


if __name__ == "__main__":
    fetch_pbr_textures()
    fetch_cc0_models()
    print("Poly Haven CC0 fetch complete!")
