extends Node

# UNBOUND — Mobile Graphics Quality & Adaptive Scaling Manager
# Defaults to ULTRA (tuned for Infinix GT 30 Pro Mali-G615), with instant live switching
# to BALANCED and BATTERY presets for friends' mid/low-tier Android devices.

signal preset_changed(preset: Preset)

enum Preset {
	ULTRA = 0,
	BALANCED = 1,
	BATTERY = 2,
}

var current_preset: Preset = Preset.ULTRA
var _active_world_env: WorldEnvironment = null


func _ready() -> void:
	Engine.max_fps = 60
	apply_preset(Preset.ULTRA)


func register_world_environment(env: WorldEnvironment) -> void:
	_active_world_env = env
	_apply_environment_settings()


func cycle_preset() -> void:
	var next_idx: int = (int(current_preset) + 1) % 3
	apply_preset(next_idx as Preset)


func get_preset_label() -> String:
	match current_preset:
		Preset.ULTRA:
			return "ULTRA"
		Preset.BALANCED:
			return "BALANCED"
		Preset.BATTERY:
			return "BATTERY"
	return "ULTRA"


func get_planar_scale() -> float:
	match current_preset:
		Preset.ULTRA:
			return 0.36
		Preset.BALANCED:
			return 0.25
		Preset.BATTERY:
			return 0.16
	return 0.36


func get_particle_ratio() -> float:
	match current_preset:
		Preset.ULTRA:
			return 1.0
		Preset.BALANCED:
			return 0.6
		Preset.BATTERY:
			return 0.35
	return 1.0


func apply_preset(preset: Preset) -> void:
	current_preset = preset
	var vp: Viewport = get_viewport()
	if vp:
		match preset:
			Preset.ULTRA:
				vp.scaling_3d_scale = 0.92
				vp.msaa_3d = Viewport.MSAA_2X
			Preset.BALANCED:
				vp.scaling_3d_scale = 0.80
				vp.msaa_3d = Viewport.MSAA_DISABLED
			Preset.BATTERY:
				vp.scaling_3d_scale = 0.68
				vp.msaa_3d = Viewport.MSAA_DISABLED
	_apply_environment_settings()
	preset_changed.emit(current_preset)


func _apply_environment_settings() -> void:
	if _active_world_env == null or _active_world_env.environment == null:
		return
	var env: Environment = _active_world_env.environment
	match current_preset:
		Preset.ULTRA:
			env.glow_enabled = true
			env.glow_bloom = 0.32
			env.glow_intensity = 0.85
		Preset.BALANCED:
			env.glow_enabled = true
			env.glow_bloom = 0.24
			env.glow_intensity = 0.70
		Preset.BATTERY:
			env.glow_enabled = true
			env.glow_bloom = 0.16
			env.glow_intensity = 0.55
