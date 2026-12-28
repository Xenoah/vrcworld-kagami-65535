"""Compile the four vegetation/weather shaders, including the lighting functions.

--draw also translates the SPIR-V and renders isolated material studies with
the project's atlases and EGL. The probes are composed for inspection: no Unity
scene capture, baked light, VR stereo, or simulation of the player's weather.
"""
from pathlib import Path
import argparse
import math
import re
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT/'Unity/Assets/Kagami'
OUT = ROOT/'work/foliage'
STUB = """
#define fixed4 float4
#define UNITY_VERTEX_INPUT_INSTANCE_ID
#define UNITY_VERTEX_OUTPUT_STEREO
#define UNITY_SETUP_INSTANCE_ID(v)
#define UNITY_INITIALIZE_OUTPUT(t,o) o=(t)0
#define UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o)
#define UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)
#define UNITY_FOG_COORDS(x) float fogCoord:TEXCOORD2;
#define UNITY_TRANSFER_FOG(o,p) o.fogCoord=p.z
#define UNITY_APPLY_FOG(f,c) c.rgb=lerp(c.rgb,float3(.42,.58,.78),saturate(f))
float4x4 unity_ObjectToWorld;
float4 _Time;
float4 UnityObjectToClipPos(float4 v){return v;}
struct SurfaceOutput {
    half3 Albedo,Normal,Emission;
    half Specular,Gloss,Alpha;
};
static const float4 _LightColor0=float4(1.1,.805,.594,1.);
half3 GammaToLinearSpace(half3 v){return pow(max((v+.055)/1.055,0),2.4);}
half3 LinearToGammaSpace(half3 v){return max(1.055*pow(max(v,0),1./2.4)-.055,0);}
"""
WRAPPER = """
float4 main(float2 uv:TEXCOORD0,float3 pointWS:TEXCOORD1,
            float3 normalWS:TEXCOORD2,float3 viewWS:TEXCOORD3):SV_Target {
    Input i;
    i.uv_MATERIAL=uv;
    i.worldPos=pointWS;
    SurfaceOutput o=(SurfaceOutput)0;
    o.Normal=normalize(normalWS);
    surf(i,o);
    clip(o.Alpha-CUTOFF);
    #ifdef UNITY_PASS_SHADOWCASTER
        return 0;
    #else
        half4 direct=LightingMODEL(o,normalize(float3(.628,.574,-.527)),normalize(viewWS),1.);
        return half4(direct.rgb+o.Emission+o.Albedo*half3(.307,.406,.538),o.Alpha);
    #endif
}
"""


def validate(temp, label, src, stage, entry, reads, cutout, gamma, draw):
    code = temp/'material.hlsl'
    binary = temp/'material.spv'
    code.write_text(STUB+src,encoding='utf-8')
    flags = ['-DUNITY_COLORSPACE_GAMMA=1'] if gamma else []
    result = sp.run(['glslangValidator','-D','--hlsl-dx9-compatible','--auto-map-bindings',
                     '-V','-S',stage,'-e',entry,*flags,'-o',binary,code],
                    text=True,capture_output=True)
    if result.returncode:
        raise RuntimeError(label+' '+result.stdout+result.stderr)
    sp.run(['spirv-val',binary],check=True)
    ops = sp.check_output(['spirv-dis',binary],text=True)
    assert ops.count('OpImageSample') == reads, label
    assert ('OpKill' in ops) == cutout, label
    if cutout and 'Forward' in label:
        assert 'OpDPdx' in ops and 'OpDPdy' in ops and ' Sin ' in ops
    assert 'OpLoopMerge' not in ops and 'OpImageWrite' not in ops
    if draw and not gamma and stage == 'frag' and 'Shadow' not in label:
        glsl = sp.check_output(['spirv-cross',binary,'--version','430','--no-es'],text=True)
        (OUT/(label+'.frag')).write_text(glsl)
    print('PASS',label,('gamma' if gamma else 'linear'),stage,reads,'texture reads')


def compile_all(draw):
    with tempfile.TemporaryDirectory() as t:
        for name,reads in [('Bough',1),('Sedge',1),('Cloud',2),('Flurry',0)]:
            text = (ASSETS/(name+'.shader')).read_text(encoding='utf-8')
            assert text.count('CGPROGRAM') == text.count('ENDCG') == 1
            assert 'Cull Off' in text and 'GrabPass' not in text
            src = text.split('CGPROGRAM')[1].split('ENDCG')[0]
            src = re.sub(r'^\s*#(?:include|pragma).*$', '',src,flags=re.M)
            for gamma in (False,True):
                if name in ('Bough','Sedge'):
                    assert 'ZWrite On' in text and 'alphatest:_Cutoff' in text
                    model = re.search(r'#pragma surface surf (\w+) ',text)[1]
                    cutoff = re.search(r'_Cutoff \(.*?= ([.\d]+)',text)[1]
                    wrapper = WRAPPER.replace('MATERIAL',name).replace('MODEL',model).replace('CUTOFF',cutoff)
                    for label,flag in [('Forward','FORWARDBASE'),('ShadowMask','SHADOWCASTER')]:
                        full = '#define UNITY_PASS_'+flag+' 1\n'+src+wrapper
                        validate(Path(t),name+label,full,'frag','main',reads,True,gamma,draw)
                else:
                    assert 'Blend SrcAlpha OneMinusSrcAlpha' in text and 'ZWrite Off' in text
                    assert 'UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o)' in src
                    assert 'UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)' in src
                    for stage in ('vert','frag'):
                        validate(Path(t),name,src,stage,stage,reads if stage=='frag' else 0,False,gamma,draw)
    print('PASS 16 HLSL/SPIR-V stages. Unity headers and pass generation are stand-ins.')


def render():
    """Run the translated fragments on a fixed projection of inspection cards."""
    import moderngl as gl
    import numpy as np
    from PIL import Image

    ctx = gl.create_standalone_context(backend='egl',require=430)
    print('Offscreen renderer:',ctx.info['GL_RENDERER'])
    w,h = 1920,1080
    frame = ctx.simple_framebuffer((w,h),components=4,dtype='f2')
    frame.use()
    prefix = """#version 430
    in vec2 pos;
    in vec2 coord;
    layout(location=0) out vec2 uv;
    """
    plants = """
    layout(location=1) out vec3 world;
    layout(location=2) out vec3 normal;
    layout(location=3) out vec3 view;
    uniform vec3 tilt;
    uniform vec3 anchor;
    void main() {
        gl_Position=vec4(pos,0,1);
        uv=coord;
        world=anchor+vec3(pos.x,pos.y*.56,0.);
        normal=tilt;
        view=vec3(-.56,-.24,1.);
    }
    """
    clouds = """
    layout(location=1) out vec4 scales;
    layout(location=2) out float fog;
    void main() {
        gl_Position=vec4(pos,0,1);
        uv=coord;
        vec2 p=pos*vec2(590.,317.)+vec2(342.,-901.);
        scales=vec4(p*.00052,vec2(.842*p.x-.539*p.y,.539*p.x+.842*p.y)*.00163);
        fog=.07;
    }
    """
    snow = """
    layout(location=1) out float visibility;
    layout(location=2) out vec2 roll;
    void main() {
        gl_Position=vec4(pos,0,1);
        uv=coord;
        visibility=.52;
        float a=dot(pos,vec2(3.2,-2.4));
        roll=vec2(cos(a),sin(a));
    }
    """
    programs = {label:ctx.program(vertex_shader=prefix+vs,fragment_shader=(OUT/(label+'.frag')).read_text(encoding='utf-8'))
                for label,vs in [('Cloud',clouds),('BoughForward',plants),('SedgeForward',plants),('Flurry',snow)]}
    textures = {}
    for atlas,n in [('Bough',256),('Sedge',512),('Strata',512)]:
        data = (ASSETS/'Editor'/(atlas+'.bytes')).read_bytes()
        if atlas == 'Sedge':
            # Unity creates Sedge as sRGB and the other two as linear.
            a = np.frombuffer(data,'u1').reshape(n,n,4).astype('f4')/255.
            a[:,:,:3] = ((a[:,:,:3]+.055)/1.055)**2.4
            tex = ctx.texture((n,n),4,a.tobytes(),dtype='f4')
        else:
            tex = ctx.texture((n,n),4,data)
        tex.repeat_x = tex.repeat_y = atlas=='Strata'
        tex.build_mipmaps()
        tex.filter = (gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
        textures[atlas] = tex
    palette=ctx.buffer(reserve=96)
    palette.bind_to_uniform_block(0)

    def card(label,points,uv):
        verts = np.column_stack([points,uv]).astype('f4')
        vbo = ctx.buffer(verts.tobytes())
        vao = ctx.simple_vertex_array(programs[label],vbo,'pos','coord')
        vao.render(gl.TRIANGLES)
        vao.release()
        vbo.release()

    def pixels():
        a=np.frombuffer(frame.read(components=4,dtype='f4'),dtype='f4').reshape(h,w,4)
        assert np.isfinite(a).all() and a.min()>=0 and a.max()<2.
        return a

    def save(label):
        rgb=pixels()[::-1,:,:3]
        assert rgb.std()>.075 and np.all(np.ptp(rgb,axis=(0,1))>.3)
        srgb=1.055*np.maximum(rgb,0)**(1/2.4)-.055
        out=OUT/(label+'.png')
        Image.fromarray(np.clip(srgb*255+.5,0,255).astype('u1')).save(out)
        print('EGL material probe:',out.relative_to(ROOT))

    # The fixed planes show the three scales of detail without relying on
    # any captured scene colour. Clouds and flakes retain alpha blending.
    quad=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,0.],[1.,1.],[0.,1.]])
    ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
    for name in ('Sedge','Bough'):
        frame.clear(.102,.225,.362,1.)
        ctx.enable(gl.BLEND)
        textures['Strata'].use(0)
        card('Cloud',quad*2-1,.21+quad*.58)
        sky=pixels()
        assert sky[:,:,2].std()>.035 and sky[:,:,3].min()>.74
        ctx.disable(gl.BLEND)
        label=name+'Forward'
        textures[name].use(int(name=='Bough'))
        if name=='Sedge':
            for tile,x,y,width,height in [
                    (1,-1.10,-1.06,1.04,1.44),(2,-.60,-1.055,1.34,1.73),
                    (3,.059,-1.087,1.14,1.83),(0,-1.26,-1.30,1.67,2.64)]:
                programs[label]['tilt'].value=(math.sin(tile*1.45),.16,math.cos(tile*1.45))
                programs[label]['anchor'].value=(120.+tile,-1850.,403.)
                uv=.5*np.array([tile%2,tile//2])+1./1024.+quad*(.5-1./512.)
                card(label,[x,y]+quad*[width,height],uv)
        else:
            # Two faces share the spine as in KagamiVisibility.FoldUV.
            fan=np.array([[.5,0],[0,1],[.5,1],[.5,0],[.5,1],[1,1.]])
            for j,(x,y,angle,length,width,color) in enumerate([
                    (-1.15,1.15,-.16,1.54,.91,'1B4241'),(-1.1,1.3,-.94,1.38,.81,'284840'),
                    (1.27,1.12,-2.11,.84,.78,'336047'),(-1.11,.92,-.47,1.52,.94,'426A51')]):
                rgb=np.array(list(bytes.fromhex(color)))/255.
                palette.write(np.array([*((rgb+.055)/1.055)**2.4,1.],dtype='f4').tobytes(),offset=80)
                programs[label]['anchor'].value=(81.+j,-3198.,37.)
                u,v=math.cos(angle),math.sin(angle)
                xy=np.array([x,y])+np.outer(fan[:,1],[u,v*w/h])*length+np.outer(fan[:,0]-.5,[-v,u*w/h])*width
                for side,sgn in [(slice(3),1),(slice(3,6),-1)]:
                    programs[label]['tilt'].value=(.42*sgn,.72,.62)
                    card(label,xy[side],fan[side])
        occupied=np.any(np.abs(sky-pixels())>.01,axis=2).mean()
        assert .12<occupied<.92,occupied
        if name=='Bough':
            ctx.enable(gl.BLEND)
            rng=np.random.default_rng(65535)
            radii=rng.uniform(.0015,.010,(140,1,1))
            centres=rng.uniform(-1.,1.,(140,1,2))
            points=centres+(quad*2-1)*radii*[1,w/h]
            before=pixels()
            card('Flurry',points.reshape(-1,2),np.tile(quad*2-1,(140,1)))
            assert np.count_nonzero(np.abs(before-pixels())>.01)>1000
        print(name,'covered pixels %.2f%%'%(occupied*100.))
        save(name)
    ctx.release()


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--draw',action='store_true')
    draw = args.parse_args().draw
    if draw:
        OUT.mkdir(parents=True,exist_ok=True)
    compile_all(draw)
    if draw:
        render()
