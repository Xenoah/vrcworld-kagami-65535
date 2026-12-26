"""Make a clean, local handoff without SDKs, accounts or Unity cache data."""
from pathlib import Path
import hashlib,zipfile,struct,wave,json
root=Path(__file__).resolve().parents[1]
out=root/'work'
out.mkdir(exist_ok=True)
src=root/'Unity/Assets/Kagami'
bundle=out/'Kagami-Worlds-Import.zip'
paths=[*src.glob('*.cs'),*src.glob('*.shader'),*src.glob('Editor/*.cs'),src/'Editor/Park.bytes',src/'Editor/Views.bytes',src/'Editor/Strata.bytes',src/'Editor/Stations.csv',*src.glob('Sound/*.wav')]
assert len(list(src.glob('Sound/*.wav')))==8
assert (src/'Editor/Strata.bytes').stat().st_size==512*512*4
assert all((src/name).is_file() for name in ['Landscape.shader','Signal.shader','Flurry.shader','AlpineWater.shader'])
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
    assert all('Deck_%02d'%i in names for i in range(32))
    assert all(any(x.startswith(key) for x in names) for key in ['Rotor_','BC_','Peak_','Cloud','Lab16','Lab28'])
def sha(b):return hashlib.sha256(b).hexdigest()
manifest={str(p.relative_to(root/'Unity')):sha(p.read_bytes()) for p in sorted(paths)}
with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for key,digest in manifest.items():z.write(root/'Unity'/key,key)
    z.write(root/'README.md','README.md')
    z.writestr('SHA256.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None
    for key,digest in manifest.items():assert sha(z.read(key))==digest
print(len(names),'meshes',tris,'triangles')
print(bundle.name,bundle.stat().st_size,'bytes',sha(bundle.read_bytes()))
