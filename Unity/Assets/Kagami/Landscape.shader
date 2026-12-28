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
        [NoScaleOffset] _DawnDepth ("Morning skyline",2D)="black" {}
        _DawnWeight ("Mountain shade",Range(0,1))=0
        _MicroRelief ("Particle relief", Range(0,1))=1
        _MineralSeed ("Pattern seed", Range(0,65535))=6553
        _CullMode ("Cull",Float)=2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        Cull [_CullMode]
        Pass
        {
        Tags { "LightMode"="ForwardBase" }
        CGPROGRAM
        #pragma target 4.0
        #pragma vertex vert
        #pragma fragment frag
        #pragma multi_compile_fwdbase nolightmap nodirlightmap nodynlightmap novertexlight
        #pragma multi_compile_fog
        #pragma multi_compile_instancing
        #include "UnityCG.cginc"
        #include "Lighting.cginc"
        #include "AutoLight.cginc"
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
            o=(SurfaceOutput)0;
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
        // Procedural layer. The integer cell address is stable on both sides
        // of an origin change. Interpolate small offsets, never 6 km * 720.
        float _MicroRelief, _MineralSeed;
        float _DawnWeight;
        sampler2D _DawnDepth;
        float distantSun(float3 p,float3 L)
        {
            // Single static fetch. Sub-texel features use the realtime
            // directional shadow pass instead. Ignore a rotated primary light.
            float2 uv=(p.xz-p.y*float2(1.094025,-.917996)+float2(14336.,20224.))/35840.;
            float top=tex2Dlod(_DawnDepth,float4(uv,0.,0.)).r*(65535./6.)-8192.;
            float morning=smoothstep(.98,.999,dot(L,float3(.62751,.57358,-.52654)));
            return 1.-_DawnWeight*morning*smoothstep(12.,60.,top-p.y);
        }
        uint kMix(uint v)
        {
            v^=v>>16; v*=0x7feb352du; v^=v>>15; v*=0x846ca68bu;
            return v^(v>>16);
        }
        uint kCell(int2 c,uint salt)
        {
            return kMix((uint)c.x*0x8da6b343u ^ (uint)c.y*0xd8163841u ^ salt);
        }
        float kUnit(uint h) { return float(h&65535u)*(1.0/65536.0); }
        // Random value and analytic derivatives. Derivatives remain well
        // defined inside divergent branches and at a grid crossing.
        float3 kField(int2 origin,float2 uv,int rate,uint seed)
        {
            float2 xy=uv*float(rate);
            int2 id=origin*rate+int2(floor(xy));
            float2 f=frac(xy);
            float2 t=f*f*(3.-2.*f);
            float2 df=6.*f*(1.-f);
            float a=kUnit(kCell(id,seed)),b=kUnit(kCell(id+int2(1,0),seed));
            float c=kUnit(kCell(id+int2(0,1),seed)),d=kUnit(kCell(id+int2(1,1),seed));
            float2 slope=float2(lerp(b-a,d-c,t.y),lerp(c-a,d-b,t.x))*df;
            return float3(lerp(lerp(a,b,t.x),lerp(c,d,t.x),t.y),slope);
        }
        struct KSkin { float3 tint; float2 slope; float rough; float cavity; };
        // Intersect a slanted eye ray with the upper halves of nine nearby
        // sheared ellipsoids. Choose the front surface, even across a cell
        // edge. A second oblique projection estimates neighbour occlusion.
        void kMinerals(inout KSkin skin,int2 origin,float2 uv,int rate,uint seed,
                       float2 viewSlope,float2 lightSlope,float weight,float density,
                       float snow,float wet,float footprint)
        {
            float2 f=uv*float(rate);
            int2 center=origin*rate+int2(floor(f));
            f=frac(f)-.5;
            float best=0.,shade=0.,cover=0.,fleck=.5;
            float2 normal=0.;
            float rough=.7;
            float aa=clamp(footprint*rate,.017,.28);
            [loop] for(int i=-1;i<=1;i++)
            [unroll] for(int j=-1;j<=1;j++)
            {
                int2 delta=int2(j,i);
                uint bits=kCell(center+delta,seed);
                uint more=kMix(bits+0x75319u);
                float active=step(float(more>>24)*(1./256.),density);
                float2 jitter=float2(bits&255u,(bits>>8)&255u)*(.79/255.)-.395;
                float2 d=f-(float2(delta)+jitter);
                float r=.30+.423*float((bits>>16)&255u)*(1./255.);
                float shear=float((bits>>24)&255u)*(.94/255.)-.47;
                float st=.70+.70*float((more>>8)&255u)*(1./255.);
                float flat=.22+.46*float(more&255u)*(1./255.);
                float2 q=float2(d.x+shear*d.y,st*d.y);
                float2 w=float2(viewSlope.x+shear*viewSlope.y,st*viewSlope.y)*flat;
                float2 l=float2(lightSlope.x+shear*lightSlope.y,st*lightSlope.y)*flat;
                float a=1.+dot(w,w), b=dot(w,q);
                float c=dot(q,q)-r*r;
                float det=b*b-a*c;
                float h=(sqrt(max(det,0.))-b)/a;
                float z=h*flat;
                float block=dot(q,l);
                float invL=rcp(1.+dot(l,l));
                float closest=max(0.,-block*invL);
                float shadowDist=dot(q+l*closest,q+l*closest)+closest*closest;
                float penumbra=1.-smoothstep(.74,1.36+aa*1.4,shadowDist/(r*r));
                float contact=1.-smoothstep(.74,1.78,dot(q,q)/(r*r));
                shade=max(shade,active*max(penumbra,.6*contact));
                if(z>best && det>0. && active>.5)
                {
                    best=z;
                    float2 n=q+w*h;
                    // Flat broken crown and irregular facet orientation.
                    float cap=smoothstep(.61,.93,h/r);
                    float2 g=float2(n.x,shear*n.x+st*n.y)*flat/max(.14,h);
                    normal=lerp(g,float2(shear,st-1.)*.55,.56*cap);
                    float2 planes=round((normal+float2(st,shear))*2.8)/2.8-float2(st,shear);
                    normal=lerp(normal,planes,.76);
                    cover=smoothstep(0.,aa*r*1.5,det)*smoothstep(0.,aa*.7,h);
                    fleck=float((more>>16)&255u)*(1./255.);
                    rough=.83-.22*flat-.23*step(.88,fleck);
                }
            }
            float a=weight*cover;
            float exposure=lerp(.63,1.04,smoothstep(0.,.31,best));
            float3 mineral=lerp(float3(.13,.22,.35),float3(1.86,2.52,3.86),fleck);
            mineral+=smoothstep(.81,.995,fleck)*float3(.87,1.02,1.62);
            float mica=saturate(1.-abs(fleck-.53)*6.);
            mineral*=lerp(float3(1.,1.,1.),float3(1.14,.66,.32),mica);
            mineral=lerp(mineral,float3(.77,.86,.95)+.29*fleck,snow);
            skin.tint=lerp(skin.tint,mineral*exposure,a);
            skin.slope=lerp(skin.slope,normal+.065*skin.slope,a);
            skin.cavity*=1.-weight*(.61-.33*snow)*shade*(1.-smoothstep(.012,.19,best));
            skin.rough=lerp(skin.rough,rough-.21*wet,a);
        }
        KSkin kDetail(float3 origin,float3 rel,float3 N,float3 V,float3 L,
                      float footprint,float dist,float3 U,float3 B,float altitude,float verge)
        {
            KSkin s;
            float flat=smoothstep(.46,.86,N.y);
            float snow=smoothstep(3900.,4660.,altitude)*flat;
            float wet=0.;
            #if defined(KAGAMI_SHORE)
                wet=1.-smoothstep(.015,.72,altitude-2447.55);
            #endif
            // Exclude living plants from all three mineral layers. In
            // particular the green shoulder and wild grasses were inheriting
            // pebbles simply because they shared the Landscape shader.
            float stone=saturate(_Stone+1.-flat);
            float turf=verge;
            #if !defined(KAGAMI_PATH) && !defined(KAGAMI_SHORE) && !defined(KAGAMI_FIRN)
                float foliage=(1.-step(.5,_Stone))*(1.-step(1.,_Scale))*(1.-step(.5,_Alpine));
                float hill=_Alpine*(1.-smoothstep(3520.,4080.,altitude))*smoothstep(.29,.8,N.y);
                turf=saturate(max(hill,foliage));
            #endif
            s.tint=1.;s.slope=0.;s.cavity=1.;
            s.rough=lerp(.81-.42*wet,.36+.25*snow,_Ice);
            float baseRough=s.rough;
            float nearMix=_MicroRelief*(1.-smoothstep(18.,36.,dist));
            UNITY_BRANCH if(nearMix>.001)
            {
                int2 cell=int2(dot(origin,U),dot(origin,B));
                float2 p=float2(dot(rel,U),dot(rel,B));
                uint seed=kMix((uint)_MineralSeed);
                float3 seams=kField(cell,p,4,seed+31u);
                float3 flakes=kField(cell,p,21,seed+57u);
                float m=1.-smoothstep(.004,.014,footprint);
                float3 pores=0.;
                UNITY_BRANCH if(m>.001)pores=kField(cell,p,92,seed+113u);
                flakes=lerp(float3(.5,0.,0.),flakes,1.-smoothstep(.012,.049,footprint));
                seams=lerp(float3(.5,0.,0.),seams,1.-smoothstep(.047,.166,footprint));
                if(turf>.93){
                    // Matt moss and fine directional fibres replace the
                    // mineral BRDF around the rooted patches.
                    float3 stalk=kField(int2(cell.x+cell.y,cell.y),
                        float2(p.x+p.y,p.y),158,seed+901u);
                    float blade=m*(.29*stalk.x+.19*pores.x-.24);
                    float grass=.77+.23*seams.x+.20*flakes.x+blade;
                    float dry=smoothstep(2980.,3550.,altitude);
                    float3 variation=lerp(float3(.86,1.04,.78),float3(1.17,1.02,.79),dry);
                    s.tint=lerp(1.,variation*grass,nearMix);
                    s.slope=nearMix*(.096*flakes.yz+.17*m*float2(stalk.y,stalk.y+stalk.z));
                    s.rough=.94;
                    return s;
                }
                float edge=seams.x+.22*(flakes.x-.5)+.073*m*(pores.x-.5);
                float cleavage=stone*(1.-smoothstep(.002,.026+footprint*4.,abs(edge-.48)));
                float3 ridge=seams+.63*flakes+.41*m*pores;
                float gain=.35*(seams.x-.5)+.38*(flakes.x-.5)+m*.41*(pores.x-.5);
                s.tint=1.+gain*float3(.89,1.,1.1)*(1.-.53*snow)-.46*cleavage;
                s.slope=(ridge.yz*.16+flakes.yz*.11+pores.yz*m*.18)*(1.-.29*snow);
                s.slope-=ridge.yz*sign(edge-.48)*cleavage*.52;
                s.rough+=gain*.16;
                float2 eye=float2(dot(V,U),dot(V,B))/max(.49,dot(V,N));
                float2 sun=float2(dot(L,U),dot(L,B))/max(.44,dot(L,N));
                float frost=saturate(snow+.76*_Ice);
                float micro=(1.-smoothstep(.00016,.00062,footprint))*(1.-smoothstep(.68,1.45,dist));
                float coarse=(1.-smoothstep(.00055,.0027,footprint))*(1.-smoothstep(2.25,5.,dist));
                float pebble=(1.-smoothstep(.0025,.009,footprint))*(1.-smoothstep(8.,16.,dist));
                // Warp silhouettes and fracture the mineral faces at successively
                // finer scales. Use integer transforms for seamless phase changes.
                float2 grit=0., dust=0.;
                float powder=0.;
                UNITY_BRANCH if(coarse+micro>.001)
                {
                    float3 stones=kField(cell,p,331,seed+2103u);
                    grit=stones.yz*.00025;
                    s.slope+=stones.yz*coarse*.25;
                    s.tint*=1.+(stones.x-.5)*coarse*.63;
                }
                UNITY_BRANCH if(micro>.001)
                {
                    float3 chips=kField(cell,p,1371,seed+353u);
                    float3 shards=kField(int2(cell.x+cell.y,cell.x-cell.y),
                        float2(p.x+p.y,p.x-p.y),2191,seed+979u);
                    float ice=1.-smoothstep(.000052,.000214,footprint);
                    powder=(chips.x-.5)+ice*(shards.x-.5);
                    dust=chips.yz+.84*ice*shards.yz;
                    s.tint*=1.+micro*.76*powder;
                    s.slope+=micro*dust*.42;
                }
                float strength=(1.-.37*stone-.16*_Ice)*(1.-turf);
                UNITY_BRANCH if(micro>.001)
                {
                    kMinerals(s,cell,p+grit*.55+dust*.000095,720,seed+4321u,eye,sun,micro*strength,.997,frost,wet,footprint);
                }
                UNITY_BRANCH if(coarse>.001)
                    kMinerals(s,cell,p+grit*.9+dust*.000089,164,seed+7523u,eye,sun,coarse*strength,
                        (.085+.36*seams.x)*(1.-.68*frost),frost,wet,footprint);
                UNITY_BRANCH if(pebble>.001)
                    kMinerals(s,cell,p+pores.yz*.0011*m+grit,39,seed+7919u,eye,sun,pebble*(1.-.65*_Ice)*(1.-turf),
                        (.033+.23*smoothstep(.32,.87,seams.x))*(1.-.67*frost),frost,wet,footprint);
                // Microfractures cut across the larger stones. Fade a frequency
                // band before it falls below two pixels.
                s.slope+=(pores.yz*.14*m+grit*coarse*890.+dust*micro*.31)*(1.-.52*frost);
                s.tint*=max(.26,1.+powder*micro*.93+dot(grit,float2(620.,320.))*coarse);
                s.slope*=nearMix;
                s.cavity=lerp(1.,s.cavity,nearMix);
                s.tint=lerp(1.,s.tint,nearMix);
                s.rough=lerp(baseRough,s.rough,nearMix);
            }
            s.rough=clamp(s.rough,.21,.94);
            return s;
        }
        float3 kLight(float3 baseColor,KSkin skin,float3 N,float3 V,float3 L,
                      float3 irradiance,float3 direct,float3 emission)
        {
            float3 H=V+L;
            H*=rsqrt(max(1e-7,dot(H,H)));
            float nl=saturate(dot(N,L)),nv=max(.06,dot(N,V));
            float nh=saturate(dot(N,H));
            float a=skin.rough*skin.rough;
            float a2=a*a;
            float denom=1.+(a2-1.)*nh*nh;
            float D=a2/(denom*denom);
            float F=.038+.962*pow(1.-saturate(dot(V,H)),5.);
            float vis=.5/max(.0001,nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
            float3 diffuse=saturate(baseColor*skin.tint)*(1.-F);
            return ((diffuse+D*F*vis)*nl*direct+diffuse*irradiance+emission)*skin.cavity;
        }
        struct KVertex
        {
            float4 vertex:POSITION;
            float3 normal:NORMAL;
            float2 uv:TEXCOORD0;
            float2 boot:TEXCOORD1;
            UNITY_VERTEX_INPUT_INSTANCE_ID
        };
        struct KFrag
        {
            float4 pos:SV_POSITION;
            float3 rel:TEXCOORD0;
            float3 normal:TEXCOORD1;
            float4 coords:TEXCOORD2;
            UNITY_FOG_COORDS(3)
            SHADOW_COORDS(4)
            UNITY_VERTEX_OUTPUT_STEREO
        };
        KFrag vert(KVertex v)
        {
            KFrag o;
            UNITY_SETUP_INSTANCE_ID(v);
            UNITY_INITIALIZE_OUTPUT(KFrag,o);
            UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
            o.pos=UnityObjectToClipPos(v.vertex);
            o.normal=UnityObjectToWorldNormal(v.normal);
            o.coords=float4(v.uv,v.boot);
            o.rel=mul(unity_ObjectToWorld,v.vertex).xyz-floor(_WorldSpaceCameraPos);
            UNITY_TRANSFER_FOG(o,o.pos);
            TRANSFER_SHADOW(o);
            return o;
        }
        half4 frag(KFrag i) : SV_Target
        {
            UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
            float3 origin=floor(_WorldSpaceCameraPos);
            float3 dir=(_WorldSpaceCameraPos-origin)-i.rel;
            float dist=max(.0001,length(dir));
            float3 V=dir/dist;
            float3 n=i.normal;
            n=dot(n,n)<1e-7 ? float3(0,1,0):normalize(n);
            if(dot(n,V)<0.)n=-n;
            Input x;
            x.worldNormal=n;
            x.worldPos=origin+i.rel;
            #if defined(KAGAMI_PATH)
                x.uv_Field=i.coords.xy;
                x.uv2_Gravel=i.coords.zw;
            #endif
            SurfaceOutput o;
            surf(x,o);
            float3 L=UnityWorldSpaceLightDir(x.worldPos);
            L*=rsqrt(max(1e-7,dot(L,L)));
            float3 q=abs(n);
            float3 U=q.x>max(q.y,q.z)?float3(0,0,1):float3(1,0,0);
            float3 B=q.y>=max(q.x,q.z)?float3(0,0,1):float3(0,1,0);
            float footprint=max(length(ddx(i.rel)),length(ddy(i.rel)));
            float verge=0.;
            #if defined(KAGAMI_PATH)
                verge=smoothstep(.66,.88,abs(x.uv_Field.x))*smoothstep(.91,1.04,o.Albedo.g/max(.001,o.Albedo.r))*
                    (1.-smoothstep(3400.,3910.,x.worldPos.y+5649.));
            #endif
            KSkin skin=kDetail(origin,i.rel,n,V,L,footprint,dist,U,B,x.worldPos.y+5649.,verge);
            float3 bump=U*skin.slope.x+B*skin.slope.y;
            float3 N=normalize(n+bump-n*dot(bump,n));
            float3 ambient=max(0.,ShadeSH9(float4(N,1)));
            float3 direct=_LightColor0.rgb;
            float3 albedo=o.Albedo,emission=o.Emission;
            #ifdef UNITY_COLORSPACE_GAMMA
                albedo=GammaToLinearSpace(albedo);
                emission=GammaToLinearSpace(emission);
                ambient=GammaToLinearSpace(ambient);
                direct=GammaToLinearSpace(direct);
            #endif
            float ambientSun=distantSun(x.worldPos,L);
            float shade=min(ambientSun,SHADOW_ATTENUATION(i));
            float3 rgb=kLight(albedo,skin,N,V,L,ambient*(.82+.18*ambientSun),
                direct*shade*smoothstep(-.08,.14,dot(n,L)),emission);
            #ifdef UNITY_COLORSPACE_GAMMA
                rgb=LinearToGammaSpace(rgb);
            #endif
            half4 col=half4(rgb,1);
            UNITY_APPLY_FOG(i.fogCoord,col);
            return col;
        }
        ENDCG
        }
        UsePass "Legacy Shaders/VertexLit/SHADOWCASTER"
    }
    FallBack "Diffuse"
}
