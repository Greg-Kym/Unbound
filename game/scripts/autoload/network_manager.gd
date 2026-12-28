extends Node

# UNBOUND — Transport-Agnostic Multiplayer & Local Wi-Fi LAN Auto-Discovery Manager
# Phase 2: Solo (+ Optional AI Buddy) + Local Wi-Fi LAN (ENet UDP 7777 + LAN Broadcast 7778)
# Phase 5: Drop-in Online 4-Letter Room Codes by swapping ONLY transport init behind this API!

signal rooms_updated(rooms: Array[Dictionary])
signal squad_roster_changed(roster: Dictionary)  # peer_id -> {name, slot, ready}
signal connection_succeeded()
signal connection_failed(reason: String)
signal match_started()

const GAME_PORT: int = 7777
const DISCOVERY_PORT: int = 7778
const MAX_PLAYERS: int = 4
const BROADCAST_MAGIC: String = "UNBOUND_LAN_V1"

enum Mode {
	SOLO = 0,
	LAN_HOST = 1,
	LAN_CLIENT = 2,
}

var mode: Mode = Mode.SOLO
var solo_ai_buddy_enabled: bool = true
var local_player_name: String = "Player"
var room_name: String = "Unbound Squad"

# peer_id -> { "name": String, "slot": int (0..3), "ready": bool }
var players: Dictionary = {}

var _udp_broadcast: PacketPeerUDP = null
var _udp_listener: PacketPeerUDP = null
var _discovered_rooms: Dictionary = {}  # ip -> {room_name, host_name, count, max, ip, port, last_seen}
var _broadcast_timer: float = 0.0
var _discovery_cleanup_timer: float = 0.0


func _ready() -> void:
	var model_name: String = OS.get_model_name()
	if model_name.is_empty() or model_name == "GenericDevice":
		local_player_name = "Survivor"
	else:
		local_player_name = model_name.substr(0, 14)

	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	multiplayer.connected_to_server.connect(_on_connected_to_server)
	multiplayer.connection_failed.connect(_on_connection_failed)
	multiplayer.server_disconnected.connect(_on_server_disconnected)


func is_host_or_solo() -> bool:
	return mode == Mode.SOLO or multiplayer.is_server()


func get_local_peer_id() -> int:
	if mode == Mode.SOLO:
		return 1
	return multiplayer.get_unique_id()


func get_slot_for_peer(peer_id: int) -> int:
	if players.has(peer_id):
		return int(players[peer_id]["slot"])
	return 0


func start_solo(with_ai_buddy: bool = true) -> void:
	disconnect_session()
	mode = Mode.SOLO
	solo_ai_buddy_enabled = with_ai_buddy
	players = {
		1: {"name": local_player_name, "slot": 0, "ready": true}
	}
	squad_roster_changed.emit(players)
	match_started.emit()


func host_lan_room(custom_room_name: String = "") -> Error:
	disconnect_session()
	if not custom_room_name.is_empty():
		room_name = custom_room_name
	else:
		room_name = "%s's Room" % local_player_name

	var peer := ENetMultiplayerPeer.new()
	var err: Error = peer.create_server(GAME_PORT, MAX_PLAYERS - 1)
	if err != OK:
		connection_failed.emit("Could not bind port %d (code %d)" % [GAME_PORT, err])
		return err

	multiplayer.multiplayer_peer = peer
	mode = Mode.LAN_HOST
	players = {
		1: {"name": local_player_name, "slot": 0, "ready": true}
	}
	_start_lan_broadcaster()
	squad_roster_changed.emit(players)
	connection_succeeded.emit()
	return OK


func join_lan_room(host_ip: String, port: int = GAME_PORT) -> Error:
	disconnect_session()
	var peer := ENetMultiplayerPeer.new()
	var err: Error = peer.create_client(host_ip.strip_edges(), port)
	if err != OK:
		connection_failed.emit("Failed to dial %s (code %d)" % [host_ip, err])
		return err

	multiplayer.multiplayer_peer = peer
	mode = Mode.LAN_CLIENT
	return OK


func start_lan_discovery() -> void:
	stop_lan_discovery()
	_discovered_rooms.clear()
	_udp_listener = PacketPeerUDP.new()
	_udp_listener.set_broadcast_enabled(true)
	var err: Error = _udp_listener.bind(DISCOVERY_PORT)
	if err != OK:
		push_warning("LAN discovery bind warning on port %d: %d" % [DISCOVERY_PORT, err])
		_udp_listener = null


func stop_lan_discovery() -> void:
	if _udp_listener != null:
		_udp_listener.close()
		_udp_listener = null


func _start_lan_broadcaster() -> void:
	_stop_lan_broadcaster()
	_udp_broadcast = PacketPeerUDP.new()
	_udp_broadcast.set_broadcast_enabled(true)
	_udp_broadcast.set_dest_address("255.255.255.255", DISCOVERY_PORT)


func _stop_lan_broadcaster() -> void:
	if _udp_broadcast != null:
		_udp_broadcast.close()
		_udp_broadcast = null


func disconnect_session() -> void:
	_stop_lan_broadcaster()
	stop_lan_discovery()
	if multiplayer.multiplayer_peer != null and not (multiplayer.multiplayer_peer is OfflineMultiplayerPeer):
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	players.clear()
	mode = Mode.SOLO


func get_local_lan_ip() -> String:
	for addr in IP.get_local_addresses():
		if addr.begins_with("192.168.") or addr.begins_with("10.") or addr.begins_with("172."):
			if not addr.contains(":"):
				return addr
	return "127.0.0.1"


func launch_lan_match() -> void:
	if mode == Mode.LAN_HOST:
		_stop_lan_broadcaster()
		_rpc_start_match.rpc()


@rpc("authority", "call_local", "reliable")
func _rpc_start_match() -> void:
	match_started.emit()


@rpc("any_peer", "reliable")
func _rpc_register_client(client_name: String) -> void:
	if not multiplayer.is_server():
		return
	var sender_id: int = multiplayer.get_remote_sender_id()
	var slot: int = _find_free_slot()
	players[sender_id] = {"name": client_name, "slot": slot, "ready": true}
	_rpc_sync_roster.rpc(players)


@rpc("authority", "call_local", "reliable")
func _rpc_sync_roster(roster: Dictionary) -> void:
	players = roster.duplicate(true)
	squad_roster_changed.emit(players)


func _find_free_slot() -> int:
	var used: Array[int] = []
	for p in players.values():
		used.append(int(p["slot"]))
	for s in range(MAX_PLAYERS):
		if not used.has(s):
			return s
	return 0


func _on_peer_connected(_id: int) -> void:
	pass  # Client calls _rpc_register_client immediately upon connect


func _on_peer_disconnected(id: int) -> void:
	if players.has(id):
		players.erase(id)
		if multiplayer.is_server():
			_rpc_sync_roster.rpc(players)
		else:
			squad_roster_changed.emit(players)


func _on_connected_to_server() -> void:
	stop_lan_discovery()
	_rpc_register_client.rpc_id(1, local_player_name)
	connection_succeeded.emit()


func _on_connection_failed() -> void:
	disconnect_session()
	connection_failed.emit("Could not reach host on Wi-Fi.")


func _on_server_disconnected() -> void:
	disconnect_session()
	connection_failed.emit("Host closed the room.")


func _process(delta: float) -> void:
	# Host advertises room over local Wi-Fi every 0.8s
	if mode == Mode.LAN_HOST and _udp_broadcast != null:
		_broadcast_timer -= delta
		if _broadcast_timer <= 0.0:
			_broadcast_timer = 0.8
			var payload := JSON.stringify({
				"magic": BROADCAST_MAGIC,
				"room": room_name,
				"host": local_player_name,
				"count": players.size(),
				"max": MAX_PLAYERS,
				"port": GAME_PORT,
			})
			_udp_broadcast.put_packet(payload.to_utf8_buffer())

	# Client listens for active LAN rooms
	if _udp_listener != null:
		var dirty: bool = false
		while _udp_listener.get_available_packet_count() > 0:
			var pkt: PackedByteArray = _udp_listener.get_packet()
			var ip: String = _udp_listener.get_packet_ip()
			var parsed: Variant = JSON.parse_string(pkt.get_string_from_utf8())
			if parsed is Dictionary and parsed.get("magic", "") == BROADCAST_MAGIC:
				parsed["ip"] = ip
				parsed["last_seen"] = Time.get_ticks_msec() * 0.001
				_discovered_rooms[ip] = parsed
				dirty = true

		_discovery_cleanup_timer -= delta
		if _discovery_cleanup_timer <= 0.0:
			_discovery_cleanup_timer = 1.0
			var now_s: float = Time.get_ticks_msec() * 0.001
			for k in _discovered_rooms.keys():
				if now_s - float(_discovered_rooms[k]["last_seen"]) > 3.2:
					_discovered_rooms.erase(k)
					dirty = true
		if dirty:
			var arr: Array[Dictionary] = []
			for r in _discovered_rooms.values():
				arr.append(r)
			rooms_updated.emit(arr)
