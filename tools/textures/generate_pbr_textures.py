"""
UNBOUND — Procedural Seamless PBR Texture Generator (1024x1024)
Generates tileable Albedo, Tangent-Space Normal, and Packed ORM (R=AO, G=Roughness, B=Metallic)
textures for Godot 4.7 Mobile Vulkan.
"""
import os
import math
import numpy as np
from PIL import Image

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "game", "assets", "textures"))
os.makedirs(OUT_DIR, exist_ok=True)
SIZE = 1024


def tileable_noise(size: int, freq: int, seed: int) -> np.ndarray:
    """Smooth periodic 2D value noise tiled seamlessly across [0, size)."""
    rng = np.random.default_rng(seed)
    grid = rng.random((freq, freq), dtype=np.float32)
    coords = np.linspace(0, freq, size, endpoint=False, dtype=np.float32)
    x0 = np.floor(coords).astype(np.int32) % freq
    x1 = (x0 + 1) % freq
    fx = coords - np.floor(coords)
    # Quintic smoothstep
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


def height_to_normal(height: np.ndarray, strength: float = 4.0) -> np.ndarray:
    """Sobel-based seamless tangent-space normal map (+Y green up / OpenGL for Godot)."""
    h_l = np.roll(height, 1, axis=1)
    h_r = np.roll(height, -1, axis=1)
    h_u = np.roll(height, 1, axis=0)
    h_d = np.roll(height, -1, axis=0)

    dx = (h_r - h_l) * strength
    dy = (h_d - h_u) * strength

    nx = -dx
    ny = -dy
    nz = np.ones_like(height, dtype=np.float32)
    length = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx /= length
    ny /= length
    nz /= length

    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_pbr_set(name: str, albedo_rgb: np.ndarray, height: np.ndarray,
                 ao: np.ndarray, roughness: np.ndarray, metallic: np.ndarray,
                 normal_strength: float = 5.0):
    albedo_img = Image.fromarray(np.clip(albedo_rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    normal_img = Image.fromarray(height_to_normal(height, normal_strength), mode="RGB")
    orm = np.stack([
        np.clip(ao * 255.0, 0, 255),
        np.clip(roughness * 255.0, 0, 255),
        np.clip(metallic * 255.0, 0, 255),
    ], axis=-1).astype(np.uint8)
    orm_img = Image.fromarray(orm, mode="RGB")

    albedo_img.save(os.path.join(OUT_DIR, f"{name}_albedo.png"), optimize=True)
    normal_img.save(os.path.join(OUT_DIR, f"{name}_normal.png"), optimize=True)
    orm_img.save(os.path.join(OUT_DIR, f"{name}_orm.png"), optimize=True)
    print(f"Generated PBR set: {name}")


def gen_wet_slate():
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    rows, cols = 10, 6
    row_id = np.floor(y * rows)
    row_frac = (y * rows) - row_id
    col_shift = (row_id % 2) * 0.5
    col_pos = (x * cols + col_shift)
    col_id = np.floor(col_pos) % cols
    col_frac = col_pos - np.floor(col_pos)

    # Tile-wise random variation
    rng = np.random.default_rng(101)
    tile_tone = rng.uniform(0.75, 1.25, (rows, cols)).astype(np.float32)
    tile_val = tile_tone[row_id.astype(np.int32) % rows, col_id.astype(np.int32)]

    # Beveled gaps & horizontal overlap step
    gap_x = np.minimum(col_frac, 1.0 - col_frac)
    gap_y = np.minimum(row_frac, 1.0 - row_frac)
    seam_x = np.clip(gap_x / 0.045, 0.0, 1.0)
    seam_y = np.clip(gap_y / 0.06, 0.0, 1.0)
    bevel = np.minimum(seam_x, seam_y)

    micro = fbm(SIZE, 8, 5, 102)
    streak = fbm(SIZE, 4, 4, 103)
    wet_mask = np.clip((fbm(SIZE, 3, 4, 104) - 0.36) * 2.6, 0.0, 1.0)

    # Stepped shingle ramp + chipping
    height = bevel * (0.55 + 0.35 * row_frac + 0.14 * micro)
    ao = np.clip(0.28 + 0.72 * bevel * (0.85 + 0.15 * micro), 0.18, 1.0)

    # Slate blue-charcoal base (#1C2733) darkened when wet + tiny crevice moss
    base = np.array([0.11, 0.155, 0.21], dtype=np.float32)
    albedo = base[None, None, :] * (tile_val * (0.72 + 0.45 * micro))[:, :, None]
    # Darken wet zones physically (wet stone lowers diffuse albedo)
    albedo *= (1.0 - 0.38 * wet_mask)[:, :, None]
    # Subtle damp moss in seams
    moss = (1.0 - bevel) * np.clip(streak * 1.4 - 0.45, 0.0, 1.0)
    albedo = albedo * (1.0 - moss[:, :, None]) + np.array([0.11, 0.16, 0.10], dtype=np.float32) * moss[:, :, None]

    # Sharp roughness separation: wet patches 0.14..0.28, dry slate 0.68..0.85
    roughness = np.clip(0.76 - 0.56 * wet_mask + 0.12 * (micro - 0.5) + (1.0 - bevel) * 0.2, 0.12, 0.95)
    metallic = np.full((SIZE, SIZE), 0.04, dtype=np.float32)
    save_pbr_set("wet_slate", albedo, height, ao, roughness, metallic, normal_strength=7.0)


def gen_worn_wood():
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    planks = 8
    p_id = np.floor(x * planks).astype(np.int32)
    p_frac = (x * planks) - p_id
    seam = np.clip(np.minimum(p_frac, 1.0 - p_frac) / 0.035, 0.0, 1.0)

    # Horizontal butt joints staggered per plank
    joint_y = (y * 2.0 + (p_id * 0.37) % 1.0) % 1.0
    joint_seam = np.clip(np.minimum(joint_y, 1.0 - joint_y) / 0.014, 0.0, 1.0)
    plank_mask = np.minimum(seam, joint_seam)

    # Anisotropic wood grain along Y
    n_coarse = fbm(SIZE, 4, 4, 201)
    grain_x = (x * 26.0 + n_coarse * 2.4 + p_id * 1.7)
    grain = 0.5 + 0.5 * np.sin(grain_x * math.pi * 2.0)
    fine = fbm(SIZE, 16, 4, 202)
    grime = fbm(SIZE, 3, 4, 203)

    rng = np.random.default_rng(204)
    p_var = rng.uniform(0.78, 1.18, planks).astype(np.float32)[p_id % planks]

    height = plank_mask * (0.65 + 0.18 * grain + 0.17 * fine)
    ao = np.clip(0.20 + 0.80 * plank_mask * (0.82 + 0.18 * grime), 0.15, 1.0)

    base = np.array([0.23, 0.155, 0.115], dtype=np.float32)
    albedo = base[None, None, :] * (p_var * (0.68 + 0.32 * grain + 0.25 * fine - 0.22 * grime))[:, :, None]
    albedo *= (0.35 + 0.65 * plank_mask)[:, :, None]

    # Worn slightly polished plank centers vs rough dusty seams
    damp = np.clip((grime - 0.52) * 2.5, 0.0, 1.0)
    roughness = np.clip(0.72 - 0.34 * damp + 0.15 * (1.0 - grain) + (1.0 - plank_mask) * 0.22, 0.28, 0.96)
    metallic = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("worn_wood", albedo, height, ao, roughness, metallic, normal_strength=6.0)


def gen_dorm_wallpaper():
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    # Victorian vertical damask stripes & diamond medallions
    stripe = 0.5 + 0.5 * np.cos(x * 12.0 * math.pi * 2.0)
    dx = np.abs(((x * 6.0) % 1.0) - 0.5) * 2.0
    dy = np.abs(((y * 6.0) % 1.0) - 0.5) * 2.0
    diamond = np.clip(1.0 - (dx + dy), 0.0, 1.0)
    motif = np.clip(0.45 * stripe + 0.75 * (diamond ** 1.6), 0.0, 1.0)

    damp_stain = fbm(SIZE, 3, 5, 301)
    peel_noise = fbm(SIZE, 6, 4, 302)
    peel_mask = np.clip((peel_noise - 0.63) * 7.0, 0.0, 1.0)  # Exposed damp plaster patches
    fine = fbm(SIZE, 24, 3, 303)

    # Damp olive wallpaper (#2E352B) + dark exposed plaster underneath
    wall_col = np.array([0.18, 0.215, 0.165], dtype=np.float32)
    motif_col = np.array([0.25, 0.29, 0.215], dtype=np.float32)
    plaster_col = np.array([0.10, 0.11, 0.105], dtype=np.float32)

    albedo = wall_col[None, None, :] * (1.0 - motif[:, :, None]) + motif_col[None, None, :] * motif[:, :, None]
    albedo *= (0.65 + 0.45 * damp_stain)[:, :, None]
    albedo = albedo * (1.0 - peel_mask[:, :, None]) + plaster_col[None, None, :] * (0.75 + 0.4 * fine)[:, :, None] * peel_mask[:, :, None]

    height = (1.0 - peel_mask * 0.45) * (0.6 + 0.12 * motif + 0.15 * fine)
    ao = np.clip(0.45 + 0.55 * (1.0 - peel_mask * 0.5) * (0.75 + 0.25 * damp_stain), 0.25, 1.0)
    roughness = np.clip(0.84 - 0.22 * (1.0 - damp_stain) + 0.08 * fine, 0.52, 0.96)
    metallic = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("dorm_wallpaper", albedo, height, ao, roughness, metallic, normal_strength=4.5)


def gen_rusted_iron():
    coarse = fbm(SIZE, 4, 5, 401)
    detail = fbm(SIZE, 16, 4, 402)
    rust_mask = np.clip((coarse + 0.35 * detail - 0.62) * 3.2, 0.0, 1.0)

    iron_col = np.array([0.14, 0.155, 0.175], dtype=np.float32)
    rust_col = np.array([0.33, 0.145, 0.075], dtype=np.float32)
    albedo = iron_col[None, None, :] * (1.0 - rust_mask[:, :, None]) + rust_col[None, None, :] * rust_mask[:, :, None]
    albedo *= (0.75 + 0.4 * detail)[:, :, None]

    height = 0.55 + 0.25 * detail - 0.22 * rust_mask
    ao = np.clip(0.55 + 0.45 * detail * (1.0 - 0.25 * rust_mask), 0.3, 1.0)
    # Huge roughness + metallic split: oily bare iron gleams, rust stays chalky matte!
    roughness = np.clip(0.28 + 0.60 * rust_mask + 0.10 * (detail - 0.5), 0.20, 0.95)
    metallic = np.clip(0.88 * (1.0 - rust_mask), 0.05, 0.92)
    save_pbr_set("rusted_iron", albedo, height, ao, roughness, metallic, normal_strength=5.5)


def gen_cellar_brick():
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    rows, cols = 12, 6
    r_id = np.floor(y * rows)
    r_frac = (y * rows) - r_id
    c_pos = x * cols + (r_id % 2) * 0.5
    c_id = np.floor(c_pos) % cols
    c_frac = c_pos - np.floor(c_pos)

    sx = np.clip(np.minimum(c_frac, 1.0 - c_frac) / 0.055, 0.0, 1.0)
    sy = np.clip(np.minimum(r_frac, 1.0 - r_frac) / 0.09, 0.0, 1.0)
    brick_mask = np.minimum(sx, sy)

    rng = np.random.default_rng(501)
    b_var = rng.uniform(0.74, 1.24, (rows, cols)).astype(np.float32)
    b_val = b_var[r_id.astype(np.int32) % rows, c_id.astype(np.int32)]

    n_med = fbm(SIZE, 8, 5, 502)
    wet = np.clip((fbm(SIZE, 3, 4, 503) - 0.42) * 2.3, 0.0, 1.0)

    brick_col = np.array([0.23, 0.14, 0.12], dtype=np.float32) * (b_val * (0.75 + 0.4 * n_med))[:, :, None]
    mortar_col = np.array([0.09, 0.095, 0.10], dtype=np.float32)
    albedo = mortar_col[None, None, :] * (1.0 - brick_mask[:, :, None]) + brick_col * brick_mask[:, :, None]
    albedo *= (1.0 - 0.32 * wet)[:, :, None]

    height = brick_mask * (0.72 + 0.24 * n_med)
    ao = np.clip(0.24 + 0.76 * brick_mask * (0.8 + 0.2 * n_med), 0.18, 1.0)
    roughness = np.clip(0.82 - 0.44 * wet + (1.0 - brick_mask) * 0.15, 0.26, 0.96)
    metallic = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("cellar_brick", albedo, height, ao, roughness, metallic, normal_strength=7.5)


def gen_fabric_cloak():
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    weave_x = 0.5 + 0.5 * np.sin(x * 160.0 * math.pi * 2.0)
    weave_y = 0.5 + 0.5 * np.sin(y * 160.0 * math.pi * 2.0)
    weave = 0.5 * (weave_x + weave_y)
    folds = fbm(SIZE, 4, 5, 601)
    damp = np.clip((fbm(SIZE, 3, 4, 602) - 0.46) * 2.2, 0.0, 1.0)

    # Neutral bright cloth albedo (tinted per squad member in Godot material!)
    base_val = 0.78 + 0.14 * weave + 0.12 * (folds - 0.5) - 0.12 * damp
    albedo = np.stack([base_val, base_val, base_val], axis=-1)
    height = 0.5 + 0.28 * folds + 0.14 * weave
    ao = np.clip(0.55 + 0.45 * folds, 0.38, 1.0)
    # Raincoat / poncho damp sheen variation
    roughness = np.clip(0.76 - 0.36 * damp + 0.1 * weave, 0.30, 0.94)
    metallic = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("fabric_cloak", albedo, height, ao, roughness, metallic, normal_strength=3.2)


if __name__ == "__main__":
    gen_wet_slate()
    gen_worn_wood()
    gen_dorm_wallpaper()
    gen_rusted_iron()
    gen_cellar_brick()
    gen_fabric_cloak()
    print("All 6 seamless 1024x1024 PBR texture sets generated successfully!")
