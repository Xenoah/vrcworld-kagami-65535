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
            #pragma target 3.0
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
                half2 axis:TEXCOORD2;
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
                // The existing centimetre-scale particles fall through a continuous
                // orientation field. No random stream or eye-dependent seed.
                float roll=dot(v.vertex.xyz,float3(.613,-.894,.347));
                o.axis=half2(cos(roll),sin(roll));
                o.attenuation=smoothstep(1.25,3.0,o.pos.w)*(.52*saturate(_Visibility));
                return o;
            }
            fixed4 frag(Output i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                half radial=saturate(1.-dot(i.uv,i.uv));
                float2 span=fwidth(i.uv);
                half visible=1.-smoothstep(.092,.39,max(span.x,span.y));
                half3 ice=half3(.855,.923,1.);
                if (visible>0.)
                {
                    // Fold the rotated crystal into six equivalent sectors.
                    // Keep the original soft particle silhouette and limit
                    // refraction glints to the large, resolved flakes.
                    half2 q=abs(half2(dot(i.uv,i.axis),dot(i.uv,half2(-i.axis.y,i.axis.x))));
                    half seam=min(q.y,abs(.8660254*q.x-.5*q.y));
                    half prism=1.-smoothstep(.013,.109,seam);
                    half sunward=saturate(.5+.48*dot(i.uv,half2(.63,.778)));
                    half lobe=prism*(.14+.31*sunward);
                    half3 facet=lerp(half3(.721,.821,.926),half3(1.,.975,.934),saturate(.46*sunward+lobe));
                    ice=lerp(ice,facet,visible);
                }
                return fixed4(ice,i.attenuation*radial);
            }
            ENDCG
        }
    }
}
