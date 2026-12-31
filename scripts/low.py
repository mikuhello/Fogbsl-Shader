"""Apply the native-resolution LOW pipeline to a private copy of pack sources."""
import re
from pathlib import Path

LOW = Path(__file__).with_name("low")


def install(data):
    def read(name):
        return data[name].decode().replace("\r\n", "\n")

    def patch(name, old, new):
        text = read(name)
        if text.count(old) != 1:
            raise ValueError(f"Expected exactly one {old!r} in {name}")
        data[name] = text.replace(old, new).encode()

    data["lib/xe/resolve.glsl"] = (LOW / "resolve.glsl").read_bytes()

    # Bloom needs the same linear input as FogBSL. Reuse the vacant shaft slot
    # for upstream composite, leaving the player-light compute pass unconditional.
    patch("lib/settings.glsl","//#define DISABLE_BLOOM","#define LOW_BLOOM")
    patch("lib/settings.glsl","#define BLOOM_STRENGTH 1.00","#define BLOOM_STRENGTH 0.75")
    patch("program/composite5.glsl","#ifdef DISABLE_BLOOM","#ifndef LOW_BLOOM")
    for code,title in [("zh_CN","泛光"),("en_US","Bloom")]:
        data[f"lang/{code}.lang"] += f"\noption.LOW_BLOOM={title}\n".encode()
    # Off uses test.12's fused path without an extra draw or mipmap generation.
    patch("program/composite5.glsl", '#include "/lib/color/lightColor.glsl"', """
#include "/lib/color/lightColor.glsl"
#ifndef LOW_BLOOM
#ifdef NETHER
#include "/lib/color/netherColor.glsl"
#endif
#ifdef END
#include "/lib/color/endColor.glsl"
#endif
uniform float shadowFade, darknessLightFactor;
uniform mat4 gbufferProjectionInverse;
#include "/lib/color/waterColor.glsl"
#include "/lib/atmospherics/waterFog.glsl"
#endif""")
    patch("program/composite5.glsl","vec3 color = texture2D(colortex0, newTexCoord).rgb;", """
    vec3 color = texture2D(colortex0, newTexCoord).rgb;
    #ifndef LOW_BLOOM
    #if ALPHA_BLEND == 0
    color *= color;
    #endif
    if(isEyeInWater == 1){
        float z = texture2D(depthtex0,newTexCoord).r;
        vec4 p = gbufferProjectionInverse * (vec4(newTexCoord,z,1.0)*2.0-1.0);
        vec4 fog = GetWaterFog(p.xyz/p.w,vec3(0.0));
        color = mix(sqrt(color),sqrt(fog.rgb),mix(waterAlpha*0.5,1.0,fog.a));
        color *= color;
    }
    color *= clamp(1.0-2.0*darknessLightFactor,0.0,1.0);
    #endif""")
    for world in ("world0","world-1","world1"):
        for ext in ("vsh","fsh"):
            data[f"{world}/composite1.{ext}"]=data.pop(f"{world}/composite.{ext}")

    # Use the shared lightmap blend. Only the input list is from the previous frame.
    patch("lib/lighting/dynamicHandlight.glsl", "#if defined ENTITY_LIGHT_CAPTURE ||",
          "#if defined LOW_PLAYER_LIGHTS || defined ENTITY_LIGHT_CAPTURE ||")
    patch("lib/color/blocklightColor.glsl", "|| defined ENTITY_LIGHT_CAPTURE",
          "|| defined ENTITY_LIGHT_CAPTURE || defined LOW_PLAYER_LIGHTS")
    patch("lib/lighting/dynamicHandlight.glsl", "float remote = RemoteHandlight(worldPos);",
          """float remote = 0.0;
    if(frameCounter > 0 && texelFetch(remoteLightTex,candidateCountCoord,0).r == uint(frameCounter)){
        vec3 shift = cameraPosition - previousCameraPosition;
        if(dot(shift,shift)<256.0) remote = RemoteHandlight(worldPos+shift);
    }""")
    stages = set()
    for name in list(data):
        if not name.startswith("program/gbuffers_") or "ApplyDynamicHandlight(" not in read(name):
            continue
        stage = Path(name).stem
        stages.add(stage)
        frag, vert = read(name).split("#ifdef VSH\n")
        if "cameraPosition, previousCameraPosition" not in frag:
            frag = frag.replace("uniform vec3 previousCameraPosition;", "")
            frag = frag.replace("uniform vec3 cameraPosition;", "uniform vec3 cameraPosition, previousCameraPosition;")
        frag = frag.replace('#include "/lib/color/blocklightColor.glsl"',
                            '#define LOW_PLAYER_LIGHTS\n#include "/lib/color/blocklightColor.glsl"')
        if stage in ("gbuffers_entities", "gbuffers_entities_glowing"):
            vert = vert.replace("uniform int entityId;", "")
            vert = vert.replace("void main() {", """#define LOW_PLAYER_LIGHTS
#include "/lib/lighting/dynamicHandlight.glsl"
void main() {
    if(entityId==10105 && currentRenderedItemId>0)
        RecordRemoteLight((gbufferModelViewInverse*(gl_ModelViewMatrix*gl_Vertex)).xyz);""")
        data[name]=(frag+"#ifdef VSH\n"+vert).encode()

    for world in ("world0","world-1","world1"):
        data[f"{world}/composite.csh"]=data[f"{world}/shadowcomp.csh"].replace(
            b"/program/shadowcomp.glsl", b"/lib/xe/resolve.glsl")
        for key in list(data):
            if key.startswith(world+"/") and key.endswith((".vsh",".fsh")) and any(
                    f"/program/{stage}.glsl" in read(key) for stage in stages):
                data[key]=re.sub(rb"(?m)^#version .*",b"#version 430 compatibility",data[key])
    props=read("shaders.properties").replace("!DISABLE_BLOOM","LOW_BLOOM")
    props=re.sub(r"(?m)(^program\.world[^/]+/composite1\.enabled=).*",r"\1LOW_BLOOM",props)
    props=re.sub(r"(?m)^screen(?:\.[^=]+)?=.*\n|^sliders=.*\n","",props)
    start=props.index("#Program Toggle")
    end=props.index("#if !defined FXAA",start)
    props=props[:start]+"""shadow.enabled=false
iris.features.required=CUSTOM_IMAGES
image.remoteLightImg=lowCandidates red_integer r32ui unsigned_int true false 1024 5
image.lowHistory=remoteLightTex red_integer r32ui unsigned_int false false 112 1
screen=ABOUT LOW_BLOOM BLOOM_STRENGTH BLOOM_RADIUS
sliders=BLOOM_STRENGTH
"""+props[end:]
    for world in ("world0","world-1","world1"):
        props+=f"\nprogram.{world}/shadow.enabled=false\nprogram.{world}/shadowcomp.enabled=false\n"
    start=props.index("#Multi-Colored Blocklight Prerequisites")
    end=props.index("#ifdef MULTICOLORED_BLOCKLIGHT",start)
    data["shaders.properties"]=(props[:start]+props[end:]).encode()
    return data
