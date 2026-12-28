"""Offline test for M43. Exercise the actual editor planting against Park.bytes.
Needs Mono, numpy, scipy, glslangValidator, spirv-val, spirv-dis. Shading
includes use stand-ins. Unity shadow and stereo variants need the Editor.
"""
from pathlib import Path
import os, re, struct, subprocess as sp, tempfile
import numpy as np
from scipy.spatial import cKDTree
from sightlines import scene,folder

TESTS=Path(__file__).resolve().parent
ROOT=TESTS.parent
HEADER="""
#define UNITY_VERTEX_INPUT_INSTANCE_ID
#define UNITY_VERTEX_OUTPUT_STEREO
#define UNITY_SETUP_INSTANCE_ID(v)
#define UNITY_INITIALIZE_OUTPUT(T,x) x=(T)0
#define UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o)
#define UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)
#define UNITY_FOG_COORDS(n) float fogCoord:TEXCOORD4;
#define UNITY_TRANSFER_FOG(o,p) o.fogCoord=p.z
#define UNITY_APPLY_FOG(f,c) c.rgb*=1.-saturate(f)
#define SHADOW_COORDS(n) float shadow:TEXCOORD5;
#define TRANSFER_SHADOW(o) o.shadow=o.pos.z
#define SHADOW_ATTENUATION(i) saturate(i.shadow)
#define V2F_SHADOW_CASTER float4 pos:SV_POSITION
#define TRANSFER_SHADOW_CASTER_NORMALOFFSET(o) o.pos=UnityObjectToClipPos(v.vertex);
#define SHADOW_CASTER_FRAGMENT(i) return i.pos.zzzz;
#define UNITY_BRANCH [branch]
float4x4 unity_WorldToObject,unity_ObjectToWorld;
float4 _Time,_LightColor0;
float3 _WorldSpaceCameraPos;
float4 UnityObjectToClipPos(float4 p){return p;}
float3 UnityObjectToWorldNormal(float3 n){return n;}
float3 UnityWorldSpaceLightDir(float3 p){return float3(.63,.58,-.52);}
float3 GammaToLinearSpace(float3 c){return pow(saturate(c),2.2);}
float3 LinearToGammaSpace(float3 c){return pow(saturate(c),1./2.2);}
float3 ShadeSH9(float4 n){return .5+.23*n.y;}
"""

def shaders(work):
    src=(folder.parent/'Meadow.shader').read_text(encoding='utf8')
    assert src.count('Bend(v);')==2 and 'SHADOW_ATTENUATION(i)' in src
    assert src.count('UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i)')==2
    shared,lit,shadow=re.findall(r'CG(?:INCLUDE|PROGRAM)(.*?)ENDCG',src,re.S)
    path=work/'meadow.hlsl'
    out=work/'meadow.spv'
    for code,entry,stage in [(lit,'vert','vert'),(lit,'frag','frag'),
                             (shadow,'castVert','vert'),(shadow,'castFrag','frag')]:
        path.write_text(HEADER+re.sub(r'^\s*#(?:pragma|include).*','',shared+code,flags=re.M),encoding='utf8')
        for gamma in (True,False):
            args=['-DUNITY_COLORSPACE_GAMMA=1'] if gamma else []
            p=sp.run(['glslangValidator','-D','-V','-S',stage,'-e',entry,*args,'-o',out,path],
                     capture_output=True,text=True)
            if p.returncode:raise RuntimeError(p.stdout+p.stderr)
            sp.run(['spirv-val',out],check=True)
            dis=sp.check_output(['spirv-dis',out],text=True)
            assert 'OpImageSample' not in dis and 'OpLoopMerge' not in dis
            if stage=='vert':assert dis.count(' Sin ')>=3
    print('PASS 8 HLSL/SPIR-V variants, no texture reads. Forward and shadow use common wind.')

def heights(pts,faces):
    # Independent XZ barycentric query on the actual bank triangles.
    faces=faces[np.max(faces[:,:,3],axis=1)<=1,:,:3]
    idx=cKDTree(faces.mean(axis=1)[:,[0,2]]).query(pts[:,[0,2]],k=8)[1]
    a,b,c=faces[idx].transpose(2,0,1,3)
    b=b-a;c=c-a;q=pts[:,None]-a
    def cross(x,y):return x[:,:,0]*y[:,:,2]-x[:,:,2]*y[:,:,0]
    den=cross(b,c)
    u=cross(q,c)/den;v=cross(b,q)/den
    err=np.abs(q[:,:,1]-u*b[:,:,1]-v*c[:,:,1])
    return np.where((u>=-1e-4)&(v>=-1e-4)&(u+v<=1.0001),err,np.inf).min(1).max()

def placement(path):
    banks={};walk=[]
    for key,v,tri in scene('Park.bytes'):
        if key.startswith('Skirt'):
            banks[int(key[5:7])]=np.column_stack([v,np.arange(len(v))%7])[tri]
        if key.startswith(('Deck_','Pass','Byway')):
            pairs=v.reshape(-1,2,3)
            mid=pairs.mean(1)[:,[0,2]]
            width=np.linalg.norm(pairs[:,1]-pairs[:,0],axis=1)*.5
            walk.extend(np.column_stack([mid[:-1],mid[1:],np.maximum(width[:-1],width[1:])]))
    walks=np.asarray(walk)
    tree=cKDTree((walks[:,:2]+walks[:,2:4])*.5)
    radius=np.max(walks[:,4]+np.linalg.norm(walks[:,2:4]-walks[:,:2],axis=1)*.5)+1.
    min_gap=100.;max_error=0.;count=0
    total=np.zeros((2,2),int)
    with path.open('rb') as f:
        for cp in range(14):
            for patch in range(15):
                for level in (0,1):
                    n,nidx,*origin=struct.unpack('<ii3f',f.read(20))
                    attrs=np.fromfile(f,'<f4',n*8).reshape(n,8).astype(float)
                    ids=np.fromfile(f,'<i4',nidx).reshape(-1,3)
                    assert n<65535 and np.isfinite(attrs).all() and ids.min()>=0 and ids.max()<n
                    points=attrs[:,:3]
                    a,b,c=points[ids].transpose(1,0,2)
                    assert np.linalg.norm(np.cross(b-a,c-a),axis=1).min()>1e-8
                    total[level]+=[n,nidx//3]
                    # Recover each planted root from paired basal vertices. Ignore
                    # texture phase so two plants with similar winds stay distinct.
                    idx=np.flatnonzero((attrs[:,3]==-1)&(attrs[:,4]==0)&(attrs[:,5]<2))
                    roots=.5*(points[idx]+points[idx+1])
                    first=np.r_[True,np.linalg.norm(np.diff(roots,axis=0),axis=1)>1e-5]
                    idx=idx[first];roots=roots[first]
                    assert idx[0]==0 and (attrs[idx,7]==0).all()
                    if level==0:
                        near=roots
                        count+=len(roots)
                        pts=roots+origin+[0,.012,0]
                        max_error=max(max_error,heights(pts,banks[cp]))
                    else:
                        assert np.max(np.abs(roots-near))<1e-5
                    ref=np.repeat(roots,np.diff(np.r_[idx,n]),axis=0)
                    # Both wind harmonics and the transverse flutter at _Wind=2.
                    envelope=np.linalg.norm((points-ref)[:,[0,2]],axis=1)+.074*attrs[:,7]/255.
                    reach=np.maximum.reduceat(envelope,idx)
                    for p,r in zip((roots+origin)[:,[0,2]],reach):
                        nearby=walks[tree.query_ball_point(p,radius)]
                        d=nearby[:,2:4]-nearby[:,:2];q=p-nearby[:,:2]
                        t=np.clip((d*q).sum(1)/(d*d).sum(1),0,1)
                        gap=np.linalg.norm(q-d*t[:,None],axis=1)-nearby[:,4]-r
                        min_gap=min(min_gap,gap.min())
        assert not f.read(1)
    print('Near and mid [vertices, triangles]',total.tolist())
    print('Roots',count,'max error mm',max_error*1000,'worst walk gap at max wind m',min_gap)
    assert count>8000 and max_error<.001 and min_gap>.06
    assert total[0,0]<700000 and total[1,0]<220000
    print('PASS both LODs on 210 patches. CPU placement only, no Unity renderer or physics.')

with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    shaders(work)
    exe=work/'Meadow.exe'
    geom=work/'placements.bin'
    runtime=os.environ.get('KAGAMI_MONO','mono')
    if 'KAGAMI_MCS_DLL' in os.environ:
        dll=Path(os.environ['KAGAMI_MCS_DLL'])
        command=[runtime,dll,'-lib:'+str(dll.parent)]
    else:command=['mcs']
    sp.run(command+['-define:UNITY_EDITOR,KAGAMI_MEADOW_TEST','-out:'+str(exe),
                    TESTS/'MeadowModel.cs',folder/'KagamiMeadow.cs'],check=True)
    sp.run([runtime,exe,folder/'Park.bytes',geom],check=True)
    placement(geom)
