Shader "Kagami/Landscape"
{
    Properties
    {
        _Color ("Base",Color)=(1,1,1,1)
        _Field ("Strata",2D)="gray" {}
        _Scale ("Scale",Float)=1
        _Ice ("Glacier",Float)=0
        _Alpine ("Elevation and aspect", Float)=0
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
        half _Ice, _Alpine;
        struct Input { float3 worldPos; float3 worldNormal; };
        void surf(Input i,inout SurfaceOutput o)
        {
            float3 w=i.worldPos*_Scale;
            float2 p=w.xz+float2(.191,-.294)*w.y;
            half4 broad=tex2D(_Field,p*.039);
            half4 grain=tex2D(_Field,float2(.72*p.x-.69*p.y,.69*p.x+.72*p.y)*.226);
            half vein=tex2D(_Field,float2(.062*(w.x+w.z),.147*w.y+.03*broad.r)).b;
            half v=.66+.29*broad.r+.27*grain.g+.12*grain.a;
            v=lerp(v,.64+.53*vein+.19*grain.a,_Ice);
            half3 tint=_Color.rgb;
            if (_Alpine>.5)
            {
                // At CP00 y = -3200, elevation = 2449 m. Keep altitude in
                // float and reuse the three existing field reads at all tiers.
                half upness=saturate(normalize(i.worldNormal).y);
                float h=i.worldPos.y+5649.+(broad.r-.5)*1040.+(grain.g-.5)*430.;
                half3 fir=half3(.158,.31,.251);
                half3 grass=half3(.574,.612,.302);
                half3 shale=half3(.347,.358,.362);
                half3 snow=half3(.854,.925,.961);
                half3 biome=lerp(fir,grass,smoothstep(2960.,3690.,h));
                biome=lerp(biome,shale,smoothstep(3720.,4350.,h));
                biome=lerp(biome,half3(.486,.609,.681),smoothstep(4360.,4970.,h));
                biome=lerp(biome,snow,smoothstep(4930.,5680.,h));
                half wall=1.-smoothstep(.39,.81,upness+.113*(grain.r-.5));
                biome=lerp(biome,half3(.284,.318,.372),wall*.94);
                #ifndef UNITY_COLORSPACE_GAMMA
                    biome=GammaToLinearSpace(biome);
                #endif
                tint=lerp(biome,tint,.098);
                v=.41+.56*broad.r+.47*grain.g+.25*grain.a;
            }
            o.Albedo=saturate(tint*v);
            o.Emission=.065*_Ice*o.Albedo;
            o.Alpha=1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
