class_name DistractorCan
extends RigidBody3D

# UNBOUND — Throwable Rusted Tin Can Distractor
# Pick up & toss to create a loud clatter wave that lures The Matron away from her patrol!

var _armed_for_clatter: bool = false
var _clatter_cooldown: float = 0.0


func _ready() -> void:
	add_to_group("throwable")
	collision_layer = 4
	collision_mask = 1 | 4
	mass = 1.2
	contact_monitor = true
	max_contacts_reported = 4
	axis_lock_linear_z = true
	body_entered.connect(_on_body_entered)

	var col := CollisionShape3D.new()
	var cyl := CylinderShape3D.new()
	cyl.radius = 0.10
	cyl.height = 0.24
	col.shape = cyl
	col.position.y = 0.12
	add_child(col)

	var scene: PackedScene = load("res://assets/models/tin_can.glb")
	if scene:
		var inst := scene.instantiate() as Node3D
		add_child(inst)
		UnboundMaterials.upgrade_scene_materials(inst, 0.25)


func throw_with_velocity(vel: Vector3) -> void:
	freeze = false
	linear_velocity = vel
	angular_velocity = Vector3(0.0, 0.0, -signf(vel.x) * 9.0)
	_armed_for_clatter = true


func _process(delta: float) -> void:
	_clatter_cooldown = maxf(0.0, _clatter_cooldown - delta)


func _on_body_entered(_body: Node) -> void:
	if not _armed_for_clatter or _clatter_cooldown > 0.0:
		return
	_armed_for_clatter = false
	_clatter_cooldown = 0.75
	_emit_clatter_alert()


func _emit_clatter_alert() -> void:
	AudioManager.play_sfx("sfx_can_clatter", -2.5, randf_range(0.92, 1.08))
	# Visual metallic sound ring
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.28
	torus.outer_radius = 0.34
	ring.mesh = torus
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color("#FFAE38")
	mat.emission_enabled = true
	mat.emission = Color("#FFAE38")
	mat.emission_energy_multiplier = 4.5
	ring.material_override = mat
	ring.top_level = true
	ring.global_position = global_position + Vector3(0.0, 0.16, 0.0)
	ring.rotation.x = PI * 0.5
	get_tree().current_scene.add_child(ring)

	var tw := ring.create_tween().set_parallel(true)
	tw.tween_property(ring, "scale", Vector3(6.5, 6.5, 6.5), 0.65).set_ease(Tween.EASE_OUT)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.65)
	tw.chain().tween_callback(ring.queue_free)

	# Lure The Matron straight to the clatter spot!
	for boss in get_tree().get_nodes_in_group("boss_enemies"):
		if boss is MatronBoss:
			(boss as MatronBoss).alert_to_noise(global_position)
