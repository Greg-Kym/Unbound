extends Node

# UNBOUND — Official Palette, Hero Model & Identity Registry for The Four Unbound
# Locked to prompts/00_style_lock.md & docs/concept_art/squad_lineup.jpg

const PROFILES: Array[Dictionary] = [
	{
		"id": 0,
		"name": "Ember",
		"model_path": "res://assets/models/kid_ember.glb",
		"cloak_color": Color("#FFC814"),
		"lantern_color": Color("#FFA22E"),
		"lantern_core": Color("#FFE082"),
		"rim_color": Color("#FFE278"),
		"wetness": 0.28,
	},
	{
		"id": 1,
		"name": "Moss",
		"model_path": "res://assets/models/kid_moss.glb",
		"cloak_color": Color("#19B5B8"),
		"lantern_color": Color("#3CE8E8"),
		"lantern_core": Color("#A6FFFF"),
		"rim_color": Color("#6DF0F0"),
		"wetness": 0.28,
	},
	{
		"id": 2,
		"name": "Rust",
		"model_path": "res://assets/models/kid_rust.glb",
		"cloak_color": Color("#D93829"),
		"lantern_color": Color("#FF5A36"),
		"lantern_core": Color("#FFB07C"),
		"rim_color": Color("#FF8A75"),
		"wetness": 0.20,
	},
	{
		"id": 3,
		"name": "Ash",
		"model_path": "res://assets/models/kid_ash.glb",
		"cloak_color": Color("#B8A9E6"),
		"lantern_color": Color("#D4C8FF"),
		"lantern_core": Color("#F2EDFF"),
		"rim_color": Color("#DFD6FF"),
		"wetness": 0.16,
	},
]


func get_profile(index: int) -> Dictionary:
	return PROFILES[posmod(index, PROFILES.size())]


func count() -> int:
	return PROFILES.size()
