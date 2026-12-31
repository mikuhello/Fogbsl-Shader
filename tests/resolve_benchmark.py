"""Time the march and the actual composite1 resolve together, with depth edges."""

import re
import sys
from statistics import median
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageStat
from shaft_scene import ctx, frame, gl, header, out, size, vertex

sys.path.insert(0, str(out.parents[1]))

# A hand mask, a near wall and a narrow post in front of the sky.
depth = ctx.texture(size, 1, dtype="f4")
depth.filter = (gl.NEAREST, gl.NEAREST)
scene = ctx.framebuffer([depth])
scene.clear(1)
scene.clear(0.98, viewport=(1111, 0, 1, 1080))
for x, y, w, h, z in [
    (0, 0, 811, 613, 0.987),
    (1031, 0, 13, 802, 0.98),
    (1300, 0, 240, 340, 0.45),
]:
    scene.clear(z, viewport=(x, y, w, h))
# Same front depth across a glass pane. A thin wall behind it and
# alternating red/green glass are deliberately invisible to front-only tests.
back = ctx.texture(size, 1, dtype="f4")
back.filter = (gl.NEAREST, gl.NEAREST)
rear = ctx.framebuffer([back])
ctx.copy_framebuffer(rear, scene)
scene.clear(0.6, viewport=(1140, 200, 320, 650))
rear.clear(0.61, viewport=(1241, 200, 1, 650))
transmission = ctx.texture(size, 3)
glass = ctx.framebuffer([transmission])
glass.clear(1, 0, 0)
glass.clear(0, 1, 0, viewport=(1243, 200, 1, 650))
depth.use(2)
back.use(5)
transmission.use(6)
noise_map = Image.open(out.parents[1] / "tex/noise.png").convert("RGB")
noise_texture = ctx.texture(noise_map.size, 3, noise_map.tobytes())
noise_texture.use(7)
rays = ctx.texture(size, 4)
rays.repeat_x = rays.repeat_y = False
background = ctx.texture(size, 4)
target = ctx.framebuffer([rays, background])
background.use(4)

inputs = """
uniform sampler2D depthtex0, depthtex1, colortex1;
uniform float viewWidth,viewHeight;
layout(location=1) out vec4 baseColor;
mat4 gbufferProjectionInverse = mat4(1.,0.,0.,0., 0.,1.,0.,0.,
    0.,0.,0.,-9.998046875, 0.,0.,-1.,10.001953125);
"""

march = """
void main(){
    float front=texture(depthtex0,texCoord).r, back=texture(depthtex1,texCoord).r;
    vec4 v=gbufferProjectionInverse*vec4(texCoord*2.-1.,front*2.-1.,1.);
    vec3 pos=v.xyz/v.w;
    baseColor=vec4(13.,20.,28.,255.)/255.;
    #ifdef PACKED_SHAFTS
    vec3 packedLight, direct;
    TracePackedShafts(front,back,pos,packedLight,direct);
    baseColor.rgb+=direct;
    color=vec4(packedLight,1);
    #else
    ShaftRay ray=ShaftRay(texCoord,pos,-pos.z,GetLinearDepth(back,gbufferProjectionInverse),
                          float(ShaftHand(front)),texture(colortex1,texCoord).rgb);
    color=vec4(GetLightShafts(ray,texture(noisetex,gl_FragCoord.xy/512.).b),1);
    #endif
}
"""


def make_vao(source, *, producer=False):
    prog = ctx.program(vertex_shader=vertex, fragment_shader=source)
    for key, value in {
        "lighttex0": 1,
        "lighttex1": 1,
        "depthtex0": 2,
        "depthtex1": 5,
        "noisetex": 7,
        "colortex1": 6 if producer else 3,
        "colortex0": 4,
        "shadowFade": 1.0,
        "screen": size,
        "viewWidth": size[0],
        "viewHeight": size[1],
    }.items():
        if key in prog:
            prog[key].value = value
    return ctx.vertex_array(prog, [])


def pipeline(name):
    path = out / f"Low-{name}.zip"
    with ZipFile(path) as pack:

        def read(path):
            return pack.read("shaders/" + path).decode()

        cfg = read("lib/settings.glsl")
        code = read("lib/atmospherics/lightShafts.glsl")
        layout = read("lib/atmospherics/shaftLayout.glsl")
        producer = read("program/composite.glsl")
        start = producer.index("float GetLinearDepth(")
        linear_depth = producer[start : producer.index("}", start) + 1]
        trace = (
            "#ifdef PACKED_SHAFTS\n"
            + read("lib/atmospherics/shaftTrace.glsl")
            + "\n#endif\n"
        )
        resolve = read("lib/atmospherics/shaftResolve.glsl")
        composite = read("program/composite1.glsl")
    steps = re.search(r"^ +#define SHAFT_SAMPLES (\d+)", cfg, re.MULTILINE)[1]
    prefix = f"#version 410\n#define SHAFT_SAMPLES {steps}\n"
    if "\n  #define HALF_RES_SHAFTS\n" in cfg:
        prefix += "#define HALF_RES_SHAFTS\n"
    prefix += layout
    setup = (
        header
        if "\n  #define MCBL_FOG\n" in cfg
        else header.replace("#define MCBL_FOG", "")
    )
    # OpenGL view space looks down -Z.
    setup = setup.replace("vec3(0.2,0.1,1)", "vec3(.2,.1,-1)")
    body = composite[
        composite.index("vec2 vlOffsets") : composite.index("//Vertex Shader")
    ]
    body = body[: body.rindex("#endif")].replace("gl_FragData[0]", "resolved")
    second = (
        prefix
        + """
#define texture2D texture
uniform sampler2D depthtex0,depthtex1,colortex1,colortex0;
uniform float viewWidth,viewHeight;
in vec2 texCoord;
out vec4 resolved;
"""
    )
    return make_vao(
        prefix + setup + inputs + linear_depth + "\n" + code + trace + march,
        producer=True,
    ), make_vao(second + resolve + body)


groups = {
    name: pipeline(name) for name in ("Baseline", "B", "Compact", "Full3", "Round3", "Half4")
}
times = {k: [] for k in groups}
images = {}
for i in range(14):
    for key, (first, second) in groups.items():
        q = ctx.query(time=True)
        with q:
            for _ in range(4):
                target.use()
                first.render(vertices=3)
                frame.use()
                rays.use(3)
                second.render(vertices=3)
        ms = q.elapsed / 4e6
        if i >= 3:
            times[key].append(ms)
        if i == 13:
            images[key] = Image.frombytes("RGB", size, frame.read()).transpose(
                Image.Transpose.FLIP_TOP_BOTTOM
            )

sheet = Image.new("RGB", (1600, 1912))
for i, (key, img) in enumerate(images.items()):
    x, y = i % 2 * 800, i // 2 * 478
    sheet.paste(img.resize((800, 450)), (x, y + 28))
    ImageDraw.Draw(sheet).text((x + 8, y + 5), "Low " + key, fill="white")
    roi = img.crop((1070, 380, 1220, 540)).convert("L")
    noise = ImageStat.Stat(
        ImageChops.difference(roi, ImageChops.offset(roi, 1, 0))
    ).mean[0]
    print(
        key, round(median(times[key]), 4), "ms", "horizontal variation", round(noise, 3)
    )
diff = ImageChops.difference(images["Full3"], images["Round3"])
print("Mean RGB error vs Full3", ImageStat.Stat(diff).mean)
def check_edges(img):
    def column_peaks(x):
        return [peak for _, peak in img.crop((x, 300, x + 1, 850)).getextrema()]

    assert img.getpixel((1111, 460)) == (13, 20, 28)
    wall = column_peaks(1241)
    green = column_peaks(1243)
    assert green[1] > green[0] + 20, green
    for x in (1240, 1242, 1244):
        red = column_peaks(x)
        assert red[0] > red[1] + 20, red
        assert red[0] > wall[0] + 20, (red, wall)
    assert img.getpixel((1400, 900)) == (13, 20, 28)
    assert img.getextrema()[0][1] > 30


for key in ("Round3", "Compact"):
    check_edges(images[key])
    print(key, "PASS: opaque wall behind glass, red/green transmission and thin edges")
sheet.paste(diff.point(lambda x: min(255, x * 12)).resize((800, 450)), (0, 1462))
ImageDraw.Draw(sheet).text(
    (8, 1439), "Absolute difference: Full3 vs Round3 (12x)", fill="white"
)
sheet.save(
    out / ("resolve-intel.png" if "Intel" in ctx.info["GL_RENDERER"] else "resolve.png")
)
