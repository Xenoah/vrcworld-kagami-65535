Shader "Kagami/Flurry"
{
    Properties
    {
        _Visibility ("Local flurry strength", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            half _Visibility;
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
                half attenuation:TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            Output vert(Vertex v)
            {
                Output o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Output,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos=UnityObjectToClipPos(v.vertex);
                o.uv=v.uv*2-1;
                o.attenuation=smoothstep(1.25,3.0,o.pos.w)*(.52*saturate(_Visibility));
                return o;
            }
            fixed4 frag(Output i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                return fixed4(.91,.95,1,i.attenuation*saturate(1-dot(i.uv,i.uv)));
            }
            ENDCG
        }
    }
}
