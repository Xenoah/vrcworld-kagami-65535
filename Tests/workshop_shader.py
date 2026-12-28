"""Validate Workshop HLSL with glslang and SPIR-V Tools. --draw also needs
spirv-cross, ModernGL/EGL, NumPy and Pillow. The resulting close-ups show
procedural shader samples under a synthetic light, not Unity or a game capture.
"""
from pathlib import Path
from subprocess import check_output, run
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT/'Unity/Assets/Kagami/Workshop.shader').read_text(encoding='utf-8')
COMPAT = """
#define UNITY_VERTEX_INPUT_INSTANCE_ID
#define UNITY_VERTEX_OUTPUT_STEREO
#define UNITY_SETUP_INSTANCE_ID(v)
#define UNITY_INITIALIZE_OUTPUT(t,o) o=(t)0
#define UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o)
#define UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)
#define UNITY_FOG_COORDS(n) float fogCoord : TEXCOORD4;
#define UNITY_TRANSFER_FOG(o,p) o.fogCoord=p.z
#define UNITY_APPLY_FOG(f,c) c.rgb=lerp(c.rgb,float3(.65,.78,.9),saturate(f))
#define SHADOW_COORDS(n) float4 shadow : TEXCOORD5;
#define TRANSFER_SHADOW(o) o.shadow=o.pos
#define SHADOW_ATTENUATION(i) saturate(i.shadow.w)
#define UNITY_SAMPLE_TEXCUBE_LOD(tex,dir,mip) float4(.5+.3*(dir),mip)
#define UNITY_BRANCH [branch]
float4x4 unity_ObjectToWorld, unity_WorldToObject;
float4 _LightColor0, unity_SpecCube0_HDR;
float3 _WorldSpaceCameraPos;
float4 UnityObjectToClipPos(float4 p) {return mul(unity_ObjectToWorld,p);}
float3 UnityObjectToWorldNormal(float3 n) {return normalize(mul(n,(float3x3)unity_WorldToObject));}
float3 UnityWorldSpaceLightDir(float3 p) {return float3(.2,.7,.1);}
float3 DecodeHDR(float4 p,float4 hdr) {return p.rgb*hdr.x;}
float3 ShadeSH9(float4 n) {return .4+.17*n.xyz;}
float3 GammaToLinearSpace(float3 x) {return pow(max(0,x),2.2);}
float3 LinearToGammaSpace(float3 x) {return pow(max(0,x),1./2.2);}
"""
# Positions are in metres. Anchors differ by 8 m, like two eyes straddling
# a grid cell. The same sample is evaluated with unchanged object coordinates.
SWATCH = """
float4 main(float2 uv:TEXCOORD0,float mode:TEXCOORD1):SV_Target
{
    float id=min(4.,floor(uv.x*5.));
    float2 patchUV=float2(frac(uv.x*5.),uv.y)-.5;
    float width=mode==0 ? .18 : (mode==7 ? 30. : .045);
    float3 p=float3(patchUV*float2(width,.75*width)+float2(.107,.947),.523);
    float3 origin=float3(-72,-3200,-6224);
    if (mode==3) {
        p+=float3(8,-8,8);
        origin-=float3(8,-8,8);
    }
    if (mode==5) {p=p.xzy;origin=origin.xzy;}
    if (mode==6) {p=p.zyx;origin=origin.zyx;}
    float3 det=surfaceDetail(p,origin,mode==2 ? 30. : .19,id);
    if (mode>=2 && mode!=4) return float4(det.x,det.y*1000,det.z,1);
    float3 color=float3(.143,.215,.243);
    float metal=0, gloss=.35;
    if (id==1) {color=float3(.32,.122,.057);gloss=.31;}
    if (id==2) {color=float3(.62,.73,.78);gloss=.62;metal=.8;}
    if (id==3) {color=float3(.99,.144,.013);gloss=.18;}
    if (id==4) {color=float3(.022,.042,.056);gloss=.26;}
    float3 toEye=float3(-patchUV*float2(width,.75*width),.90*width);
    float3 N=reliefNormal(float3(0,0,mode==4 ? 0 : 1),toEye,det.y);
    float3 V=normalize(toEye), L=normalize(float3(-.38,.58,.67));
    float3 R=reflect(-V,N);
    float3 env=lerp(float3(.08,.05,.033),float3(.49,.66,.82),smoothstep(-.24,.26,R.y));
    float3 lit=shadeFinish(N,V,L,saturate(color*det.x),metal,clamp(1-gloss-det.z,.19,1),
                           float3(1.24,1.13,.96),float3(.24,.30,.39),env);
    return float4(lit,1);
}
"""
VERTEX = """#version 430
layout(location=0) out vec2 uv;
layout(location=1) out float mode;
uniform float testMode;
void main() {
    uv=vec2(gl_VertexID==1?2.:0.,gl_VertexID==2?2.:0.);
    mode=testMode;
    gl_Position=vec4(2.*uv-1.,0.,1.);
}
"""


def validate(folder, name, src, stage='frag', entry='main'):
    path = folder/(name+'.hlsl')
    out = path.with_suffix('.spv')
    path.write_text(src, encoding='utf-8')
    run(['glslangValidator', '-D', '-V', '-S', stage, '-e', entry, '-o', out, path], check=True)
    run(['spirv-val', out], check=True)
    return out


def render(spirv):
    import moderngl as gl
    import numpy as np
    from PIL import Image
    ctx = gl.create_standalone_context(require=430, backend='egl')
    print('Offscreen renderer:', ctx.info['GL_RENDERER'])
    frag = check_output(['spirv-cross', spirv, '--version', '430', '--no-es'], text=True)
    program = ctx.program(vertex_shader=VERTEX, fragment_shader=frag)
    quad = ctx.vertex_array(program, [])
    width, height = 2000, 300
    fbo = ctx.framebuffer([ctx.texture((width, height), 4, dtype='f4')])
    fbo.use()

    def frame(mode):
        program['testMode'].value = float(mode)
        quad.render(vertices=3)
        out = np.frombuffer(fbo.read(components=3, dtype='f4'), 'f4').reshape(height, width, 3)[::-1]
        assert np.isfinite(out).all()
        return out

    wide, close = frame(0), frame(1)
    assert np.min(close) >= 0
    assert np.max(np.abs(frame(4)-close)) < 1.e-4, 'missing normals'
    assert np.max(np.abs(frame(2)-[1., 0., 0.])) == 0, 'distance cutoff'
    assert np.max(np.abs(frame(7)-[1., 0., 0.])) == 0, 'spatial cutoff'
    adjacent, top, side = frame(3), frame(5), frame(6)
    assert np.max(np.abs(top-side)) < 1.e-4, 'inconsistent face projection'
    for index, (shift, ref) in enumerate(zip(np.split(adjacent, 5, axis=1), np.split(top, 5, axis=1))):
        error = np.abs(shift-ref)
        std = ref.std(axis=(0, 1), dtype='f8')
        assert np.max(error.mean(axis=(0, 1))) < .001, 'pattern shifted at tile edge'
        assert std[0] > .01 and std[1] > .005, 'no variation in gain or relief'
        print('finish', index, 'gain SD %.4f, relief SD %.4f mm, max tile MAE %.6f'
              % (std[0], std[1], error.mean(axis=(0, 1)).max()))
    # A top and bottom crop of the same surface, 18 cm and 4.5 cm wide.
    gap = np.full((6, width, 3), .016)
    pixels = np.concatenate((wide, gap, close))
    # Shoulder only for the contact sheet so metal highlights retain detail.
    pixels = np.where(pixels < .75, pixels, .75+.25*(1-np.exp(-4*(pixels-.75))))
    pixels[:, 398::400] = .016
    pixels[:, 399::400] = .016
    out = ROOT/'work/workshop/swatches.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.rint(255*np.clip(pixels, 0, 1)**(1/2.2)).astype('u1')).save(out)
    print('PASS near/far, three projections, absent normals and 8 m rebase near 6.2 km:', out)


def main():
    for token in ['UNITY_SETUP_INSTANCE_ID(v)', 'UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o)',
                  'UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)', 'UNITY_APPLY_FOG',
                  'TRANSFER_SHADOW(o)', 'SHADOW_ATTENUATION(i)', 'UNITY_SAMPLE_TEXCUBE_LOD']:
        assert token in SOURCE, token
    body = SOURCE[SOURCE.index('float4 _Color;'):SOURCE.index('ENDCG')]
    detail = body[body.index('float4 gridHash'):body.index('half4 frag')]
    assert all(token not in detail for token in ['_WorldSpaceCameraPos', '_Time', 'tex2D', 'sampler'])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        validate(folder, 'workshop.vert', COMPAT+body, 'vert', 'vert')
        for space in ['linear', 'gamma']:
            flag = '#define UNITY_COLORSPACE_GAMMA 1\n' if space == 'gamma' else ''
            validate(folder, space+'.frag', flag+COMPAT+body, 'frag', 'frag')
        swatch = validate(folder, 'swatches', '#define UNITY_BRANCH [branch]\n'+detail+SWATCH)
        print('PASS Workshop vertex, linear/gamma fragments and swatch HLSL/SPIR-V with Unity stand-ins')
        if '--draw' in sys.argv:
            render(swatch)


if __name__ == '__main__':
    main()
