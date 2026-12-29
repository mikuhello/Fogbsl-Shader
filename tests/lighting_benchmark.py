"""Synthetic shadow filtering and dense six-neighbor propagation, not game FPS."""

from shaft_scene import ctx, frame, measure, out, vertex

root = out.parents[1]
s = (root / "lib/lighting/shadows.glsl").read_text()
for count in (9, 5):
    frag = (
        f"""#version 410
#define SHADOW_TAPS {count}
#define shadow2D(s,p) vec4(texture(s,p))
uniform sampler2DShadow shadowtex0;
in vec2 texCoord;
out vec4 color;
"""
        + s[s.index("vec2 shadowOffsets") : s.index("// float biasDistribution")]
        + s[
            s.index("float texture2DShadow(sampler2DShadow") : s.index(
                "vec3 DistortShadow"
            )
        ]
        + s[s.index("vec2 FilterTap") : s.index("vec3 GetShadow(")]
        + """
void main(){
    color=vec4(SampleFilteredShadow(vec3(texCoord,.5),.001,0.),1.);
}
"""
    )
    vao = ctx.vertex_array(ctx.program(vertex_shader=vertex, fragment_shader=frag), [])
    print(count, "shadow taps ms", measure(vao))
    assert min(frame.read()) == 0 and max(frame.read()) == 255

# GL 4.1 proxy for neighbor texture traffic. Does not include compute dispatch or early outs.
s = (root / "program/shadowcomp.glsl").read_text()
frag = (
    """#version 410
uniform sampler3D tex;
out vec4 color;
"""
    + s[s.index("vec4 GetLightFromNeighbors") : s.index("//Includes//")]
    + """
void main(){
    ivec2 p=ivec2(gl_FragCoord.xy);
    ivec3 d=textureSize(tex,0);
    ivec3 loc=ivec3(p.x%d.x,p.y%d.y,p.x/d.x+16*(p.y/d.y));
    color=GetLightFromNeighbors(tex,clamp(loc,ivec3(1),d-2));
}
"""
)
vao = ctx.vertex_array(ctx.program(vertex_shader=vertex, fragment_shader=frag), [])
for h in (128, 64):
    tex = ctx.texture3d((128, h, 128), 4, dtype="f2")
    tex.use(0)
    target = ctx.simple_framebuffer((128 * 16, h * 8), components=4, dtype="f2")
    target.use()
    print(h, "voxel height ms", measure(vao))
