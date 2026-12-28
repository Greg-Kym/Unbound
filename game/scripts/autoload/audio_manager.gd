extends Node

# UNBOUND — Dynamic Atmospheric Soundscape & Foley Manager
# Crossfades seamlessly across Chapter 1 Zones (1A Rain -> 1B Dorm -> 1C Furnace -> 1D Cellar)
# and plays pitch-varied footsteps, co-op pings, tin can clatters, Matron stomps & horror stings.

var _amb_players: Dictionary = {}  # zone_key -> AudioStreamPlayer
var _sfx_pool: Array[AudioStreamPlayer] = []
var _sfx_cache: Dictionary = {}
var _current_zone: String = "1a"


func _ready() -> void:
	for i in range(10):
		var p := AudioStreamPlayer.new()
		add_child(p)
		_sfx_pool.append(p)

	_setup_ambience("1a", "res://assets/audio/amb_1a_rain.wav")
	_setup_ambience("1b", "res://assets/audio/amb_1b_dorm.wav")
	_setup_ambience("1c", "res://assets/audio/amb_1c_furnace.wav")
	_setup_ambience("1d", "res://assets/audio/amb_1d_cellar.wav")
	set_zone_ambience("1a", true)


func _setup_ambience(key: String, path: String) -> void:
	if not ResourceLoader.exists(path):
		return
	var stream: AudioStream = load(path)
	if stream is AudioStreamWAV:
		(stream as AudioStreamWAV).loop_mode = AudioStreamWAV.LOOP_FORWARD
		(stream as AudioStreamWAV).loop_end = int((stream as AudioStreamWAV).get_length() * (stream as AudioStreamWAV).mix_rate)
	var player := AudioStreamPlayer.new()
	player.stream = stream
	player.volume_db = -45.0
	add_child(player)
	player.play()
	_amb_players[key] = player


func set_zone_ambience(zone_key: String, instant: bool = false) -> void:
	if zone_key == _current_zone and not instant:
		return
	_current_zone = zone_key
	for k in _amb_players.keys():
		var p: AudioStreamPlayer = _amb_players[k]
		var target_db: float = -7.5 if k == zone_key else -48.0
		if instant:
			p.volume_db = target_db
		else:
			var tw := create_tween()
			tw.tween_property(p, "volume_db", target_db, 1.4)


func play_sfx(sfx_name: String, volume_db: float = -4.0, pitch_scale: float = 1.0) -> void:
	var path := "res://assets/audio/%s.wav" % sfx_name
	if not _sfx_cache.has(path):
		if not ResourceLoader.exists(path):
			return
		_sfx_cache[path] = load(path)
	var stream: AudioStream = _sfx_cache[path]
	for p in _sfx_pool:
		if not p.playing:
			p.stream = stream
			p.volume_db = volume_db
			p.pitch_scale = pitch_scale
			p.play()
			return
	_sfx_pool[0].stream = stream
	_sfx_pool[0].volume_db = volume_db
	_sfx_pool[0].pitch_scale = pitch_scale
	_sfx_pool[0].play()
