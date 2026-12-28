shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

// UNBOUND — Half-Res Real-Time Planar Reflections + Procedural Rain Ripples + Water Caustics
// Gives rooftop puddles & the Flooded Cellar true mirror reflections at 60 FPS on mobile.

uniform sampler2D reflection_tex : source_color, filter_linear;
uniform vec4 water_tint : source_color = vec4(0.04, 0.07, 0.10, 1.0);
uniform vec4 caustic_color : source_color = vec4(0.32, 0.68, 0.84, 1.0);

uniform float reflection_strength : hint_range(0.0, 1.5) = 0.96;
uniform float distortion_strength : hint_range(0.0, 0.06) = 0.011;
uniform float rain_ripple_intensity : hint_range(0.0, 1.5) = 0.62;
uniform float caustic_intensity : hint_range(0.0, 1.5) = 0.22;
uniform float edge_feather : hint_range(0.02, 0.45) = 0.16;
uniform bool feather_puddle_edges = true;

varying vec3 v_world_pos;

vec2 hash22(vec2 p) {
	p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)));
	return fract(sin(p) * 43758.5453);
}

// Expanding concentric raindrop rings tiled seamlessly in world space
vec2 compute_rain_ripples(vec2 wp, float t) {
	vec2 total_grad = vec2(0.0);
	for (int layer = 0; layer < 2; layer++) {
		float scale = (layer == 0) ? 1.85 : 3.1;
		vec2 p = wp * scale + vec2(float(layer) * 13.7, float(layer) * 7.3);
		vec2 cell = floor(p);
		vec2 local = fract(p);
		vec2 rnd = hash22(cell);
		float cycle = fract(t * (0.68 + 0.35 * rnd.x) + rnd.y);
		vec2 center = 0.2 + 0.6 * rnd;
		vec2 delta = local - center;
		float dist = length(delta) + 0.0001;
		float ring_radius = cycle * 0.46;
		float ring = sin((dist - ring_radius) * 44.0) * exp(-abs(dist - ring_radius) * 22.0);
		float fade = (1.0 - cycle) * smoothstep(0.0, 0.08, cycle);
		total_grad += (delta / dist) * ring * fade;
	}
	return total_grad;
}

// Lightweight Voronoi cell-edge caustics
float voronoi_caustic(vec2 p, float t) {
	vec2 n = floor(p);
	vec2 f = fract(p);
	float min_d1 = 8.0;
	float min_d2 = 8.0;
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = vec2(float(i), float(j));
			vec2 o = hash22(n + g);
			o = 0.5 + 0.42 * sin(t * 1.15 + 6.2831 * o);
			vec2 r = g + o - f;
			float d = dot(r, r);
			if (d < min_d1) {
				min_d2 = min_d1;
				min_d1 = d;
			} else if (d < min_d2) {
				min_d2 = d;
			}
		}
	}
	float edge = sqrt(min_d2) - sqrt(min_d1);
	return pow(1.0 - clamp(edge * 2.1, 0.0, 1.0), 3.2);
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// Gentle surface swell + animated concentric raindrop ripples
	vec2 swell = vec2(
		sin(v_world_pos.x * 2.4 + TIME * 1.3) * 0.35,
		cos(v_world_pos.z * 2.8 - TIME * 1.1) * 0.35
	);
	vec2 ripples = compute_rain_ripples(v_world_pos.xz, TIME) * rain_ripple_intensity;
	vec2 distort = (swell * 0.25 + ripples) * distortion_strength;

	// Mirrored planar SubViewport maps directly to (SCREEN_UV.x, 1.0 - SCREEN_UV.y)
	vec2 refl_uv = clamp(vec2(SCREEN_UV.x, 1.0 - SCREEN_UV.y) + distort, vec2(0.002), vec2(0.998));
	vec3 refl_col = texture(reflection_tex, refl_uv).rgb;

	// Subtle underwater Voronoi caustics glowing beneath the mirror layer
	float caust = voronoi_caustic(v_world_pos.xz * 1.35 + vec2(TIME * 0.12, -TIME * 0.08), TIME);
	vec3 under_water = water_tint.rgb + caustic_color.rgb * caust * caustic_intensity * 0.35;

	float ndotv = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float fresnel = clamp(0.28 + 0.72 * pow(1.0 - ndotv, 3.0), 0.0, 1.0);

	// Blend physical dark water tint with crisp mirror reflection + subtle ripple specular
	vec3 surface_col = mix(under_water, refl_col, clamp(fresnel * reflection_strength, 0.0, 0.96));
	float ripple_glint = length(ripples) * 0.22;

	ALBEDO = water_tint.rgb * 0.35;
	EMISSION = surface_col + vec3(0.45, 0.65, 0.85) * ripple_glint;
	ROUGHNESS = clamp(0.06 + length(ripples) * 0.08, 0.04, 0.22);
	METALLIC = 0.05;

	// Soft organic puddle silhouette feathering if used as rooftop puddle
	if (feather_puddle_edges) {
		vec2 d = UV * 2.0 - 1.0;
		float radial = length(d) + 0.14 * sin(atan(d.y, d.x) * 5.0) + 0.08 * cos(atan(d.y, d.x) * 3.0);
		ALPHA = 1.0 - smoothstep(1.0 - edge_feather, 1.0, radial);
	} else {
		ALPHA = 0.96;
	}
}
