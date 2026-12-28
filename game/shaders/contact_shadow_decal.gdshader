shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, unshaded;

// UNBOUND — Grounding Contact Shadow Shader (Zero Floating Characters!)
// Projects a crisp soft-edge contact shadow under kids and props, fading cleanly with jump height.

uniform vec4 shadow_color : source_color = vec4(0.02, 0.03, 0.05, 1.0);
uniform float opacity : hint_range(0.0, 1.0) = 0.84;
uniform float softness : hint_range(0.5, 4.0) = 2.1;

void fragment() {
	vec2 d = UV * 2.0 - 1.0;
	float r = clamp(1.0 - length(d), 0.0, 1.0);
	float falloff = pow(r, softness);
	ALBEDO = shadow_color.rgb;
	ALPHA = falloff * opacity;
}
