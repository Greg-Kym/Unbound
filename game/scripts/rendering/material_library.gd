class_name UnboundMaterials
extends RefCounted

# UNBOUND — Centralized Custom Shader Material Factory
# Automatically upgrades Blender .glb material slots into our Mobile Vulkan PBR + Fresnel + SSS + Bloom shaders.

static var _cache: Dictionary = {}

static var _shader_pbr: Shader = preload("res://shaders/fresnel_rim_pbr.gdshader")
static var _shader_cloth_sss: Shader = preload("res://shaders/backlit_cloth_sss.gdshader")
static var _shader_lantern: Shader = preload("res://shaders/glowing_lantern_fire.gdshader")
static var _shader_shaft: Shader = preload("res://shaders/volumetric_shaft.gdshader")
static var _shader_mist: Shader = preload("res://shaders/mist_sheet.gdshader")


static func make_pbr(tex_key: String, tint: Color = Color.WHITE, uv_scale: Vector2 = Vector2.ONE,
		wetness: float = 0.0, rim_color: Color = Color("#6FA8DC"), rim_strength: float = 0.38,
		rim_power: float = 3.4, grime: float = 0.18, unique: bool = false) -> ShaderMaterial:
	var cache_key := "%s_%s_%s_%.2f_%.2f" % [tex_key, tint.to_html(), str(uv_scale), wetness, rim_strength]
	if not unique and _cache.has(cache_key):
		return _cache[cache_key]

	var mat := ShaderMaterial.new()
	mat.shader = _shader_pbr
	mat.set_shader_parameter("albedo_tex", load("res://assets/textures/%s_albedo.png" % tex_key))
	mat.set_shader_parameter("normal_tex", load("res://assets/textures/%s_normal.png" % tex_key))
	mat.set_shader_parameter("orm_tex", load("res://assets/textures/%s_orm.png" % tex_key))
	mat.set_shader_parameter("albedo_tint", tint)
	mat.set_shader_parameter("uv_scale", uv_scale)
	mat.set_shader_parameter("wetness", wetness)
	mat.set_shader_parameter("rim_color", rim_color)
	mat.set_shader_parameter("rim_strength", rim_strength)
	mat.set_shader_parameter("rim_power", rim_power)
	mat.set_shader_parameter("world_grime_strength", grime)

	if not unique:
		_cache[cache_key] = mat
	return mat


static func make_backlit_cloth(tint: Color = Color("#C2C4B6"), sss_tint: Color = Color("#9EC4E8"),
		sss_strength: float = 1.45) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = _shader_cloth_sss
	mat.set_shader_parameter("albedo_tex", load("res://assets/textures/fabric_cloak_albedo.png"))
	mat.set_shader_parameter("normal_tex", load("res://assets/textures/fabric_cloak_normal.png"))
	mat.set_shader_parameter("cloth_tint", tint)
	mat.set_shader_parameter("sss_tint", sss_tint)
	mat.set_shader_parameter("sss_strength", sss_strength)
	return mat


static func make_glowing_fire(core: Color, rim: Color, energy: float = 8.0, speed: float = 6.5) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = _shader_lantern
	mat.set_shader_parameter("core_color", core)
	mat.set_shader_parameter("rim_glow_color", rim)
	mat.set_shader_parameter("hdr_energy", energy)
	mat.set_shader_parameter("flicker_speed", speed)
	return mat


static func make_volumetric_shaft(col: Color, intensity: float = 0.42, edge_soft: float = 2.4) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = _shader_shaft
	mat.set_shader_parameter("shaft_color", col)
	mat.set_shader_parameter("intensity", intensity)
	mat.set_shader_parameter("edge_softness", edge_soft)
	return mat


static func make_mist_sheet(col: Color, opacity: float = 0.34, speed: float = 0.025, scale: float = 3.2) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = _shader_mist
	mat.set_shader_parameter("mist_color", col)
	mat.set_shader_parameter("opacity", opacity)
	mat.set_shader_parameter("speed", speed)
	mat.set_shader_parameter("noise_scale", scale)
	return mat


static func make_void_black() -> StandardMaterial3D:
	if _cache.has("void_black"):
		return _cache["void_black"]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.008, 0.008, 0.012)
	m.roughness = 0.98
	m.metallic = 0.0
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_cache["void_black"] = m
	return m


static func make_eye_glow() -> StandardMaterial3D:
	if _cache.has("eye_glow"):
		return _cache["eye_glow"]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color.WHITE
	m.emission_enabled = true
	m.emission = Color(1.0, 0.99, 0.95)
	m.emission_energy_multiplier = 4.2
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_cache["eye_glow"] = m
	return m


static func upgrade_scene_materials(root: Node, wetness_boost: float = 0.0) -> void:
	for child in root.get_children():
		if child is MeshInstance3D:
			var mi := child as MeshInstance3D
			if mi.mesh:
				for s in range(mi.mesh.get_surface_count()):
					var orig: Material = mi.get_active_material(s)
					if orig == null:
						continue
					var mname := orig.resource_name.to_lower()
					var replacement: Material = _resolve_slot(mname, wetness_boost)
					if replacement != null:
						mi.set_surface_override_material(s, replacement)
		upgrade_scene_materials(child, wetness_boost)


static func _resolve_slot(mname: String, wetness_boost: float) -> Material:
	if mname.contains("wet_slate"):
		return make_pbr("wet_slate", Color(0.92, 0.98, 1.04), Vector2(1.2, 1.2), clamp(0.45 + wetness_boost * 0.5, 0.0, 0.78), Color("#7CB2DA"), 0.28, 3.6)
	if mname.contains("worn_wood"):
		return make_pbr("worn_wood", Color(0.95, 0.90, 0.86), Vector2(1.1, 1.1), clamp(0.14 + wetness_boost * 0.3, 0.0, 0.6), Color("#8AB4D6"), 0.22, 3.8)
	if mname.contains("dorm_wallpaper"):
		return make_pbr("dorm_wallpaper", Color(0.92, 0.96, 0.90), Vector2(1.0, 1.0), 0.10, Color("#6C957A"), 0.14, 4.2)
	if mname.contains("rusted_iron"):
		return make_pbr("rusted_iron", Color(0.92, 0.94, 0.98), Vector2(1.2, 1.2), clamp(0.28 + wetness_boost * 0.4, 0.0, 0.7), Color("#8BBBE0"), 0.34, 3.2)
	if mname.contains("cellar_brick"):
		return make_pbr("cellar_brick", Color(0.96, 0.90, 0.86), Vector2(1.1, 1.1), clamp(0.18 + wetness_boost * 0.3, 0.0, 0.55), Color("#7EA5C6"), 0.22, 3.8)
	if mname.contains("kitchen_tile"):
		return make_pbr("kitchen_tile", Color(1.0, 0.96, 0.92), Vector2(1.4, 1.4), clamp(0.32 + wetness_boost * 0.4, 0.0, 0.72), Color("#FFB074"), 0.26, 3.4)
	if mname.contains("backlit_cloth"):
		return make_backlit_cloth(Color("#666B60"), Color("#78A0C4"), 0.42)
	if mname.contains("furnace_fire"):
		return make_glowing_fire(Color("#FFE08C"), Color("#FF4D0A"), 12.5, 8.5)
	if mname.contains("matron_lantern"):
		return make_glowing_fire(Color("#F0FFAC"), Color("#A6C946"), 10.5, 4.8)
	if mname.contains("lantern_glow"):
		return make_glowing_fire(Color("#FFE8A6"), Color("#FF8F24"), 7.8, 5.5)
	if mname.contains("beacon_glow"):
		return make_glowing_fire(Color("#E6FDFF"), Color("#56E2FF"), 12.5, 1.8)
	if mname.contains("void_face"):
		return make_void_black()
	if mname.contains("eye_glow"):
		return make_eye_glow()
	return null
