vec3 GetRandomEmissionHSV(vec3 pos, uint data) {
	float rand = fract(pos.x * 0.618 + pos.y * 0.414 + pos.z * 0.707);
	float s = (data >= 11 && data <= 24) || (data >= 36 && data <= 49) ? 0.33 : 0.75;
	float v = data > 25 ? 1.0 : 4.0;
	return vec3(rand, s, v);
}

vec3 SaturateOreColor(vec3 color) {
	float luminance = dot(color, vec3(0.299, 0.587, 0.114));
	return clamp(vec3(luminance) + (color - vec3(luminance)) * 1.20, 0.0, 1.0);
}

vec3 GetEmission(uint data) {
	vec3 emission = vec3(0.0);
	#ifdef GLOWING_ORES
	if (data == 76u) return SaturateOreColor(vec3(1.00, 0.24, 0.03)); // copper
	if (data == 77u) return SaturateOreColor(vec3(0.72, 0.86, 1.00)); // iron
	if (data == 78u) return SaturateOreColor(vec3(1.00, 0.65, 0.08)); // gold
	if (data == 79u) return SaturateOreColor(vec3(1.00, 0.04, 0.02)); // redstone
	if (data == 80u) return SaturateOreColor(vec3(0.03, 1.00, 0.25)); // emerald
	if (data == 81u) return SaturateOreColor(vec3(0.03, 0.18, 1.00)); // lapis
	if (data == 82u) return SaturateOreColor(vec3(0.08, 0.90, 1.00)); // diamond
	if (data == 83u) return SaturateOreColor(vec3(0.75, 0.80, 1.00)); // coal
	if (data == 84u) return SaturateOreColor(vec3(1.00, 0.85, 0.65)); // quartz
	if (data == 85u) return SaturateOreColor(vec3(0.65, 0.28, 0.12)); // ancient debris
	#endif
	if (data >= 1 && data <= 50) {
		uint colorIndex = data - 1;
		emission = lightColorsRGB[colorIndex];
	}
	return emission;
}

vec3 GetTint(uint data) {
	vec3 tint = vec3(1.0);
	if (data >= 51 && data <= 75) {
		uint colorIndex = data - 51;
		tint = tintColorsRGB[colorIndex];
	}
	return tint;
}