Shader "Kagami/AlpineWater"
{
    Properties
    {
        _Color ("Tint", Color)=(.13,.45,.52,1)
        _Falls ("Waterfall", Range(0,1))=0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            float4 _Color;
            float _Falls;
            struct Vertex { float4 vertex:POSITION; float3 normal:NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Vary
            {
                float4 pos:SV_POSITION;
                float3 world:TEXCOORD0;
                half3 normal:TEXCOORD1;
                UNITY_FOG_COORDS(2)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            Vary vert(Vertex v)
            {
                Vary o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Vary,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos=UnityObjectToClipPos(v.vertex);
                o.world=mul(unity_ObjectToWorld,v.vertex).xyz;
                o.normal=UnityObjectToWorldNormal(v.normal);
                UNITY_TRANSFER_FOG(o,o.pos);
                return o;
            }
            half4 frag(Vary i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float tim=_Time.y;
                float3 delta=i.world-float3(10.67,-3200,-5090.015);
                float2 p=delta.xz;
                half3 viewDir=normalize(_WorldSpaceCameraPos-i.world);
                float2 flow=float2(sin(dot(p,float2(.76,1.41))+tim*.73),
                                   sin(dot(p,float2(-1.82,.37))+tim*1.21));
                float2 wave=flow*.024+.009*cos(p.yx*7.12+flow+tim*1.04);
                half3 n=normalize(half3(wave.x,1,wave.y));
                half3 ray=reflect(-viewDir,n);
                half rim=pow(1-saturate(dot(n,viewDir)),3);
                half3 alpineSky=lerp(half3(.18,.29,.37),half3(.63,.77,.84),smoothstep(-.1,.6,ray.y));
                half sparkle=pow(saturate(dot(ray,normalize(half3(-.55,.35,.77)))),260);
                half3 lake=lerp(_Color.rgb*.56,alpineSky,.18+.74*rim)+sparkle*half3(1.3,1.1,.72);
                float across=delta.z*.55-delta.x*.83;
                float ripple=sin(across*7.5+sin(across*3.1+tim*.5)*.6)+sin((delta.y+tim*5.4)*1.7+across*9.1);
                half3 falls=_Color.rgb*(.79+.10*ripple+.14*abs(i.normal.z));
                half4 col=half4(lerp(lake,falls,_Falls),1);
                UNITY_APPLY_FOG(i.fogCoord,col);
                return col;
            }
            ENDCG
        }
    }
    FallBack "Diffuse"
}
