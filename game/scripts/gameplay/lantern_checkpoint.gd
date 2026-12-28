class_name LanternCheckpoint
extends Area3D

# UNBOUND — Diegetic Lantern Checkpoint
# Ignites into warm golden ACES bloom when any squad member passes it, saving respawn progress.

signal checkpoint_activated(checkpoint_pos: Vector3, zone_label: String)

@export var zone_label: String = "The Crooked Dormitory"
@export var start_lit: bool = false

var is_lit: bool = false
var _light: OmniLight3D
var _flame_mat: ShaderMaterial


func _ready() -> void:
	collision_layer = 0
	collision_mask = 2
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(2.2, 2.5, 3.2)
	col.shape = box
	col.position.y = 1.0
	add_child(col)

	var lan_path := "res://assets/models/ph_lantern.glb" if ResourceLoader.exists("res://assets/models/ph_lantern.glb") else "res://assets/models/wrought_iron_lantern.glb"
	var scene: PackedScene = load(lan_path)
	if scene:
		var inst := scene.instantiate() as Node3D
		inst.scale = Vector3(1.15, 1.15, 1.15)
		add_child(inst)
		if lan_path.contains("wrought_iron"):
			UnboundMaterials.upgrade_scene_materials(inst, 0.2)
		_flame_mat = UnboundMaterials.make_glowing_fire(Color("#FFE8A6"), Color("#FF8F24"), 0.1, 5.5)
		_override_core(inst)

	_light = OmniLight3D.new()
	_light.position.y = 0.42
	_light.light_color = Color("#FFA03A")
	_light.light_energy = 0.0
	_light.omni_range = 7.2
	_light.omni_attenuation = 1.5
	add_child(_light)

	body_entered.connect(_on_body_entered)
	if start_lit:
		ignite(true)


func _override_core(node: Node) -> void:
	for c in node.get_children():
		if c is MeshInstance3D:
			var mi := c as MeshInstance3D
			if mi.mesh:
				for s in range(mi.mesh.get_surface_count()):
					var m: Material = mi.mesh.surface_get_material(s)
					if m and m.resource_name.to_lower().contains("lantern_glow"):
						mi.set_surface_override_material(s, _flame_mat)
		_override_core(c)


func _on_body_entered(body: Node3D) -> void:
	if is_lit:
		return
	if body is SquadMemberController and not (body as SquadMemberController).is_ai_buddy:
		ignite(false)


func ignite(silent: bool = false) -> void:
	if is_lit:
		return
	is_lit = true
	if _flame_mat:
		_flame_mat.set_shader_parameter("hdr_energy", 9.5)
	var tw := create_tween()
	tw.tween_property(_light, "light_energy", 4.6, 0.55).set_trans(Tween.TRANS_SINE)
	if not silent:
		AudioManager.play_sfx("sfx_checkpoint", -3.0, 1.0)
		checkpoint_activated.emit(global_position + Vector3(0.0, 0.2, 0.2), zone_label)
