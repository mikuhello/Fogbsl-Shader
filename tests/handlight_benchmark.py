"""Compare remote-light fragment costs on a synthetic horizontal surface."""

import re
from pathlib import Path
from statistics import median
from struct import pack

import moderngl as gl
from gpu_timer import draw_ms

ctx = gl.create_standalone_context(require=410)
print(ctx.info["GL_RENDERER"])
root = Path(__file__).resolve().parents[1] / "lib/lighting"
source = (
    (root / "dynamicHandlight.glsl")
    .read_text()
    .replace(
        '#include "/lib/lighting/heldEmitters.glsl"',
        (root / "heldEmitters.glsl").read_text(),
    )
)
layout = {
    key: int(value)
    for key, value in re.findall(r"const (?:int|uint) (remote\w+) = (\d+)u?;", source)
}
slab_width = layout["remoteSlabWidth"]
radius = layout["remoteRadius"]
origin = layout["remoteGridOrigin"]
units = layout["remoteUnitsPerBlock"]
vertex = """#version 410
out vec2 uv;
void main(){
    uv=vec2(gl_VertexID==1 ? 2 : 0, gl_VertexID==2 ? 2 : 0);
    gl_Position=vec4(uv*2-1,0,1);
}
"""
header = """
#define SHADOW
#define SHADOW_ENTITY
#define MULTICOLORED_BLOCKLIGHT
#define DYNAMIC_HANDLIGHT 2
#define FSH
uniform int heldBlockLightValue, heldBlockLightValue2;
vec3 relativeEyePosition = vec3(0);
uniform vec3 lightColorsRGB[64];
in vec2 uv;
out vec4 color;
"""
main = """
void main(){
    float l=RemoteHandlight(vec3((uv.x-.5)*32,-1,uv.y*32));
    color=vec4(l,remoteLightColor.r,.1,1);
}
"""
frame = ctx.simple_framebuffer((1920, 1080))
frame.use()
properties = (root.parents[1] / "shaders.properties").read_text()
image = next(
    line for line in properties.splitlines() if line.startswith("image.remoteLightImg=")
)
width, height = map(int, image.split()[-2:])
lights = ctx.texture((width, height), 1, dtype="u4")
lights.use(0)
lights.filter = (gl.NEAREST, gl.NEAREST)
for capacity in (8, 32):
    vaos = {}
    for mode in ("reference", "axis", "zero", "bins"):
        body = source
        if mode != "bins":
            start = body.index("    // Clamping keeps")
            stop = body.index("        uint entry = texelFetch", start)
            body = (
                body[:start]
                + "    for (int i = 0; i < remoteLightCapacity; ++i) {\n"
                + body[stop:]
            )
        if mode not in ("axis", "bins"):
            guard = "if (abs(gridPos.z - z) >= float(remoteRadius)) continue;"
            assert guard in body
            body = body.replace(guard, "")
        if mode == "zero":
            body = body.replace(
                "intensity = max(intensity, light);",
                """
        if (light <= 0.0) continue;
        intensity = max(intensity, light);""",
            )
        frag = (
            f"#version 410\n#define REMOTE_LIGHT_LIMIT {capacity}\n"
            + header
            + body
            + main
        )
        program = ctx.program(vertex_shader=vertex, fragment_shader=frag)
        colors = program["lightColorsRGB"]
        colors.write(pack("3f", 1, 1, 1) * colors.array_length)
        vaos[mode] = ctx.vertex_array(program, [])
    for count in sorted({0, 2, 8, capacity}):
        table = [0] * (width * height)
        for i in range(count):
            table[i] = ((1 + i % 3) << 27) | (origin + (i * 7 % 32) * units)
            table[i + capacity + 1] = (origin << 16) | (
                origin + (i * 5 % 24 - 12) * units
            )
            z = table[i] & layout["remoteCoordMask"]
            for cell in range(layout["remoteSlabCount"]):
                if (
                    cell * slab_width <= z + radius
                    and (cell + 1) * slab_width > z - radius
                ):
                    table[layout["remoteMaskBase"] + cell] |= 1 << i
        lights.write(pack(f"{len(table)}I", *table))
        results = {mode: [] for mode in vaos}
        for repeat in range(15):
            for mode, vao in vaos.items():
                elapsed = draw_ms(ctx, vao, 5)
                if repeat > 3:
                    results[mode].append(elapsed)
                if repeat == 14:
                    if mode == "reference":
                        reference = frame.read()
                    else:
                        assert frame.read() == reference
        print(
            capacity, count, "ms", {k: round(median(v), 4) for k, v in results.items()}
        )
