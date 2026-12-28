"""Translate the production lake function to SPIR-V with Unity constants stubbed.
Optional --draw uses the translated SPIR-V, real generated data and an EGL renderer.
The CP00 and CP04 water passes run the actual lakeColour and fallsColour functions.
The surrounding terrain, boughs, timber and light use simplified preview materials.
This is an offline shader preview, not Unity or a capture of VRChat.
"""
from pathlib import Path
import subprocess as sp,sys,numpy as np
root=Path(__file__).resolve().parents[1]
assets=root/'Unity/Assets/Kagami'
work=root/'work'/'water'
work.mkdir(parents=True,exist_ok=True)
src=(assets/'AlpineWater.shader').read_text()
assert 'UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)' in src
assert 'UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o)' in src
assert 'UNITY_APPLY_FOG' in src and 'GrabPass {' not in src
assert 'float3 eye=_WorldSpaceCameraPos-pier;' in src
# Compile both complete entry points as well, including the separate CP04 path.
compat="""
#define UNITY_VERTEX_INPUT_INSTANCE_ID
#define UNITY_VERTEX_OUTPUT_STEREO
#define UNITY_SETUP_INSTANCE_ID(x)
#define UNITY_INITIALIZE_OUTPUT(t,x) x=(t)0
#define UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(x)
#define UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(x)
#define UNITY_FOG_COORDS(x) float fogCoord:TEXCOORD2;
#define UNITY_TRANSFER_FOG(o,p) o.fogCoord=p.z
#define UNITY_APPLY_FOG(f,c) c.rgb=lerp(c.rgb,float3(.42,.58,.78),saturate(f))
#define UNITY_BRANCH [branch]
float4x4 unity_ObjectToWorld;
float3 _WorldSpaceCameraPos;
float4 _Time;
float4 UnityObjectToClipPos(float4 x){return x;}
float3 UnityObjectToWorldNormal(float3 x){return x;}
float3 LinearToGammaSpace(float3 v){return max(1.055*pow(max(v,0),1/2.4)-.055,0);}
"""
for stage in ('vert','frag'):
    f=work/('full.'+stage+'.hlsl')
    f.write_text(compat+src[src.index('float4 _Color;'):src.index('ENDCG')])
    out=f.with_suffix('.spv')
    sp.run(['glslangValidator','-D','--hlsl-dx9-compatible','-V','-S',stage,'-e',stage,'-o',out,f],check=True)
    sp.run(['spirv-val',out],check=True)
print('PASS full lake and falls HLSL with Unity macro stand-ins')
body=src[src.index('float4 sampleLake'):src.index('half4 frag')]
assert body.count('tex2D(')==6 and body.count('sampleLake(')==3
header="""
#define UNITY_BRANCH [branch]
sampler2D _LakeView:register(s0);
sampler2D _LakeField:register(s1);
static const float4 _Color=float4(.023,.216,.25,1);
static const float _LakeReady=1, _Breeze=1;
float3 LinearToGammaSpace(float3 v){ return max(1.055*pow(max(v,0),1/2.4)-.055,0); }
"""
entry="""
float4 main(float3 p:TEXCOORD0,float3 toEye:TEXCOORD1,float tim:TEXCOORD2):SV_Target {
 return float4(lakeColour(p,toEye,tim),1);
}
"""
for name,gamma in [('gamma',True),('linear',False)]:
    text=('#define UNITY_COLORSPACE_GAMMA 1\n' if gamma else '')+header+body+entry
    f=work/(name+'.frag.hlsl')
    f.write_text(text)
    out=work/(name+'.spv')
    sp.run(['glslangValidator','-D','--hlsl-dx9-compatible','-V','-S','frag','-e','main','-o',out,f],check=True)
    sp.run(['spirv-val',out],check=True)
    dump=sp.check_output(['spirv-dis',out],text=True)
    assert dump.count('OpImageSample')==12
    assert sum('OpImageSampleExplicitLod' in line and ' Lod ' in line for line in dump.splitlines())==4
    print('PASS',name,'8 texture samples + 4 conditional shallow close-up depth taps')
# Exercise the actual CP04 material path as an independent entry point.
fallEntry="""
float4 main(float3 p:TEXCOORD0,float3 normal:TEXCOORD1,float3 tint:TEXCOORD2,float tim:TEXCOORD3):SV_Target {
 return float4(fallsColour(p,normal,tint,tim),1);
}
"""
fallSrc=work/'falls.frag.hlsl'
fallSrc.write_text(header+body+fallEntry)
fallOut=work/'falls.spv'
sp.run(['glslangValidator','-D','--hlsl-dx9-compatible','-V','-S','frag','-e','main','-o',fallOut,fallSrc],check=True)
sp.run(['spirv-val',fallOut],check=True)
assert 'OpImageSample' not in sp.check_output(['spirv-dis',fallOut],text=True)
print('PASS CP04 waterfall, 0 texture samples')
view=np.fromfile(assets/'Editor/LakeView.bytes','u1').reshape(512,2048,4)
field=np.fromfile(assets/'Editor/LakeField.bytes','u1').reshape(512,512,4)
assert .22<np.mean(view[:,:,3]<255)<.57
assert np.max(abs(field[:,:,:2].mean((0,1))-127.5))<.6
assert field[256,256,3]<140 and field[10,256,3]>190
if '--draw' in sys.argv:
    import moderngl as gl
    from PIL import Image
    ctx=gl.create_standalone_context(backend='egl',require=430)
    print(ctx.info['GL_RENDERER'])
    shader=sp.check_output(['spirv-cross',out,'--version','430','--no-es'],text=True)
    (work/'water.frag').write_text(shader)
    from sightlines import scene,stations,local
    import math
    w,h=1600,900
    cam="""
    uniform vec3 eye,rightAxis,upAxis,forward;
    uniform float focal;
    vec4 project(vec3 v) {
        vec3 d=v-eye;
        float z=dot(d,forward);
        return vec4(dot(d,rightAxis)*focal*.5625,dot(d,upAxis)*focal,z*1.000011-.14,z);
    }
    """
    vs='#version 430\n'+cam+"""
    in vec3 position;
    layout(location=0) out vec3 p;
    layout(location=1) out vec3 toEye;
    layout(location=2) out float tim;
    uniform float seconds;
    void main(){
        p=position;tim=seconds;toEye=eye-p;gl_Position=project(p);
    }
    """
    water=ctx.program(vertex_shader=vs,fragment_shader=shader)
    cascade=ctx.program(vertex_shader='#version 430\n'+cam+"""
    in vec3 position,normal,tint;
    layout(location=0) out vec3 p;
    layout(location=1) out vec3 n;
    layout(location=2) out vec3 colour;
    layout(location=3) out float tim;
    uniform float seconds;
    uniform vec3 fallOrigin;
    void main(){
        p=position-fallOrigin;n=normal;colour=tint;
        tim=seconds;gl_Position=project(position);
    }
    """,fragment_shader=sp.check_output(['spirv-cross',fallOut,'--version','430','--no-es'],text=True))
    base=ctx.program(vertex_shader='#version 430\n'+cam+"""
    in vec3 position;
    in vec3 color,material;
    out vec3 lit,world,attr;
    void main(){
        world=position;lit=color;attr=material;gl_Position=project(position);
    }
    """,fragment_shader="""#version 430
    in vec3 lit,world,attr;
    layout(binding=2) uniform sampler2D bough;
    layout(binding=3) uniform sampler2D strata;
    uniform vec3 eye;
    out vec4 result;
    void main(){
        float d=distance(world,eye);
        vec3 colour=lit;
        if(attr.z<.5){
            // Match the folded branch and cutout in Bough.shader.
            vec2 uv=attr.xy;
            uv.x=.5+(uv.x-.5)/(.08+.92*uv.y);
            vec4 leaf=texture(bough,uv);
            if(leaf.a<.4)discard;
            colour=mix(lit*(.58+1.16*leaf.r+leaf.b*vec3(.48,.35,.12)),vec3(.082,.041,.021),leaf.g);
        }else if(attr.z<1.5){
            // Fibre direction follows the pier timbers. This preview does
            // not load Unity's full lighting or material pipeline.
            vec2 grain=vec2(world.x+.6*world.z,world.y+world.z);
            float ring=texture(strata,grain*vec2(.44,.65)).r;
            float fine=texture(strata,grain*vec2(.26,4.9)+vec2(.04,.07)*ring).g;
            float wave=sin(108.*grain.y+ring*4.1+fine*2.);
            colour*=.52+.37*ring+.58*fine+.053*wave;
        }else if(attr.z<2.5){
            // Broad strata, fine veins, lichen and a dark wet margin.
            vec3 p=world*(attr.x>.5?1.72:.082);
            vec2 uv=p.xz+vec2(.191,-.294)*p.y;
            vec4 broad=texture(strata,uv*.039);
            vec4 grain=texture(strata,mat2(.72,.69,-.69,.72)*uv*.226);
            float vein=texture(strata,vec2(.062*(p.x+p.z),.147*p.y+.03*broad.r)).b;
            float rim=smoothstep(.56,.66,vein+.16*(grain.r-.5));
            float dry=smoothstep(.06,.76,world.y+.32*(grain.r-.5)+.21*(broad.r-.5));
            float growth=smoothstep(.4,.67,.62*broad.a+.29*grain.a+.09*grain.g);
            colour=mix(colour,colour*vec3(1.78,1.69,.63),.84*growth*dry*smoothstep(.39,.87,attr.y));
            colour*=(.41+.59*dry)*(.23+.62*broad.r+.44*grain.g+.43*rim);
        }
        result=vec4(mix(colour,vec3(.48,.61,.78),1-exp(-d/5700)),1);
    }
    """)
    sky=ctx.program(vertex_shader="""#version 430
    out vec2 uv;
    void main(){
      uv=vec2(gl_VertexID==1?3:-1,gl_VertexID==2?3:-1);
      gl_Position=vec4(uv,.999999,1);
    }""",fragment_shader="""#version 430
    in vec2 uv;
    uniform vec3 rightAxis,upAxis,forward;
    uniform float focal;
    layout(binding=0) uniform sampler2D env;
    out vec4 result;
    void main(){
        vec3 r=normalize(forward*focal+uv.x*(16./9.)*rightAxis+uv.y*upAxis);
        vec4 p=textureLod(env,vec2(.5+atan(r.x,r.z)*.15915494,clamp(r.y,.004,.996)),0);
        vec3 c=p.a>.998?p.rgb*p.rgb:vec3(.72,.78,.88);
        result=vec4(c+vec3(1,.86,.58)*pow(max(0.,dot(r,vec3(.6275,.57358,-.52654))),980.),1.);
    }""")
    def use(img,slot):
        tex=ctx.texture(img.shape[1::-1],4,img.tobytes())
        tex.build_mipmaps()
        tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
        tex.use(slot)
        return tex
    bough=np.fromfile(assets/'Editor/Bough.bytes','u1').reshape(256,256,4)
    strata=np.fromfile(assets/'Editor/Strata.bytes','u1').reshape(512,512,4)
    maps=[use(view,0),use(field,1),use(bough,2),use(strata,3)]
    maps[2].repeat_x=maps[2].repeat_y=False
    origin=np.array([-73.06925,-3201.45,-6223.45])
    station=stations[4]
    # Keep the shader in the route's actual station frame after a reroute.
    assert ','.join(f'{v:g}' if v.is_integer() else str(v) for v in station[1:4]) in src
    assert all(('.'+str(v).split('.')[-1]) in src for v in station[5:7])
    cascade['fallOrigin'].value=tuple(station[1:4]-origin)
    batches=[]
    flows=[]
    for tag,v,faces in scene('Park.bytes'):
        v-=origin
        if tag=='Lake':
            waterbuf=ctx.buffer(v[faces].astype('f4').tobytes())
            continue
        if not tag.startswith(('BC_','Pier_','Backbank','Ridge','Foreshore','Horizon','Massif_','Crags','Skirt','Deck_','Falls_','Rotor_')):continue
        if v[:,1].max()<0:continue
        value=tag.split('_')[-1]
        if len(value)!=6:value='71817E'
        albedo=(np.array(list(bytes.fromhex(value)))/255)**2.2
        tri=v[faces]
        keep=tri[:,:,1].max(axis=1)>-.02
        tri=tri[keep]
        a,b,d=tri.transpose(1,0,2)
        n=np.cross(b-a,d-a)
        n/=np.maximum(1.e-5,np.linalg.norm(n,axis=1,keepdims=True))
        if tag.startswith('Falls_') and value in ('87CEDE','9CCFDE','C3EBF5','DAF5FF'):
            tint=np.broadcast_to(albedo,tri.shape)
            flows.append(np.concatenate([tri,n[:,None,:].repeat(3,axis=1),tint],axis=2).astype('f4'))
            continue
        mat=np.full((len(tri)*3,3),3.,dtype='f4')
        if tag.startswith('BC_') and value in ('123737','1F5141','1B4241','336047','284840','426A51','754225','D68A32'):
            mat[:]=np.array([[.5,0,0],[0,1,0],[.5,1,0],[1,1,0]])[faces[keep].flatten()%4]
        elif value in ('884932','955B3D','9B6245','A26B48','AC7953','B27D55','553D32'):
            mat[:,2]=1
        elif value in ('364C44','45584B','4D6150','3F5148','354841','505C52','364143','2A4840') or tag.startswith(('Ridge','Skirt','Backbank','Massif','Crags','Horizon')):
            mat[:,0]=int(tag.startswith(('BC_','Falls_')))
            mat[:,1]=np.repeat(np.abs(n[:,1]),3)
            mat[:,2]=2
        snow=np.clip((a[:,1]-1290)/700,0,.93)*np.clip(n[:,1]*1.2,0,1)
        alb=albedo[None,:]*(1-snow[:,None])+np.array([.83,.90,.96])*snow[:,None]
        light=np.maximum(0,n@[.6275,.5736,-.5265])
        col=alb*(np.array([.33,.41,.52])+light[:,None]*[1.14,.96,.78])
        batches.append(np.concatenate([tri.reshape(-1,3),col.repeat(3,axis=0),mat],axis=1).astype('f4'))
    buf=ctx.buffer(np.concatenate(batches).tobytes())
    geometry=ctx.vertex_array(base,[(buf,'3f 3f 3f','position','color','material')])
    flowbuf=ctx.buffer(np.concatenate(flows).tobytes())
    falls=ctx.vertex_array(cascade,[(flowbuf,'3f 3f 3f','position','normal','tint')])
    plane=ctx.vertex_array(water,[(waterbuf,'3f','position')])
    dome=ctx.vertex_array(sky,[])
    fbo=ctx.framebuffer(ctx.texture((w,h),4,dtype='f4'),ctx.depth_renderbuffer((w,h)))
    fbo.use()
    ctx.enable(gl.DEPTH_TEST)
    def unit(a):return a/np.linalg.norm(a)
    def frame(name,pos,yaw,tilt,fov,tim):
        ang,tilt=np.deg2rad([yaw,tilt])
        f=unit(np.array([np.sin(ang),np.tan(tilt),-np.cos(ang)]))
        right=unit(np.cross([0,1,0],f))
        up=np.cross(f,right)
        for prog in (base,water,sky,cascade):
            if 'eye' in prog:prog['eye'].value=pos
            prog['forward'].value=tuple(f)
            prog['rightAxis'].value=tuple(right)
            prog['upAxis'].value=tuple(up)
            prog['focal'].value=1/math.tan(math.radians(fov*.5))
        cascade['seconds'].value=water['seconds'].value=tim
        fbo.clear(.48,.62,.74,1)
        dome.render(vertices=3)
        geometry.render()
        if pos[1]>250:falls.render()
        else:plane.render()
        frame=np.frombuffer(fbo.read(components=3,dtype='f4'),dtype='f4').reshape(h,w,3)[::-1]
        assert np.isfinite(frame).all()
        pixels=np.rint((np.clip(frame,0,1)**(1/2.2))*255).astype('u1')
        if name:Image.fromarray(pixels).save(work/(name+'.png'))
        return pixels
    a=frame('pier',(0,3.06,1.32),20,-10,52,33)
    b=frame(None,(0,3.06,1.32),20,-10,52,33.5)
    c=frame(None,(.064,3.06,1.32),20,-10,52,33)
    assert np.any(a!=b) and np.any(a!=c)
    print('Changed pixel fractions at 0.50s and 64 mm',*[round((a!=img).any(2).mean(),4) for img in (b,c)])
    frame('dawn',(1,3.07,1.06),49,-23,47,95)
    frame('shore',(-12.2,3.05,1.35),-73,-14,53,32)
    frame('bank',(12.83,3.04,1.17),65,-20,49,18)
    frame('gravel',(3,3.07,1.10),12,-47,46,11)

    # Waterline macro cameras, separate from the standing eye views.
    macroEye=(23.125,.14,-.575)
    macro=frame('sand',macroEye,1,-71,35,14)
    # An otherwise identical SPIR-V pass with the grain contribution zeroed.
    # Verify the textureless detail actually reaches the shore and switches
    # off at the eye height on the pier. Neither saved image is this control.
    refSrc=work/'control.frag.hlsl'
    assert body.count('if(grains>0)')==1
    refSrc.write_text(header+body.replace('if(grains>0)','if(false)')+entry)
    refSpv=work/'control.spv'
    sp.run(['glslangValidator','-D','--hlsl-dx9-compatible','-V','-S','frag','-e','main','-o',refSpv,refSrc],check=True)
    sp.run(['spirv-val',refSpv],check=True)
    waterSaved,planeSaved=water,plane
    water=ctx.program(vertex_shader=vs,fragment_shader=sp.check_output(['spirv-cross',refSpv,'--version','430','--no-es'],text=True))
    plane=ctx.vertex_array(water,[(waterbuf,'3f','position')])
    near=frame(None,macroEye,1,-71,35,14)
    far=frame(None,(0,3.06,1.32),20,-10,52,33)
    plane.release();water.release()
    water,plane=waterSaved,planeSaved
    nearDiff=(np.abs(near.astype(int)-macro)>3).any(2).mean()
    farDiff=(np.abs(far.astype(int)-a)>3).any(2).mean()
    print('Grain A/B >3/255 changed fraction near water and on pier',round(nearDiff,4),round(farDiff,4))
    assert nearDiff>.25 and farDiff<.0001
    frame('pool',(23.125,.145,-.664),-50,-52,35,17)
    frame('shallows',(23.125,.135,-.64),23,-63,23,14)
    # Looking out from the CP04 platform, in its local frame.
    fallEye=tuple(local(4,1.9,1.63,4)-origin)
    yaw=np.rad2deg(np.arctan2(station[6],station[5]))
    first=frame('falls',fallEye,yaw-5,17,63,17.2)
    second=frame(None,fallEye,yaw-5,17,63,17.35)
    fraction=(first!=second).any(2).mean()
    print('CP04 changed pixel fraction after 150 ms',round(fraction,4))
    assert fraction>.025
    frame('stones',(19.5,.71,-1.91),10,-58,36,14)
    frame('brook',(23,.31,-.953),-75,-37,39,8)
    if '--clip' in sys.argv:
        cmd=['ffmpeg','-y','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','rgb24',
             '-video_size',f'{w}x{h}','-framerate','24','-i','-','-an','-c:v','libx264',
             '-pix_fmt','yuv420p','-threads','3','-crf','16','-movflags','+faststart',work/'Kagami-M41-Lake.mp4']
        with sp.Popen(cmd,stdin=sp.PIPE) as ff:
            for j in range(120):
                if j<48:
                    turn=.5-.5*math.cos(math.pi*j/47)
                    pixels=frame(None,(1+.21*turn,3.07,1.06),49-4*turn,-23+3*turn,47,95+j/24)
                elif j<84:
                    turn=.5-.5*math.cos(math.pi*(j-48)/35)
                    pixels=frame(None,(23.125+.011*turn,.14,-.575),1,-71,35,14+(j-48)/24)
                else:
                    pixels=frame(None,fallEye,yaw-5,17,63,17.2+(j-84)/24)
                ff.stdin.write(pixels.tobytes())
            ff.stdin.close()
            assert ff.wait()==0
