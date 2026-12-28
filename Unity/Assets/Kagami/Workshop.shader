Shader "Kagami/Workshop"
{
    Properties
    {
        _Color ("Base", Color) = (1,1,1,1)
        _Metallic ("Metallic", Range(0,1)) = 0
        _Glossiness ("Smoothness", Range(0,1)) = .35
        [Enum(Paint,0,Cedar,1,Brushed,2,Canvas,3,Rubber,4)] _Finish ("Finish", Float) = 0
    }
    SubShader
    {
        // A dynamic batch would bake the moving props into world space.
        Tags { "Queue"="Geometry" "RenderType"="Opaque" "DisableBatching"="True" }
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fwdbase nolightmap nodirlightmap nodynlightmap novertexlight
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            #include "Lighting.cginc"
            #include "AutoLight.cginc"

            float4 _Color;
            float _Metallic, _Glossiness, _Finish;
            struct MeshVertex
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Interpolants
            {
                float4 pos : SV_POSITION;
                float3 local : TEXCOORD0;
                float3 origin : TEXCOORD1;
                float3 toEye : TEXCOORD2;
                float3 normal : TEXCOORD3;
                UNITY_FOG_COORDS(4)
                SHADOW_COORDS(5)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            Interpolants vert(MeshVertex v)
            {
                Interpolants o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Interpolants,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos=UnityObjectToClipPos(v.vertex);
                float3 scale=float3(length(mul((float3x3)unity_ObjectToWorld,float3(1,0,0))),
                                    length(mul((float3x3)unity_ObjectToWorld,float3(0,1,0))),
                                    length(mul((float3x3)unity_ObjectToWorld,float3(0,0,1))));
                // Park meshes may store vertices >6 km from the object pivot.
                // Interpolate the small offset. Restore the integer cell in
                // grainNoise so changing eyes or crossing an 8 m tile is seamless.
                float3 eyeLocal=mul(unity_WorldToObject,float4(_WorldSpaceCameraPos,1)).xyz;
                o.origin=8*floor(eyeLocal*scale*.125);
                o.local=v.vertex.xyz*scale-o.origin;
                o.toEye=_WorldSpaceCameraPos-mul(unity_ObjectToWorld,v.vertex).xyz;
                o.normal=0;
                if (dot(v.normal,v.normal)>1e-8) o.normal=UnityObjectToWorldNormal(v.normal);
                UNITY_TRANSFER_FOG(o,o.pos);
                TRANSFER_SHADOW(o);
                return o;
            }

            // Integral frequencies per metre keep the phase exact across tiles.
            float4 gridHash(int2 grid)
            {
                uint x=0x9e3779b1u, y=0x85ebca77u;
                uint4 h=asuint(grid.x)*x+asuint(grid.y)*y+uint4(0,x,y,x+y);
                h=(h^(h>>16))*0x7feb352du;
                h=(h^(h>>15))*0x846ca68bu;
                return float4(h^(h>>16))*(1.0/4294967296.0);
            }
            float grainNoise(float2 p, float2 origin, float2 frequency)
            {
                float2 uv=p*frequency;
                int2 grid=(int2)floor(uv)+(int2)(origin*frequency);
                float4 samples=gridHash(grid);
                float2 f=frac(uv);
                f=f*f*(3-2*f);
                return lerp(lerp(samples.x,samples.y,f.x),lerp(samples.z,samples.w,f.x),f.y)-.5;
            }
            // Four stochastic dimples, compactly supported so an outgoing
            // neighbour has zero influence at the cell boundary.
            float dimples(float2 p, float2 origin, float frequency)
            {
                float2 uv=p*frequency;
                int2 cell=(int2)floor(uv)+(int2)(origin*frequency);
                float4 dx=frac(uv.x)-float4(0,1,0,1)+.72*(gridHash(cell)-.5);
                float4 dy=frac(uv.y)-float4(0,0,1,1)+.72*(gridHash(cell+int2(19,37))-.5);
                float4 weight=1-smoothstep(.01,.38,dx*dx+dy*dy);
                return max(max(weight.x,weight.y),max(weight.z,weight.w))-.53;
            }
            float resolved(float pixel, float frequency)
            {
                return 1-smoothstep(.19,.49,pixel*frequency);
            }

            // Returns diffuse gain, relief in metres and a smoothness offset.
            // A single material branch per draw, no tangent or UV streams.
            float3 finishDetail(float2 p, float2 origin, float pixel, float finish)
            {
                float mottle=grainNoise(p,origin,float2(9,13))*resolved(pixel,13);
                UNITY_BRANCH if (finish<.5)
                {
                    // Orange peel in enamel and a scattering of fine pores.
                    float stipple=grainNoise(p,origin,float2(91,93))*resolved(pixel,93);
                    float dust=grainNoise(p,origin,float2(579,533));
                    float peel=dimples(p+float2(stipple,mottle)*.0017,origin,953);
                    float pits=smoothstep(.30,.48,-dust)*resolved(pixel,684);
                    float grit=.55*dust*resolved(pixel,722)
                              +.47*peel*resolved(pixel,1151)-.68*pits;
                    return float3(1+.085*mottle+.12*stipple+.21*grit,
                                  .00039*stipple+.00016*grit,.08*stipple-.16*pits);
                }
                UNITY_BRANCH if (finish<1.5)
                {
                    // A slow wandering cut through growth bands; late wood is
                    // denser and darker. Split fibres follow the same bend.
                    float knot=smoothstep(.19,.48,mottle);
                    float warp=grainNoise(p,origin,float2(4,5))*.069+.013*mottle+.009*knot;
                    float2 q=p+float2(0,warp);
                    float annual=grainNoise(q,origin,float2(4,41));
                    float ring=.5+.5*sin(6.2831853*frac(117*q.y+2.14*annual));
                    float dark=(ring*ring*ring-.3125)*resolved(pixel,279);
                    float streak=annual*resolved(pixel,46);
                    float fibre=grainNoise(q,origin,float2(44,427))*resolved(pixel,450);
                    fibre+=.83*grainNoise(q,origin,float2(154,1361))*resolved(pixel,1510);
                    return float3(1+.18*mottle+.43*streak-.49*dark+.61*fibre-.24*knot,
                                  .00044*streak+.00031*dark+.00025*fibre,.11*dark+.13*fibre);
                }
                UNITY_BRANCH if (finish<2.5)
                {
                    // Long grinding tracks interrupted by short scuffs.
                    float brush=grainNoise(p,origin,float2(5,174))*resolved(pixel,174);
                    float hair=grainNoise(p,origin,float2(17,971))*resolved(pixel,971);
                    float scratch=smoothstep(.26,.47,-hair);
                    return float3(1+.042*mottle+.136*brush+.23*hair-.18*scratch,
                                  .00014*brush+.000059*hair-.000027*scratch,
                                  .073*brush+.115*hair-.13*scratch);
                }
                UNITY_BRANCH if (finish<3.5)
                {
                    // Ripstop reinforcement every 9.8 mm. Alternating warp and
                    // weft cross above and below one another, never two flat grids.
                    float2 rib=.5+.5*cos(6.2831853*frac(102*p));
                    float ridge=(max(rib.x,rib.y)-.7)*resolved(pixel,102);
                    float2 wave=cos(6.2831853*frac(306*p));
                    float2 yarn=wave*wave;
                    float over=.5+.5*wave.x*wave.y;
                    float thread=(lerp(yarn.x,yarn.y,over)-.5)*resolved(pixel,918);
                    return float3(1+.13*mottle+.18*ridge+.48*thread,
                                  .00026*ridge+.00015*thread,.066*ridge+.13*thread);
                }
                // Moulded rubber with pebbled, slightly polished high spots.
                float grain=dimples(p,origin,347);
                float bumps=grain*resolved(pixel,411);
                float pores=grainNoise(p,origin,float2(1241,1263))*resolved(pixel,1263);
                return float3(1+.13*mottle+.25*bumps+.24*pores,
                              .00023*bumps+.000094*pores,.11*bumps+.055*pores);
            }

            float2 projectFace(float3 p, float3 axis)
            {
                if (axis.y>=max(axis.x,axis.z)) return p.xz;
                if (axis.x>axis.z) return p.zy;
                return p.xy;
            }
            float3 surfaceDetail(float3 local, float3 anchor, float distanceM, float finish)
            {
                float3 dx=ddx(local), dy=ddy(local);
                float pixel=sqrt(max(dot(dx,dx),dot(dy,dy)));
                float fade=(1-smoothstep(13.,26.,distanceM))*resolved(pixel,9);
                UNITY_BRANCH if (fade<=0) return float3(1,0,0);
                float3 axis=abs(cross(dx,dy));
                float2 p=projectFace(local,axis);
                float2 origin=projectFace(8*round(anchor*.125),axis);
                return lerp(float3(1,0,0),finishDetail(p,origin,pixel,finish),fade);
            }

            // Surface gradient in world space. Limit grazing-angle outliers.
            float3 reliefNormal(float3 N, float3 toEye, float height)
            {
                float3 dx=-ddx(toEye), dy=-ddy(toEye);
                float3 face=cross(dx,dy);
                if (dot(N,N)<1e-6)
                {
                    // Some double-sided triangles in Park share their vertices.
                    N=(dot(face,toEye)<0 ? -face : face)*rsqrt(max(1e-30,dot(face,face)));
                    if (dot(N,N)<1e-6) N=float3(0,1,0);
                }
                N=normalize(N);
                float3 a=cross(dy,N), b=cross(N,dx);
                float det=dot(dx,a);
                float3 slope=(a*ddx(height)+b*ddy(height))*sign(det)/max(abs(det),1e-13);
                return normalize(N-slope*rsqrt(1+4*dot(slope,slope)));
            }

            // GGX, Schlick Fresnel and correlated Smith masking. Light,
            // hemispherical ambient and the nearest reflection probe are linear.
            float3 shadeFinish(float3 N, float3 V, float3 L, float3 baseColor, float metal,
                               float rough, float3 sun, float3 ambient, float3 probe)
            {
                float3 H=(V+L)*rsqrt(max(1e-6,dot(V+L,V+L)));
                float nl=saturate(dot(N,L)), nv=max(.001,saturate(dot(N,V)));
                float nh=saturate(dot(N,H));
                float a2=rough*rough*rough*rough;
                float d=1+(a2-1)*nh*nh;
                float D=a2/max(1e-8,3.141593*d*d);
                float vis=.5/max(.0001,nl*sqrt(nv*nv*(1-a2)+a2)+nv*sqrt(nl*nl*(1-a2)+a2));
                float3 f0=lerp(float3(.04,.04,.04),baseColor,metal);
                float3 F=f0+(1-f0)*pow(1-saturate(dot(V,H)),5);
                float3 env=f0+(max(1-rough,f0)-f0)*pow(1-nv,5);
                float3 diffuse=baseColor*(1-metal);
                return (diffuse*(1-F)+3.141593*D*vis*F)*nl*sun
                      +diffuse*(1-env)*ambient+probe*env/(1+a2);
            }
            half4 frag(Interpolants i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float3 detail=surfaceDetail(i.local,i.origin,length(i.toEye),_Finish);
                float3 N=reliefNormal(i.normal,i.toEye,detail.y);
                float3 V=normalize(i.toEye);
                float3 L=UnityWorldSpaceLightDir(_WorldSpaceCameraPos-i.toEye);
                L*=rsqrt(max(1e-8,dot(L,L)));
                float rough=clamp(1-_Glossiness-detail.z,.19,1);
                float mip=6*rough*(1.7-.7*rough);
                float4 encoded=UNITY_SAMPLE_TEXCUBE_LOD(unity_SpecCube0,reflect(-V,N),mip);
                float3 probe=DecodeHDR(encoded,unity_SpecCube0_HDR);
                float3 ambient=max(0,ShadeSH9(float4(N,1)));
                float3 sun=_LightColor0.rgb;
                float3 pigment=_Color.rgb;
                #if defined(UNITY_COLORSPACE_GAMMA)
                    pigment=GammaToLinearSpace(pigment);
                    ambient=GammaToLinearSpace(ambient);
                    sun=GammaToLinearSpace(sun);
                    probe=GammaToLinearSpace(probe);
                #endif
                float3 result=shadeFinish(N,V,L,saturate(pigment*detail.x),saturate(_Metallic),
                                          rough,sun*SHADOW_ATTENUATION(i),ambient,probe);
                #if defined(UNITY_COLORSPACE_GAMMA)
                    result=LinearToGammaSpace(result);
                #endif
                half4 color=half4(result,1);
                UNITY_APPLY_FOG(i.fogCoord,color);
                return color;
            }
            ENDCG
        }
        UsePass "Legacy Shaders/VertexLit/SHADOWCASTER"
    }
    FallBack "Diffuse"
}
