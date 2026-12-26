Shader "Kagami/Signal"
{
    Properties
    {
        _Observer ("Station",Vector)=(0,0,0,0)
        _Band ("Band",Color)=(1,.63,.13,1)
        _Core ("Core",Color)=(1,.99,.91,1)
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" "DisableBatching"="True" }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha
            ZTest LEqual
            ZWrite Off
            Cull Off
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            float4 _Observer;
            fixed4 _Band, _Core;
            struct InputData
            {
                float4 vertex : POSITION;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct OutputData
            {
                float4 pos : SV_POSITION;
                float2 angular : TEXCOORD0;
                float visible : TEXCOORD1;
                UNITY_FOG_COORDS(2)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            OutputData vert(InputData v)
            {
                OutputData o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(OutputData,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 center=mul(unity_ObjectToWorld,float4(0,0,0,1)).xyz;
                float3 eye=mul(UNITY_MATRIX_V,float4(center,1)).xyz;
                o.angular=(v.uv-.5)*.026;
                eye.xy+=o.angular*length(eye);
                o.pos=mul(UNITY_MATRIX_P,float4(eye,1));
                o.visible=1-smoothstep(18,36,distance(_Observer.xyz,_WorldSpaceCameraPos.xyz));
                UNITY_TRANSFER_FOG(o,o.pos);
                return o;
            }
            fixed4 frag(OutputData i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float r=length(i.angular);
                float w=max(.00015,fwidth(r)*.60);
                fixed4 color=lerp(_Core,_Band,smoothstep(.0055-w,.0055+w,r));
                color=lerp(color,fixed4(.008,.022,.038,1),smoothstep(.0084-w,.0084+w,r));
                color.a=i.visible*(1-smoothstep(.011-w,.011+w,r));
                UNITY_APPLY_FOG(i.fogCoord,color);
                return color;
            }
            ENDCG
        }
    }
}
