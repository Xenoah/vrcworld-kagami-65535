"""Optional HLSL portability check of Landscape's surf function.
Use glslangValidator plus spirv-val and spirv-dis on PATH. Inputs and
Unity's lighting library are stand-ins. This does not run the Unity importer.
"""
from pathlib import Path
import subprocess,tempfile
shader=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Landscape.shader'
src=shader.read_text()
assert 'float above=i.worldPos.y+3201.45' in src and 'o.Albedo=saturate(cover*(.41+.59*dry)*bed)' in src
assert '#pragma shader_feature_local _ KAGAMI_PATH KAGAMI_SHORE KAGAMI_FIRN' in src
assert src.count('CGPROGRAM')==src.count('ENDCG')==1
assert 'half4 chips=tex2D(_Gravel,field*.219);' in src
assert 'abs(i.uv_Field.x-drift)' in src and 'max(.14,patina)' in src
body=src[src.index('sampler2D _Field;'):src.index('// Procedural layer')]
header="""
#define fixed4 float4
float3 _WorldSpaceCameraPos;
struct SurfaceOutput { half3 Albedo; half3 Emission; half Alpha; };
half3 GammaToLinearSpace(half3 value) { return pow(saturate(value),2.2); }
"""
wrapper="""
float4 main(float3 p:TEXCOORD0,float3 n:TEXCOORD1,float2 uv:TEXCOORD2,float2 boot:TEXCOORD3):SV_Target
{
    Input i;
    i.worldPos=p;
    i.worldNormal=n;
    #if defined(KAGAMI_PATH)
        i.uv_Field=uv;
        i.uv2_Gravel=boot;
    #endif
    SurfaceOutput o;
    surf(i,o);
    return float4(o.Albedo+o.Emission,o.Alpha);
}
"""
with tempfile.TemporaryDirectory() as temp:
    code=Path(temp)/'terrain.frag.hlsl'
    binary=Path(temp)/'check.spv'
    code.write_text(header+body+wrapper)
    for gamma in [False,True]:
        for mode in ('base','path','shore','firn'):
            path=mode=='path'
            keywords=(['-DUNITY_COLORSPACE_GAMMA=1'] if gamma else [])+(['-DKAGAMI_PATH=1'] if path else [])
            if mode=='firn':keywords.append('-DKAGAMI_FIRN=1')
            if mode=='shore':keywords.append('-DKAGAMI_SHORE=1')
            test=subprocess.run(['glslangValidator','-D','-S','frag','-e','main','--hlsl-dx9-compatible',
                '--auto-map-bindings','-V',*keywords,'-o',str(binary),str(code)],capture_output=True)
            if test.returncode:raise RuntimeError(test.stdout.decode()+test.stderr.decode())
            subprocess.run(['spirv-val',str(binary)],check=True)
            listing=subprocess.check_output(['spirv-dis',str(binary)]).decode()
            reads=listing.count('OpImageSample')
            assert reads==(4 if path else 3),reads
            print('gamma',gamma,'surface',mode,'texture sample instructions',reads)
assert 'float2 boot=i.uv2_Gravel;' in src and 'float stride=frac(boot.y)-.5;' in src
print('PASS snow impressions use the same four path reads with the secondary UV enabled.')
print('PASS 2 firn variants, three field reads and no extra texture sample instruction.')
print('PASS 2 shore variants using three shared field reads, HLSL and SPIR-V only.')
print('PASS 4 extracted surface-function variants, glslang and SPIR-V validation. No Unity shader import.')
fir=shader.with_name('Bough.shader').read_text()
assert 'alphatest:_Cutoff addshadow' in fir and 'Cull Off' in fir and 'ZWrite On' in fir
assert 'Queue"="AlphaTest' in fir
assert 'uv.x=.5+(uv.x-.5)/(.08+.92*uv.y);' in fir and 'tex2D(_Bough,uv)' in fir
body=fir[fir.index('sampler2D _Bough;'):fir.index('ENDCG')]
wrapper="""
float4 main(float2 uv:TEXCOORD0) : SV_Target
{
    Input i;
    i.uv_Bough=uv;
    SurfaceOutput o;
    surf(i,o);
    clip(o.Alpha-.4);
    return float4(o.Albedo+o.Emission,o.Alpha);
}
"""
with tempfile.TemporaryDirectory() as temp:
    code=Path(temp)/'fir.frag.hlsl'
    binary=Path(temp)/'fir.spv'
    code.write_text(header+body+wrapper)
    for gamma in [False,True]:
        options=['-DUNITY_COLORSPACE_GAMMA=1'] if gamma else []
        test=subprocess.run(['glslangValidator','-D','-S','frag','-e','main','--hlsl-dx9-compatible',
            '--auto-map-bindings','-V',*options,'-o',str(binary),str(code)],capture_output=True)
        if test.returncode:raise RuntimeError(test.stdout.decode()+test.stderr.decode())
        subprocess.run(['spirv-val',str(binary)],check=True)
        listing=subprocess.check_output(['spirv-dis',str(binary)]).decode()
        assert listing.count('OpImageSample')==1 and 'OpKill' in listing
print('PASS 2 bough variants with one texture read each and surrogate alpha test. No shadow pass or GPU test.')
cloud=shader.with_name('Cloud.shader').read_text()
for mark in ('ZTest LEqual','ZWrite Off','Blend SrcAlpha OneMinusSrcAlpha','Cull Off',
             'UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);','UNITY_APPLY_FOG(i.fogCoord,c);'):
    assert mark in cloud
body=cloud[cloud.index('sampler2D _Field;'):cloud.index('half4 frag(')]
wrapper="""
float4 main(float2 uv:TEXCOORD0,float4 scales:TEXCOORD1):SV_Target
{
    return cloudLayer(uv,scales);
}
"""
with tempfile.TemporaryDirectory() as temp:
    code=Path(temp)/'cloud.frag.hlsl'
    binary=Path(temp)/'check.spv'
    code.write_text("half3 LinearToGammaSpace(half3 c){return pow(saturate(c),1.0/2.2);}\n"+body+wrapper)
    for gamma in (False,True):
        options=['-DUNITY_COLORSPACE_GAMMA=1'] if gamma else []
        test=subprocess.run(['glslangValidator','-D','-S','frag','-e','main','--hlsl-dx9-compatible',
            '--auto-map-bindings','-V',*options,'-o',str(binary),str(code)],capture_output=True)
        if test.returncode:raise RuntimeError(test.stdout.decode()+test.stderr.decode())
        subprocess.run(['spirv-val',str(binary)],check=True)
        listing=subprocess.check_output(['spirv-dis',str(binary)]).decode()
        assert listing.count('OpImageSample')==2 and 'OpKill' not in listing
print('PASS 2 cloud fragment variants with two texture reads each. Fog, stereo macros and blending require Unity.')
sedge=shader.with_name('Sedge.shader').read_text()
assert 'alphatest:_Cutoff noforwardadd' in sedge and 'Cull Off' in sedge and 'ZWrite On' in sedge
assert 'Queue"="AlphaTest' in sedge
assert 'tex2D(_Sedge,i.uv_Sedge)' in sedge and 'Range(0,1)) = 0.39' in sedge
body=sedge[sedge.index('sampler2D _Sedge;'):sedge.index('ENDCG')]
wrapper="""
float4 main(float2 uv:TEXCOORD0) : SV_Target
{
    Input i;
    i.uv_Sedge=uv;
    SurfaceOutput o;
    surf(i,o);
    clip(o.Alpha-.39);
    return float4(o.Albedo+o.Emission,o.Alpha);
}
"""
with tempfile.TemporaryDirectory() as temp:
    code=Path(temp)/'sedge.frag.hlsl'
    binary=Path(temp)/'sedge.spv'
    code.write_text(header+body+wrapper)
    for gamma in [False,True]:
        options=['-DUNITY_COLORSPACE_GAMMA=1'] if gamma else []
        test=subprocess.run(['glslangValidator','-D','-S','frag','-e','main','--hlsl-dx9-compatible',
            '--auto-map-bindings','-V',*options,'-o',str(binary),str(code)],capture_output=True)
        if test.returncode:raise RuntimeError(test.stdout.decode()+test.stderr.decode())
        subprocess.run(['spirv-val',str(binary)],check=True)
        listing=subprocess.check_output(['spirv-dis',str(binary)]).decode()
        assert listing.count('OpImageSample')==1 and 'OpKill' in listing
print('PASS 2 sedge variants with one texture read each and surrogate alpha test. No shadow pass or GPU test.')
flurry=shader.with_name('Flurry.shader').read_text()
assert 'ZWrite Off' in flurry and 'Blend SrcAlpha OneMinusSrcAlpha' in flurry
assert 'smoothstep(1.25,3.0,o.pos.w)*(.52*saturate(_Visibility))' in flurry
assert 'UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)' in flurry
header="""
#define fixed4 float4
#define UNITY_VERTEX_INPUT_INSTANCE_ID
#define UNITY_VERTEX_OUTPUT_STEREO
#define UNITY_SETUP_INSTANCE_ID(v)
#define UNITY_INITIALIZE_OUTPUT(t,o) o=(t)0;
#define UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o)
#define UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)
float4 UnityObjectToClipPos(float4 v){return v;}
"""
with tempfile.TemporaryDirectory() as temp:
    code=Path(temp)/'flurry.hlsl'
    code.write_text(header+flurry[flurry.index('half _Visibility;'):flurry.index('ENDCG')])
    binary=code.with_suffix('.spv')
    for stage in ('vert','frag'):
        subprocess.run(['glslangValidator','-D','-S',stage,'-e',stage,'--auto-map-bindings','-V',
                        '-o',str(binary),str(code)],stdout=subprocess.PIPE,check=True)
        subprocess.run(['spirv-val',str(binary)],check=True)
        assert b'OpImageSample' not in subprocess.check_output(['spirv-dis',str(binary)])
print('PASS flurry vertex and fragment HLSL with identity projection and stereo macros stubbed, no texture reads.')
