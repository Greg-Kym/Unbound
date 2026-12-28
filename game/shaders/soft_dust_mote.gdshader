shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, fog_disabled;

// UNBOUND — Soft Circular Bokeh Dust Mote Shader (No Hard Square Particle Edges)

uniform vec4 mote_color : source_color = vec4(0.76, 0.88, 1.0, 1.0);
uniform float opacity : hint_range(0.0, 1.0) = 0.55;

void vertex() {
	// Camera-facing billboard
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(
		INV_VIEW_MATRIX[0],
		INV_VIEW_MATRIX[1],
		INV_VIEW_MATRIX[2],
		MODEL_MATRIX[3]
	);
}

void fragment() {
	float d = length(UV * 2.0 - 1.0);
	float glow = pow(clamp(1.0 - d, 0.0, 1.0), 2.4);
	ALBEDO = mote_color.rgb * glow * opacity;
	ALPHA = glow * opacity;
}
