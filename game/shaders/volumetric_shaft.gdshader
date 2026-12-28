shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, fog_disabled;

// UNBOUND — Cinema-Grade Mobile Volumetric Light Shaft ("See the Air")
// Fresnel-faded additive beam with dual-layer scrolling procedural dust noise & soft depth fade.

uniform vec4 shaft_color : source_color = vec4(0.62, 0.78, 0.94, 1.0);
uniform float intensity : hint_range(0.0, 2.5) = 0.52;
uniform float edge_softness : hint_range(0.5, 6.0) = 2.4;
uniform float vertical_fade_top : hint_range(0.01, 0.5) = 0.12;
uniform float vertical_fade_bottom : hint_range(0.1, 1.0) = 0.85;
uniform float dust_speed : hint_range(0.0, 1.0) = 0.06;
uniform float dust_scale : hint_range(1.0, 12.0) = 4.2;
uniform float depth_fade_distance : hint_range(0.1, 3.0) = 0.85;

uniform sampler2D depth_tex : hint_depth_texture, filter_linear_mipmap;

float hash21(vec2 p) {
	p = fract(p * vec2(234.34, 435.345));
	p += dot(p, p + 34.23);
	return fract(p.x * p.y);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void fragment() {
	// Softly dissolve cone silhouette borders using view-normal grazing angle
	float ndotv = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float edge = pow(clamp(ndotv, 0.0, 1.0), edge_softness);

	// Smooth attenuation from light window (UV.y = 0) down to floor (UV.y = 1)
	float top_fade = smoothstep(0.0, vertical_fade_top, UV.y);
	float bot_fade = 1.0 - smoothstep(1.0 - vertical_fade_bottom, 1.0, UV.y);

	// Dual-layer drifting dusty air wisps
	vec2 uv1 = UV * vec2(dust_scale, dust_scale * 0.65) + vec2(TIME * dust_speed * 0.4, -TIME * dust_speed);
	vec2 uv2 = UV * vec2(dust_scale * 1.7, dust_scale * 1.1) + vec2(-TIME * dust_speed * 0.25, TIME * dust_speed * 0.55);
	float dust = noise(uv1) * 0.6 + noise(uv2) * 0.4;
	float air_density = mix(0.62, 1.25, dust);

	// Soft depth intersection so beams melt gently into floors & walls
	float scene_depth_raw = texture(depth_tex, SCREEN_UV).r;
	vec3 ndc = vec3(SCREEN_UV * 2.0 - 1.0, scene_depth_raw);
	vec4 view_pos = INV_PROJECTION_MATRIX * vec4(ndc, 1.0);
	view_pos.xyz /= view_pos.w;
	float depth_diff = max(0.0, VERTEX.z - view_pos.z);
	float soft_depth = smoothstep(0.0, depth_fade_distance, depth_diff);

	float alpha = edge * top_fade * bot_fade * air_density * soft_depth * intensity;
	ALBEDO = shaft_color.rgb * alpha;
	ALPHA = clamp(alpha, 0.0, 1.0);
}
