// Trace only visible water. A miss leaves the BSL sky reflection intact.
vec4 TraceWaterReflection(vec3 p, vec3 n, float f, out float mask){
    mask=0.0;
    if(f<=0.045 || -p.z>=72.0 || isEyeInWater!=0) return vec4(0.0);
    vec3 ray=reflect(normalize(p),n);
    if(ray.z>=-0.025) return vec4(0.0);
    vec3 start=p+n*0.06;
    vec4 origin=gbufferProjection*vec4(start,1.0);
    vec4 direction=gbufferProjection*vec4(ray,0.0);
    float lo=0.0, hi=0.45;
    for(int i=0;i<8;++i){
        vec4 clip=origin+direction*hi;
        vec3 projected=clip.xyz*(0.5/clip.w)+0.5;
        vec2 uv=projected.xy;
        if(any(greaterThan(abs(uv-0.5),vec2(0.498)))) break;
        float z=texture2D(depthtex1,uv).r;
        if(z<1.0 && z<projected.z){
            for(int j=0;j<3;++j){
                float mid=(lo+hi)*0.5;
                vec4 c=origin+direction*mid;
                vec3 testPos=c.xyz*(0.5/c.w)+0.5;
                vec2 u=testPos.xy;
                float depth=texture2D(depthtex1,u).r;
                if(depth<testPos.z){hi=mid;uv=u;z=depth;}
                else lo=mid;
            }
            vec4 hit=gbufferProjectionInverse*vec4(vec3(uv,z)*2.0-1.0,1.0);
            float gap=hit.z/hit.w-(start.z+ray.z*hi);
            if(gap>1.0+hi*0.09) break;
            vec4 col=texture2D(gaux2,uv);
            vec2 edge=min(uv,1.0-uv);
            mask=col.a*smoothstep(0.0,0.06,min(edge.x,edge.y))*smoothstep(0.045,0.14,f)
                 *(1.0-smoothstep(50.0,72.0,-p.z));
            return vec4(col.rgb,mask);
        }
        lo=hi;
        hi=hi*1.85+0.25;
    }
    return vec4(0.0);
}
