"""Optimistic upper bound for skipping dark voxel bricks, excluding mask construction."""

from shaft_scene import ctx, measure, out, vertex

s = (out.parents[1] / "program/shadowcomp.glsl").read_text()
frag = (
    """#version 410
uniform sampler3D tex, occupied;
out vec4 color;
"""
    + s[s.index("vec4 GetLightFromNeighbors") : s.index("//Includes//")]
    + """
void main(){
    ivec2 p=ivec2(gl_FragCoord.xy);
    ivec3 loc=ivec3(p.x%128,p.y%64,p.x/128+16*(p.y/64));
    #ifdef BRICKS
    if(texelFetch(occupied,loc/8,0).r==0.){color=vec4(0);return;}
    #endif
    color=GetLightFromNeighbors(tex,clamp(loc,ivec3(1),ivec3(126,62,126)));
}
"""
)
target = ctx.simple_framebuffer((2048, 512), components=4, dtype="f2")
target.use()
tex = ctx.texture3d((128, 64, 128), 4, dtype="f2")
mask = ctx.texture3d((16, 8, 16), 1)
tex.use(0)
mask.use(1)
for lit in (8, 64, 128):
    tex.write((b"\0\x38" * 4 * lit + bytes((128 - lit) * 8)) * (64 * 128))
    # Include the border brick receiving propagated light from an adjacent slab.
    mask.write(bytes(int(x * 8 <= lit) for x in range(16)) * (8 * 16))
    for mode in ("full", "bricks"):
        code = (
            frag.replace("uniform sampler3D", "#define BRICKS\nuniform sampler3D")
            if mode == "bricks"
            else frag
        )
        prog = ctx.program(vertex_shader=vertex, fragment_shader=code)
        if mode == "bricks":
            prog["occupied"].value = 1
        vao = ctx.vertex_array(prog, [])
        ms = measure(vao, samples=10)
        if mode == "full":
            original = target.read(dtype="f2", components=4)
        else:
            assert original == target.read(dtype="f2", components=4)
        print(lit, mode, ms, "ms")
