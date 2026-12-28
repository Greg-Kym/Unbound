"""
UNBOUND — Procedural Seamless PBR Texture Generator v2 (1024x1024)
Phase 1.5 Visual Overhaul:
  - Softly pre-blurred bevel heights (eliminates spiky sparkle specular dots on mobile)
  - Anti-aliased organic cloth fabric (eliminates horizontal Moire striping on characters)
  - Painterly stop-motion Little Nightmares albedo & roughness balance
"""
import os
import math
import numpy as np
from PIL import Image

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "game", "assets", "textures"))
os.makedirs(OUT_DIR, exist_ok=True)
SIZE = 1024


def tileable_noise(size: int, freq: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((freq, freq), dtype=np.float32)
    coords = np.linspace(0, freq, size, endpoint=False, dtype=np.float32)
    x0 = np.floor(coords).astype(np.int32) % freq
    x1 = (x0 + 1) % freq
    fx = coords - np.floor(coords)
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = ux[:, None]
    ux_row = ux[None, :]

    c00 = grid[x0[:, None], x0[None, :]]
    c10 = grid[x0[:, None], x1[None, :]]
    c01 = grid[x1[:, None], x0[None, :]]
    c11 = grid[x1[:, None], x1[None, :]]

    nx0 = c00 * (1.0 - ux_row) + c10 * ux_row
    nx1 = c01 * (1.0 - ux_row) + c11 * ux_row
    return (nx0 * (1.0 - uy) + nx1 * uy).astype(np.float32)


def fbm(size: int, base_freq: int, octaves: int, seed: int, persistence: float = 0.52) -> np.ndarray:
    total = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    freq = base_freq
    for i in range(octaves):
        total += tileable_noise(size, min(freq, size // 2), seed + i * 31) * amp
        norm += amp
        amp *= persistence
        freq *= 2
    return total / norm


def blur_periodic(img: np.ndarray, passes: int = 2) -> np.ndarray:
    """Fast tileable 3x3 binomial blur to give stone/brick bevels smooth painterly speculars."""
    out = img.astype(np.float32)
    for _ in range(passes):
        h = (np.roll(out, 1, axis=1) + 2.0 * out + np.roll(out, -1, axis=1)) * 0.25
        out = (np.roll(h, 1, axis=0) + 2.0 * h + np.roll(h, -1, axis=0)) * 0.25
    return out


def height_to_normal(height: np.ndarray, strength: float = 3.2, blur_passes: int = 2) -> np.ndarray:
    smooth_h = blur_periodic(height, passes=blur_passes)
    h_l = np.roll(smooth_h, 1, axis=1)
    h_r = np.roll(smooth_h, -1, axis=1)
    h_u = np.roll(smooth_h, 1, axis=0)
    h_d = np.roll(smooth_h, -1, axis=0)

    dx = (h_r - h_l) * strength
    dy = (h_d - h_u) * strength

    nx = -dx
    ny = -dy
    nz = np.ones_like(smooth_h, dtype=np.float32)
    length = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx /= length
    ny /= length
    nz /= length

    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_pbr_set(name: str, albedo_rgb: np.ndarray, height: np.ndarray,
                 ao: np.ndarray, roughness: np.ndarray, metallic: np.ndarray,
                 normal_strength: float = 3.2, blur_passes: int = 2):
    albedo_img = Image.fromarray(np.clip(albedo_rgb * 255.0, 0, 255).astype(np.uint8))
    normal_img = Image.fromarray(height_to_normal(height, normal_strength, blur_passes))
    orm = np.stack([
        np.clip(ao * 255.0, 0, 255),
        np.clip(roughness * 255.0, 0, 255),
        np.clip(metallic * 255.0, 0, 255),
    ], axis=-1).astype(np.uint8)
    orm_img = Image.fromarray(orm)

    albedo_img.save(os.path.join(OUT_DIR, f"{name}_albedo.png"), optimize=True)
    normal_img.save(os.path.join(OUT_DIR, f"{name}_normal.png"), optimize=True)
    orm_img.save(os.path.join(OUT_DIR, f"{name}_orm.png"), optimize=True)
    print(f"Generated PBR set v2: {name}")


def gen_wet_slate():
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    rows, cols = 8, 5
    row_id = np.floor(y * rows)
    row_frac = (y * rows) - row_id
    col_shift = (row_id % 2) * 0.5
    col_pos = (x * cols + col_shift)
    col_id = np.floor(col_pos) % cols
    col_frac = col_pos - np.floor(col_pos)

    rng = np.random.default_rng(101)
    tile_tone = rng.uniform(0.76, 1.24, (rows, cols)).astype(np.float32)
    tile_val = tile_tone[row_id.astype(np.int32) % rows, col_id.astype(np.int32)]

    # Broad painterly bevel edges (prevents harsh sparkling highlights)
    gap_x = np.minimum(col_frac, 1.0 - col_frac)
    gap_y = np.minimum(row_frac, 1.0 - row_frac)
    seam_x = np.clip(gap_x / 0.085, 0.0, 1.0)
    seam_y = np.clip(gap_y / 0.095, 0.0, 1.0)
    bevel = np.minimum(seam_x, seam_y)
    bevel = bevel * bevel * (3.0 - 2.0 * bevel)

    micro = fbm(SIZE, 6, 4, 102)
    wet_mask = np.clip((fbm(SIZE, 3, 4, 104) - 0.38) * 2.3, 0.0, 1.0)
    streak = fbm(SIZE, 4, 3, 103)

    height = bevel * (0.62 + 0.24 * row_frac + 0.12 * micro)
    ao = np.clip(0.24 + 0.76 * bevel * (0.86 + 0.14 * micro), 0.18, 1.0)

    # Storm-slate charcoal blue-grey matching Zone 1A concept art
    base = np.array([0.16, 0.20, 0.24], dtype=np.float32)
    albedo = base[None, None, :] * (tile_val * (0.76 + 0.38 * micro))[:, :, None]
    albedo *= (1.0 - 0.30 * wet_mask)[:, :, None]
    moss = (1.0 - bevel) * np.clip(streak * 1.4 - 0.50, 0.0, 1.0)
    albedo = albedo * (1.0 - moss[:, :, None]) + np.array([0.12, 0.17, 0.13], dtype=np.float32) * moss[:, :, None]

    # Creamy wet sheen (0.28..0.44) vs matte dry stone (0.74..0.88) — zero pin-prick sparkles!
    roughness = np.clip(0.78 - 0.44 * wet_mask + 0.10 * (micro - 0.5) + (1.0 - bevel) * 0.18, 0.26, 0.94)
    metallic = np.full((SIZE, SIZE), 0.03, dtype=np.float32)
    save_pbr_set("wet_slate", albedo, height, ao, roughness, metallic, normal_strength=3.4, blur_passes=3)


def gen_worn_wood():
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    planks = 6
    p_id = np.floor(x * planks).astype(np.int32)
    p_frac = (x * planks) - p_id
    seam = np.clip(np.minimum(p_frac, 1.0 - p_frac) / 0.055, 0.0, 1.0)
    seam = seam * seam * (3.0 - 2.0 * seam)

    joint_y = (y * 2.0 + (p_id * 0.37) % 1.0) % 1.0
    joint_seam = np.clip(np.minimum(joint_y, 1.0 - joint_y) / 0.025, 0.0, 1.0)
    plank_mask = np.minimum(seam, joint_seam)

    n_coarse = fbm(SIZE, 4, 4, 201)
    grain_x = (x * 16.0 + n_coarse * 2.2 + p_id * 1.7)
    grain = 0.5 + 0.5 * np.sin(grain_x * math.pi * 2.0)
    fine = fbm(SIZE, 10, 4, 202)
    grime = fbm(SIZE, 3, 4, 203)

    rng = np.random.default_rng(204)
    p_var = rng.uniform(0.80, 1.16, planks).astype(np.float32)[p_id % planks]

    height = plank_mask * (0.68 + 0.14 * grain + 0.14 * fine)
    ao = np.clip(0.24 + 0.76 * plank_mask * (0.84 + 0.16 * grime), 0.18, 1.0)

    base = np.array([0.24, 0.165, 0.12], dtype=np.float32)
    albedo = base[None, None, :] * (p_var * (0.72 + 0.26 * grain + 0.20 * fine - 0.18 * grime))[:, :, None]
    albedo *= (0.38 + 0.62 * plank_mask)[:, :, None]

    damp = np.clip((grime - 0.50) * 2.2, 0.0, 1.0)
    roughness = np.clip(0.76 - 0.28 * damp + 0.12 * (1.0 - grain) + (1.0 - plank_mask) * 0.18, 0.38, 0.96)
    metallic = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("worn_wood", albedo, height, ao, roughness, metallic, normal_strength=3.0, blur_passes=2)


def gen_dorm_wallpaper():
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    stripe = 0.5 + 0.5 * np.cos(x * 10.0 * math.pi * 2.0)
    dx = np.abs(((x * 5.0) % 1.0) - 0.5) * 2.0
    dy = np.abs(((y * 5.0) % 1.0) - 0.5) * 2.0
    diamond = np.clip(1.0 - (dx + dy), 0.0, 1.0)
    motif = np.clip(0.45 * stripe + 0.75 * (diamond ** 1.6), 0.0, 1.0)

    damp_stain = fbm(SIZE, 3, 5, 301)
    peel_noise = fbm(SIZE, 5, 4, 302)
    peel_mask = np.clip((peel_noise - 0.62) * 6.5, 0.0, 1.0)
    fine = fbm(SIZE, 16, 3, 303)

    wall_col = np.array([0.21, 0.25, 0.19], dtype=np.float32)
    motif_col = np.array([0.28, 0.32, 0.24], dtype=np.float32)
    plaster_col = np.array([0.13, 0.14, 0.135], dtype=np.float32)

    albedo = wall_col[None, None, :] * (1.0 - motif[:, :, None]) + motif_col[None, None, :] * motif[:, :, None]
    albedo *= (0.68 + 0.42 * damp_stain)[:, :, None]
    albedo = albedo * (1.0 - peel_mask[:, :, None]) + plaster_col[None, None, :] * (0.78 + 0.35 * fine)[:, :, None] * peel_mask[:, :, None]

    height = (1.0 - peel_mask * 0.42) * (0.6 + 0.10 * motif + 0.14 * fine)
    ao = np.clip(0.48 + 0.52 * (1.0 - peel_mask * 0.45) * (0.78 + 0.22 * damp_stain), 0.28, 1.0)
    roughness = np.clip(0.86 - 0.18 * (1.0 - damp_stain) + 0.06 * fine, 0.58, 0.96)
    metallic = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("dorm_wallpaper", albedo, height, ao, roughness, metallic, normal_strength=2.6, blur_passes=2)


def gen_rusted_iron():
    coarse = fbm(SIZE, 4, 5, 401)
    detail = fbm(SIZE, 12, 4, 402)
    rust_mask = np.clip((coarse + 0.35 * detail - 0.58) * 3.0, 0.0, 1.0)

    iron_col = np.array([0.15, 0.17, 0.19], dtype=np.float32)
    rust_col = np.array([0.34, 0.16, 0.085], dtype=np.float32)
    albedo = iron_col[None, None, :] * (1.0 - rust_mask[:, :, None]) + rust_col[None, None, :] * rust_mask[:, :, None]
    albedo *= (0.76 + 0.36 * detail)[:, :, None]

    height = 0.55 + 0.20 * detail - 0.18 * rust_mask
    ao = np.clip(0.55 + 0.45 * detail * (1.0 - 0.22 * rust_mask), 0.32, 1.0)
    roughness = np.clip(0.36 + 0.52 * rust_mask + 0.08 * (detail - 0.5), 0.30, 0.94)
    metallic = np.clip(0.78 * (1.0 - rust_mask), 0.05, 0.85)
    save_pbr_set("rusted_iron", albedo, height, ao, roughness, metallic, normal_strength=2.8, blur_passes=2)


def gen_cellar_brick():
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    rows, cols = 10, 5
    r_id = np.floor(y * rows)
    r_frac = (y * rows) - r_id
    c_pos = x * cols + (r_id % 2) * 0.5
    c_id = np.floor(c_pos) % cols
    c_frac = c_pos - np.floor(c_pos)

    sx = np.clip(np.minimum(c_frac, 1.0 - c_frac) / 0.09, 0.0, 1.0)
    sy = np.clip(np.minimum(r_frac, 1.0 - r_frac) / 0.12, 0.0, 1.0)
    brick_mask = np.minimum(sx, sy)
    brick_mask = brick_mask * brick_mask * (3.0 - 2.0 * brick_mask)

    rng = np.random.default_rng(501)
    b_var = rng.uniform(0.76, 1.24, (rows, cols)).astype(np.float32)
    b_val = b_var[r_id.astype(np.int32) % rows, c_id.astype(np.int32)]

    n_med = fbm(SIZE, 6, 4, 502)
    wet = np.clip((fbm(SIZE, 3, 4, 503) - 0.44) * 2.0, 0.0, 1.0)

    # Warm aged terracotta Victorian brick contrasting stormy slate blue!
    brick_col = np.array([0.30, 0.175, 0.135], dtype=np.float32) * (b_val * (0.78 + 0.36 * n_med))[:, :, None]
    mortar_col = np.array([0.13, 0.135, 0.14], dtype=np.float32)
    albedo = mortar_col[None, None, :] * (1.0 - brick_mask[:, :, None]) + brick_col * brick_mask[:, :, None]
    albedo *= (1.0 - 0.24 * wet)[:, :, None]

    height = brick_mask * (0.72 + 0.22 * n_med)
    ao = np.clip(0.28 + 0.72 * brick_mask * (0.82 + 0.18 * n_med), 0.20, 1.0)
    # Matte weathered brickwork (no bright vertical glint lines!)
    roughness = np.clip(0.84 - 0.28 * wet + (1.0 - brick_mask) * 0.12, 0.48, 0.96)
    metallic = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("cellar_brick", albedo, height, ao, roughness, metallic, normal_strength=3.6, blur_passes=3)


def gen_fabric_cloak():
    # Painterly matte-damp canvas/raincoat fabric — ZERO high-frequency Moire stripes!
    folds_broad = fbm(SIZE, 3, 4, 601)
    folds_fine = fbm(SIZE, 8, 4, 603)
    grain = fbm(SIZE, 24, 2, 604)
    damp = np.clip((fbm(SIZE, 3, 4, 602) - 0.48) * 2.0, 0.0, 1.0)

    # Soft shaded neutral cloth base (tinted richly per squad member in Godot!)
    base_val = 0.76 + 0.14 * (folds_broad - 0.5) + 0.08 * (folds_fine - 0.5) + 0.04 * (grain - 0.5) - 0.10 * damp
    albedo = np.stack([base_val, base_val, base_val], axis=-1)
    height = 0.5 + 0.22 * folds_broad + 0.12 * folds_fine + 0.04 * grain
    ao = np.clip(0.62 + 0.38 * folds_broad, 0.44, 1.0)
    # Soft matte cloth with gentle damp rain sheen (no glowing plastic!)
    roughness = np.clip(0.74 - 0.24 * damp + 0.08 * (1.0 - folds_fine), 0.42, 0.92)
    metallic = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("fabric_cloak", albedo, height, ao, roughness, metallic, normal_strength=1.4, blur_passes=2)


def gen_kitchen_tile():
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    cells = 8
    cx = np.floor(x * cells).astype(np.int32)
    cy = np.floor(y * cells).astype(np.int32)
    fx = (x * cells) - cx
    fy = (y * cells) - cy
    checker = ((cx + cy) % 2).astype(np.float32)

    sx = np.clip(np.minimum(fx, 1.0 - fx) / 0.065, 0.0, 1.0)
    sy = np.clip(np.minimum(fy, 1.0 - fy) / 0.065, 0.0, 1.0)
    tile_mask = np.minimum(sx, sy)
    tile_mask = tile_mask * tile_mask * (3.0 - 2.0 * tile_mask)

    grime = fbm(SIZE, 4, 4, 701)
    grease = np.clip((fbm(SIZE, 3, 4, 702) - 0.36) * 2.4, 0.0, 1.0)
    micro = fbm(SIZE, 12, 3, 703)

    # Terracotta & dark charcoal checkered vintage Victorian kitchen tiles!
    col_a = np.array([0.36, 0.17, 0.12], dtype=np.float32)
    col_b = np.array([0.13, 0.14, 0.15], dtype=np.float32)
    grout = np.array([0.07, 0.07, 0.075], dtype=np.float32)

    tile_col = col_a[None, None, :] * (1.0 - checker[:, :, None]) + col_b[None, None, :] * checker[:, :, None]
    tile_col *= (0.76 + 0.38 * micro - 0.24 * grime)[:, :, None]
    albedo = grout[None, None, :] * (1.0 - tile_mask[:, :, None]) + tile_col * tile_mask[:, :, None]

    height = tile_mask * (0.75 + 0.15 * micro)
    ao = np.clip(0.22 + 0.78 * tile_mask * (0.82 + 0.18 * grime), 0.16, 1.0)
    # Greasy glossy patches (0.20) contrasting matte grimy tiles (0.78) to catch warm furnace bloom!
    roughness = np.clip(0.74 - 0.50 * grease + (1.0 - tile_mask) * 0.20, 0.20, 0.96)
    metallic = np.full((SIZE, SIZE), 0.04, dtype=np.float32)
    save_pbr_set("kitchen_tile", albedo, height, ao, roughness, metallic, normal_strength=3.0, blur_passes=2)


if __name__ == "__main__":
    gen_wet_slate()
    gen_worn_wood()
    gen_dorm_wallpaper()
    gen_rusted_iron()
    gen_cellar_brick()
    gen_fabric_cloak()
    gen_kitchen_tile()
    print("All 7 v2 seamless 1024x1024 PBR texture sets generated!")
