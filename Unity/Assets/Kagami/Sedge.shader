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
        #pragma surface surf Rush alphatest:_Cutoff addshadow noforwardadd
        #include "Lighting.cginc"
        half4 LightingRush(SurfaceOutput s,half3 lightDir,half3 viewDir,half atten)
        {
            half side=dot(s.Normal,viewDir)<0 ? -1 : 1;
            half nl=side*dot(s.Normal,lightDir);
            half through=saturate(-dot(viewDir,lightDir));
            half scatter=saturate(-nl)*s.Gloss*(.49+.42*through*through);
            half3 flux=(.13+.87*saturate(nl))+scatter*half3(1.12,1.02,.64);
            return half4(s.Albedo*flux*_LightColor0.rgb*atten,s.Alpha);
        }

        sampler2D _Sedge;
        struct Input { float2 uv_Sedge; float3 worldPos; };
        void surf(Input i,inout SurfaceOutput o)
        {
            half4 plant=tex2D(_Sedge,i.uv_Sedge);
            // Same four quadrants and wind coefficients as Tools/sedge.py.
            float2 tile=i.uv_Sedge*2.;
            float2 blade=frac(tile);
            float wind=tile.y<1. ? (tile.x<1. ? .12 : .23) : (tile.x<1. ? -.095 : .18);
            float phase=dot(i.worldPos,float3(-1.136,.437,.782));
            half patchTone=sin(phase+.47*sin(.86*i.worldPos.x));
            half top=smoothstep(.12,.78,blade.y);
            half3 pigment=plant.rgb*(1.+patchTone*half3(.12,.056,-.031));
            // Approximate leaf thickness using the original filtered colour
            // and coverage. Resolve the rise towards each actual lit blade.
            float2 texel=tile*256.;
            float2 dx=ddx(texel),dy=ddy(texel);
            float footprint=max(length(dx),length(dy));
            float height=plant.a*(.46+.54*plant.g);
            float hx=ddx(height),hy=ddy(height);
            half nearWeight=1.-smoothstep(.63,2.15,footprint);
            if (nearWeight>0.)
            {
                float det=dx.x*dy.y-dy.x*dx.y;
                float rise=(hx*dy.y-hy*dx.y)*sign(det)/max(abs(det),1.e-7);
                half bevel=clamp(rise,-.68,.68);
                // Curved flutes follow the laid-over blades. Suppress these
                // before the footprint reaches half the flute wavelength.
                float x=blade.x-wind*blade.y*blade.y*1.24;
                float rib=x*437.+phase+1.4*sin(x*41.+blade.y*7.);
                half fade=1.-smoothstep(.31,.94,footprint);
                half ridge=sin(rib);
                half fibre=fade*(.092*ridge+.075*(ridge*ridge-.5)*fade);
                // Fine longitudinal veins on the near, well-resolved blades.
                float flute=x*190.+.26*sin(phase+blade.y*28.+x*47.);
                float h=frac(floor(flute)*.1031);
                h*=h+33.33;
                half strength=frac(h*(h+h));
                float local=frac(flute)-.5;
                half vein=saturate(1.-abs(local)*3.54);
                fibre+=(1.-smoothstep(.12,.47,footprint))*
                    (vein*(.18+.23*strength-.62*local)-.08);
                // Dense roots and seed heads break up the axial fibres.
                // The blue component separates pale husks from green blades.
                #if defined(UNITY_COLORSPACE_GAMMA)
                    half husk=top*smoothstep(.41,.58,plant.b);
                #else
                    half husk=top*smoothstep(.14,.29,plant.b);
                #endif
                fibre*=.21+.34*top+.5*abs(bevel);
                float2 chaff=float2(flute*.58,blade.y*45.+.37*flute);
                chaff.y+=.5*frac(floor(chaff.x)*.5);
                float2 hull=frac(chaff)-.5;
                half seed=1.-smoothstep(.015,.23,dot(hull,hull));
                fibre=lerp(fibre,fade*seed*(.055-.62*hull.x-.36*hull.y),husk);
                pigment*=1.+nearWeight*(.46*bevel+fibre-.12*(1.-plant.a));
            }
            o.Albedo=saturate(pigment);
            #if defined(UNITY_PASS_FORWARDBASE)
                // A dense basal sheath transmits less light than the tips.
                o.Gloss=.36+.53*top;
            #endif
            o.Emission=o.Albedo*(.083+.035*top);
            o.Alpha=plant.a;
        }
        ENDCG
    }
    FallBack Off
}
