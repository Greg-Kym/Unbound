shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;

// UNBOUND — Lightweight Subsurface Scattering / Backlit Cloth Shader
// Makes moonlight & lanterns glow realistically through tattered bedsheets, curtains, and cloaks.

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform vec4 cloth_tint : source_color = vec4(0.42, 0.44, 0.39, 1.0);
uniform vec4 sss_tint : source_color = vec4(0.58, 0.72, 0.86, 1.0);
uniform float sss_strength : hint_range(0.0, 3.0) = 0.42;
uniform float sss_power : hint_range(1.0, 8.0) = 3.2;
uniform float sway_amplitude : hint_range(0.0, 0.15) = 0.032;
uniform float sway_speed : hint_range(0.0, 4.0) = 1.4;

void vertex() {
	// Subtle draft breeze swaying hanging bedsheet hems (anchored near top UV.y)
	float sway = sin(TIME * sway_speed + VERTEX.x * 2.8 + VERTEX.y * 1.9) * sway_amplitude;
	VERTEX.z += sway * (1.0 - clamp(UV.y, 0.0, 1.0));
}

void fragment() {
	vec3 tex = texture(albedo_tex, UV * 2.0).rgb;
	ALBEDO = tex * cloth_tint.rgb;
	NORMAL_MAP = texture(normal_tex, UV * 2.0).rgb;
	NORMAL_MAP_DEPTH = 0.8;
	ROUGHNESS = 0.86;
	METALLIC = 0.0;
}

void light() {
	// Standard diffuse + cheap view-dependent backlit subsurface transmission
	float ndotl = max(dot(NORMAL, LIGHT), 0.0);
	DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR * ATTENUATION * ndotl;

	vec3 back_dir = normalize(LIGHT + NORMAL * 0.35);
	float back_dot = pow(clamp(dot(VIEW, -back_dir), 0.0, 1.0), sss_power);
	float wrap_back = max(0.0, dot(-NORMAL, LIGHT) * 0.5 + 0.5);
	DIFFUSE_LIGHT += sss_tint.rgb * LIGHT_COLOR * ATTENUATION * (back_dot * 0.85 + wrap_back * 0.25) * sss_strength;
}
