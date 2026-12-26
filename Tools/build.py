"""Regenerate the 6553.5 m trail (progress revision 2) and validate the exported Unity input."""
import hashlib
import subprocess
import shutil
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'Generator'
OUT = ROOT / 'Unity/Assets/Kagami/Editor'
for step in ['route', 'block', 'verify']:
    subprocess.run([sys.executable, str(GEN / (step + '.py'))], check=True)
for filename, expected in {
    'Route.csv': '60d8d05d2a24bcc893a33ce2e08c4acba74a0961d8b758d01b6840fff6085196',
    'Stations.csv': '0a047b2e70d733060205548ff26a2f4ef8ffda3bbe2d28419f6cf5894d09635c',
}.items():
    if hashlib.sha256((GEN / filename).read_bytes()).hexdigest() != expected:
        raise ValueError('Unexpected route revision: ' + filename)
p = np.loadtxt(GEN / 'Route.csv', skiprows=1, delimiter=',')
assert p.shape == (9601, 8)
assert np.allclose(np.diff(p[:, 0]), 2.5)
assert np.array_equal(p[::1200,4], [2449,2757,3167,3667,4219,4809,5425,6028,6553.5])
assert np.min(2*p[:,7]) >= 3.48
assert np.min(np.diff(p[:,2])) >= 0
assert np.min(np.diff(p[:,3])) > 0
for index in range(0,len(p),300):
    section = p[max(0,index-7):index+8]
    assert np.ptp(section[:,2]) < .001, index
print('33 level landings / min width %.4f m' % np.min(p[:,7]*2))
OUT.mkdir(parents=True, exist_ok=True)
shutil.copyfile(GEN / 'Stations.csv', OUT / 'Stations.csv')
assert hashlib.sha256((GEN/'Park.bin').read_bytes()).hexdigest() == '9d83f340efc74630aa60a3ac93673725b1acbd36060eb1a77dbe093dfe3488c6'
subprocess.run([sys.executable, str(GEN/'scenery.py')],check=True)
subprocess.run([sys.executable, str(ROOT/'Tools/ambience.py')], check=True)
subprocess.run([sys.executable, str(ROOT/'Tools/soil.py')],check=True)
