"""Make a clean, local handoff without SDKs, accounts or Unity cache data."""
from pathlib import Path
import hashlib,zipfile,struct,wave,json
root=Path(__file__).resolve().parents[1]
out=root/'work'
out.mkdir(exist_ok=True)
src=root/'Unity/Assets/Kagami'
bundle=out/'Kagami-Worlds-Import.zip'
paths=[*src.glob('*.cs'),*src.glob('*.shader'),*src.glob('Editor/*.cs'),src/'Editor/Park.bytes',src/'Editor/Views.bytes',src/'Editor/Strata.bytes',src/'Editor/Gravel.bytes',src/'Editor/Bough.bytes',src/'Editor/Sedge.bytes',src/'Editor/Firn.bytes',src/'Editor/Atlas.bytes',src/'Editor/Stations.csv',*src.glob('Sound/*.wav')]
for name,width in [('LakeView',2048),('LakeField',512)]:
    p=src/'Editor'/(name+'.bytes')
    assert p.stat().st_size==width*512*4
    paths.append(p)
assert len(list(src.glob('Sound/*.wav')))==8
assert (src/'Editor/Atlas.bytes').stat().st_size==2048*1024*4
assert (src/'Editor/Strata.bytes').stat().st_size==512*512*4
assert (src/'Editor/Gravel.bytes').stat().st_size==512*512*2
assert (src/'Editor/Bough.bytes').stat().st_size==256*256*4
assert (src/'Editor/Sedge.bytes').stat().st_size==512*512*4
assert (src/'Editor/Firn.bytes').stat().st_size==512*512*4
assert all((src/name).is_file() for name in ['Relief.shader','Sedge.shader','Cloud.shader','Bough.shader','Landscape.shader','Meadow.shader','Leaf.shader','Signal.shader','Workshop.shader','Flurry.shader','AlpineWater.shader'])
for audio in src.glob('Sound/*.wav'):
    with wave.open(str(audio)) as w:
        assert w.getframerate()==24000 and w.getnchannels()==1 and w.getsampwidth()==2 and w.getnframes()>0
with (src/'Editor/Park.bytes').open('rb') as f:
    assert f.read(4)==b'KAG1'
    names=set();tris=0
    while h:=f.read(54):
        name,_,n,k=struct.unpack('<40s6sii',h)
        name=name.rstrip(bytes(1)).decode()
        assert name not in names
        names.add(name);tris+=k;f.seek(12*(n+k),1)
    assert f.tell()==(src/'Editor/Park.bytes').stat().st_size
    assert sum(k.startswith('Pass') for k in names)==4
    assert all('Deck_%02d'%i in names for i in range(32))
    assert all(any(x.startswith(key) for x in names) for key in ['Rotor_','BC_','Peak_','Cloud','Lab16','Lab28'])
def sha(b):return hashlib.sha256(b).hexdigest()
manifest={p.relative_to(root/'Unity').as_posix():sha(p.read_bytes()) for p in sorted(paths)}
# A fixed DOS timestamp and explicit Unix mode avoid machine-specific file
# metadata. Identical source and generated files can produce identical imports.
def write(z,name,payload):
    info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
    info.create_system=3
    info.external_attr=0o100644<<16
    z.writestr(info,payload,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
assert 'Assets/Kagami/Editor/KagamiProgramAssets.cs' in manifest
assert len(manifest)==54
with zipfile.ZipFile(bundle,'w') as z:
    for key in manifest:write(z,key,(root/'Unity'/key).read_bytes())
    write(z,'README.md',(root/'README.md').read_bytes())
    write(z,'SHA256.json',json.dumps(manifest,indent=2).encode())
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None
    for key,digest in manifest.items():assert sha(z.read(key))==digest
print(len(names),'meshes',tris,'triangles')
print(bundle.name,bundle.stat().st_size,'bytes',sha(bundle.read_bytes()))


# Cumulative M39b through M42 upgrade. Keep .meta GUIDs and recompile UdonSharp.
changes=['Editor/Park.bytes','Editor/Atlas.bytes','KagamiAtlas.cs','KagamiControl.cs','KagamiLog.cs','KagamiSignal.cs',
         'Editor/KagamiSun.cs','Editor/KagamiObstacle.cs','Editor/KagamiMeadow.cs','Meadow.shader',
         'AlpineWater.shader','Editor/KagamiTerrain.cs','Editor/KagamiLayout.cs',
         'Editor/KagamiAudit.cs','Editor/LakeView.bytes','Editor/LakeField.bytes',
         'Editor/KagamiLeaves.cs','Leaf.shader','Workshop.shader','Bough.shader','Cloud.shader','Sedge.shader','Flurry.shader','Landscape.shader']
patch=out/'Kagami-M39b-to-M43.zip'
subset={'Assets/Kagami/'+k:manifest['Assets/Kagami/'+k] for k in changes}
with zipfile.ZipFile(patch,'w') as z:
    for key in subset:write(z,key,(root/'Unity'/key).read_bytes())
    write(z,'M43.md',('## M43'+(root/'README.md').read_text(encoding='utf-8').split('## M43',1)[1].split('## M42',1)[0]).encode())
    write(z,'SHA256.json',json.dumps(subset,indent=2).encode())
with zipfile.ZipFile(patch) as z:
    assert z.testzip() is None and len(z.namelist())==len(changes)+2
    for key,digest in subset.items():assert sha(z.read(key))==digest
print(patch.name,patch.stat().st_size,'bytes',sha(patch.read_bytes()))
