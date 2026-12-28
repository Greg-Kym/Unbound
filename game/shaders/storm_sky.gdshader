shader_type sky;

// UNBOUND — Deep Midnight Storm-Cloud Sky Shader (Little Nightmares II x Limbo)
// True moody midnight atmosphere with dark storm clouds & subtle silver-cyan lighthouse halo.

uniform vec3 zenith_color : source_color = vec3(0.015, 0.025, 0.045);
uniform vec3 mid_cloud_color : source_color = vec3(0.05, 0.085, 0.125);
uniform vec3 horizon_mist_color : source_color = vec3(0.11, 0.17, 0.23);
uniform vec3 beacon_halo_color : source_color = vec3(0.32, 0.56, 0.68);
uniform vec3 beacon_direction = vec3(-0.08, 0.23, -0.97);
uniform float cloud_speed : hint_range(0.0, 0.2) = 0.014;
uniform float lightning_flash : hint_range(0.0, 3.0) = 0.0;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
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

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.52;
	for (int i = 0; i < 4; i++) {
		v += a * noise(p);
		p = p * 2.05 + vec2(1.7, 9.2);
		a *= 0.5;
	}
	return v;
}

void sky() {
	vec3 dir = normalize(EYEDIR);
	float elev = clamp(dir.y, -0.25, 1.0);
	float horizon_t = smoothstep(-0.08, 0.48, elev);

	// Base luminous misty horizon fading into brooding storm clouds overhead
	vec3 sky_col = mix(horizon_mist_color, zenith_color, pow(horizon_t, 0.72));

	// Billowing layered storm clouds projected cleanly onto the sky dome
	vec2 cloud_uv = dir.xz / (abs(dir.y) + 0.32) * 1.45;
	float c1 = fbm(cloud_uv + vec2(TIME * cloud_speed, -TIME * cloud_speed * 0.35));
	float c2 = fbm(cloud_uv * 2.1 - vec2(TIME * cloud_speed * 0.6, TIME * cloud_speed * 0.2));
	float clouds = smoothstep(0.32, 0.80, c1 * 0.65 + c2 * 0.35);

	// Dramatic backlit silver-blue rim along cloud undersides near horizon/beacon
	vec3 b_dir = normalize(beacon_direction);
	float b_align = max(dot(dir, b_dir), 0.0);
	float halo = pow(b_align, 9.0) * 0.85 + pow(b_align, 2.6) * 0.32;

	vec3 cloud_lit = mix(mid_cloud_color, horizon_mist_color * 1.25, clamp((1.0 - horizon_t) * 0.8 + halo, 0.0, 1.0));
	sky_col = mix(sky_col, cloud_lit, clouds * smoothstep(-0.02, 0.16, elev) * 0.82);

	// Glowing mist aura behind the Signal Tower Lighthouse
	sky_col += beacon_halo_color * halo * (0.55 + 0.55 * (1.0 - clouds * 0.4));

	// Subtle distant sheet lightning illuminating the cloud bank
	sky_col += vec3(0.55, 0.74, 0.92) * lightning_flash * (0.28 + 0.72 * clouds);

	// Deep misty chasm darkening below horizon
	float abyss = smoothstep(0.02, -0.22, elev);
	sky_col = mix(sky_col, vec3(0.08, 0.13, 0.18), abyss);

	COLOR = sky_col;
}
