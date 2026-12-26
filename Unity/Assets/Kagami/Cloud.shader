Shader "Kagami/Cloud"
{
    Properties
    {
        [NoScaleOffset] _Field ("Terrain noise", 2D) = "gray" {}
    }
    SubShader
    {
        Tags { "Queue"="Transparent-100" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            ZWrite Off
            ZTest LEqual
            Blend SrcAlpha OneMinusSrcAlpha
            Cull Off
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            struct Vertex
            {
                float4 vertex:POSITION;
                float2 uv:TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Output
            {
                float4 pos:SV_POSITION;
                float2 uv:TEXCOORD0;
                float4 scales:TEXCOORD1;
                UNITY_FOG_COORDS(2)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            Output vert(Vertex v)
            {
                Output o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Output,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos=UnityObjectToClipPos(v.vertex);
                o.uv=v.uv;
                // Project on a common sloping plane. Vertical folds should
                // carry texture as well as the top of the sea of clouds.
                float3 w=mul(unity_ObjectToWorld,v.vertex).xyz;
                float2 p=w.xz+w.y*float2(.25,-.31);
                o.scales=float4(p*.00052,p*.00163);
                UNITY_TRANSFER_FOG(o,o.pos);
                return o;
            }

            sampler2D _Field;
            half4 cloudLayer(float2 uv,float4 scales)
            {
                half broad=tex2D(_Field,scales.xy).r;
                half wisp=tex2D(_Field,scales.zw).r;
                float2 rim=min(uv,1.0-uv);
                float inset=min(rim.x,rim.y)+(wisp-.5)*.045;
                half cover=smoothstep(.028,.18,inset);
                half mass=smoothstep(.065,.88,.66*broad+.34*wisp);
                half3 light=lerp(half3(.38,.50,.64),half3(.92,.97,1.0),mass);
                #if defined(UNITY_COLORSPACE_GAMMA)
                    light=LinearToGammaSpace(light);
                #endif
                return half4(light,cover*(.13+.68*mass));
            }

            half4 frag(Output i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                half4 c=cloudLayer(i.uv,i.scales);
                UNITY_APPLY_FOG(i.fogCoord,c);
                return c;
            }
            ENDCG
        }
    }
    Fallback Off
}
