Shader "Kagami/Meadow"
{
    Properties
    {
        _Wind ("Wind response", Range(0,2)) = 1
        _Translucence ("Backlighting", Range(0,1)) = .72
    }
    SubShader
    {
        Tags { "Queue"="Geometry" "RenderType"="Opaque" }
        Cull Off
        ZWrite On
        CGINCLUDE
        #include "UnityCG.cginc"
        float _Wind, _Translucence;
        struct Vertex
        {
            float4 vertex:POSITION;
            float3 normal:NORMAL;
            float2 uv:TEXCOORD0;
            float2 traits:TEXCOORD1;
            float4 color:COLOR;
            UNITY_VERTEX_INPUT_INSTANCE_ID
        };
        // All vertices on a plant inherit one root phase in world metres.
        // Identical flex at every joint keeps petals and anthers attached.
        void Bend(inout Vertex v)
        {
            float phase=v.traits.y;
            float gust=.65*sin(phase+1.72*_Time.y)+.29*sin(2.16*phase+3.06*_Time.y);
            float flutter=sin(5.6*phase+5.14*_Time.y);
            float3 drift=float3(gust,-.12*gust*gust,.36*gust+.18*flutter);
            float3 offset=drift*(.034*_Wind*v.color.a);
            v.vertex.xyz+=mul((float3x3)unity_WorldToObject,offset);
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
            #include "Lighting.cginc"
            #include "AutoLight.cginc"
            struct Vary
            {
                float4 pos:SV_POSITION;
                float3 n:TEXCOORD0;
                float4 shape:TEXCOORD1;
                float3 view:TEXCOORD2;
                half3 albedo:TEXCOORD3;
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
                Bend(v);
                o.pos=UnityObjectToClipPos(v.vertex);
                o.n=UnityObjectToWorldNormal(v.normal);
                o.shape=float4(v.uv,v.traits.x,frac(v.traits.y*.1819));
                o.view=_WorldSpaceCameraPos-mul(unity_ObjectToWorld,v.vertex).xyz;
                o.albedo=GammaToLinearSpace(v.color.rgb);
                UNITY_TRANSFER_FOG(o,o.pos);
                TRANSFER_SHADOW(o);
                return o;
            }
            half4 frag(Vary i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float3 V=normalize(i.view);
                float3 N=normalize(i.n);
                if(dot(N,V)<0.)N=-N;
                float3 L=UnityWorldSpaceLightDir(_WorldSpaceCameraPos-i.view);
                L*=rsqrt(max(1.e-5,dot(L,L)));
                float x=i.shape.x,t=i.shape.y,kind=i.shape.z,seed=i.shape.w;
                float2 px=fwidth(i.shape.xy);
                float detail=1.-smoothstep(.038,.24,max(px.x,3.*px.y));
                float petals=1.-step(.5,abs(kind-2.));
                float basal=1.-step(1.5,kind);
                float3 hue=i.albedo*lerp(1.,.35+.72*smoothstep(.01,.88,t),basal);
                float ridge=0.;
                UNITY_BRANCH if(detail>.001)
                {
                    float edge=abs(x);
                    float midrib=1.-smoothstep(.031,.11+px.x,edge);
                    float curve=x*(.88+.23*t)+.028*sin(14.*t+seed*15.);
                    float fan=lerp(3.3,5.8,seed);
                    float vein=abs(frac(curve*fan+.5)-.5);
                    float axial=(1.-smoothstep(.028,.11+px.x*fan,vein))*
                        (1.-smoothstep(.04,.37,px.x*fan));
                    float side=abs(frac(7.*t-.86*edge-.69*edge*edge+.5)-.5);
                    float crossVein=1.-smoothstep(.02,.09+px.y*7.,side);
                    float rosette=1.-step(.5,abs(kind-1.));
                    ridge=detail*(.22*midrib+.109*lerp(axial,crossVein,rosette));
                    float fleck=sin(94.*t+17.*x+13.*seed);
                    hue*=1.+ridge+.04*detail*fleck*(1.-smoothstep(.005,.027,px.y));
                    hue=lerp(hue,hue*float3(1.23,.83,.44),petals*(1.-smoothstep(.08,.45,t)));
                }
                float nl=dot(N,L);
                float3 H=V+L;
                H*=rsqrt(max(1.e-5,dot(H,H)));
                float through=saturate(-dot(V,L));
                float scatter=_Translucence*saturate(.08-.92*nl)*(.5+.48*through*through);
                float3 transmitted=scatter*(1.-.5*ridge)*lerp(float3(1.15,1.08,.67),float3(1.14,1.,1.),petals);
                float spec=(.017+.037*detail)*pow(saturate(dot(N,H)),24.)*saturate(nl);
                float3 ambient=max(0.,ShadeSH9(float4(N,1)));
                float3 sun=_LightColor0.rgb;
                #ifdef UNITY_COLORSPACE_GAMMA
                    ambient=GammaToLinearSpace(ambient);
                    sun=GammaToLinearSpace(sun);
                #endif
                float3 c=hue*(ambient+.022)+(hue*(saturate(nl)+transmitted)+spec)*sun*SHADOW_ATTENUATION(i);
                #ifdef UNITY_COLORSPACE_GAMMA
                    c=LinearToGammaSpace(c);
                #endif
                half4 o=half4(c,1.);
                UNITY_APPLY_FOG(i.fogCoord,o);
                return o;
            }
            ENDCG
        }
        Pass
        {
            Tags { "LightMode"="ShadowCaster" }
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex castVert
            #pragma fragment castFrag
            #pragma multi_compile_shadowcaster
            #pragma multi_compile_instancing
            struct ShadowOut
            {
                V2F_SHADOW_CASTER;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            ShadowOut castVert(Vertex v)
            {
                ShadowOut o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(ShadowOut,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                Bend(v);
                TRANSFER_SHADOW_CASTER_NORMALOFFSET(o)
                return o;
            }
            half4 castFrag(ShadowOut i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                SHADOW_CASTER_FRAGMENT(i)
            }
            ENDCG
        }
    }
    FallBack Off
}
