"""Regenerate the 6553.5 m trail (progress revision 3) and validate the exported Unity input."""
import hashlib,os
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
    'Route.csv': '5933d9ae41b085f2f1c2a61fccd8b154c9b877e836e2fa01e5ef901bd2589dd8',
    'Stations.csv': '73dd70786754a5e67b82a6456c7b12f10e3006849d5098050218315c1132f1e9',
}.items():
    if hashlib.sha256((GEN / filename).read_bytes()).hexdigest() != expected:
        raise ValueError('Unexpected route revision: ' + filename)
p = np.loadtxt(GEN / 'Route.csv', skiprows=1, delimiter=',')
assert p.shape == (9601, 8)
assert np.allclose(np.diff(p[:, 0]), 2.5)
assert np.array_equal(p[::1200,4], [2449,2757,3167,3667,4219,4809,5425,6028,6553.5])
assert np.min(2*p[:,7]) >= 3.48
assert np.min(np.diff(p[:,2])) >= 0
# Northing deliberately decreases on returns. Check the true directed
# step in the local tangent frame and forbid folds in the plan trace.
legs=np.diff(p[:,[1,3]],axis=0)
mid=(p[1:,5:7]+p[:-1,5:7])*.5
assert np.min((mid*legs).sum(axis=1))>2.35
assert 3100<np.linalg.norm(legs[legs[:,1]<0],axis=1).sum()<3400
from scipy.spatial import cKDTree
pairs=cKDTree(p[:,[1,3]]).query_pairs(18,output_type='ndarray')
assert np.max(pairs[:,1]-pairs[:,0])<=8
for index in range(0,len(p),300):
    section = p[max(0,index-7):index+8]
    assert np.ptp(section[:,2]) < .001, index
print('33 level landings / min width %.4f m' % np.min(p[:,7]*2))
OUT.mkdir(parents=True, exist_ok=True)
shutil.copyfile(GEN / 'Stations.csv', OUT / 'Stations.csv')
assert hashlib.sha256((GEN/'Park.bin').read_bytes()).hexdigest() == '9db12fc9d28b5bb42139bc0225dc70e26ea8a61c765e12e0b82bdbd8dbb4aa11'
subprocess.run([sys.executable, str(GEN/'scenery.py')],check=True)
subprocess.run([sys.executable, str(ROOT/'Tools/ambience.py')], check=True)
subprocess.run([sys.executable, str(ROOT/'Tools/soil.py')],check=True)
subprocess.run([sys.executable, str(ROOT/'Tools/gravel.py')],check=True)
subprocess.run([sys.executable, str(ROOT/'Tools/bough.py')],check=True)
subprocess.run([sys.executable, str(ROOT/'Tools/sedge.py')],check=True)
subprocess.run([sys.executable, str(ROOT/'Tools/firn.py')],check=True)
subprocess.run([os.environ.get('BLENDER','blender'),'-b','--factory-startup','--disable-autoexec',
                '--python-exit-code','1','-P',str(ROOT/'Tools/lake.py')],check=True)
