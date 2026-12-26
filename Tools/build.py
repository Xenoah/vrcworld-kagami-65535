"""Regenerate the original trail and validate the exported Unity input."""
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
    'Route.csv': '36346619f13f8c357f5a01e0a50e2508fcc94db8cdf57e393f24e8edccbb4b6b',
    'Stations.csv': '9b36b662cd44376f60521f75b5f1fca4574994a8ea6a29d1b61eb3ed8c1050b7',
}.items():
    if hashlib.sha256((GEN / filename).read_bytes()).hexdigest() != expected:
        raise ValueError('Unexpected route revision: ' + filename)
p = np.loadtxt(GEN / 'Route.csv', skiprows=1, delimiter=',')
assert p.shape == (9601, 8)
assert np.allclose(np.diff(p[:, 0]), 2.5)
assert np.array_equal(p[::1200,4], [2449,2929,3569,4349,5209,6129,7089,8029,8849])
assert np.min(2*p[:,7]) >= 3.48
assert np.min(np.diff(p[:,2])) >= 0
assert np.min(np.diff(p[:,3])) > 0
for index in range(0,len(p),300):
    section = p[max(0,index-7):index+8]
    assert np.ptp(section[:,2]) < .001, index
print('33 level landings / min width %.4f m' % np.min(p[:,7]*2))
OUT.mkdir(parents=True, exist_ok=True)
shutil.copyfile(GEN / 'Stations.csv', OUT / 'Stations.csv')
assert hashlib.sha256((GEN/'Park.bin').read_bytes()).hexdigest() == 'd710f64542c5607858b6e1a4366f1e3d79104944027390379ef7ef6f4320413f'
subprocess.run([sys.executable, str(GEN/'scenery.py')],check=True)
subprocess.run([sys.executable, str(ROOT/'Tools/ambience.py')], check=True)
subprocess.run([sys.executable, str(ROOT/'Tools/soil.py')],check=True)
