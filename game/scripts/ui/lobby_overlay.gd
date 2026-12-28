class_name LobbyOverlay
extends CanvasLayer

# UNBOUND — Atmospheric Title Screen & 2–4 Player Local Wi-Fi LAN Lobby
# Floats cleanly over the live rain-soaked midnight 3D Storm Rooftop scene!

signal play_requested()

var _root: Control
var _main_panel: VBoxContainer
var _host_panel: VBoxContainer
var _join_panel: VBoxContainer
var _status_label: Label
var _roster_list: VBoxContainer
var _rooms_list: VBoxContainer
var _ip_input: LineEdit
var _host_ip_label: Label
var _start_lan_btn: Button


func _ready() -> void:
	layer = 20
	_build_ui()
	NetworkManager.rooms_updated.connect(_on_rooms_updated)
	NetworkManager.squad_roster_changed.connect(_on_roster_changed)
	NetworkManager.connection_failed.connect(_on_connection_failed)
	NetworkManager.match_started.connect(_on_match_started)


func open_menu() -> void:
	visible = true
	_show_panel(_main_panel)
	_status_label.text = ""


func _build_ui() -> void:
	_root = Control.new()
	_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_root)

	# Subtle dark horror vignette gradient backdrop (keeps live rain & lighthouse visible behind!)
	var dim := ColorRect.new()
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.color = Color(0.02, 0.035, 0.055, 0.56)
	_root.add_child(dim)

	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_root.add_child(center)

	var card := PanelContainer.new()
	card.custom_minimum_size = Vector2(640, 0)
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.04, 0.06, 0.09, 0.84)
	style.border_color = Color(0.45, 0.65, 0.82, 0.35)
	style.set_border_width_all(2)
	style.set_corner_radius_all(14)
	style.set_content_margin_all(28)
	card.add_theme_stylebox_override("panel", style)
	center.add_child(card)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 14)
	card.add_child(vbox)

	# Title Block
	var title := Label.new()
	title.text = "U  N  B  O  U  N  D"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 46)
	title.add_theme_color_override("font_color", Color("#F2B705"))
	vbox.add_child(title)

	var sub := Label.new()
	sub.text = "CHAPTER 1 · THE DORMITORY OF STILL WATER"
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.add_theme_font_size_override("font_size", 16)
	sub.add_theme_color_override("font_color", Color("#8FAAC0"))
	vbox.add_child(sub)

	var sep := HSeparator.new()
	vbox.add_child(sep)

	# 1. MAIN MENU PANEL
	_main_panel = VBoxContainer.new()
	_main_panel.add_theme_constant_override("separation", 12)
	vbox.add_child(_main_panel)

	var btn_solo := _make_button("PLAY SOLO  (+ AI BUDDY MOSS)", Color("#F2B705"))
	btn_solo.pressed.connect(func():
		NetworkManager.start_solo(true)
	)
	_main_panel.add_child(btn_solo)

	var btn_host := _make_button("HOST WI-FI LAN ROOM  (2–4 SQUAD)", Color("#19B5B8"))
	btn_host.pressed.connect(_on_host_pressed)
	_main_panel.add_child(btn_host)

	var btn_join := _make_button("JOIN WI-FI LAN ROOM", Color("#B8A9E6"))
	btn_join.pressed.connect(_on_join_menu_pressed)
	_main_panel.add_child(btn_join)

	var hint := Label.new()
	hint.text = "Tip: Tap HEY/LAMP near a high ledge in Solo to call Moss for a Crouch-Boost!"
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD
	hint.add_theme_font_size_override("font_size", 14)
	hint.add_theme_color_override("font_color", Color("#7C94A8"))
	_main_panel.add_child(hint)

	# 2. HOST LOBBY PANEL
	_host_panel = VBoxContainer.new()
	_host_panel.add_theme_constant_override("separation", 10)
	_host_panel.visible = false
	vbox.add_child(_host_panel)

	_host_ip_label = Label.new()
	_host_ip_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_host_ip_label.add_theme_font_size_override("font_size", 18)
	_host_ip_label.add_theme_color_override("font_color", Color("#6DF0F0"))
	_host_panel.add_child(_host_ip_label)

	_roster_list = VBoxContainer.new()
	_roster_list.add_theme_constant_override("separation", 6)
	_host_panel.add_child(_roster_list)

	_start_lan_btn = _make_button("START SQUAD RUN", Color("#F2B705"))
	_start_lan_btn.pressed.connect(func():
		NetworkManager.launch_lan_match()
	)
	_host_panel.add_child(_start_lan_btn)

	var btn_host_back := _make_button("CANCEL ROOM", Color("#D93829"))
	btn_host_back.pressed.connect(func():
		NetworkManager.disconnect_session()
		_show_panel(_main_panel)
	)
	_host_panel.add_child(btn_host_back)

	# 3. JOIN LAN DISCOVERY PANEL
	_join_panel = VBoxContainer.new()
	_join_panel.add_theme_constant_override("separation", 10)
	_join_panel.visible = false
	vbox.add_child(_join_panel)

	var scan_lbl := Label.new()
	scan_lbl.text = "Scanning local Wi-Fi for active UNBOUND rooms..."
	scan_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	scan_lbl.add_theme_font_size_override("font_size", 16)
	scan_lbl.add_theme_color_override("font_color", Color("#9BB6CC"))
	_join_panel.add_child(scan_lbl)

	_rooms_list = VBoxContainer.new()
	_rooms_list.add_theme_constant_override("separation", 8)
	_join_panel.add_child(_rooms_list)

	var direct_row := HBoxContainer.new()
	direct_row.add_theme_constant_override("separation", 8)
	_join_panel.add_child(direct_row)

	_ip_input = LineEdit.new()
	_ip_input.placeholder_text = "Manual IP (e.g. 192.168.1.25)"
	_ip_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_ip_input.add_theme_font_size_override("font_size", 18)
	direct_row.add_child(_ip_input)

	var btn_dial := _make_button("CONNECT", Color("#19B5B8"))
	btn_dial.custom_minimum_size = Vector2(150, 48)
	btn_dial.pressed.connect(func():
		if not _ip_input.text.strip_edges().is_empty():
			_status_label.text = "Connecting to %s..." % _ip_input.text.strip_edges()
			NetworkManager.join_lan_room(_ip_input.text.strip_edges())
	)
	direct_row.add_child(btn_dial)

	var btn_join_back := _make_button("BACK", Color("#7A92A6"))
	btn_join_back.pressed.connect(func():
		NetworkManager.stop_lan_discovery()
		_show_panel(_main_panel)
	)
	_join_panel.add_child(btn_join_back)

	# Status footer
	_status_label = Label.new()
	_status_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status_label.add_theme_font_size_override("font_size", 15)
	_status_label.add_theme_color_override("font_color", Color("#FF9E2C"))
	vbox.add_child(_status_label)


func _make_button(text: String, accent: Color) -> Button:
	var btn := Button.new()
	btn.text = text
	btn.custom_minimum_size = Vector2(0, 56)
	btn.add_theme_font_size_override("font_size", 20)
	btn.add_theme_color_override("font_color", Color("#F2F6FA"))
	var normal := StyleBoxFlat.new()
	normal.bg_color = Color(0.08, 0.12, 0.17, 0.88)
	normal.border_color = Color(accent, 0.80)
	normal.set_border_width_all(2)
	normal.set_corner_radius_all(10)
	var pressed := normal.duplicate() as StyleBoxFlat
	pressed.bg_color = Color(accent, 0.35)
	btn.add_theme_stylebox_override("normal", normal)
	btn.add_theme_stylebox_override("hover", pressed)
	btn.add_theme_stylebox_override("pressed", pressed)
	return btn


func _show_panel(panel: Control) -> void:
	_main_panel.visible = (panel == _main_panel)
	_host_panel.visible = (panel == _host_panel)
	_join_panel.visible = (panel == _join_panel)


func _on_host_pressed() -> void:
	_status_label.text = ""
	if NetworkManager.host_lan_room() == OK:
		_host_ip_label.text = "WI-FI HOST READY · IP: %s (Port %d)" % [NetworkManager.get_local_lan_ip(), NetworkManager.GAME_PORT]
		_start_lan_btn.visible = true
		_show_panel(_host_panel)
		_refresh_roster_ui(NetworkManager.players)


func _on_join_menu_pressed() -> void:
	_status_label.text = ""
	_show_panel(_join_panel)
	_on_rooms_updated([])
	NetworkManager.start_lan_discovery()


func _on_rooms_updated(rooms: Array[Dictionary]) -> void:
	for c in _rooms_list.get_children():
		c.queue_free()
	if rooms.is_empty():
		var empty := Label.new()
		empty.text = "No LAN rooms found yet — make sure both phones are on the same Wi-Fi!"
		empty.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		empty.add_theme_font_size_override("font_size", 15)
		empty.add_theme_color_override("font_color", Color("#6B8296"))
		_rooms_list.add_child(empty)
		return
	for room in rooms:
		var label_txt := "%s  (%d/%d) — %s" % [room.get("room", "Room"), int(room.get("count", 1)), int(room.get("max", 4)), room.get("ip", "")]
		var btn := _make_button("JOIN: " + label_txt, Color("#19B5B8"))
		var ip: String = room.get("ip", "")
		var port: int = int(room.get("port", NetworkManager.GAME_PORT))
		btn.pressed.connect(func():
			_status_label.text = "Joining %s..." % ip
			NetworkManager.join_lan_room(ip, port)
		)
		_rooms_list.add_child(btn)


func _on_roster_changed(roster: Dictionary) -> void:
	if NetworkManager.mode == NetworkManager.Mode.LAN_CLIENT:
		_host_ip_label.text = "CONNECTED TO SQUAD — WAITING FOR HOST TO START"
		_start_lan_btn.visible = false
		_show_panel(_host_panel)
	_refresh_roster_ui(roster)


func _refresh_roster_ui(roster: Dictionary) -> void:
	for c in _roster_list.get_children():
		c.queue_free()
	for peer_id in roster.keys():
		var info: Dictionary = roster[peer_id]
		var prof: Dictionary = SquadProfiles.get_profile(int(info["slot"]))
		var lbl := Label.new()
		lbl.text = "●  P%d  %s  —  %s" % [int(info["slot"]) + 1, prof["name"].to_upper(), info["name"]]
		lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		lbl.add_theme_font_size_override("font_size", 19)
		lbl.add_theme_color_override("font_color", prof["cloak_color"])
		_roster_list.add_child(lbl)


func _on_connection_failed(reason: String) -> void:
	_status_label.text = reason
	_show_panel(_main_panel)


func _on_match_started() -> void:
	visible = false
	play_requested.emit()
