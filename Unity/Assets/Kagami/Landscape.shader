Shader "Kagami/Landscape"
{
    Properties
    {
        _Color ("Base",Color)=(1,1,1,1)
        _Field ("Strata",2D)="gray" {}
        _Gravel ("Trail gravel",2D)="gray" {}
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
        #pragma shader_feature_local _ KAGAMI_PATH KAGAMI_SHORE KAGAMI_FIRN
        sampler2D _Field;
        #if defined(KAGAMI_PATH)
            sampler2D _Gravel;
        #endif
        fixed4 _Color;
        float _Scale;
        half _Ice, _Alpine, _Stone;
        struct Input
        {
            float3 worldPos;
            float3 worldNormal;
            #if defined(KAGAMI_PATH)
                float2 uv_Field;
                float2 uv2_Gravel;
            #endif
        };
        void surf(Input i,inout SurfaceOutput o)
        {
            #if defined(KAGAMI_FIRN)
                // Ice layers cross the material seams of the three separate
                // bands. Keep the metre-scale projection in full precision.
                float3 x=i.worldPos;
                half4 deep=tex2D(_Field,float2(dot(x,float3(.093,.019,.063)),dot(x,float3(.004,.21,.007))));
                half4 layer=tex2D(_Field,float2(dot(x,float3(-.13,.031,.212)),dot(x,float3(-.015,.226,-.007))));
                half4 grain=tex2D(_Field,float2(dot(x,float3(.63,.057,-.34)),dot(x,float3(.38,.098,.61))));
                half crack=saturate(deep.r+.77*layer.r+.32*grain.r);
                half lip=saturate(deep.a+.66*layer.a+.27*grain.a);
                half frost=smoothstep(.39,.87,.55*layer.b+.32*deep.b+.13*grain.b);
                half up=smoothstep(.27,.82,normalize(i.worldNormal).y);
                half3 snow=half3(.90,.966,1.);
                half3 cobalt=half3(.126,.341,.47);
                #ifndef UNITY_COLORSPACE_GAMMA
                    snow=GammaToLinearSpace(snow);
                    cobalt=GammaToLinearSpace(cobalt);
                #endif
                half3 hue=lerp(_Color.rgb,snow,saturate(.26*frost+.53*up+.38*lip));
                half gain=.41+.46*deep.g+.39*layer.g+.22*grain.g+.36*lip;
                o.Albedo=saturate(lerp(hue,cobalt,.77*crack)*gain);
            #else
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
            #if defined(KAGAMI_SHORE)
                // The lake triangle is at -3201.45 m. Measure the margin in
                // metres before reducing to half precision for the colours.
                float above=i.worldPos.y+3201.45+.32*(grain.r-.5)+.21*(broad.r-.5);
                half dry=smoothstep(.06,.76,above);
                half flat=smoothstep(.39,.87,normalize(i.worldNormal).y);
                half growth=smoothstep(.40,.67,.62*broad.a+.29*grain.a+.09*grain.g);
                half3 lichen=half3(.429,.494,.218);
                #ifndef UNITY_COLORSPACE_GAMMA
                    lichen=GammaToLinearSpace(lichen);
                #endif
                half3 cover=lerp(tint,lichen,.84*dry*growth*flat);
                half bed=.37+.53*broad.r+.47*grain.g+.48*split+.18*chipsInRock;
                o.Albedo=saturate(cover*(.41+.59*dry)*bed);
            #endif
            #if defined(KAGAMI_PATH)
                // Continue the elevation bands from the banks onto the tread.
                // One extra sample for paths. R and A still match Strata.
                float2 field=i.worldPos.xz+float2(.051,-.087)*i.worldPos.y;
                half4 chips=tex2D(_Gravel,field*.219);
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
                // The compacted strip weaves within the walkable envelope.
                // Keep it subdued in plazas. Snow softens exposed gravel.
                half drift=clamp(.56*(grain.a-.5)+.19*(grain.r-.5),-.165,.165)*(1.-wear);
                half width=clamp(.153+.25*wear+.12*(grain.r-.5)+.105*(chips.a-.5),.14,.46);
                half tread=1.-smoothstep(width-.098,width+.092,abs(i.uv_Field.x-drift));
                half bare=1.-smoothstep(4070.,4950.,hTread)*.64;
                half exposure=(1.-.37*tread)*bare;
                half track=amount*(1.-.49*(1.-wear)*(1.-tread));
                half patina=.976+.32*(chips.r-.5)+.16*(chips.a-.5)-.09*tread
                    +exposure*(2.07*(chips.g-.48)+.39*(chips.b-.278));
                o.Albedo=lerp(o.Albedo,saturate(ground*max(.14,patina)),track);
                // Intermittent snow impressions on two high saddles. No extra texture reads.
                float2 boot=i.uv2_Gravel;
                if(boot.y>53. && boot.y<1135.)
                {
                    float side=2.*step(.5,frac(boot.y*.5))-1.;
                    float stride=frac(boot.y)-.5;
                    float lateral=abs(boot.x-side*(.105+.039*stride));
                    // Rounded forefoot and shorter heel. Packed snow lifts at the arch.
                    float2 toe=float2(lateral*13.,(stride-.078)*6.65);
                    float2 heel=float2(lateral*16.,(stride+.132)*10.1);
                    float sole=sqrt(min(dot(toe,toe),dot(heel,heel)));
                    half instep=smoothstep(.009,.051,abs(stride+.048));
                    half dent=1.-smoothstep(.72,1.09,sole);
                    half berm=(1.-smoothstep(1.06,1.42,sole))-dent;
                    float sight=distance(_WorldSpaceCameraPos,i.worldPos);
                    half show=smoothstep(53.,100.,boot.y)*(1.-smoothstep(1086.,1135.,boot.y))*
                        (1.-smoothstep(9.,19.,sight))*smoothstep(.31,.54,grain.a+.22*(chips.r-.5));
                    o.Albedo*=1.+show*(.092*berm-(.122+.195*instep)*dent);
                }
            #endif
            #endif
            o.Emission=.065*_Ice*o.Albedo;
            o.Alpha=1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
