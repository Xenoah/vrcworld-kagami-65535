Shader "Kagami/Leaf"
{
    Properties
    {
        _Wind ("Wind response", Range(0,2))=1
        _Seed ("Pigment seed", Range(0,65535))=65535
        _Translucence ("Backlighting", Range(0,1))=.79
    }
    SubShader
    {
        Tags { "Queue"="AlphaTest" "RenderType"="TransparentCutout" "DisableBatching"="True" }
        Cull Off
        ZWrite On
        CGINCLUDE
        #include "UnityCG.cginc"
            float _Wind,_Seed,_Translucence;
            struct Vertex
            {
                float4 vertex:POSITION;
                float3 normal:NORMAL;
                float2 leaf:TEXCOORD0;
                float2 phase:TEXCOORD1;
                float4 pigment:COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            float3 Sway(inout Vertex v,float3 world)
            {
                float wave=dot(world.xz,float2(.53,.37))+.48*v.phase.y;
                float gust=.58*sin(wave+_Time.y*1.7)+.24*sin(wave*2.47+_Time.y*3.13);
                float ripple=sin(_Time.y*5.13+v.phase.y*23.+wave);
                float3 offset=float3(gust,.11*ripple,.34*gust+.21*ripple)*(.019*_Wind*v.pigment.a);
                v.vertex.xyz+=mul((float3x3)unity_WorldToObject,offset);
                return offset;
            }
        ENDCG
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

            struct Vary
            {
                float4 pos:SV_POSITION;
                float3 n:TEXCOORD0;
                float4 uv:TEXCOORD1;
                float3 view:TEXCOORD2;
                float3 pigment:TEXCOORD3;
                UNITY_FOG_COORDS(4)
                SHADOW_COORDS(5)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            Vary vert(Vertex v)
            {
                Vary o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Vary,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 world=mul(unity_ObjectToWorld,v.vertex).xyz;
                float3 offset=Sway(v,world);
                o.pos=UnityObjectToClipPos(v.vertex);
                o.view=_WorldSpaceCameraPos-world-offset;
                o.uv=float4(v.leaf,v.phase);
                o.n=UnityObjectToWorldNormal(v.normal);
                o.pigment=v.pigment.rgb;
                UNITY_TRANSFER_FOG(o,o.pos);
                TRANSFER_SHADOW(o);
                return o;
            }
            float speck(float2 c)
            {
                float3 p=frac(float3(c.xyx)*float3(.1031,.1030,.0973));
                p+=dot(p,p.yzx+33.33);
                return frac((p.x+p.y)*p.z);
            }
            half4 frag(Vary i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float3 V=normalize(i.view);
                float3 N=normalize(i.n);
                if(dot(V,N)<0)N=-N;
                float3 L=UnityWorldSpaceLightDir(_WorldSpaceCameraPos-i.view);
                L*=rsqrt(max(.00001,dot(L,L)));
                float2 uv=i.uv.xy;
                float2 pixel=fwidth(uv);
                float scale=max(pixel.x*.29,pixel.y);
                float s=frac(i.uv.z+.000831*_Seed);
                float blade=1.-step(2.,uv.x);
                float edge=abs(uv.x);
                float3 color=GammaToLinearSpace(i.pigment);
                float vein=0.,shine=.007;
                float detail=(1.-smoothstep(.015,.091,scale))*blade;
                UNITY_BRANCH if(detail>.001)
                {
                    float sides=step(0.,uv.x);
                    float count=6.+floor(5.*s);
                    float x=uv.y*count+.36*s+.26*sides;
                    float teeth=abs(frac(2.*x+.22*sin(x+13.*s))-.5)*2.;
                    float notch=.11*teeth*(1.-s)*detail;
                    clip(1.-notch-edge);
                    float arc=x-edge*(.85+.44*s)-.92*edge*edge;
                    float rib=1.-smoothstep(.013,.04+pixel.x,edge);
                    float branch=1.-smoothstep(.016,.049+scale*count,abs(frac(arc+.5)-.5));
                    float young=1.-smoothstep(.07,.95,edge);
                    float capillary=abs(frac(arc*3.1+1.9*sin(edge*3.14)+s)-.5);
                    float net=(1.-smoothstep(.04,.116,capillary))*(1.-smoothstep(.003,.019,scale));
                    vein=detail*saturate(rib+.55*branch*(.25+.75*young)+.15*net);
                    float2 cells=uv*float2(35,128)+float2(s*137.,s*91.);
                    float grit=(speck(floor(cells))-.5)*(1.-smoothstep(.002,.009,scale));
                    float stain=sin(uv.y*23.+s*61.+3.*sin(uv.x*4.3+uv.y*13.));
                    float filigree=abs(frac(arc*4.+1.9*sin(uv.x*9.+uv.y*3.))-.5);
                    float etch=(1.-smoothstep(.014,.085,filigree))*(1.-smoothstep(.001,.016,scale));
                    vein=saturate(vein+.085*etch);
                    float freckle=smoothstep(.83,1.,stain)*smoothstep(.21,.44,grit);
                    color*=1.+detail*(.14*grit+.071*stain);
                    color=lerp(color,float3(.135,.045,.008),freckle*.72*detail);
                    color=lerp(color,color*1.53+float3(.06,.048,.004),.75*vein);
                    color*=1.+.24*detail*smoothstep(.82,.999,edge);
                    shine+=.029*detail*(1.-.55*vein);
                }
                float cosine=dot(N,L);
                float transmitted=blade*_Translucence*saturate(-cosine)*(.78-.49*vein);
                float3 soft=transmitted*float3(1.23,1.04,.51);
                float3 H=V+L;
                H*=rsqrt(max(1.e-5,dot(H,H)));
                float spec=shine*pow(saturate(dot(N,H)),34.)*saturate(cosine);
                float3 sky=max(0.,ShadeSH9(float4(N,1)));
                float3 sun=_LightColor0.rgb;
                #ifdef UNITY_COLORSPACE_GAMMA
                    sky=GammaToLinearSpace(sky);
                    sun=GammaToLinearSpace(sun);
                #endif
                float shade=lerp(1.,.70+.30*smoothstep(.02,.86,uv.y),blade);
                color*=shade;
                float3 c=color*(sky+.036)+(color*(saturate(cosine)+soft)+spec)*sun*SHADOW_ATTENUATION(i);
                #ifdef UNITY_COLORSPACE_GAMMA
                    c=LinearToGammaSpace(c);
                #endif
                half4 result=half4(c,1);
                UNITY_APPLY_FOG(i.fogCoord,result);
                return result;
            }
            ENDCG
        }
        // The low LOD is excluded by the renderer. Use the bent blade
        // silhouette at short range without tracing sub-pixel serrations.
        Pass
        {
            Tags { "LightMode"="ShadowCaster" }
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex cast
            #pragma fragment shadow
            #pragma multi_compile_shadowcaster
            #pragma multi_compile_instancing
            struct Depth
            {
                V2F_SHADOW_CASTER;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            Depth cast(Vertex v)
            {
                Depth o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Depth,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 world=mul(unity_ObjectToWorld,v.vertex).xyz;
                Sway(v,world);
                TRANSFER_SHADOW_CASTER_NORMALOFFSET(o)
                return o;
            }
            float4 shadow(Depth i):SV_Target
            {
                SHADOW_CASTER_FRAGMENT(i)
            }
            ENDCG
        }
    }
    FallBack Off
}
