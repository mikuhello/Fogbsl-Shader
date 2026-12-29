"""Run with: uv run --with moderngl==5.12.0 python tests/remote_handlight.py"""
from itertools import permutations
from pathlib import Path
from struct import pack, unpack

import moderngl

root = Path(__file__).resolve().parents[1] / "lib" / "lighting"
source = (root / "dynamicHandlight.glsl").read_text().replace(
    '#include "/lib/lighting/heldEmitters.glsl"', (root / "heldEmitters.glsl").read_text()
)
header = """#version 430
#define SHADOW
#define SHADOW_ENTITY
#define MULTICOLORED_BLOCKLIGHT
#define DYNAMIC_HANDLIGHT 2
"""
compute = header + "layout(local_size_x=1) in;\n"
ctx = moderngl.create_standalone_context(require=430)
writer = ctx.compute_shader(compute + "#define VSH\n" + source + """
uniform vec3 vertex;
void main() { RecordRemoteLight(vertex); }
""")
resolver = ctx.compute_shader(compute + "#define CSH\n" + source + """
void main() { ResolveRemoteLights(); }
""")
reader = ctx.compute_shader(compute + """
#define FSH
uniform int heldBlockLightValue, heldBlockLightValue2;
vec3 relativeEyePosition = vec3(0);
vec3 lightColorsRGB[64];
layout(std430, binding=0) buffer Result { vec2 result; };
""" + source + """
void main() {
    for (int i = 0; i < 64; i++) lightColorsRGB[i] = vec3(1);
    result.x = ApplyDynamicHandlight(vec2(0), vec3(2, -1, 0)).x;
    result.y = remoteLightColor.r;
}
""")
properties = (root.parents[1] / "shaders.properties").read_text(encoding="utf-8")
image = next(line for line in properties.splitlines() if line.startswith("image.remoteLightImg="))
width, height = map(int, image.split()[-2:])
lights = ctx.texture((width, height), 1, dtype="u4")
lights.filter = (moderngl.NEAREST, moderngl.NEAREST)
lights.bind_to_image(0)
lights.use(0)
result = ctx.buffer(reserve=8)
result.bind_to_storage_buffer(0)


blank = bytes(width * height * 4)


def resolve():
    resolver.run()
    ctx.memory_barrier()


def read_entries():
    words = unpack("17I", lights.read()[:68])
    return tuple((z, xy) for z, xy in zip(words[:8], words[9:]) if z)


def render(vertices, item=15039):
    lights.write(blank)
    writer["entityId"].value = 10105
    writer["currentRenderedItemId"].value = item
    # Separate dispatches force a particular legal ordering of atomic writes.
    for vertex in vertices:
        writer["vertex"].value = vertex
        writer.run()
        ctx.memory_barrier()
    resolve()
    reader.run()
    ctx.memory_barrier()
    entries = read_entries()
    return entries, unpack("2f", result.read())


torch = [(2, 0, 0), (2, 0.5, 0)]
bottom_first, top_first = render(torch), render(torch[::-1])
print("bottom first:", bottom_first, "top first:", top_first)
assert len(bottom_first[0]) == 1 and min(bottom_first[1]) > 0
assert bottom_first == top_first, "vertex order changed the light at a fixed surface"

# All corners fit in the existing half-block merge radius. Include ties in Y.
corners = [(2, 0, 0), (2.25, 0, 0), (2, 0.5, 0), (2.25, 0.5, 0.25)]
for item in (15039, 15044, 15026, 15043):
    expected = render(corners, item)
    assert len(expected[0]) == 1
    for order in permutations(corners):
        assert render(order, item) == expected, (item, order)

assert render([], 15039) == render(torch, 0) == ((), (0, 0))
assert len(render(torch + [(4, 0, 0), (4, 0.5, 0)])[0]) == 2
assert len(render([(x, 0, 0) for x in range(10, 0, -1)])[0]) == 8
print("PASS: 96 torch permutations, empty frame, non-emitter, two lights, capacity")

# Exercise the real vertex stage with simultaneous contenders in one draw.
program = ctx.program(vertex_shader=header + "#define VSH\n" + source + """
uniform int phase;
uniform vec3 corners[4];
void main() {
    RecordRemoteLight(corners[(gl_VertexID + phase) % 4]);
    gl_Position = vec4(0,0,0,1);
}
""")
program["entityId"].value = 10105
program["currentRenderedItemId"].value = 15039
vao = ctx.vertex_array(program, [])
ctx.simple_framebuffer((1, 1)).use()
ctx.enable(moderngl.RASTERIZER_DISCARD)


def check_concurrent(vertices, expected):
    program["corners"].value = vertices
    for frame in range(100):
        lights.write(blank)
        program["phase"].value = frame % 4
        vao.render(mode=moderngl.POINTS, vertices=256)
        ctx.memory_barrier()
        resolve()
        assert read_entries() == expected, frame


check_concurrent(corners, render(corners)[0])
print("PASS: 100 concurrent draws with 256 vertices each")

# Each torch spans half a block. A moving merge centre used to swallow its neighbour.
adjacent = [(x, 0, 0) for x in (2, 2.5, 3, 3.5)]
pairs = [render(order) for order in permutations(adjacent)]
# Seven closer lights leave one slot. Rank the last torch by its nearest
# vertex (2), even though its chosen emission point (2.5) is farther away.
near = [(0, y, z) for y in (-1, 0, 1) for z in (-1, 0, 1)][:7]
boundary = [(x, 0, 0) for x in (2, -2.25, 2.5)]
full = [render(near + list(order)) for order in permutations(boundary)]
print("adjacent outcomes:", len(set(pairs)), "full outcomes:", len(set(full)))
assert len(set(pairs)) == 1 and len(pairs[0][0]) == 2
assert len(set(full)) == 1 and full[0] == render(near + boundary[::2])
assert len(full[0][0]) == 8

# A full deduplication table must still admit a closer light.
far = [(x, y, z) for x in range(20, 20 + width // 64) for y in range(8) for z in range(8)]
close = [(2, 0, 0)]
late, early = render(far + close), render(close + far)
print("overflow, near last/first:", late[1], early[1])
assert late == early and late[1][0] > 0

# Crossing a grid boundary with a lower lantern vertex must not move its tip.
lantern = [(2, 0.5, 0), (2.126, 0, 0)]
shifted = [(x - 0.002, y, z) for x, y, z in lantern]
assert render(lantern, 15119) == render(shifted, 15119)
print("PASS: nearest light survives overflow, lantern tip stable")

for edge in (0.125, -0.125):
    samples = [render([(2, y, 0), (2, y + 0.5, 0)])
               for y in (edge - 0.001, edge + 0.001)]
    assert all(len(entries) == 1 for entries, _ in samples)
    assert abs(samples[0][1][1] / samples[1][1][1] - 1) < 0.01, samples

tints = [render([(2, i / 64, 0)])[1][1] for i in range(-8, 9)]
assert all(0.98 < b / a < 1 for a, b in zip(tints, tints[1:])), tints
print("PASS: smooth torch movement across and within coarse cells")

cell = [(2.09, 0, 0), (2, 0.09, 0), (2, 0.09, 0.09), (2.09, 0.09, 0.09)]
check_concurrent(cell, render([cell[-1]])[0])
print("PASS: deterministic sub-cell position under concurrent writes")

tip = [(2, 0.124, 0), (2.5, 0.110, 0)]
assert render(tip) == render([(x, y + 0.002, z) for x, y, z in tip]) == render(tip[:1])

fine = [(2, 0.09, 0)]
assert render(fine + far[:-1]) == render(fine + far[:-2])
assert render(fine + far) == render(far + fine)
print("PASS: stable emission across vertex ties and table saturation")

# Fill the table first so all eight nearby vertices contend for replacements.
overflow_program = ctx.program(vertex_shader=header + "#define VSH\n" + source + """
in vec3 position;
void main() {
    RecordRemoteLight(position);
    gl_Position = vec4(0, 0, 0, 1);
}
""")
overflow_program["entityId"].value = 10105
overflow_program["currentRenderedItemId"].value = 15039
nearby = [(x, 0, 0) for x in range(1, 9)]
expected = render(nearby)[0]
contenders = [(x, 0.09, 0) for x, _, _ in nearby]
positions = ctx.buffer(reserve=12 * (width + len(contenders)))
overflow_vao = ctx.vertex_array(overflow_program, [(positions, "3f", "position")])
for frame in range(32):
    lights.write(blank)
    vertices = far + contenders[frame % 8:] + contenders[:frame % 8]
    positions.write(b"".join(pack("3f", *v) for v in vertices))
    if frame < 16:
        overflow_vao.render(mode=moderngl.POINTS, vertices=width)
        ctx.memory_barrier()
        overflow_vao.render(mode=moderngl.POINTS, first=width, vertices=len(contenders))
    else:
        overflow_vao.render(mode=moderngl.POINTS, vertices=len(vertices))
    ctx.memory_barrier()
    resolve()
    assert read_entries() == expected, frame
print("PASS: concurrent overflow preserves all eight nearest lights")
