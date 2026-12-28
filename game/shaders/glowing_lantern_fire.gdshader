shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, unshaded;

// UNBOUND — Animated HDR Emissive Lantern / Furnace Flame Shader
// Drives ACES Filmic Emissive Bloom so lights feel warm & alive instead of flat plastic.

uniform vec4 core_color : source_color = vec4(1.0, 0.78, 0.32, 1.0);
uniform vec4 rim_glow_color : source_color = vec4(1.0, 0.42, 0.08, 1.0);
uniform float hdr_energy : hint_range(1.0, 20.0) = 7.5;
uniform float flicker_speed : hint_range(0.0, 15.0) = 6.5;
uniform float flicker_amount : hint_range(0.0, 0.5) = 0.18;

void fragment() {
	float flick = 1.0 + flicker_amount * (
		sin(TIME * flicker_speed) * 0.55 +
		sin(TIME * flicker_speed * 2.37 + 1.3) * 0.30 +
		cos(TIME * flicker_speed * 4.11) * 0.15
	);
	float ndotv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	vec3 col = mix(rim_glow_color.rgb, core_color.rgb, pow(ndotv, 1.2));
	ALBEDO = col * hdr_energy * flick;
}
