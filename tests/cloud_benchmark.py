"""Compare the actual skybox cloud loop against the pack's noise texture."""

import re

from PIL import Image, ImageDraw, ImageStat
from shaft_scene import ctx, frame, measure, out, size, vertex

root = out.parents[1]
noise = Image.open(root / "tex/noise.png").convert("RGBA")
tex = ctx.texture(noise.size, 4, noise.tobytes())
tex.use(5)
code = (root / "lib/atmospherics/clouds.glsl").read_text()
code = code[
    code.index("float CloudSampleBasePerlin") : code.index("vec3 GetReflectedCameraPos")
]
settings = (root / "lib/settings.glsl").read_text()
defines = "\n".join(re.findall(r"^ +#define CLOUD_.*", settings, re.MULTILINE))
body = (
    """
#define texture2D texture
uniform sampler2D noisetex;
uniform float rainStrength;
float time=245., shadowFade=1., fogDensity=1., sunSkyVisibility=1.;
vec3 cameraPosition=vec3(1250,80,500), lightVec=normalize(vec3(.4,.6,1)), upVec=vec3(0,1,0);
mat4 gbufferModelViewInverse=mat4(1);
in vec2 texCoord;
out vec4 color;
"""
    + code
    + """
void main(){
    float d=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00583))));
    vec4 cloud=DrawCloudSkybox(vec3(texCoord.x*2.-1.,texCoord.y*.65,1.),1.,d,vec3(1),vec3(.6),false);
    color=vec4(mix(vec3(.2,.42,.7),cloud.rgb,cloud.a),cloud.a);
}
"""
)
sheet = Image.new("RGB", (1920, 768))
reference_opacity = {}
for x, steps in enumerate([0, 6, 4]):
    frag = f"#version 410\n#define SKY_CLOUD_STEPS {steps}\n" + defines + "\n" + body
    program = ctx.program(vertex_shader=vertex, fragment_shader=frag)
    program["noisetex"].value = 5
    vao = ctx.vertex_array(program, [])
    for y, rain in enumerate([0.0, 0.8]):
        program["rainStrength"].value = rain
        ms = measure(vao, draws=4, warmup=3, samples=9)
        image = Image.frombytes("RGBA", size, frame.read(components=4)).transpose(
            Image.Transpose.FLIP_TOP_BOTTOM
        )
        assert image.getextrema()[3][1] > 0
        opacity = ImageStat.Stat(image).mean[3] / 255
        if steps == 0:
            reference_opacity[rain] = opacity
        else:
            assert abs(opacity - reference_opacity[rain]) < 0.02, (rain, opacity)
        print(
            steps or 10,
            rain,
            ms,
            "ms, mean opacity",
            round(opacity, 3),
        )
        sheet.paste(image.convert("RGB").resize((640, 360)), (640 * x, 384 * y + 24))
        ImageDraw.Draw(sheet).text(
            (640 * x + 8, 384 * y + 4),
            f"{steps or 10} steps / rain {rain}",
            fill="white",
        )
sheet.save(
    out / ("cloud-intel.png" if "Intel" in ctx.info["GL_RENDERER"] else "cloud.png")
)
