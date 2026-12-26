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
                float3 delta=i.world-float3(8.411914,-3200,-5225.016634);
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
                // Along CP04's lip in metres. A downward moving phase
                // preserves the different speeds of broad sheets and streaks.
                float3 local=i.world-float3(-300.69,-2720,-3863.235);
                float across=dot(local.xz,float2(-.962098,.272703));
                float lane=across+sin(across*3.8+local.y*.23+tim)*.064;
                float streak=sin(lane*31.0+sin(lane*6.1)*3.4+(local.y+tim*4.7)*1.14);
                float sheet=sin(lane*6.3+(local.y+tim*6.1)*1.47);
                float breaks=smoothstep(.34,.97,streak*.5+sheet*.5);
                half3 falls=lerp(_Color.rgb*(.68+.102*sheet+.083*streak+.14*abs(i.normal.z)),
                                 half3(.83,.97,1.),.59*breaks+.18*saturate(-local.y*.31));
                half4 col=half4(lerp(lake,falls,_Falls),1);
                UNITY_APPLY_FOG(i.fogCoord,col);
                return col;
            }
            ENDCG
        }
    }
    FallBack "Diffuse"
}
