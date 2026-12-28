class_name TouchHUD
extends CanvasLayer

# UNBOUND — Minimalist Diegetic Multi-Touch Mobile Controls
# Zero cluttered HUD: invisible floating left thumbstick + 4 clean dark-glass right-side actions
# + compact top-left MENU button & top-right Squad/GFX pills.

signal menu_pressed()

@export var player: SquadMemberController

var _overlay: Control
var _stick_touch_id: int = -1
var _stick_origin: Vector2 = Vector2.ZERO
var _stick_current: Vector2 = Vector2.ZERO
var _stick_radius: float = 110.0

var _buttons: Dictionary = {}  # id -> {pos, radius, label, touch_id, pressed, hold_time, color}
var _fps_label: String = "60 FPS"
var _fps_timer: float = 0.0
var _squad_name: String = "Ember"
var _squad_color: Color = Color("#F2B705")


func set_player(p: SquadMemberController) -> void:
	player = p
	if player:
		if not player.profile_changed.is_connected(_on_profile_changed):
			player.profile_changed.connect(_on_profile_changed)
		var prof: Dictionary = SquadProfiles.get_profile(player.squad_index)
		_on_profile_changed(prof)


func _ready() -> void:
	layer = 10
	_overlay = _TouchOverlay.new(self)
	_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_overlay)
	_layout_buttons()
	get_viewport().size_changed.connect(_layout_buttons)
	if player:
		set_player(player)


func _on_profile_changed(prof: Dictionary) -> void:
	_squad_name = prof["name"]
	_squad_color = prof["cloak_color"]
	_overlay.queue_redraw()


func _layout_buttons() -> void:
	var vp: Vector2 = get_viewport().get_visible_rect().size
	if vp.x < 100:
		vp = Vector2(1920, 1080)
	var u: float = minf(vp.x, vp.y) * 0.082  # Responsive radius across phones & desktop!
	_stick_radius = u * 1.45

	var rx: float = vp.x - u * 1.55
	var by: float = vp.y - u * 1.45

	_buttons = {
		"jump": {
			"pos": Vector2(rx, by - u * 0.25),
			"radius": u * 0.92,
			"label": "JUMP",
			"touch_id": -1,
			"pressed": false,
			"hold_time": 0.0,
		},
		"grab": {
			"pos": Vector2(rx - u * 2.05, by + u * 0.15),
			"radius": u * 0.82,
			"label": "GRAB",
			"touch_id": -1,
			"pressed": false,
			"hold_time": 0.0,
		},
		"crouch": {
			"pos": Vector2(rx - u * 1.95, by - u * 1.85),
			"radius": u * 0.78,
			"label": "HIDE",
			"touch_id": -1,
			"pressed": false,
			"hold_time": 0.0,
		},
		"ping": {
			"pos": Vector2(rx - u * 0.05, by - u * 2.35),
			"radius": u * 0.78,
			"label": "HEY / LAMP",
			"touch_id": -1,
			"pressed": false,
			"hold_time": 0.0,
		},
		"menu_pill": {
			"pos": Vector2(u * 1.15, u * 0.78),
			"radius": u * 0.60,
			"label": "MENU",
			"touch_id": -1,
			"pressed": false,
			"hold_time": 0.0,
		},
		"squad_pill": {
			"pos": Vector2(vp.x - u * 3.65, u * 0.78),
			"radius": u * 0.62,
			"label": "SQUAD",
			"touch_id": -1,
			"pressed": false,
			"hold_time": 0.0,
		},
		"gfx_pill": {
			"pos": Vector2(vp.x - u * 1.45, u * 0.78),
			"radius": u * 0.62,
			"label": "GFX",
			"touch_id": -1,
			"pressed": false,
			"hold_time": 0.0,
		},
	}
	if _overlay:
		_overlay.queue_redraw()


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var te := event as InputEventScreenTouch
		if te.pressed:
			_handle_pointer_down(te.index, te.position)
		else:
			_handle_pointer_up(te.index)
	elif event is InputEventScreenDrag:
		var de := event as InputEventScreenDrag
		_handle_pointer_drag(de.index, de.position)
	elif event is InputEventMouseButton and OS.get_name() != "Android":
		# Allow desktop mouse click on top-right Squad/GFX pills too!
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed:
				_handle_pointer_down(99, mb.position, true)
			else:
				_handle_pointer_up(99)


func _handle_pointer_down(id: int, pos: Vector2, pills_only: bool = false) -> void:
	if not visible:
		return
	for key in _buttons.keys():
		if pills_only and key != "squad_pill" and key != "gfx_pill" and key != "menu_pill":
			continue
		var btn: Dictionary = _buttons[key]
		if pos.distance_to(btn["pos"]) <= btn["radius"] * 1.25:
			btn["touch_id"] = id
			btn["pressed"] = true
			btn["hold_time"] = 0.0
			_on_button_pressed(key)
			_overlay.queue_redraw()
			return

	if pills_only:
		return

	# Left half of screen spawns the floating invisible thumbstick
	var vp_w: float = get_viewport().get_visible_rect().size.x
	if pos.x < vp_w * 0.52 and _stick_touch_id == -1:
		_stick_touch_id = id
		_stick_origin = pos
		_stick_current = pos
		_overlay.queue_redraw()


func _handle_pointer_drag(id: int, pos: Vector2) -> void:
	if id == _stick_touch_id:
		var delta_v: Vector2 = pos - _stick_origin
		if delta_v.length() > _stick_radius:
			delta_v = delta_v.normalized() * _stick_radius
		_stick_current = _stick_origin + delta_v
		if player:
			player.touch_move = delta_v / _stick_radius
		_overlay.queue_redraw()


func _handle_pointer_up(id: int) -> void:
	if id == _stick_touch_id:
		_stick_touch_id = -1
		if player:
			player.touch_move = Vector2.ZERO
		_overlay.queue_redraw()
		return

	for key in _buttons.keys():
		var btn: Dictionary = _buttons[key]
		if btn["touch_id"] == id:
			var held: float = btn["hold_time"]
			btn["touch_id"] = -1
			btn["pressed"] = false
			_on_button_released(key, held)
			_overlay.queue_redraw()


func _on_button_pressed(key: String) -> void:
	if player == null:
		return
	match key:
		"jump":
			player.touch_jump_held = true
			player.trigger_jump_input()
		"grab":
			player.touch_grab_held = true
		"crouch":
			player.touch_crouch_held = true
		"menu_pill":
			menu_pressed.emit()
		"squad_pill":
			if NetworkManager.mode == NetworkManager.Mode.SOLO:
				player.apply_squad_profile(player.squad_index + 1)
		"gfx_pill":
			GraphicsManager.cycle_preset()


func _on_button_released(key: String, held_secs: float) -> void:
	if player == null:
		return
	match key:
		"jump":
			player.touch_jump_held = false
		"grab":
			player.touch_grab_held = false
		"crouch":
			player.touch_crouch_held = false
		"ping":
			if held_secs >= 0.35:
				player.toggle_lantern()
			else:
				player.emit_ping()


func _process(delta: float) -> void:
	if _buttons.has("ping") and _buttons["ping"]["pressed"]:
		_buttons["ping"]["hold_time"] += delta

	_fps_timer += delta
	if _fps_timer >= 0.35:
		_fps_timer = 0.0
		_fps_label = "%s · %d FPS" % [GraphicsManager.get_preset_label(), Engine.get_frames_per_second()]
		_overlay.queue_redraw()


class _TouchOverlay extends Control:
	var hud: TouchHUD

	func _init(owner_hud: TouchHUD) -> void:
		hud = owner_hud

	func _draw() -> void:
		var font: Font = ThemeDB.fallback_font
		# Draw floating thumbstick only while touched (zero HUD clutter!)
		if hud._stick_touch_id != -1:
			draw_circle(hud._stick_origin, hud._stick_radius, Color(0.05, 0.07, 0.10, 0.24))
			draw_arc(hud._stick_origin, hud._stick_radius, 0.0, TAU, 36, Color(hud._squad_color, 0.45), 2.5, true)
			draw_circle(hud._stick_current, hud._stick_radius * 0.36, Color(hud._squad_color, 0.62))

		for key in hud._buttons.keys():
			var btn: Dictionary = hud._buttons[key]
			var p: Vector2 = btn["pos"]
			var r: float = btn["radius"]
			var pressed: bool = btn["pressed"]

			if key == "menu_pill":
				var rectm := Rect2(p - Vector2(r * 1.15, r * 0.58), Vector2(r * 2.3, r * 1.16))
				draw_rect(rectm, Color(0.05, 0.07, 0.10, 0.58), true)
				draw_rect(rectm, Color(0.65, 0.78, 0.88, 0.55), false, 2.0)
				draw_string(font, Vector2(rectm.position.x + 18.0, p.y + 6.0), "LAN / MENU", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.90, 0.94, 0.98, 0.90))
				continue

			if key == "squad_pill":
				var rect := Rect2(p - Vector2(r * 1.55, r * 0.58), Vector2(r * 3.1, r * 1.16))
				draw_rect(rect, Color(0.05, 0.07, 0.10, 0.58), true)
				draw_rect(rect, Color(hud._squad_color, 0.85), false, 2.0)
				draw_circle(Vector2(rect.position.x + 22.0, p.y), 9.0, hud._squad_color)
				draw_string(font, Vector2(rect.position.x + 38.0, p.y + 6.0), hud._squad_name.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(0.92, 0.95, 0.98, 0.92))
				continue

			if key == "gfx_pill":
				var rect2 := Rect2(p - Vector2(r * 1.85, r * 0.58), Vector2(r * 3.7, r * 1.16))
				draw_rect(rect2, Color(0.05, 0.07, 0.10, 0.58), true)
				draw_rect(rect2, Color(0.45, 0.72, 0.92, 0.65), false, 2.0)
				draw_string(font, Vector2(rect2.position.x + 14.0, p.y + 6.0), hud._fps_label, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color(0.86, 0.93, 0.98, 0.92))
				continue

			var fill_col: Color = Color(hud._squad_color, 0.34) if pressed else Color(0.05, 0.07, 0.11, 0.34)
			var ring_col: Color = Color(hud._squad_color, 0.92) if pressed else Color(0.75, 0.84, 0.92, 0.38)
			draw_circle(p, r, fill_col)
			draw_arc(p, r, 0.0, TAU, 32, ring_col, 2.5 if pressed else 1.8, true)
			var lbl: String = btn["label"]
			var font_size: int = 15 if lbl.length() > 5 else 18
			var tw: float = font.get_string_size(lbl, HORIZONTAL_ALIGNMENT_CENTER, -1, font_size).x
			draw_string(font, Vector2(p.x - tw * 0.5, p.y + font_size * 0.35), lbl, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, Color(0.94, 0.96, 0.99, 0.82))
