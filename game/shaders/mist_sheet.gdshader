shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded, fog_disabled;

// UNBOUND — Drifting Billowing Abyss Mist Sheet (Multi-Layer Parallax Depth)

uniform vec4 mist_color : source_color = vec4(0.42, 0.56, 0.66, 1.0);
uniform float opacity : hint_range(0.0, 1.0) = 0.38;
uniform float speed : hint_range(-0.3, 0.3) = 0.028;
uniform float noise_scale : hint_range(1.0, 10.0) = 3.2;

float hash21(vec2 p) {
	p = fract(p * vec2(234.34, 435.345));
	p += dot(p, p + 34.23);
	return fract(p.x * p.y);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

void fragment() {
	vec2 uv1 = UV * vec2(noise_scale, noise_scale * 0.6) + vec2(TIME * speed, 0.0);
	vec2 uv2 = UV * vec2(noise_scale * 2.1, noise_scale * 1.1) + vec2(-TIME * speed * 0.55, TIME * 0.01);
	float wisp = noise(uv1) * 0.62 + noise(uv2) * 0.38;
	float edge_x = smoothstep(0.0, 0.18, UV.x) * (1.0 - smoothstep(0.82, 1.0, UV.x));
	float edge_y = smoothstep(0.0, 0.28, UV.y) * (1.0 - smoothstep(0.55, 1.0, UV.y));
	float a = smoothstep(0.26, 0.82, wisp) * edge_x * edge_y * opacity;
	ALBEDO = mist_color.rgb;
	ALPHA = a;
}
