"""Synthetic OpenGL shaft microbenchmark. Run build.py --benchmark first."""

import re
from statistics import median
from zipfile import ZipFile

from gpu_timer import draw_ms
from PIL import Image, ImageChops, ImageDraw
from shaft_scene import ctx, frame, header, out, size, vertex

main = """
void main(){
    float noise=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00583))));
    vec3 base=vec3(.05,.08,.11)+.1*texCoord.y;
    vec3 vl=vec3(0);
    #ifdef LIGHT_SHAFT
    vl=GetLightShafts(ShaftRay(texCoord,vec3(texCoord*2-1,1)*128,128.,128.,0.,vec3(0)),noise);
    #endif
    color=vec4(base+vl,1);
}
"""
draws = {}
for name in ("Baseline", "A", "B", "C"):
    with ZipFile(out / f"Low-{name}.zip") as pack:
        settings = pack.read("shaders/lib/settings.glsl").decode()
        code = pack.read("shaders/lib/atmospherics/lightShafts.glsl").decode()
    defines = re.findall(
        r"^ *#define (?:LIGHT_SHAFT|SHAFT_SAMPLES|TEST_SHAFT_CULL)\b.*",
        settings,
        re.MULTILINE,
    )
    frag = "#version 410\n" + "\n".join(defines) + "\n" + header
    program = ctx.program(
        vertex_shader=vertex,
        fragment_shader=frag + "\n#ifdef LIGHT_SHAFT\n" + code + "\n#endif\n" + main,
    )
    for key in ("lighttex0", "lighttex1"):
        if key in program:
            program[key].value = 1
    draws[name] = ctx.vertex_array(program, [])

for fade in (1, 0):
    timings = {k: [] for k in draws}
    images = {}
    for i in range(17):
        for key, vao in draws.items():
            if "shadowFade" in vao.program:
                vao.program["shadowFade"].value = fade
            elapsed = draw_ms(ctx, vao, 12)
            if i >= 4:
                timings[key].append(elapsed)
            if i == 16:
                images[key] = Image.frombytes("RGB", size, frame.read()).transpose(
                    Image.Transpose.FLIP_TOP_BOTTOM
                )
    print(
        "shadowFade",
        fade,
        "median ms",
        {k: round(median(t), 4) for k, t in timings.items()},
    )
    diff = ImageChops.difference(images["B"], images["C"])
    assert max(hi for _, hi in diff.getextrema()) <= 1, diff.getextrema()
    sheet = Image.new("RGB", (1280, 768))
    for i, (key, img) in enumerate(images.items()):
        x, y = i % 2 * 640, i // 2 * 384
        sheet.paste(img.resize((640, 360)), (x, y + 24))
        ImageDraw.Draw(sheet).text((x + 8, y + 4), "Low " + key, fill="white")
    sheet.save(out / f"synthetic-{fade}.png")
