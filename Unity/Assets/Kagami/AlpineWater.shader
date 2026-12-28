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
            // World-locked cells. Mix the integer coordinates, never tile the
            // seed over a UV rectangle. Use only 24 bits for float conversion.
            uint waterSeed(int2 cell)
            {
                uint n=(uint)cell.x*0x8da6b343u ^ (uint)cell.y*0xd8163841u;
                n=(n^(n>>16))*0x7feb352du;
                n=(n^(n>>15))*0x846ca68bu;
                return n^(n>>16);
            }
            float streamNoise(float2 p)
            {
                int2 c=(int2)floor(p);
                float2 a=frac(p);
                a*=a*(3-2*a);
                float2 v0=float2(waterSeed(c)>>8,waterSeed(c+int2(1,0))>>8);
                float2 v1=float2(waterSeed(c+int2(0,1))>>8,waterSeed(c+int2(1,1))>>8);
                float2 v=lerp(v0,v1,a.y);
                return lerp(v.x,v.y,a.x)*(1.0/16777216);
            }
            // Intersect the eye ray with low rounded caps. Four candidates,
            // bounded jitter and radius, including the projected silhouette
            // at the critical angle. No dependent texture fetch or marching.
            float4 sediment(float2 uv,float2 ray,float width,float3 base,float sand)
            {
                int2 cell=(int2)floor(uv);
                float2 p=frac(uv);
                float top=-1,shade=1,mask=0;
                float3 rock=base;
                [unroll] for(int i=0;i<4;i++)
                {
                    int2 offset=int2(i&1,i>>1);
                    uint h=waterSeed(cell+offset);
                    float4 param=float4(h&255u,(h>>8)&255u,(h>>16)&255u,h>>24)/255.0;
                    float2 d=p-offset-(param.xy-.5)*.64;
                    float radius=lerp(.156,.49,param.z)+sand*.035;
                    float2 axis=radius*float2(.75+.25*param.w,1.0-.24*param.x);
                    float height=radius*(.30+.24*param.y);
                    // In units of height: |(d+ray*z)/axis|^2 + z^2 = 1.
                    float2 o=d/axis, k=ray*height/axis;
                    float a=1+dot(k,k), b=dot(o,k), c=dot(o,o)-1;
                    float det=b*b-a*c;
                    float z=(sqrt(max(0,det))-b)/a;
                    float2 edge=(d+float2(.40,-.32)*height)/axis;
                    float contact=saturate(1.47-.89*dot(edge,edge));
                    shade=min(shade,1-.55*contact);
                    if(det>0 && z>0 && z*height>top)
                    {
                        top=z*height;
                        float3 n=normalize(float3((o+k*z)*(height/axis),z));
                        float diffuse=saturate(dot(n,float3(.469,-.394,.791)));
                        float3 halfRay=normalize(float3(ray,1)+float3(.593,-.498,1));
                        float gloss=pow(saturate(dot(n,halfRay)),24);
                        float occlusion=.45+.55*smoothstep(0,.66,z);
                        float3 tint=lerp(float3(.57,.52,.48),float3(1.40,1.36,1.18),param.w);
                        tint*=lerp(float3(.84,.97,1.13),float3(1.14,1,.78),param.x);
                        rock=(base*tint*(.30+diffuse*.96)+(.023+.037*sand)*gloss)*occlusion;
                        mask=smoothstep(0,width+.023,det);
                        rock=lerp(base*.62,rock,mask);
                    }
                }
                return float4(top<0?base*shade:rock,mask);
            }
            float3 fallsColour(float3 local,float3 normal,float3 tint,float tim)
            {
                // CP04 tangent, in metres along the actual outlet. Time of
                // flight increases with sqrt(drop): streaks stretch downhill.
                float across=dot(local.xz,float2(.831374,.555713));
                float drop=max(0,34.4-local.y);
                float elapsed=sqrt(.19+.204*drop);
                float u=across+.105*streamNoise(float2(across*.83,elapsed*3.87-tim*2));
                float2 flow=float2(u,(elapsed-tim)*4.17);
                float plume=streamNoise(flow*float2(1.54,1.22));
                float sheet=streamNoise(flow*float2(6.45,2.7)+plume*.70);
                float2 detail=flow*float2(31.3,16.54)+float2(.9*sheet,plume);
                float lod=1-smoothstep(.18,.88,max(fwidth(detail.x),fwidth(detail.y)));
                float streak=.5, spray=.5;
                UNITY_BRANCH if(lod>0)
                {
                    streak=lerp(.5,streamNoise(detail),lod);
                    spray=lerp(.5,streamNoise(detail*float2(2.7,5.4)),lod*lod);
                }
                float pool=smoothstep(29,38,drop);
                float foam=smoothstep(.43,.82,.32*plume+.45*sheet+.23*streak+.19*pool);
                float3 wet=tint*(.33+.56*sheet+.27*streak+.12*abs(normal.z));
                float cloud=streamNoise(float2(across*4.34,drop*3.33-tim*4.1)+plume*3.14);
                foam=saturate(foam+.29*(cloud-.5));
                float3 white=float3(.82,.94,.99)*(.48+.37*streak+.21*spray+.18*cloud);
                return lerp(wet,white,foam);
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
                // Irregular capillary ripples ride the spectral field. Limit
                // their normal contribution before it becomes subpixel.
                float waterPixel=max(length(ddx(p)),length(ddy(p)));
                float ripple=(1-smoothstep(.002,.019,waterPixel))*(1-smoothstep(9,29,dist));
                UNITY_BRANCH if(ripple>0)
                {
                    float2 w=float2(dot(p,float2(76.2,-36.4)),dot(p,float2(81.57,105.8)));
                    slope+=_Breeze*ripple*.005*sin(w+float2(-5.3,7.7)*t+5.2*c+4*b);
                }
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
                // Some GPUs filter R8 in fixed point. At 10 cm depth even
                // one level of sqrt(depth/12) moves the bed several grains.
                // Reconstruct in float only within the shoreline macro view.
                float macro=(1-smoothstep(.55,1.45,dist))*(1-smoothstep(.25,.39,depth))*shelf;
                UNITY_BRANCH if(macro>0)
                {
                    float2 cell=field*512-.5;
                    float2 corner=(floor(cell)+.5)/512;
                    float2 w=frac(cell);
                    float d00=tex2Dlod(_LakeField,float4(corner,0,0)).a;
                    float d10=tex2Dlod(_LakeField,float4(corner+float2(1,0)/512,0,0)).a;
                    float d01=tex2Dlod(_LakeField,float4(corner+float2(0,1)/512,0,0)).a;
                    float d11=tex2Dlod(_LakeField,float4(corner+float2(1,1)/512,0,0)).a;
                    depth=lerp(depth,lerp(lerp(d00,d10,w.x),lerp(d01,d11,w.x),w.y),macro);
                }
                depth=lerp(12,12*depth*depth,shelf*_LakeReady);
                float2 ray=(V.xz*.748+slope*lerp(.42,.31,macro))*rsqrt(.44+.56*V.y*V.y);
                // The bed is a single-valued depth field, not a watertight
                // volume. Taper the offset near the contact line at glancing
                // angles so the ray does not pull the shore across the lake.
                float shoreRay=lerp(.23,1,smoothstep(0,.62,depth));
                shoreRay=lerp(shoreRay,1,smoothstep(.26,.85,V.y));
                float2 refracted=p-ray*(min(depth,4)*shoreRay);
                float footprint=max(waterPixel,max(length(ddx(refracted)),length(ddy(refracted))));
                // Gently shear the two stored tone fields in different bases.
                float2 bed=refracted+.058*sin(refracted.yx*float2(2.48,3.21)+refracted*.83);
                float gravel=tex2D(_LakeField,bed/3.37).b;
                float fine=tex2D(_LakeField,bed.yx*.86+.19).b;
                // Short bright filaments on the bed and moving patches of shade.
                float2 caustic=a+.49*b.yx+.16*c;
                float focus=pow(saturate(1-abs(dot(caustic,float2(1,.62)))*6.7),2.4);
                float fleck=pow(saturate(1-abs(dot(caustic,float2(-.61,1)))*5.6),2.2);
                float light=.57+smoothstep(-.33,.76,.38*gust+.61*a.x)*.55;
                float3 bottom=lerp(float3(.074,.063,.05),float3(.66,.58,.40),gravel)*(.56+fine);
                // Coarse gravel and individual sand grains. Filter by the
                // *refracted* footprint so wave distortions cannot turn a
                // subpixel grain into a blinking highlight in one eye.
                float relief=(1-smoothstep(1.8,4.8,depth))*(1-smoothstep(7,19,dist));
                float pebbles=relief*(1-smoothstep(.003,.013,footprint));
                float grains=(1-smoothstep(.21,.99,depth))*(1-smoothstep(.00021,.00083,footprint));
                float exposed=1;
                UNITY_BRANCH if(pebbles>0)
                {
                    float2 uv=refracted*28.7+.17*sin(refracted.yx*float2(35.7,43.9));
                    uv+=grains*.026*sin(uv.yx*float2(6.4,7.6)+uv*4.7);
                    float4 pebble=sediment(uv,ray,footprint*62,bottom,0);
                    exposed-=pebble.a*pebbles;
                    bottom=lerp(bottom,pebble.rgb,pebbles);
                }
                UNITY_BRANCH if(grains>0)
                {
                    // Sediment in the gaps, flecks in the stone itself.
                    float2 uv=refracted*546.7+.15*sin(refracted.yx*float2(1012.3,852.1));
                    float3 grain=sediment(uv,ray,footprint*1181,bottom,1).rgb;
                    float mica=streamNoise(uv*1.69);
                    float seam=streamNoise(uv*float2(.22,.82)+uv.yx*float2(.1,.61));
                    float3 mineral=bottom*(.54+.65*mica+.34*seam)+.057*smoothstep(.67,.98,mica);
                    bottom=lerp(bottom,lerp(mineral,grain,exposed),grains);
                }
                bottom*=light*(.80+.23*macro+smoothstep(.025,.68,depth)*(.68*focus+.46*fleck));
                bottom*=lerp(.78,1.0,smoothstep(.02,.78,depth));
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
                    float3 local=i.localPos+pier-float3(-941.360626,-2892,-4139.940134);
                    col=half4(fallsColour(local,i.normal,_Color.rgb,tim),1);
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
