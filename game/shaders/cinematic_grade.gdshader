shader_type canvas_item;

// UNBOUND — Stop-Motion Cinema Post-Process Overlay (Zero-Cost Mobile Vignette + 35mm Film Grain + Boss Tension Pulse)

uniform float vignette_strength : hint_range(0.0, 1.5) = 0.72;
uniform float vignette_softness : hint_range(0.1, 1.0) = 0.52;
uniform float grain_strength : hint_range(0.0, 0.15) = 0.032;
uniform float danger_pulse : hint_range(0.0, 1.0) = 0.0;

float hash12(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

void fragment() {
	vec2 centered = UV - 0.5;
	float dist = length(centered * vec2(1.18, 1.0));
	float vig = smoothstep(vignette_softness, 0.92, dist) * vignette_strength;

	// Living 35mm stop-motion photographic grain (subtle Limbo x Little Nightmares texture!)
	float grain = (hash12(floor(FRAGCOORD.xy) + fract(TIME * 24.0) * 173.0) - 0.5) * grain_strength;

	// Subtle crimson heartbeat rim when The Matron is hunting nearby!
	float beat = 0.5 + 0.5 * sin(TIME * 7.5);
	vec3 edge_tint = mix(vec3(0.015, 0.022, 0.032), vec3(0.32, 0.04, 0.03), danger_pulse * (0.5 + 0.5 * beat));

	float total_alpha = clamp(vig + danger_pulse * vig * 0.45, 0.0, 0.88);
	COLOR = vec4(edge_tint + vec3(grain), clamp(total_alpha + abs(grain) * 0.65, 0.0, 0.90));
}
