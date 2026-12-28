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
        #pragma surface surf Needles alphatest:_Cutoff addshadow noforwardadd
        #include "Lighting.cginc"
        // Folded branches have no tangent stream. Light the two faces in the
        // same space as Lambert, passing direct light through the needles.
        half4 LightingNeedles(SurfaceOutput s,half3 lightDir,half3 viewDir,half atten)
        {
            half side=dot(s.Normal,viewDir)<0 ? -1 : 1;
            half nl=side*dot(s.Normal,lightDir);
            half through=saturate(-dot(viewDir,lightDir));
            half scatter=saturate(-nl)*s.Gloss*(.34+.48*through*through);
            half3 flux=(.085+.915*saturate(nl))+scatter*half3(1.06,1.18,.67);
            return half4(s.Albedo*flux*_LightColor0.rgb*atten,s.Alpha);
        }

        sampler2D _Bough;
        fixed4 _Color;
        struct Input { float2 uv_Bough; float3 worldPos; };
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
            // The canopy varies continuously between trees. No per-eye seed.
            float phase=dot(i.worldPos,float3(.481,.193,-.714));
            half sunPatch=sin(phase+.54*sin(.86*i.worldPos.y));
            half3 pigment=lerp(tint,wood,leaf.g);
            pigment*=1.+sunPatch*half3(.106,.067,.028);
            // Recover the signed slope of the authored needle and stem
            // relief in atlas coordinates. UV derivatives undo screen roll.
            float2 texel=uv*256.;
            float2 dx=ddx(texel),dy=ddy(texel);
            float footprint=max(length(dx),length(dy));
            float relief=leaf.a*(.55+.36*leaf.r+.22*leaf.g);
            float hx=ddx(relief),hy=ddy(relief);
            half nearWeight=1.-smoothstep(.38,1.65,footprint);
            if (nearWeight>0.)
            {
                float det=dx.x*dy.y-dy.x*dx.y;
                float2 slope=float2(hx*dy.y-hy*dx.y,hy*dx.x-hx*dy.x);
                slope*=sign(det)/max(abs(det),1.e-7);
                half bevel=clamp(dot(slope,float2(.85,.52)),-.65,.65);
                pigment*=1.+nearWeight*(.38*bevel-.105*(1.-leaf.a));
                // A short convex needle in each staggered cell. The stable
                // seed varies inclination, growth and length. Envelope goes
                // to zero on all four edges, including staggered row ends.
                half resolve=1.-smoothstep(.19,.74,footprint);
                if (resolve>0.)
                {
                    float d=abs(texel.x-128.);
                    float2 q=float2(.84*d+.54*texel.y,.84*texel.y-.54*d);
                    q.y+=1.24*sin(.18*q.x+phase)+2.1*leaf.b;
                    q=lerp(q,texel.yx,smoothstep(.57,.9,leaf.g));
                    q*=float2(.17,.58);
                    q.x+=frac(floor(q.y)*.618034);
                    float3 h=frac(floor(q.xyx)*float3(.1031,.103,.0973));
                    h+=dot(h,h.yzx+33.33);
                    float2 seed=frac((h.xx+h.yz)*h.zy);
                    float2 cell=frac(q)-.5;
                    half variation=frac((h.y+h.z)*h.x);
                    half width=cell.y+(seed.x-.5)*cell.x*.93+(variation-.5)*.22;
                    half taper=(1.-smoothstep(.16,.32+.18*seed.y,abs(cell.x)))*
                        (1.-smoothstep(.29,.5,abs(cell.y)));
                    taper*=lerp(.42,1.,saturate(6.*abs(variation-.5)));
                    half crown=saturate(1.-abs(width)*3.3);
                    half facet=saturate(.5-2.55*width);
                    half strand=crown*(.31+.68*facet+.38*seed.y)-.232;
                    pigment*=1.+.78*resolve*taper*strand;
                }
            }
            o.Albedo=saturate(pigment);
            #if defined(UNITY_PASS_FORWARDBASE)
                // Reserve the unused Lambert gloss channel for transmission.
                o.Gloss=(1.-leaf.g)*(.48+.50*leaf.b);
            #endif
            o.Emission=o.Albedo*.053;
            o.Alpha=leaf.a;
        }
        ENDCG
    }
    FallBack Off
}
