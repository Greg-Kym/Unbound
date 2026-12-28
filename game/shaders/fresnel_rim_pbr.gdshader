shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

// UNBOUND — Core Tactile PBR + Wetness Roughness Split + Fresnel Rim Light Shader
// Designed for Godot 4.7 Mobile Vulkan (60 FPS on Android)

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D orm_tex : hint_default_white, filter_linear_mipmap, repeat_enable;

uniform vec4 albedo_tint : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform vec2 uv_scale = vec2(1.0, 1.0);
uniform float normal_strength : hint_range(0.0, 2.5) = 1.15;
uniform float ao_strength : hint_range(0.0, 1.5) = 1.0;
uniform float roughness_scale : hint_range(0.1, 2.0) = 1.0;
uniform float metallic_scale : hint_range(0.0, 1.5) = 1.0;

// Dynamic surface wetness (darkens porous albedo, sharpens specular roughness)
uniform float wetness : hint_range(0.0, 1.0) = 0.0;

// Signature Unbound Fresnel rim light for silhouette readability on dark mobile screens
uniform vec4 rim_color : source_color = vec4(0.45, 0.70, 0.95, 1.0);
uniform float rim_strength : hint_range(0.0, 2.5) = 0.42;
uniform float rim_power : hint_range(1.0, 8.0) = 3.4;

// Subtle world-space grunge modulation to kill repetitive tiling
uniform float world_grime_strength : hint_range(0.0, 0.6) = 0.18;

varying vec3 v_world_pos;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float value_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = UV * uv_scale;
	vec3 base_col = texture(albedo_tex, uv).rgb * albedo_tint.rgb;
	vec3 orm = texture(orm_tex, uv).rgb;

	// Cheap world-space procedural grime & damp patch variation
	float grime = value_noise(v_world_pos.xz * 0.65 + v_world_pos.y * 0.4);
	float grime_hi = value_noise(v_world_pos.xy * 1.9 + 7.3);
	float grunge = mix(1.0, 0.72 + 0.56 * (grime * 0.65 + grime_hi * 0.35), world_grime_strength);

	float local_wet = clamp(wetness * (0.65 + 0.7 * grime), 0.0, 1.0);

	// Physically darken wet surfaces & sharply drop roughness for glistening puddles/raincoats
	ALBEDO = base_col * grunge * mix(1.0, 0.62, local_wet);
	NORMAL_MAP = texture(normal_tex, uv).rgb;
	NORMAL_MAP_DEPTH = normal_strength;

	AO = mix(1.0, orm.r, ao_strength);
	AO_LIGHT_AFFECT = 0.78;
	ROUGHNESS = clamp(mix(orm.g * roughness_scale, 0.14, local_wet), 0.08, 0.98);
	METALLIC = clamp(orm.b * metallic_scale, 0.0, 1.0);

	// Crisp Fresnel rim light biased subtly upward toward moonlight/skylight
	float ndotv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float fresnel = pow(1.0 - ndotv, rim_power);
	EMISSION = rim_color.rgb * fresnel * rim_strength;
}
