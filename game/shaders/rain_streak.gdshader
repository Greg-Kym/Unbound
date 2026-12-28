shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, fog_disabled;

// UNBOUND — Ultra-Fine Tapered Slanted Rain Streak Shader (Zero Thick White Laser Bars!)

uniform vec4 rain_color : source_color = vec4(0.62, 0.78, 0.90, 1.0);
uniform float opacity : hint_range(0.0, 1.0) = 0.24;
uniform float wind_slant : hint_range(-0.6, 0.6) = -0.22;

void vertex() {
	// Camera-facing billboard slanted softly along midnight storm wind
	vec3 cam_right = normalize(vec3(INV_VIEW_MATRIX[0].x, 0.0, INV_VIEW_MATRIX[0].z));
	vec3 rain_up = normalize(vec3(-wind_slant, 1.0, 0.0));
	vec3 rain_fwd = normalize(cross(cam_right, rain_up));
	cam_right = normalize(cross(rain_up, rain_fwd));
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(
		vec4(cam_right, 0.0),
		vec4(rain_up, 0.0),
		vec4(rain_fwd, 0.0),
		MODEL_MATRIX[3]
	);
}

void fragment() {
	// Needle-thin horizontal core + soft tapered drop tail vertically
	float core_x = 1.0 - abs(UV.x * 2.0 - 1.0);
	core_x = pow(clamp(core_x, 0.0, 1.0), 3.6);
	float tail_y = smoothstep(0.0, 0.22, UV.y) * (1.0 - smoothstep(0.68, 1.0, UV.y));
	float a = core_x * tail_y * opacity;
	ALBEDO = rain_color.rgb * a;
	ALPHA = a;
}
