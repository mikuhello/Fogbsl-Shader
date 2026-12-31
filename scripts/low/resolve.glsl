#include "/lib/settings.glsl"
#define LOW_PLAYER_LIGHTS
#include "/lib/lighting/dynamicHandlight.glsl"
layout(local_size_x=1) in;
const ivec3 workGroups=ivec3(1,1,1);
layout(r32ui) writeonly uniform uimage2D lowHistory;
uniform int frameCounter;
void main(){
    // The clear-on-frame candidate image is distinct from the persistent list.
    if(imageLoad(remoteLightImg,candidateCountCoord).r==0u){
        imageStore(lowHistory,candidateCountCoord,uvec4(0));
        return;
    }
    ResolveRemoteLights();
    memoryBarrierImage();
    for(int i=0;i<remoteLightCapacity*2+1;i++)
        imageStore(lowHistory,ivec2(i,0),imageLoad(remoteLightImg,ivec2(i,0)));
    for(int i=0;i<remoteSlabCount;i++){
        ivec2 cell=ivec2(remoteMaskBase+i,0);
        imageStore(lowHistory,cell,imageLoad(remoteLightImg,cell));
    }
    imageStore(lowHistory,candidateCountCoord,uvec4(uint(frameCounter)+1u));
}
