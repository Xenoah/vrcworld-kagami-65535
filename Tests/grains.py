"""Compile both Landscape entries for each surface. Optional --draw uses the
same fragment entry, real packed assets, a plane and a fixed test light on EGL.
Unity includes, fog, shadow maps and headset macros are stand-ins.
"""
from pathlib import Path
import subprocess as sp,sys
root=Path(__file__).resolve().parents[1]
assets=root/'Unity/Assets/Kagami'
out=root/'work/grains'
out.mkdir(exist_ok=True,parents=True)
shader=(assets/'Landscape.shader').read_text()
for mark in ['UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o)','UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)',
             'SHADOW_ATTENUATION(i)','UNITY_APPLY_FOG','[loop] for(int i=-1;i<=1;i++)',
             'floor(_WorldSpaceCameraPos)','UNITY_BRANCH if(micro','UNITY_BRANCH if(pebble']:
    assert mark in shader
body=shader[shader.index('sampler2D _Field;'):shader.index('ENDCG')]
compat="""
#define fixed4 float4
#define UNITY_VERTEX_INPUT_INSTANCE_ID
#define UNITY_VERTEX_OUTPUT_STEREO
#define UNITY_SETUP_INSTANCE_ID(v)
#define UNITY_INITIALIZE_OUTPUT(t,o) o=(t)0
#define UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o)
#define UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)
#define UNITY_FOG_COORDS(idx) float fogCoord:TEXCOORD3;
#define SHADOW_COORDS(idx) float shadow:TEXCOORD4;
#define UNITY_TRANSFER_FOG(o,p) o.fogCoord=p.z
#define TRANSFER_SHADOW(o) o.shadow=1.
#define SHADOW_ATTENUATION(i) i.shadow
#define UNITY_APPLY_FOG(f,col) col.rgb=lerp(col.rgb,float3(.45,.61,.72),saturate(f))
#define UNITY_BRANCH [branch]
float4x4 unity_ObjectToWorld;
float4 UnityObjectToClipPos(float4 v){return v;}
float3 UnityObjectToWorldNormal(float3 n){return n;}
float3 GammaToLinearSpace(float3 x){return pow(max(x,0.),2.2);}
float3 LinearToGammaSpace(float3 x){return max(1.055*pow(max(x,0.),1./2.4)-.055,0.);}
struct SurfaceOutput { half3 Albedo; half3 Emission; half Alpha; };
"""
def compile_pass(name,source,stage,entry):
    path=out/(name+'.hlsl')
    binary=out/(name+'.spv')
    path.write_text(source)
    result=sp.run(['glslangValidator','-D','--hlsl-dx9-compatible','--auto-map-bindings','-V',
                   '-S',stage,'-e',entry,'-o',binary,path],capture_output=True)
    if result.returncode:raise RuntimeError(result.stdout.decode()+result.stderr.decode())
    sp.run(['spirv-val',binary],check=True)
    return binary
for mode in ('base','path','shore','firn'):
    for gamma in (False,True):
        prefix=('#define UNITY_COLORSPACE_GAMMA 1\n' if gamma else '')+'#define KAGAMI_'+mode.upper()+' 1\n'
        for stage in ('vert','frag'):
            binary=compile_pass(mode+str(int(gamma))+stage,prefix+compat+"""
                float3 _WorldSpaceCameraPos,_LightColor0,_Sun,_Ambient;
                float3 UnityWorldSpaceLightDir(float3 x){return _Sun;}
                float3 ShadeSH9(float4 n){return _Ambient;}
                """+body,stage,stage)
            if stage=='frag':
                dump=sp.check_output(['spirv-dis',binary],text=True)
                assert dump.count('OpImageSample')==(5 if mode=='path' else 4)
                assert 'OpDPdx' in dump and 'OpDPdy' in dump and 'OpLoopMerge' in dump
print('PASS 16 Landscape stage/variant combinations. 4 or 5 texture reads including static mountain shade. Unity includes stubbed.')
if '--draw' not in sys.argv:sys.exit(0)
import numpy as np,moderngl as gl
from PIL import Image
ctx=gl.create_standalone_context(backend='egl',require=430)
print(ctx.info['GL_RENDERER'])
vs="""#version 430
uniform vec3 camera,lighting;
uniform float seed,relief,angle,zoom,anchor;
uniform vec2 extent;
layout(location=0) out vec3 loc;
layout(location=1) out vec3 cam;
layout(location=2) out vec3 sun;
layout(location=3) out float salt;
layout(location=4) out float strength;
void main() {
    vec2 xy=vec2(float(gl_VertexID&1),float(gl_VertexID>>1))*2.-1.;
    vec3 ray=vec3(xy.x*extent.x/extent.y*zoom,-sin(angle)+xy.y*zoom*cos(angle),cos(angle)+xy.y*zoom*sin(angle));
    float range=-fract(camera.y)/ray.y;
    gl_Position=vec4(xy*range,0.,range);
    loc=fract(camera)+ray*range;
    cam=camera;loc.x+=anchor;sun=lighting;salt=seed;strength=relief+10.*anchor;
}
"""
def shader_for(mode):
    test=body.replace('floor(_WorldSpaceCameraPos)','(floor(_WorldSpaceCameraPos)-float3(_testAnchor,0,0))')
    test=test.replace('float _DawnWeight;', 'static const float _DawnWeight=0.;')
    test=test.replace('fixed4 _Color;', 'static const float4 _Color=float4(.21,.32,.37,1.);')
    test=test.replace('float _Scale;', 'static const float _Scale=.073;')
    test=test.replace('half _Ice, _Alpine, _Stone;',
        'static const float _Ice=%d., _Alpine=%d., _Stone=0.;'%(mode=='firn',mode=='path'))
    test=test.replace('float _MicroRelief, _MineralSeed;', 'static float _MicroRelief, _MineralSeed;')
    binary=compile_pass('test'+mode,'#define KAGAMI_'+mode.upper()+' 1\n'+compat+"""
        static float _testAnchor;static float3 _WorldSpaceCameraPos,_Sun;
        static const float3 _LightColor0=float3(1.57,1.26,.94);
        float3 UnityWorldSpaceLightDir(float3 x){return _Sun;}
        float3 ShadeSH9(float4 n){return float3(.24,.32,.43)*(.47+.53*max(0.,n.y));}
    """+test+"""
        float4 main(float3 loc:TEXCOORD0,float3 cam:TEXCOORD1,float3 sun:TEXCOORD2,
                    float salt:TEXCOORD3,float amount:TEXCOORD4):SV_Target
        {
            _WorldSpaceCameraPos=cam;
            _Sun=sun; _MineralSeed=round(salt); _MicroRelief=amount;
            KFrag i=(KFrag)0; i.normal=float3(0,1,0); i.rel=loc; _testAnchor=round(amount/10.); _MicroRelief-=10.*_testAnchor;
            i.coords=float4(.16,.96,0,0); i.shadow=1.;
            return frag(i);
        }
    """,'frag','main')
    glsl=sp.check_output(['spirv-cross',binary,'--version','430','--no-es'],text=True)
    program=ctx.program(vertex_shader=vs,fragment_shader=glsl)
    program['_Field'].value=0
    if mode=='path':program['_Gravel'].value=1
    return program,ctx.vertex_array(program,[])
def upload(pixels):
    tex=ctx.texture((512,512),4,pixels.tobytes())
    tex.build_mipmaps()
    tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
    return tex
def read(name):return np.fromfile(assets/('Editor/'+name+'.bytes'),'u1').reshape(512,512,-1)
field=read('Strata')
gravel=field.copy()
gravel[:,:,1:3]=read('Gravel')
textures=[upload(x) for x in [field,gravel,read('Firn')]]
programs={k:shader_for(k) for k in ['path','firn','shore']}
def render(name=None,mode='path',eye=(-73.064,-3199.946,-6214.991),sun=(-.8,.43,.66),
           anchor=0,angle=.58,zoom=.242,seed=6553,relief=1,size=(480,270)):
    program,vao=programs[mode]
    fbo=ctx.simple_framebuffer(size,components=4,dtype='f4')
    fbo.use()
    textures[2 if mode=='firn' else 0].use(0)
    textures[1].use(1)
    for key,val in dict(anchor=anchor,extent=size,lighting=sun,seed=seed,relief=relief,angle=angle,zoom=zoom,camera=eye).items():
        program[key].value=val
    vao.render(mode=gl.TRIANGLE_STRIP,vertices=4)
    data=np.frombuffer(fbo.read(components=3,dtype='f4'),np.float32).reshape(size[1],size[0],3)[::-1]
    fbo.release()
    assert np.isfinite(data).all() and data.min()>=0 and data.max()<200
    if name:
        srgb=np.clip(1.055*data**(1/2.4)-.055,0,1)
        Image.fromarray(np.round(255*srgb).astype('u1')).save(out/(name+'.png'))
    return data
a=render()
assert np.array_equal(a,render())
b=render(seed=36700)
c=render(relief=0)
assert np.mean(abs(a-b))>.01 and np.mean(abs(a-c))>.01
print('PASS repeatable frame, seed and relief deltas',np.mean(abs(a-b)),np.mean(abs(a-c)))
size=(1600,900)
# Cross a negative integer boundary with a fixed world sample point by
# shifting the camera anchor one metre, not the lens or the fitted plane.
# Check lateral movement separately from identical render tests.
d=render(eye=(-73.061,-3199.946,-6214.991))
assert np.mean(abs(d-a))>.01
pattern=[]
for offset in (0,1):
    img=render(anchor=offset)
    pattern.append(img)
delta=np.mean(abs(pattern[0]-pattern[1]))
assert delta<.001,delta
print('PASS metre shift at 6.2 km, mean absolute error',delta)
render('sand',size=size)
render('grit',eye=(-73.097,-3199.852,-6215.031),size=size,angle=.47,zoom=.32)
render('shore',mode='shore',eye=(-80.05,-3200.91,-6199.88),size=size,angle=.57,zoom=.30)
render('firn',mode='firn',eye=(1464.132,-1278.936,97.55),size=size,angle=.49,zoom=.28)
print('PASS EGL Landscape test swatches rendered. No Unity or VRChat runtime.')

# Project the actual paired trail mesh from Park.bytes, including its grade,
# crossfall, UV stream and per-vertex averaged normals. The camera stays within
# the tread. This intentionally does not draw any other scene meshes.
from sightlines import scene
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True).clip(1.e-9)
trailvs="""#version 430
uniform vec3 eye,rightAxis,upAxis,forward;
uniform float zoom,amount;
in vec3 worldPosition,worldNormal;
in vec4 profile;
layout(location=0) out vec3 loc;
layout(location=1) out vec3 cam;
layout(location=2) out vec3 sun;
layout(location=3) out float salt;
layout(location=4) out float strength;
layout(location=5) out vec3 face;
layout(location=6) out vec4 tread;
void main(){
    loc=worldPosition-floor(eye);
    vec3 delta=loc-fract(eye);
    float z=dot(delta,forward);
    gl_Position=vec4(dot(delta,rightAxis)*.5625/zoom,dot(delta,upAxis)/zoom,z*1.001-.04,z);
    cam=eye;sun=vec3(.6275,.57358,-.52654);salt=6553.;strength=amount;
    face=worldNormal;tread=profile;
}
"""
source=(out/'testpath.hlsl').read_text().replace('float amount:TEXCOORD4)',
    'float amount:TEXCOORD4,float3 face:TEXCOORD5,float4 trail:TEXCOORD6)')
source=source.replace('i.normal=float3(0,1,0);','i.normal=face;').replace('i.coords=float4(.16,.96,0,0);','i.coords=trail;')
binary=compile_pass('deck',source,'frag','main')
prog=ctx.program(vertex_shader=trailvs,fragment_shader=sp.check_output(
    ['spirv-cross',binary,'--version','430','--no-es'],text=True))
prog['_Field'].value=0
prog['_Gravel'].value=1
textures[0].use(0)
textures[1].use(1)
def mesh(cp):
    p,t=next((p,t) for n,p,t in scene('Park.bytes') if n=='Deck_%02d'%cp)
    n=np.zeros_like(p)
    a,b,c=p[t].transpose(1,0,2)
    for col in t.T:np.add.at(n,col,np.cross(b-a,c-a))
    n=unit(n)
    pairs=p.reshape(-1,2,3)
    width=.5*np.linalg.norm(pairs[:,0]-pairs[:,1],axis=1)
    u=np.clip((width-2.7)/1.9,0,1)
    wear=.76+.24*u*u*(3-2*u)
    uv=np.zeros((len(p),4))
    uv[:,0]=np.tile([-1,1],len(width))
    uv[:,1]=np.repeat(wear,2)
    if cp in (27,28):
        j=np.arange(len(width))
        offset=.208*np.sin(j*.124+cp)+.102*np.sin(j*.316)
        uv[:,2]=uv[:,0]*np.repeat(width,2)-np.repeat(offset,2)
        uv[:,3]=np.repeat(j*3.96+.46*np.sin(j*.33)+.28*np.sin(j*.074+cp),2)
    buf=ctx.buffer(np.hstack([p,n,uv]).astype('f4').tobytes())
    idx=ctx.buffer(t.astype('u4').tobytes())
    vao=ctx.vertex_array(prog,[(buf,'3f 3f 4f','worldPosition','worldNormal','profile')],idx)
    center=pairs.mean(axis=1)
    return vao,center[150],unit(center[151]-center[149]),unit(pairs[150,1]-pairs[150,0])
meshes={cp:mesh(cp) for cp in [1,8,27]}
def deck(cp,height,lateral=0,tilt=.69,zoom=.31,amount=1.,size=(1600,900)):
    vao,mid,along,right=meshes[cp]
    n=unit(np.cross(along,right))
    assert n[1]>.85
    eye=mid+right*lateral+height*n
    forward=np.cos(tilt)*along-np.sin(tilt)*n
    up=unit(np.cross(forward,right))
    for key,val in dict(eye=tuple(eye),rightAxis=tuple(right),upAxis=tuple(up),forward=tuple(forward),
                        zoom=zoom,amount=amount).items():prog[key].value=val
    frame=ctx.simple_framebuffer(size,components=4,dtype='f4')
    frame.use()
    frame.clear(0,0,0,0)
    ctx.enable(gl.DEPTH_TEST)
    vao.render()
    data=np.frombuffer(frame.read(components=4,dtype='f4'),np.float32).reshape(size[1],size[0],4)[::-1]
    frame.release()
    assert np.isfinite(data).all() and data[:,:,3].min()>.99,(cp,np.isfinite(data).all(),data[:,:,3].mean())
    srgb=np.clip(1.055*data[:,:,:3]**(1/2.4)-.055,0,1)
    return Image.fromarray(np.round(255*srgb).astype('u1'))
for label,cp,height in [('CP01',1,.09),('CP08',8,.19),('CP27',27,1.62)]:
    deck(cp,height,tilt=1.04 if cp==27 else .69).save(out/(label+'.png'))
assert not np.array_equal(np.asarray(deck(1,.09,size=(320,180))),
                          np.asarray(deck(1,.09,amount=0.,size=(320,180))))
print('PASS 3 exported trail meshes. CP01 relief on/off, CP08, CP27 standing. Test lighting only.')
if '--clip' in sys.argv:
    target=out/'Kagami-M41-Trail.mp4'
    size=(1280,720)
    with sp.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-s','1280x720',
                   '-pix_fmt','rgb24','-r','24','-i','-','-an','-pix_fmt','yuv420p','-vcodec','libx264',
                   '-threads','3','-preset','veryfast','-crf','15','-movflags','+faststart',target],stdin=sp.PIPE) as enc:
        for j in range(96):
            t=.5-.5*np.cos(np.pi*j/95.)
            frame=deck(1,.183-.115*t,lateral=.021*t-.011,tilt=.57+.086*t,zoom=.28,size=size)
            enc.stdin.write(frame.tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError('video encode')
    print('PASS four second CP01 macro approach at 24 fps',target.stat().st_size,'bytes')
