#if defined SHADOW && defined SHADOW_ENTITY && defined MULTICOLORED_BLOCKLIGHT && DYNAMIC_HANDLIGHT == 2
#define ACTIVE_PLAYER_LIGHTS
#include "/lib/lighting/heldEmitters.glsl"
const int remoteLightCapacity = 32;

vec3 RemoteLightGridPosition(uint entry) {
    return vec3(entry & 511u, (entry >> 18u) & 511u, (entry >> 9u) & 511u);
}

#ifdef VSH
uniform int entityId;
uniform int currentRenderedItemId;
layout(r32ui) uniform uimage2D remoteLightImg;

void RecordRemoteLight(vec3 pos) {
    if (entityId != 10105) return;
    uint kind = HeldEmitter(currentRenderedItemId);
    if (kind == 0u || any(greaterThan(abs(pos), vec3(63.75)))) return;

    uvec3 q = uvec3(floor(pos * 4.0 + 256.5));
    uint entry = q.x | (q.z << 9u) | (q.y << 18u) | (kind << 27u);
    vec3 offset = vec3(q) - 256.0;
    float distanceSq = dot(offset, offset);
    // A rotated half-block cube can span three quarter-grid steps.
    // Glowstone and jack o'lantern share IDs with lanterns and campfires.
    bool cube = kind == EMITTER_SEA_LANTERN_OR_BEACON || kind == EMITTER_MAGMA_BLOCK ||
                kind == EMITTER_WARM_LIGHT_15 || currentRenderedItemId == 15102 || currentRenderedItemId == 202 ||
                kind == EMITTER_CRYING_OBSIDIAN || kind == EMITTER_OCHRE_FROGLIGHT ||
                kind == EMITTER_VERDANT_FROGLIGHT || kind == EMITTER_PEARLESCENT_FROGLIGHT;
    float span = cube ? 3.0 : 2.0;
    // If another invocation won the farthest slot, recheck all candidates.
    // Bound retries so contending vertices never wait on each other.
    // Give candidates within 16 blocks more chances under contention.
    int attempts = distanceSq <= 64.0 * 64.0 ? 4 * remoteLightCapacity : remoteLightCapacity;
    for (int attempt = 0; attempt < attempts; ++attempt) {
        uint worst = entry;
        float worstSq = distanceSq;
        ivec2 target = ivec2(0);
        for (int i = 0; i < remoteLightCapacity; ++i) {
            ivec2 slot = ivec2(i, 0);
            uint prev = imageAtomicCompSwap(remoteLightImg, slot, 0u, entry);
            if (prev == 0u || prev == entry) return;
            vec3 grid = RemoteLightGridPosition(prev);
            // Keep the first vertex fixed so a series of nearby vertices
            // cannot move the anchor across multiple held items.
            vec3 delta = vec3(q) - grid;
            if ((prev >> 27u) == kind && all(lessThanEqual(abs(delta), vec3(span)))) return;
            vec3 other = grid - 256.0;
            float otherSq = dot(other, other);
            if (otherSq > worstSq || (otherSq == worstSq && prev > worst)) {
                worst = prev;
                worstSq = otherSq;
                target = slot;
            }
        }
        if (worst == entry) return;
        if (imageAtomicCompSwap(remoteLightImg, target, worst, entry) == worst) return;
    }
}
#else
uniform usampler2D remoteLightTex;
vec3 remoteLightColor = vec3(0.0);

float RemoteHandlight(vec3 pos) {
    float intensity = 0.0;
    vec3 gridPos = pos * 4.0 + 256.0;
    for (int i = 0; i < remoteLightCapacity; ++i) {
        uint entry = texelFetch(remoteLightTex, ivec2(i, 0), 0).r;
        if (entry == 0u) break;
        vec3 q = RemoteLightGridPosition(entry);
        vec3 delta = gridPos - q;
        float distanceSquared = dot(delta, delta);
        // Even level 15 fades completely at 7.5 blocks (30 grid steps).
        if (distanceSquared >= 30.0 * 30.0) continue;

        EmitterData emitter = GetEmitterData(entry >> 27u);
        float d = 0.25 * sqrt(distanceSquared);
        float light = float(emitter.level) - 2.0 * d;
        intensity = max(intensity, light);
        // Smoothstep also zeros the tint outside this emitter's radius.
        float fade = smoothstep(0.0, 1.0, light);
        float weight = 0.5 * pow(0.3, d) * fade * fade;
        remoteLightColor += lightColorsRGB[emitter.colorIndex] * weight;
    }
    return min(intensity / 15.0, 0.9333);
}
#endif
#endif

#ifdef FSH
#if DYNAMIC_HANDLIGHT > 0
float BlendHandlight(float base, float light) {
    return log2(exp2(base * 32.0) + exp2(light * 32.0)) / 32.0;
}

vec2 ApplyDynamicHandlight(vec2 lightmap, vec3 worldPos) {
    float heldLightValue = max(float(heldBlockLightValue), float(heldBlockLightValue2));

    #if defined ACTIVE_PLAYER_LIGHTS
    float remote = RemoteHandlight(worldPos);
    if (remote > 0.0) {
        // Fade only the added brightness over the final half block.
        float added = max(BlendHandlight(lightmap.x, remote) - lightmap.x, 0.0);
        lightmap.x += added * smoothstep(0.0, 1.0, remote * 15.0);
    }
    #endif

    if (heldLightValue == 0.0) return lightmap;
    
    vec3 heldLightPos = worldPos + relativeEyePosition + vec3(0.0, 0.5, 0.0);

    float handlight = min((heldLightValue - 2.0 * length(heldLightPos)) / 15.0,  0.9333);    
    lightmap.x = BlendHandlight(lightmap.x, handlight);

    return lightmap;
}

vec2 ApplyDynamicHandlightHand(vec2 lightmap) {
    float heldLightValue = max(float(heldBlockLightValue), float(heldBlockLightValue2));

    float handlight = min(heldLightValue / 15.0,  0.9333);    
    lightmap.x = max(lightmap.x, handlight);

    return lightmap;
}
#endif
#endif
