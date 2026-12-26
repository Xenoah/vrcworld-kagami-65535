Shader "Kagami/Relief"
{
    Properties
    {
        _Color ("Ink", Color) = (1,1,1,1)
        _Layer ("Terrain, path, marker", Float) = 0
        _Write ("Depth", Float) = 1
    }
    SubShader
    {
        Tags { "DisableBatching"="True" "IgnoreProjector"="True" }
        Pass
        {
            Cull Off
            ZWrite [_Write]
            ZTest LEqual
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            float4 _Color;
            float _Layer;
            struct app
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct outputData
            {
                float4 position : SV_POSITION;
                float3 n : TEXCOORD0;
                float2 uv : TEXCOORD1;
                float elevation : TEXCOORD2;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            outputData vert(app v)
            {
                outputData o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(outputData,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.position=UnityObjectToClipPos(v.vertex);
                o.n=v.normal;
                o.elevation=v.vertex.y+5649.0;
                o.uv=v.uv;
                if (_Layer>0.5)
                {
                    // Bias depth only. The projected xy and stereo disparity
                    // still come from the real positions. Never use ZTest Always.
                    float3 eye=UnityObjectToViewPos(v.vertex.xyz);
                    float bias=_Layer<1.5?0.025:0.10;
                    float3 nearer=eye*(1.0-min(0.32,bias/max(0.001,-eye.z)));
                    float4 adjusted=mul(UNITY_MATRIX_P,float4(nearer,1));
                    o.position.z=adjusted.z*o.position.w/max(adjusted.w,0.0001);
                }
                return o;
            }
            float4 frag(outputData i) : SV_Target
            {
                if (_Layer<0.5)
                {
                    float height=i.elevation;
                    float shade=saturate(dot(normalize(i.n),normalize(float3(-.62,.68,-.40))));
                    float3 ground=lerp(float3(.018,.084,.125),float3(.052,.36,.31),smoothstep(900,3300,height));
                    ground=lerp(ground,float3(.43,.44,.39),smoothstep(3350,4640,height));
                    ground=lerp(ground,float3(.76,.9,.99),smoothstep(4640,5800,height));
                    float contour=abs(frac(height/250.0+.5)-.5);
                    float width=max(.003,fwidth(height/250.0));
                    ground*=1.0-.38*(1.0-smoothstep(.0,width,contour))*(1.0-saturate(width));
                    return float4(ground*(.26+.86*shade),1);
                }
                if (_Layer<1.5) return _Color;
                float radius=length(i.uv);
                if (_Layer>5.5 && _Layer<6.5)radius=abs(i.uv.x)+abs(i.uv.y);
                clip(1.0-radius);
                if (_Layer>5.5)clip(radius-.57);
                else if (_Layer>2.5)clip(radius-.36);
                float edge=min(1.0-radius,_Layer>5.5?radius-.57:1.0);
                return edge<.12?float4(.003,.011,.021,1):_Color;
            }
            ENDCG
        }
    }
}
