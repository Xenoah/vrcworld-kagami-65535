"""Compile M39 HLSL with neutral camera stand-ins. No Unity or device here."""
from pathlib import Path
import tempfile,subprocess
src=(Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Relief.shader').read_text()
body=src[src.index('float4 _Color;'):src.index('ENDCG')]
assert 'ZTest LEqual' in src and 'ZWrite [_Write]' in src
assert 'UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO' in body
assert 'o.position.z=' in body and 'o.position.xy=' not in body
header="""
#define UNITY_VERTEX_INPUT_INSTANCE_ID
#define UNITY_VERTEX_OUTPUT_STEREO
#define UNITY_SETUP_INSTANCE_ID(x)
#define UNITY_INITIALIZE_OUTPUT(t,x) x=(t)0
#define UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(x)
float4x4 UNITY_MATRIX_P;
float4 UnityObjectToClipPos(float4 x){return mul(UNITY_MATRIX_P,x);}
float3 UnityObjectToViewPos(float3 x){return x;}
"""
with tempfile.TemporaryDirectory() as tmp:
    for stage in ('vert','frag'):
        p=Path(tmp)/('Relief.'+stage+'.hlsl')
        p.write_text(header+body)
        out=p.with_suffix('.spv')
        subprocess.run(['glslangValidator','-D','-V','-S',stage,'-e',stage,'-o',out,p],check=True)
        subprocess.run(['spirv-val',out],check=True)
print('PASS relief HLSL vertex + fragment and SPIR-V, neutral test matrices. No Unity shader import or stereo runtime.')
