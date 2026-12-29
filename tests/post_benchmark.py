import re
from pathlib import Path

from shaft_scene import ctx, frame, measure, size, vertex

tex = ctx.texture(size, 4)
tex.use(5)


def vao(body):
    p = ctx.program(
        vertex_shader=vertex,
        fragment_shader="""#version 410
#define texture2D texture
#define texture2DLod textureLod
#define FXAA
#define TAA
#define FXAA_EDGE_SENSITIVITY 1
#define FXAA_SUBPIXEL 0.50
out vec4 result;
"""
        + body,
    )
    for k, v in {
        "colortex0": 5,
        "colortex1": 5,
        "viewWidth": 1920.0,
        "viewHeight": 1080.0,
        "aspectRatio": 1920 / 1080,
    }.items():
        if k in p:
            p[k].value = v
    return ctx.vertex_array(p, [])


draws = {}
for n in [4, 6]:
    s = (
        Path(f"program/composite{n}.glsl")
        .read_text()
        .split("#ifdef FSH")[1]
        .split("//Vertex Shader")[0]
        .rsplit("#endif", 1)[0]
    )
    s = (
        re.sub(r'#include "/([^"]+)"', lambda m: Path(m[1]).read_text(), s)
        .replace("varying vec2", "in vec2")
        .replace("gl_FragData[0]", "result")
    )
    if n == 4:
        draws["standard"] = vao("#define BLOOM_KERNEL 6\n#define BLOOM_RADIUS 3\n" + s)
        draws["low"] = vao("#define BLOOM_KERNEL 4\n#define BLOOM_RADIUS 1\n" + s)
    else:
        draws["FXAA"] = vao(s)
for pitch in [128, 12]:
    src = ctx.framebuffer([tex])
    src.use()
    vao(
        "in vec2 texCoord;void main(){result=vec4(vec3(.15+.7*mod(dot(floor(gl_FragCoord.xy/"
        + str(pitch)
        + ".),vec2(1)),2.)),1);}"
    ).render(vertices=3)
    frame.use()
    tex.build_mipmaps()
    tex.use(5)
    for k, v in draws.items():
        ms = measure(v, draws=6, samples=10)
        print(pitch, k, ms, min(frame.read()), max(frame.read()))
