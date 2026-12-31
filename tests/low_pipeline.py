"""GPU A/B on the packaged LOW shader. Synthetic scene; no game FPS model."""
import posixpath
import re
import sys
from pathlib import Path
from statistics import median
from struct import pack, unpack
from zipfile import ZipFile

import moderngl as gl

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from scripts.build import VERSION

ctx = gl.create_standalone_context(require=210)
print(ctx.info["GL_RENDERER"])
with ZipFile(root / "dist" / f"FOGBSL-{VERSION}-LOW.zip") as z:
    data = {k[8:]: z.read(k).decode() for k in z.namelist() if k.endswith((".glsl",".csh",".fsh",".vsh"))}

def expand(path):
    return re.sub(r'(?m)^[ \t]*#include "([^"]+)"', lambda m: expand(posixpath.normpath(posixpath.join(posixpath.dirname(path),m[1])).lstrip("/")),
                  data[path].replace("//#include", "// include"))

def setup(path):
    src = re.sub(r"#version .*", "#version 430 compatibility\n#define IS_IRIS\n#define MC_VERSION 260200\n#define MC_GL_VERSION 460",expand(path))
    return src.replace("layout(r32ui) writeonly uniform uimage2D lowHistory","layout(r32ui,binding=1) writeonly uniform uimage2D lowHistory")

def set_uniforms(p, **kwargs):
    for key,value in kwargs.items():
        if key in p:
            p[key].value = value

vertex = """#version 430 compatibility
out vec2 xeUV,texCoord;
out vec3 upVec,sunVec;
void main(){
    vec2 uv=vec2(gl_VertexID==1?2:0,gl_VertexID==2?2:0);
    gl_Position=vec4(uv*2-1,0,1);
    xeUV=texCoord=uv;upVec=vec3(0,1,0);sunVec=vec3(0,.2,-.98);
}"""
empty=bytes(1024*5*4)
lamps=ctx.texture((1024,5),1,empty,dtype="u4")
cache=ctx.texture((112,1),1,bytes(448),dtype="u4")
lamps.bind_to_image(0)
cache.bind_to_image(1)
lamps.filter=(gl.NEAREST,gl.NEAREST)
writer=ctx.compute_shader("""#version 430 compatibility
#define VSH
#define LOW_PLAYER_LIGHTS
#define REMOTE_LIGHT_LIMIT 8
layout(local_size_x=1) in;
uniform vec3 pos;
""" + expand("lib/lighting/dynamicHandlight.glsl") + """
void main(){RecordRemoteLight(pos);}
""")

resolve=ctx.compute_shader(setup("world0/composite.csh"))
cache.filter=(gl.NEAREST,gl.NEAREST)
cache.use(0)
frame=ctx.simple_framebuffer((1920,1080))
frame.use()

def publish(positions):
    lamps.write(empty)
    for pos in positions:
        set_uniforms(writer,entityId=10105,currentRenderedItemId=15039,pos=pos)
        writer.run()
        ctx.memory_barrier()
    set_uniforms(resolve,frameCounter=10)
    resolve.run()
    ctx.memory_barrier()
    assert unpack("112I",cache.read())[8]==(11 if positions else 0)

capture=ctx.program(vertex_shader=setup("world0/gbuffers_entities.vsh"),
                    fragment_shader="#version 430 compatibility\nvoid main(){gl_FragColor=vec4(1);}")
vao=ctx.vertex_array(capture,[])
for player in [10105,10106]:
    lamps.write(empty)
    set_uniforms(capture,entityId=player,currentRenderedItemId=15039,
                 gbufferModelViewInverse=tuple(float(i%5==0) for i in range(16)))
    ctx.enable(gl.RASTERIZER_DISCARD)
    vao.render(vertices=3)
    ctx.disable(gl.RASTERIZER_DISCARD)
    ctx.memory_barrier()
    assert any(lamps.read())==(player==10105)
print("PASS entity capture and self exclusion")

# Compare the same packaged blend at vertices and fragments, no game CPU.
common="""
#define FSH
#define LOW_PLAYER_LIGHTS
#define REMOTE_LIGHT_LIMIT 8
#define DYNAMIC_HANDLIGHT 2
#define BLOCKLIGHT_I 0.85
#define BLOCKLIGHT_R 255.
#define BLOCKLIGHT_G 210.
#define BLOCKLIGHT_B 180.
uniform int heldBlockLightValue,heldBlockLightValue2,heldItemId,heldItemId2,frameCounter;
uniform vec3 cameraPosition,previousCameraPosition,relativeEyePosition;
"""+expand("lib/color/blocklightColor.glsl")+"\n"+expand("lib/lighting/dynamicHandlight.glsl")+"""
float shade(vec3 p){return ApplyDynamicHandlight(vec2(0),p).x;}
"""
header="#version 430 compatibility\n"
cases={}
for mode in ("pixel","vertex"):
    vs=header+(common if mode=="vertex" else "")+"""
uniform int grid;
out vec3 v;
void main(){
    int cell=gl_VertexID/6;
    int k=int[6](0,1,2,2,1,3)[gl_VertexID%6];
    vec2 uv=(vec2(cell%grid,cell/grid)+vec2(k&1,k>>1))/float(grid);
    gl_Position=vec4(uv*2.-1.,0,1);
    vec3 p=vec3((uv-.5)*16.,-4.);
    v="""+("vec3(shade(p))" if mode=="vertex" else "p")+";}"
    fs=header+(common if mode=="pixel" else "")+"in vec3 v;void main(){gl_FragColor=vec4(vec3("+("shade(v)" if mode=="pixel" else "v.x")+"),1);}"
    prog=ctx.program(vertex_shader=vs,fragment_shader=fs)
    set_uniforms(prog,frameCounter=11,remoteLightTex=0)
    cases[mode]=(prog,ctx.vertex_array(prog,[]))
def center(frameId,shift,held=0):
    prog,vao=cases["pixel"]
    set_uniforms(prog,grid=1,frameCounter=frameId,cameraPosition=(shift,0,0),heldBlockLightValue=held)
    vao.render(vertices=6)
    return frame.read(viewport=(960,540,1,1))[0]
publish([(2,0,-4)])
assert center(11,2)>center(11,0)>0
assert center(10,2)==center(12,2)==center(11,20)==0
publish([])
assert center(11,0)==0 and center(11,0,14)>0
center(11,0)
print("PASS frame validity, camera shift, expiration and local lamp")
from PIL import Image,ImageStat,ImageChops
for count in (0,1,8):
    publish([(0,0,-4),(3,1,-4),(-4,1,-4),(2,4,-5),(5,5,-4),(-5,3,-4),(0,-5,-4),(6,-5,-4)][:count])
    for grid in (16,2,1):
        timings={}
        for mode,(prog,vao) in cases.items():
            set_uniforms(prog,grid=grid)
            times=[]
            for i in range(19):
                q=ctx.query(time=True)
                with q:
                    for _ in range(8): vao.render(vertices=grid*grid*6)
                times.append(q.elapsed/8e6)
            timings[mode]=median(times[5:])
            img=Image.frombytes("RGB",(1920,1080),frame.read())
            if mode=="pixel": ref=img
        diff=ImageStat.Stat(ImageChops.difference(img,ref)).mean[0]
        print(count,"lamps, block side",16//grid,timings,"MAE",round(diff,3))
        if count==1 and grid==1: assert diff>10
# Flat water seen at grazing incidence, opaque wall at depth 8.
water=ctx.program(vertex_shader=vertex,fragment_shader="""#version 430 compatibility
uniform sampler2D depthtex1,gaux2;
uniform mat4 gbufferProjection,gbufferProjectionInverse;
uniform float f,dist;
uniform int isEyeInWater;

""" + data["lib/reflections/waterSSR.glsl"] + """
void main(){
    float mask;
    vec4 c=TraceWaterReflection(vec3(0,-1,-dist),vec3(0,1,0),f,mask);
    gl_FragColor=c;
}""")
probe=ctx.simple_framebuffer((4,4))
probe.use()
wall=ctx.texture((1,1),1,pack("f",.5+(5.005-1/8)/9.99),dtype="f4")
wall.use(1)
paint=ctx.texture((1,1),4,bytes([50,60,70,255]))
paint.use(2)
inv=(1.7778,0,0,0, 0,1,0,0, 0,0,0,-4.995, 0,0,-1,5.005)
proj=(1/1.7778,0,0,0, 0,1,0,0, 0,0,-5.005/4.995,-1, 0,0,-1/4.995,0)
quad=ctx.vertex_array(water,[])
for dist,f,under,expected in [(.5,.6,0,0),(4,.6,0,255),(4,.02,0,0),(74,.6,0,0),(4,.6,1,0)]:
    set_uniforms(water,depthtex1=1,gaux2=2,gbufferProjection=proj,gbufferProjectionInverse=inv,dist=dist,f=f,isEyeInWater=under)
    quad.render(vertices=3)
    actual=probe.read(components=4)[3]
    assert actual==expected,(actual,expected)
wall.write(pack("f",1.))
set_uniforms(water,isEyeInWater=0)
quad.render(vertices=3)
assert probe.read(components=4)[3]==0
print("PASS water hit, weak reflection, distance, underwater and sky miss")
assert ctx.error=="GL_NO_ERROR"
