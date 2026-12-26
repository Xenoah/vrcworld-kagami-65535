Shader "Kagami/Landscape"
{
    Properties
    {
        _Color ("Base",Color)=(1,1,1,1)
        _Field ("Strata",2D)="gray" {}
        _Scale ("Scale",Float)=1
        _Ice ("Glacier",Float)=0
        _Stone ("Scree",Float)=0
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
        #pragma shader_feature_local _ KAGAMI_PATH
        sampler2D _Field;
        fixed4 _Color;
        float _Scale;
        half _Ice, _Alpine, _Stone;
        struct Input
        {
            float3 worldPos;
            float3 worldNormal;
            #if defined(KAGAMI_PATH)
                float2 uv_Field;
            #endif
        };
        void surf(Input i,inout SurfaceOutput o)
        {
            float3 w=i.worldPos*_Scale;
            float2 p=w.xz+float2(.191,-.294)*w.y;
            half4 broad=tex2D(_Field,p*.039);
            half4 grain=tex2D(_Field,float2(.72*p.x-.69*p.y,.69*p.x+.72*p.y)*.226);
            half vein=tex2D(_Field,float2(.062*(w.x+w.z),.147*w.y+.03*broad.r)).b;
            half v=.66+.29*broad.r+.27*grain.g+.12*grain.a;
            v=lerp(v,.64+.53*vein+.19*grain.a,_Ice);
            // Quartz seams on broken shale. Reuse all three field reads.
            // The same vein channel forms the compressed blue ice above it.
            half split=smoothstep(.56,.66,vein+.16*(grain.r-.5));
            half chipsInRock=smoothstep(.72,.96,grain.g);
            v=lerp(v,.40+.48*broad.r+.39*grain.g+.23*grain.a+.32*split+.21*chipsInRock,_Stone);
            half3 tint=_Color.rgb;
            if (_Alpine>.5)
            {
                // At CP00 y = -3200, elevation = 2449 m. Keep altitude in
                // float and reuse the three existing field reads at all tiers.
                half upness=saturate(normalize(i.worldNormal).y);
                float h=i.worldPos.y+5649.+(broad.r-.5)*666.+(grain.g-.5)*276.;
                half3 fir=half3(.158,.31,.251);
                half3 grass=half3(.574,.612,.302);
                half3 shale=half3(.347,.358,.362);
                half3 snow=half3(.854,.925,.961);
                half3 biome=lerp(fir,grass,smoothstep(2777.,3245.,h));
                biome=lerp(biome,shale,smoothstep(3264.,3668.,h));
                biome=lerp(biome,half3(.486,.609,.681),smoothstep(3675.,4066.,h));
                biome=lerp(biome,snow,smoothstep(4040.,4521.,h));
                half wall=1.-smoothstep(.39,.81,upness+.113*(grain.r-.5));
                biome=lerp(biome,half3(.284,.318,.372),wall*.94);
                #ifndef UNITY_COLORSPACE_GAMMA
                    biome=GammaToLinearSpace(biome);
                #endif
                tint=lerp(biome,tint,.098);
                v=.41+.56*broad.r+.47*grain.g+.25*grain.a;
            }
            o.Albedo=saturate(tint*v);
            #if defined(KAGAMI_PATH)
                // Continue the elevation bands from the banks onto the tread.
                // One extra sample only for paths, from the existing mip chain.
                float2 field=i.worldPos.xz+float2(.051,-.087)*i.worldPos.y;
                half4 chips=tex2D(_Field,field*.219);
                half wear=saturate(i.uv_Field.y);
                half crossfall=abs(i.uv_Field.x);
                half edge=clamp(.43+.34*wear+.43*(grain.r-.5)+.31*(chips.r-.5)+.14*(chips.a-.5),.34,.83);
                half filled=1.-smoothstep(edge-.17,edge+.157,crossfall);
                half amount=filled*lerp(.69,.982,wear);
                // Meltwater darkens the packed surface, with pale flecks
                // on the smaller, high-frequency stones.
                float hTread=i.worldPos.y+5649.+(broad.r-.5)*176.+(grain.g-.5)*59.;
                half3 ground=lerp(half3(.479,.319,.207),half3(.635,.507,.359),smoothstep(2600.,3330.,hTread));
                ground=lerp(ground,half3(.371,.373,.366),smoothstep(3350.,3840.,hTread));
                ground=lerp(ground,half3(.469,.566,.603),smoothstep(3930.,4520.,hTread));
                ground=lerp(ground,half3(.706,.786,.838),smoothstep(4530.,6400.,hTread));
                #ifndef UNITY_COLORSPACE_GAMMA
                    ground=GammaToLinearSpace(ground);
                #endif
                half flecks=smoothstep(.74,.96,chips.g);
                half patina=.61+.35*chips.r+.24*chips.g+.17*chips.a+.26*flecks;
                o.Albedo=lerp(o.Albedo,saturate(ground*patina),amount);
            #endif
            o.Emission=.065*_Ice*o.Albedo;
            o.Alpha=1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
