// Packed texel (i,j) stores the ray through full-size pixel (2i,2j).
vec3 ResolveShafts(vec2 uv, vec2 size) {
    float center = texture2D(depthtex0, uv).r;
    if (ShaftHand(center) || ShaftTransparent(center, texture2D(depthtex1, uv).r)) return vec3(0.0);
    vec2 grid = ShaftGrid(uv, size);
    vec2 base = floor(grid);
    // Let aligned pixels share neighboring noise while preserving the depth rejection.
    vec2 sampleFraction = mix(fract(grid), vec2(0.5), 0.4);
    vec2 last = ShaftExtent(size) - 1.0;
    vec3 sum = vec3(0.0);
    float weight = 0.0;
    for (int i = 0; i < 4; ++i) {
        vec2 corner = vec2(mod(float(i), 2.0), floor(float(i) * 0.5));
        vec2 cell = clamp(base + corner, vec2(0.0), last);
        vec2 rayUV = ShaftRayUV(cell, size);
        float z = texture2D(depthtex0, rayUV).r;
        if (ShaftHand(z) || ShaftTransparent(z, texture2D(depthtex1, rayUV).r)) continue;
        vec2 spatial = mix(1.0 - sampleFraction, sampleFraction, corner);
        float delta = abs(z - center) / max(1.0 - center, 0.0001);
        // Reject unrelated background taps before normalization on thin silhouettes.
        float sampleWeight = spatial.x * spatial.y * (1.0 - smoothstep(0.4, 0.8, delta)) / (1.0 + 64.0 * delta * delta);
        sum += texture2D(colortex1, (cell + 0.5) / size).rgb * sampleWeight;
        weight += sampleWeight;
    }
    // Match the four-tap sum before the original fourth-power decode.
    return sum * (4.0 / max(weight, 0.01));
}
