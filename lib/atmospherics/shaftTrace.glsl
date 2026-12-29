// Emit packed opaque rays and a separate full-resolution transparent contribution.
void TracePackedShafts(float z0, float z1, vec3 viewPos, out vec3 vl, out vec3 directShaft) {
	directShaft = vec3(0.0);
	// The packed buffer cannot retain per-pixel transmission. Shade transparent
	// surfaces at full resolution before colortex1 is reused for packed rays.
	if (ShaftTransparent(z0, z1) && !ShaftHand(z0)) {
		ShaftRay direct = ShaftRay(texCoord, viewPos, -viewPos.z,
			GetLinearDepth(z1, gbufferProjectionInverse), 0.0, texture2D(colortex1, texCoord).rgb);
		directShaft = DirectShaft(direct, texture2D(noisetex, gl_FragCoord.xy / 512.0).b);
	}
	vl = vec3(0.0);
	vec2 fullSize = vec2(viewWidth, viewHeight);
	if (all(lessThan(gl_FragCoord.xy, ShaftExtent(fullSize)))) {
		vec2 rayUV = ShaftRayUV(floor(gl_FragCoord.xy), fullSize);
		float front = texture2D(depthtex0, rayUV).r;
		float back = texture2D(depthtex1, rayUV).r;
		if (!ShaftTransparent(front, back) && !ShaftHand(front)) {
			vec4 projected = gbufferProjectionInverse * (vec4(rayUV, front, 1.0) * 2.0 - 1.0);
			vec3 pos = projected.xyz / projected.w;
			ShaftRay packedRay = ShaftRay(rayUV, pos, -pos.z, GetLinearDepth(back, gbufferProjectionInverse),
				0.0, texture2D(colortex1, rayUV).rgb);
			vl = GetLightShafts(packedRay, texture2D(noisetex, gl_FragCoord.xy / 512.0).b);
		}
	}
}
