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
                // Two wind speeds skew the billows. Time and coordinates stay
                // in float. Rotate only the secondary octave to break tiling.
                float2 drift=float2(.89,-.456)*_Time.y;
                float2 puff=p-drift*1.23;
                float2 curl=float2(.842*puff.x-.539*puff.y,.539*puff.x+.842*puff.y);
                o.scales=float4((p-drift*.61)*.00052,curl*.00163);
                UNITY_TRANSFER_FOG(o,o.pos);
                return o;
            }

            sampler2D _Field;
            half4 cloudLayer(float2 uv,float4 scales)
            {
                // Strata.r contains the long scales and .a the tuft-scale
                // detail. Bend the second read with the first at no extra fetch.
                half4 low=tex2D(_Field,scales.xy);
                float2 eddy=(low.ra-.5)*float2(.072,-.034);
                half4 high=tex2D(_Field,scales.zw+eddy);
                half broad=low.r;
                half wisp=high.r;
                float2 rim=min(uv,1.0-uv);
                float inset=min(rim.x,rim.y)+(wisp-.5)*.045;
                half cover=smoothstep(.028,.18,inset);
                half mass=smoothstep(.065,.88,.66*broad+.34*wisp);
                // A cool occluded trough, then a warmer scattering rim on
                // tall puffs exposed to the dawn above the lower cloud deck.
                half loft=low.a*.41+high.a*.59;
                half shoulder=4.*mass*(1.-mass);
                half rimLight=shoulder*smoothstep(.02,.5,wisp-broad+.28*(loft-.5));
                half shade=saturate(mass+.32*(loft-.5)*shoulder+.16*(wisp-broad));
                half3 light=lerp(half3(.305,.427,.602),half3(.966,.966,.949),shade);
                light=lerp(light,half3(1.,.922,.802),rimLight*.48);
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
