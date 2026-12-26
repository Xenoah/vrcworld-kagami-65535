Shader "Kagami/Sedge"
{
    Properties
    {
        _Sedge ("Leaf and seed head", 2D) = "white" {}
        _Cutoff ("Coverage", Range(0,1)) = 0.39
    }
    SubShader
    {
        Tags { "Queue"="AlphaTest" "RenderType"="TransparentCutout" }
        Cull Off
        ZWrite On
        CGPROGRAM
        #pragma target 3.0
        #pragma surface surf Lambert alphatest:_Cutoff noforwardadd
        sampler2D _Sedge;
        struct Input { float2 uv_Sedge; };
        void surf(Input i,inout SurfaceOutput o)
        {
            half4 plant=tex2D(_Sedge,i.uv_Sedge);
            o.Albedo=plant.rgb;
            o.Emission=plant.rgb*.17;
            o.Alpha=plant.a;
        }
        ENDCG
    }
    FallBack Off
}
