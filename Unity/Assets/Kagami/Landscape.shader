Shader "Kagami/Landscape"
{
    Properties
    {
        _Color ("Base",Color)=(1,1,1,1)
        _Field ("Strata",2D)="gray" {}
        _Scale ("Scale",Float)=1
        _Ice ("Glacier",Float)=0
        _CullMode ("Cull",Float)=2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        Cull [_CullMode]
        CGPROGRAM
        #pragma target 3.0
        #pragma surface surf Lambert noforwardadd
        sampler2D _Field;
        fixed4 _Color;
        float _Scale;
        half _Ice;
        struct Input { float3 worldPos; };
        void surf(Input i,inout SurfaceOutput o)
        {
            float3 w=i.worldPos*_Scale;
            float2 p=w.xz+float2(.191,-.294)*w.y;
            half4 broad=tex2D(_Field,p*.039);
            half4 grain=tex2D(_Field,float2(.72*p.x-.69*p.y,.69*p.x+.72*p.y)*.226);
            half vein=tex2D(_Field,float2(.062*(w.x+w.z),.147*w.y+.03*broad.r)).b;
            half v=.66+.29*broad.r+.27*grain.g+.12*grain.a;
            v=lerp(v,.64+.53*vein+.19*grain.a,_Ice);
            o.Albedo=saturate(_Color.rgb*v);
            o.Emission=.065*_Ice*o.Albedo;
            o.Alpha=1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
