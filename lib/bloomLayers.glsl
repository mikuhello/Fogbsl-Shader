// Dirt modulation uses layer 6 even when the selected blur radius is small.
#if BLOOM_RADIUS >= 2 || defined DIRTY_LENS
#define BLOOM_LAYER_6
#endif
#if BLOOM_RADIUS >= 3
#define BLOOM_LAYER_7
#endif
