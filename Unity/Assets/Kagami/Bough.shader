Shader "Kagami/Bough"
{
    Properties
    {
        _Color ("Needle tint", Color) = (1,1,1,1)
        _Bough ("Needles and wood", 2D) = "white" {}
        _Cutoff ("Coverage", Range(0,1)) = 0.4
    }
    SubShader
    {
        Tags { "Queue"="AlphaTest" "RenderType"="TransparentCutout" }
        Cull Off
        ZWrite On
        CGPROGRAM
        #pragma target 3.0
        #pragma surface surf Lambert alphatest:_Cutoff addshadow noforwardadd
        sampler2D _Bough;
        fixed4 _Color;
        struct Input { float2 uv_Bough; };
        void surf(Input i,inout SurfaceOutput o)
        {
            // Undo the triangular squeeze at the junction with the trunk.
            // Both halves share the centreline. Keep its derivative finite.
            float2 uv=i.uv_Bough;
            uv.x=.5+(uv.x-.5)/(.08+.92*uv.y);
            half4 leaf=tex2D(_Bough,uv);
            half3 wood=half3(.32,.235,.175);
            #if !defined(UNITY_COLORSPACE_GAMMA)
                wood=GammaToLinearSpace(wood);
            #endif
            half3 tint=_Color.rgb*(.58+leaf.r*1.16);
            tint+=_Color.rgb*leaf.b*half3(.48,.35,.12);
            o.Albedo=lerp(tint,wood,leaf.g);
            o.Emission=o.Albedo*.065;
            o.Alpha=leaf.a;
        }
        ENDCG
    }
    FallBack Off
}
