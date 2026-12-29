from pathlib import Path
from statistics import median

import moderngl as gl
from gpu_timer import draw_ms

out = Path(__file__).resolve().parents[1] / "dist/benchmark"
ctx = gl.create_standalone_context(require=410)
print(ctx.info["GL_RENDERER"])
size = (1920, 1080)
frame = ctx.simple_framebuffer(size)
frame.use()
depth = ctx.depth_texture((1024, 1024))
depth.use(0)
# Alternating occluders and openings in a synthetic shadow map.
occlusion = ctx.framebuffer(depth_attachment=depth)
occlusion.clear(depth=1)
for i in range(0, 1024, 61):
    occlusion.clear(depth=0.1, viewport=(i, 0, 25, 1024))
ctx.texture3d((32, 32, 32), 3, bytes([25, 12, 4]) * 32768).use(1)
frame.use()

vertex = """#version 410
out vec2 texCoord;
void main(){
    texCoord = vec2(gl_VertexID == 1 ? 2 : 0, gl_VertexID == 2 ? 2 : 0);
    gl_Position = vec4(texCoord * 2 - 1, 0, 1);
}
"""
header = """
#define OVERWORLD
#define TAA
#define TAA_MODE 0
#define MULTICOLORED_BLOCKLIGHT
#define MCBL_FOG
#define shadow2D(s,p) vec4(texture(s,p))
#define texture2D texture
#define texture3D texture
uniform sampler2DShadow shadowtex0;
uniform sampler2D noisetex;
uniform sampler3D lighttex0, lighttex1;
uniform float shadowFade;
in vec2 texCoord;
out vec4 color;
vec3 sunVec=normalize(vec3(0.2,0.1,1)), cameraPosition=vec3(0,80,0);
vec3 lightCol=vec3(1,.9,.7), voxelMapSize=vec3(32);
vec4 waterColor=vec4(1);
float timeAngle=.3, timeBrightness=1, sunVisibility=1, rainStrength=0, eBS=1;
float near=.05, far=256, shadowMapBias=.8, time=0, waterAlpha=1;
float blindFactor=0, darknessFactor=0, isEyeInWater=0, shadowMapResolution=1024;
float LIGHT_SHAFT_MORNING_FALLOFF=.25, LIGHT_SHAFT_DAY_FALLOFF=.1;
float LIGHT_SHAFT_NIGHT_FALLOFF=.5, LIGHT_SHAFT_WEATHER_FALLOFF=8;
float LIGHT_SHAFT_STRENGTH=1, MCBL_FOG_STRENGTH=1, BLOCKLIGHT_I=.6;
int frameCounter=2;
vec3 ToNDC(vec3 v){return vec3(v.xy*2-1,1)*near*far/(far-v.z*(far-near));}
vec3 ToWorld(vec3 v){return v;}
vec3 ToShadow(vec3 v){return vec3(v.x-.2*v.z,v.y,-v.z)/128.;}
vec3 WorldToVoxel(vec3 v){return v*.125+16;}
bool IsInVoxelMapVolume(vec3 v){return all(lessThan(abs(v-16),vec3(16)));}
"""


def measure(vao, *, draws=8, warmup=4, samples=13):
    """Median GPU milliseconds per draw after warming up the same program."""
    timings = []
    for i in range(warmup + samples):
        elapsed = draw_ms(ctx, vao, draws)
        if i >= warmup:
            timings.append(elapsed)
    return round(median(timings), 4)
