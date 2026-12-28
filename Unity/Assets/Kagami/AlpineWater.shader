Shader "Kagami/AlpineWater"
{
    Properties
    {
        _Color ("Tint", Color)=(.13,.45,.52,1)
        _Falls ("Waterfall", Range(0,1))=0
        [NoScaleOffset] _LakeView ("CP00 radiance and range", 2D)="black"{}
        [NoScaleOffset] _LakeField ("Slopes, gravel and depth", 2D)="gray"{}
        _LakeReady ("Lake capture present", Float)=0
        _Breeze ("Breeze", Range(0,2))=1
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #include "UnityCG.cginc"
            float4 _Color;
            float _Falls, _LakeReady, _Breeze;
            sampler2D _LakeView, _LakeField;
            static const float3 pier=float3(-73.06925,-3201.45,-6223.45);
            struct Vertex { float4 vertex:POSITION; float3 normal:NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Vary
            {
                float4 pos:SV_POSITION;
                float3 localPos:TEXCOORD0;
                half3 normal:TEXCOORD1;
                UNITY_FOG_COORDS(2)
                UNITY_VERTEX_OUTPUT_STEREO
            };
            Vary vert(Vertex v)
            {
                Vary o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_OUTPUT(Vary,o);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos=UnityObjectToClipPos(v.vertex);
                o.localPos=mul(unity_ObjectToWorld,v.vertex).xyz-pier;
                o.normal=UnityObjectToWorldNormal(v.normal);
                UNITY_TRANSFER_FOG(o,o.pos);
                return o;
            }
            // A single static sky and shoreline capture. Wrap longitude only.
            // Keep the vertical footprint away from the horizon/zenith wrap.
            float4 sampleLake(float3 dir)
            {
                float2 uv=float2(.5+atan2(dir.x,dir.z+1e-7)*.159154943,dir.y);
                float2 dx=ddx(uv),dy=ddy(uv);
                dx.x-=round(dx.x);
                dy.x-=round(dy.x);
                dx=clamp(dx,float2(-.006,-.014),float2(.006,.014));
                dy=clamp(dy,float2(-.006,-.014),float2(.006,.014));
                float pad=max(.0015,2.2*max(max(abs(dx.y),abs(dy.y)),4*max(abs(dx.x),abs(dy.x))));
                uv.y=clamp(uv.y,pad,1-pad);
                return tex2Dgrad(_LakeView,uv,dx,dy);
            }
            float3 lakeColour(float3 pointLocal,float3 toEye,float t)
            {
                float2 p=pointLocal.xz;
                float dist=max(.01,length(toEye));
                float3 V=toEye/dist;
                // The wind field is a periodic height derivative, sampled in
                // different bases at different speeds. The short waves filter
                // away first to avoid glittering at oblique angles in VR.
                float2 q=float2(.8*p.x+.6*p.y,-.6*p.x+.8*p.y);
                float2 r=float2(.6*p.x-.8*p.y,.8*p.x+.6*p.y);
                float2 a=tex2D(_LakeField,p/21.8+float2(-.033,-.041)*t).rg-.5;
                float2 b=tex2D(_LakeField,q/7.1+float2(-.076,.023)*t).rg-.5;
                float2 c=tex2D(_LakeField,r/2.14+float2(.065,-.118)*t).rg-.5;
                float2 slope=.133*a+.076*float2(.8*b.x-.6*b.y,.6*b.x+.8*b.y)
                            +.051*float2(.6*c.x+.8*c.y,-.8*c.x+.6*c.y);
                float gust=sin(dot(p,float2(.49,.26))-1.34*t)+.61*sin(dot(p,float2(.37,-.67))-1.82*t);
                slope+=float2(.009,.005)*gust;
                slope*=.93+.23*sin(dot(p,float2(-.15,.28))+.43*t);
                slope*=_Breeze*(1-.82*smoothstep(32,370,dist));
                float3 N=normalize(float3(slope.x,1,slope.y));
                float3 R=reflect(-V,N);
                // Project the reflected ray back into the lake's baked range
                // field. Apply parallax only near the capture, with a soft
                // limit at silhouettes where the second layer is unknown.
                float4 env=sampleLake(R);
                float reach=exp2(env.a*14);
                float3 hit=pointLocal+R*max(1,reach-dot(R,pointLocal));
                float3 offsetDir=hit/max(.1,length(hit));
                float weight=(1-smoothstep(22,100,length(p)))*smoothstep(.58,.96,dot(R,offsetDir));
                float3 shifted=normalize(lerp(R,offsetDir,weight));
                float3 sky=sampleLake(shifted).rgb;
                sky*=sky;
                if(_LakeReady<.5)sky=lerp(float3(.35,.5,.64),float3(.08,.23,.48),saturate(R.y));
                float nv=saturate(dot(N,V));
                float F=.02037+.97963*pow(1-nv,5);
                // Precomputed submerged rocks and the gravel shelf behind
                // the rail. No GrabPass, camera depth or second scene render.
                float2 field=p/128+.5;
                float shelf=1-smoothstep(.405,.493,max(abs(field.x-.5),abs(field.y-.5)));
                float depth=tex2D(_LakeField,field).a;
                depth=lerp(12,12*depth*depth,shelf*_LakeReady);
                float2 refracted=p-(V.xz*.748+slope*.42)*(min(depth,4)*rsqrt(.44+.56*V.y*V.y));
                float gravel=tex2D(_LakeField,refracted/3.37).b;
                float fine=tex2D(_LakeField,refracted.yx*.86+.19).b;
                // Short bright filaments on the bed and moving patches of shade.
                float2 caustic=a+.49*b.yx+.16*c;
                float focus=pow(saturate(1-abs(dot(caustic,float2(1,.62)))*6.7),2.4);
                float fleck=pow(saturate(1-abs(dot(caustic,float2(-.61,1)))*5.6),2.2);
                float light=.57+smoothstep(-.33,.76,.38*gust+.61*a.x)*.55;
                float3 bottom=lerp(float3(.074,.063,.05),float3(.66,.58,.40),gravel)*(.56+fine);
                bottom*=light*(.78+.68*focus+.46*fleck);
                bottom*=lerp(.47,1.0,smoothstep(.02,.78,depth));
                float3 trans=exp(-float3(.67,.26,.20)*(depth/max(.27,nv)));
                float3 scatter=float3(.005,.071,.087)+.021*_Color.rgb;
                scatter*=.92+.22*light;
                float3 body=lerp(scatter,bottom,trans);
                // Direction opposite the forward axis of the scene's Dawn light.
                float3 L=normalize(float3(.62751,.57358,-.52654));
                float sun=saturate(dot(R,L));
                float tight=lerp(3600,310,smoothstep(9,130,dist));
                float flash=pow(sun,tight)+.071*pow(sun,108);
                // Rough facets catch sky light even against a dark mountain.
                float grazing=pow(1-nv,3);
                float rough=saturate(.14+1.85*abs(dot(a+b*.63+c*.27,float2(.56,.85))));
                float3 sheen=float3(.28,.43,.53)*rough*grazing*(1-smoothstep(24,120,dist));
                float3 colour=lerp(body,sky,F)+sheen*.28+float3(1,.858,.626)*(flash*(1.22+2.0*F));
                #ifdef UNITY_COLORSPACE_GAMMA
                    colour=LinearToGammaSpace(colour);
                #endif
                return colour;
            }
            half4 frag(Vary i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float tim=_Time.y;
                half4 col;
                UNITY_BRANCH if(_Falls>.5)
                {
                    float3 local=i.localPos+pier-float3(-300.69,-2720,-3863.235);
                    float across=dot(local.xz,float2(-.962098,.272703));
                    float lane=across+sin(across*3.8+local.y*.23+tim)*.064;
                    float streak=sin(lane*31.0+sin(lane*6.1)*3.4+(local.y+tim*4.7)*1.14);
                    float sheet=sin(lane*6.3+(local.y+tim*6.1)*1.47);
                    float breaks=smoothstep(.34,.97,streak*.5+sheet*.5);
                    half3 falls=lerp(_Color.rgb*(.68+.102*sheet+.083*streak+.14*abs(i.normal.z)),
                                     half3(.83,.97,1.),.59*breaks+.18*saturate(-local.y*.31));
                    col=half4(falls,1);
                }
                else
                {
                    float3 eye=_WorldSpaceCameraPos-pier;
                    col=half4(lakeColour(i.localPos,eye-i.localPos,tim),1);
                }
                UNITY_APPLY_FOG(i.fogCoord,col);
                return col;
            }
            ENDCG
        }
    }
    FallBack "Diffuse"
}
