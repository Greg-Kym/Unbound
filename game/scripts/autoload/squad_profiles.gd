extends Node

# UNBOUND — Official Palette & Identity Registry for The Four Unbound
# Locked to prompts/00_style_lock.md

const PROFILES: Array[Dictionary] = [
	{
		"id": 0,
		"name": "Ember",
		"cloak_color": Color("#F2B705"),
		"lantern_color": Color("#FF9E2C"),
		"lantern_core": Color("#FFD97D"),
		"rim_color": Color("#FFE082"),
		"wetness": 0.45,
	},
	{
		"id": 1,
		"name": "Moss",
		"cloak_color": Color("#19B5B8"),
		"lantern_color": Color("#3CE8E8"),
		"lantern_core": Color("#A6FFFF"),
		"rim_color": Color("#6DF0F0"),
		"wetness": 0.35,
	},
	{
		"id": 2,
		"name": "Rust",
		"cloak_color": Color("#D93829"),
		"lantern_color": Color("#FF5A36"),
		"lantern_core": Color("#FFB07C"),
		"rim_color": Color("#FF8A75"),
		"wetness": 0.25,
	},
	{
		"id": 3,
		"name": "Ash",
		"cloak_color": Color("#B8A9E6"),
		"lantern_color": Color("#D4C8FF"),
		"lantern_core": Color("#F2EDFF"),
		"rim_color": Color("#DFD6FF"),
		"wetness": 0.20,
	},
]


func get_profile(index: int) -> Dictionary:
	return PROFILES[posmod(index, PROFILES.size())]


func count() -> int:
	return PROFILES.size()
