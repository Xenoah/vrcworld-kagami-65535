"""Check that distance tiers are render-only and retain the deck/skirt seam."""
from pathlib import Path
from collections import Counter
import struct,numpy as np
p=Path(__file__).resolve().parents[1]/'Unity/Assets/Kagami/Editor'
def load(file):
    out={}
    with (p/file).open('rb') as f:
        assert f.read(4)==b'KAG1'
        while h:=f.read(54):
            name,_,n,k=struct.unpack('<40s6sii',h)
            name=name.rstrip(bytes(1)).decode()
            assert name not in out
            v=np.frombuffer(f.read(n*12),'<f4').reshape(n,3)
            t=np.frombuffer(f.read(k*12),'<i4').reshape(k,3)
            assert np.isfinite(v).all() and t.min()>=0 and t.max()<len(v)
            out[name]=(v,k)
    return out
main=load('Park.bytes')
views=load('Views.bytes')
assert not any('Deck' in name or 'Gate' in name for name in views)
assert all(name.startswith(('Mid','Far')) for name in views)
families={name.split('_')[0] for name in main if name.startswith(('Ridge','Skirt','Flora'))}
assert all(name[3:].split('_')[0] in families for name in views)
for family in sorted(families):
    if family.startswith('Flora'):continue
    for tier in ['Mid','Far']:
        assert any(name.startswith(tier+family+'_') for name in views)
for i in range(32):
    deck=main['Deck_%02d'%i][0].reshape(301,2,3)
    for source,tier,width in [(main,'',7),(views,'Mid',4),(views,'Far',3)]:
        key=next(k for k in source if k.startswith(tier+'Skirt%02d_'%i))
        sides=source[key][0].reshape(2,301,width,3)
        assert np.array_equal(sides[:,:,0,:].transpose(1,0,2),deck)
for family in ['Ridge','Skirt','Flora']:
    amounts=[]
    for source,tier in [(main,''),(views,'Mid'),(views,'Far')]:
        amounts.append(sum(k for name,(_,k) in source.items() if name.startswith(tier+family)))
    assert amounts[0]>amounts[1]>amounts[2]
    print(family,amounts)
print('32 road edges x 2 sides x 3 levels match. Level-of-detail mesh edges checked independently of collision.')

