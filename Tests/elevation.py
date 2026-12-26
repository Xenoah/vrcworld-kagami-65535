"""Revision 3 checks on the actual import geometry, signs and survey.

Run after Tests/import_entry.py. All distances are metres in Unity coordinates.
"""
from pathlib import Path
import hashlib
import sys
import numpy as np
from sightlines import folder, local, scene, stations

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'Generator'))
from lettering import altitude_label, painter

def check():
    route = np.loadtxt(root/'Generator/Route.csv', delimiter=',', skiprows=1)
    assert hashlib.sha256((folder/'Stations.csv').read_bytes()).hexdigest() == (
        '73dd70786754a5e67b82a6456c7b12f10e3006849d5098050218315c1132f1e9')
    assert np.array_equal(stations, route[::300])
    assert np.array_equal(stations[:,0], np.arange(33)*750)
    assert np.array_equal(stations[::4,4], [2449,2757,3167,3667,4219,4809,5425,6028,6553.5])
    assert np.max(abs(route[:,2]+5649-route[:,4])) < .000002
    legs = np.diff(route[:,1:4], axis=0)
    assert np.max(abs(np.linalg.norm(legs, axis=1)-2.5)) < .000002
    plan = np.linalg.norm(legs[:,[0,2]], axis=1).sum()
    assert abs(plan-23578.432703)<.002
    assert (legs[:,1]>=0).all() and abs(legs[:,1].sum()-4104.5)<.000002
    print('Plan %.4f m, rise %.4f m, 9600 three-dimensional steps'% (plan,legs[:,1].sum()))
    # Only retain the parts being measured. Never substitute the prototype Park.bin.
    chosen = {n:(p,t) for n,p,t in scene('Park.bytes') if n.startswith('Deck_')
              or (n.startswith('Board') and n.endswith('_FAECD0'))
              or n in ['BC_A5F1FA','Lookout_A5F1FA']}
    last = None
    length = grade = 0.
    for i in range(32):
        pts, tri = chosen['Deck_%02d'%i]
        if last is not None: assert np.array_equal(last,pts[:2])
        last = pts[-2:]
        centre = pts.reshape(-1,2,3).mean(axis=1)
        assert np.max(np.linalg.norm(centre-route[300*i:300*i+301,1:4],axis=1)) < .001
        piece = np.linalg.norm(np.diff(centre,axis=0),axis=1).sum()
        assert abs(piece-750)<.002
        length += piece
        a,b,c = pts[tri].transpose(1,0,2)
        normals = np.cross(b-a,c-a)
        assert (normals[:,1]>0).all() and len(normals)==600
        grade = max(grade,np.degrees(np.arctan2(np.hypot(normals[:,0],normals[:,2]),normals[:,1])).max())
    assert abs(length-24000)<.005 and grade<=22.4
    print('Export %.6f m, steepest %.5f degrees, 31 bit-identical joins'%(length,grade))

    # Regenerate only the strokes of the altitude. Require their exact vertices on
    # both faces of every final board, including the half-decimetre rounding cases.
    for i,r in enumerate(stations):
        metres = altitude_label(r[4])
        dm = int(np.rint((np.float32(r[2])+np.float32(5649))*np.float32(10)))
        assert round(float(metres)*10)==dm, (i,metres,dm)
        glyphs = set(map(tuple, chosen['Board%02d_FAECD0'%i][0]))
        for side in [-1,1]:
            expected = []
            def record(colour,pts,faces):
                expected.extend(local(i,x,h,z).astype('<f4') for x,z,h in pts)
            _, write = painter(3.14 if i==32 else -3.14,3.49 if i==0 else .08,side,record)
            write(metres+' m',-.946,1.209,.158 if '.' in metres else .194)
            assert expected and all(tuple(pt) in glyphs for pt in expected), (i,side,metres)
    print('66 physical altitude labels, 33 stations and decimetre rounding agree')

    active = (root/'work/active.tsv').read_text()
    for i,r in enumerate(stations[::4]):
        assert 'CP%02d  >  CP%02d   %.1f m'%((4*i-4)%36,4*i,r[4]) in active
    assert 'SUMMIT   6553.5 m' in active and '8849 m' not in active
    survey = np.linalg.norm(stations[28,1:4]-stations[32,1:4])
    assert round(survey)==1979 and 'SLOPE RANGE   1979 m' in active
    key = (folder.parent/'KagamiLog.cs').read_text()
    assert 'kagami_route1' not in key and 'kagami_route2' not in key and key.count('"kagami_route3_6553p5_highest"')==1
    print('CP28 survey %.4f m, 9 portal displays, summit sign and independent R3 key'%survey)
    # Fit the two-sided glass with a plane through its centre. Its normal must be
    # parallel to the actual ray between the lake and the summit sighting station.
    ray = local(32,-22.24,3.45,-37.21)-local(0,0,1.70,0)
    distance = np.linalg.norm(ray)
    tilt = np.degrees(np.arcsin(ray[1]/distance))
    assert abs(distance-13055.593909)<.002 and abs(tilt-18.331860)<.001
    for name in ['BC_A5F1FA','Lookout_A5F1FA']:
        glass = chosen[name][0]
        normal = np.linalg.eigh(np.cov(glass.T))[1][:,0]
        angle = np.degrees(np.arccos(np.clip(abs(normal@(ray/distance)),0,1)))
        assert angle < .05, (name,angle)
        print('%s optical axis error %.5f degrees'%(name,angle))
    print('Sightline %.4f m, elevation %.5f degrees'%(distance,tilt))
    print('PASS route revision 3, summit 6553.5 m. Geometry and offline states only.')

if __name__=='__main__':
    check()
