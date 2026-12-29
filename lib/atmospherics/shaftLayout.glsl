// Both composite stages must choose the same layout. Refracted and distant
// rays require the adjusted coordinates of the full-resolution path.
#if defined HALF_RES_SHAFTS && !defined VOXY && !defined DISTANT_HORIZONS && REFRACTION == 0
#define PACKED_SHAFTS
#endif

bool ShaftHand(float depth) { return depth < 0.56; }
bool ShaftTransparent(float front, float back) { return back > front; }
vec2 ShaftExtent(vec2 size) { return ceil(size * 0.5); }
vec2 ShaftRayUV(vec2 cell, vec2 size) { return (cell * 2.0 + 0.5) / size; }
vec2 ShaftGrid(vec2 uv, vec2 size) { return (uv * size - 0.5) * 0.5; }

vec3 DecodeShaftSum(vec3 sum) {
    vec3 squared = sum * sum;
    return squared * squared * 0.125;
}
