"""Exercise KagamiObstacle on the real Park mesh arrays with Mono stand-ins.
Reuse SceneModel only in a temporary folder. This does not run Unity or PhysX.
Run after Tests/import_entry.py for exported movement, arrival and button poses.
"""
import os, subprocess, tempfile
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree
from sightlines import scene, stations, hit
from volume import corridor, intersects, UP
from access import objects, station, visibility

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
SOURCE=ROOT/'Unity/Assets/Kagami'
DRIVER=r"""
using System;
using System.IO;
using System.Linq;
using UnityEngine;
class ObstacleTest {
    static void Reject(Transform root) {
        try {KagamiObstacle.Verify(root);}
        catch(InvalidOperationException) {return;}
        throw new Exception("Bad obstacle accepted");
    }
    static void Main(string[] args) {
        var root=new GameObject("Terrain").transform;
        using(var r=new BinaryReader(File.OpenRead(args[0]))) {
            if(new string(r.ReadChars(4))!="KAG1")throw new Exception();
            while(r.BaseStream.Position<r.BaseStream.Length) {
                string key=new string(r.ReadChars(40)).TrimEnd((char)0);
                r.ReadBytes(6);
                int n=r.ReadInt32(),k=r.ReadInt32();
                var node=new GameObject(key);node.transform.SetParent(root,false);
                var v=new Vector3[n];var t=new int[3*k];
                for(int i=0;i<n;i++)v[i]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                for(int i=0;i<t.Length;i++)t[i]=r.ReadInt32();
                node.AddComponent<MeshFilter>().sharedMesh=new Mesh{name=key,vertices=v,triangles=t};
            }
        }
        int total=KagamiObstacle.Install(root,"Assets",true);
        if(total<1 || KagamiObstacle.Install(root,"Assets",false)!=0)throw new Exception("duplicate");
        var parts=root.GetComponentsInChildren<MeshCollider>(true);
        if(total!=parts.Length)throw new Exception("collider count");
        var first=parts[0];
        first.enabled=false;Reject(root);first.enabled=true;
        first.isTrigger=true;Reject(root);first.isTrigger=false;
        var p=first.transform.localPosition;
        first.transform.localPosition+=Vector3.up*.1f;Reject(root);first.transform.localPosition=p;
        KagamiObstacle.Verify(root);
        using(var wr=new BinaryWriter(File.Create(args[1]))) {
            foreach(var c in parts) {
                var m=c.sharedMesh;
                wr.Write(m.name.PadRight(40).ToCharArray());
                wr.Write(m.triangles.Length/3);
                foreach(var i in m.triangles) {
                    var q=c.transform.TransformPoint(m.vertices[i]);
                    wr.Write(q.x);wr.Write(q.y);wr.Write(q.z);
                }
            }
        }
    }
}
"""


def bake():
    # Enable UNITY_EDITOR only for the actual production baker. The layout
    # driver stays in its normal LAYOUT test configuration.
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)
        model=(ROOT/'Tests/SceneModel.cs').read_text()
        model=model.replace('public Transform parent;', '''
        public Transform Find(string s){return GameObject.objects.Where(o=>o.transform.parent==this && o.name==s).Select(o=>o.transform).SingleOrDefault();}
        public Transform parent;''')
        model=model.replace('public static void RecordObject(', '''
        public static void RegisterCreatedObjectUndo(object o,string s){}
        public static void RecordObject(''')
        model=model.replace('void Log(string s){}','void Log(string s){Console.WriteLine(s);}')
        (path/'Graph.cs').write_text(model)
        (path/'Driver.cs').write_text(DRIVER)
        source=SOURCE/'Editor/KagamiObstacle.cs'
        (path/'Bake.cs').write_text('#define UNITY_EDITOR\n'+source.read_text())
        runtime=os.environ.get('KAGAMI_MONO','mono')
        compiler=['mcs']
        if 'KAGAMI_MCS_DLL' in os.environ:
            dll=Path(os.environ['KAGAMI_MCS_DLL'])
            compiler=[runtime,str(dll),'-lib:'+str(dll.parent)]
        exe=path/'Bake.exe'
        scripts=[p for p in SOURCE.rglob('*.cs') if p!=source]
        subprocess.run(compiler+['-define:LAYOUT','-main:ObstacleTest','-out:'+str(exe),ROOT/'Tests/Offline.cs',
                                *path.glob('*.cs'),*scripts],check=True,cwd=path)
        data=path/'output'
        subprocess.run([runtime,exe,SOURCE/'Editor/Park.bytes',data],check=True,cwd=path)
        batches={}
        with data.open('rb') as f:
            while raw:=f.read(40):
                name=raw.decode().strip()
                assert name.startswith('Obstacle ') and name not in batches
                size=int.from_bytes(f.read(4),'little')
                batches[name]=np.fromfile(f,'<f4',count=size*9).astype(float).reshape(size,3,3)
        return batches


def prism(q):
    return np.concatenate((q+.05*UP,q+2.10*UP),axis=-2)


def body(p,forward,half):
    axis=np.cross(UP,forward)
    return prism(p+half*np.array([-axis-forward,-axis+forward,axis+forward,axis-forward]))


def contacts(batches):
    # Fire short rays inward across three side faces of each combined mesh.
    # A point should hit both the original rendered surface and its local
    # collision copy at the same depth, even at the far end of the trail.
    wanted={key.split(' ',2)[2] for key in batches}
    render={band:[] for band in wanted}
    for name,v,t in scene('Park.bytes'):
        tag=name.rsplit('_',1)[0]
        if tag in wanted:render[tag].append(v[t])
    tests=Counter()
    for name,tris in batches.items():
        _,kind,band=name.split(' ',2)
        visual=np.concatenate(render[band])
        low,high=visual.min(axis=1),visual.max(axis=1)
        normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        areas=np.linalg.norm(normals,axis=1)
        walls=np.flatnonzero((np.abs(normals[:,1])<.82*areas)&(areas>1.e-5))
        assert len(walls)>=3,name
        for k in walls[np.linspace(0,len(walls)-1,3).astype(int)]:
            p=tris[k].mean(axis=0)
            outward=.025*normals[k]/areas[k]
            mask=((low<=p+.026)&(high>=p-.026)).all(axis=1)
            # The decorative sign, cap or bough in front of a post is not
            # its load-bearing surface. Pair the actual source triangle by
            # winding and all three vertex positions, not by band or paint.
            candidates=visual[mask]
            same=candidates[np.max(np.abs(candidates-tris[k]),axis=(1,2))<.001]
            assert len(same),(name,k)
            distances=[]
            for batch in (tris[k:k+1],same):
                t=np.arange(len(batch)*3).reshape(-1,3)
                distances.append(hit(p+outward,p-outward,batch.reshape(-1,3),t))
            assert None not in distances and abs(distances[0]-distances[1])<.002,(name,k,distances)
            t=np.arange(len(tris)*3).reshape(-1,3)
            first=hit(p+outward,p-outward,tris.reshape(-1,3),t)
            assert first is not None and first<=.027,(name,k,first)
            tests[kind]+=1
    print('Paired surface rays',sum(tests.values()),tests)


def probes(batches):
    cells=list(corridor())
    labels=['main '+str(i//2) for i in range(len(cells))]
    for name,p,_ in scene('Park.bytes'):
        if not name.startswith(('Pass','Byway')):continue
        a,b=p[::2],p[1::2]
        d=(b-a)/np.linalg.norm(b-a,axis=1)[:,None]
        c=.5*(a+b)
        left,right=c-.42*d,c+.42*d
        for k in range(len(c)-1):
            cells.append(prism(np.array([left[k],left[k+1],right[k+1],right[k]])))
            labels.append(name+' '+str(k))
    poses=np.loadtxt(WORK/'arrivals.tsv',delimiter='\t',usecols=range(1,7))
    assert len(poses)==37
    for i,q in enumerate(poses):
        cells.append(body(q[:3]-.12*UP,q[3:],.66))
        labels.append('arrival '+str(i))
    for i in range(24):
        plate=next(b for b in objects(WORK/('step%02d.tsv'%i)) if b.name=='Foot plate')
        cells.append(body(plate.p+plate.extent[1]*UP,plate.rotation[2],.34))
        labels.append('step '+str(i))
    layout=list(objects(WORK/'layout.tsv'))
    bridge=next(b for b in layout if b.name=='Ice crossing')
    for t in np.linspace(-bridge.extent[2],bridge.extent[2],40):
        cells.append(body(bridge.p+bridge.extent[1]*UP+t*bridge.rotation[2],bridge.rotation[2],.36))
        labels.append('bridge')
    # Summit spur including both lateral routes around the monument.
    for offset in [-.85,0,.85]:
        z=2.2+offset
        route=np.array([[offset,.1],[offset,5.35+offset],[-11.6+offset,5.35+offset],
                        [-11.6+offset,z],[-22+offset,z],[-22+offset,-37.1]])
        for a,b in zip(route,route[1:]):
            for x,y in np.linspace(a,b,int(np.linalg.norm(b-a)*10)+2):
                cells.append(body(stations[-1,1:4]+[x,0,y],np.array([0.,0.,1.]),.33))
                labels.append('spur')
    geometry=[(k,t.reshape(-1,3),np.arange(3*len(t)).reshape(-1,3),t.min((0,1)),t.max((0,1)))
              for k,t in batches.items()]
    buttons=[b for b in layout if b.kind=='button']
    assert len(buttons)==75
    for b in buttons:
        facing=b.rotation[2]*(1 if b.name=='Summit | transmit' else -1)
        foot=b.p+1.26*facing
        foot[1]=b.p[1]-1.11 if b.name.startswith(('Cross Pass','Steps Pass')) else stations[station(b),2]
        cells.append(body(foot,facing,.33))
        labels.append('approach '+b.name)
        for h in [1.1,1.65]:
            strikes=list(visibility(foot+h*UP,b.p+facing*b.extent[2],geometry))
            assert not strikes,(b.name,h,strikes)
    cells=np.array(cells)
    low,high=cells.min(1),cells.max(1)
    mid=(low+high)*.5
    radius=np.linalg.norm(high-mid,axis=1).max()
    tree=cKDTree(mid)
    failures=[]
    for name,faces in batches.items():
        for tris in np.array_split(faces,max(1,len(faces)//4096)):
            lo,hi=tris.min(1),tris.max(1)
            centers=.5*(lo+hi)
            neighbours=tree.query_ball_point(centers,np.linalg.norm(hi-centers,axis=1)+radius+.001)
            i=np.repeat(np.arange(len(tris)),[len(row) for row in neighbours])
            if not len(i):continue
            j=np.concatenate(neighbours).astype(int)
            overlap=((hi[i]>=low[j])&(lo[i]<=high[j])).all(axis=1)
            i,j=i[overlap],j[overlap]
            if len(i):
                mask=intersects(cells[j],tris[i])
                failures.extend((name,labels[k]) for k in j[mask])
    print('Body prisms',len(cells),'control sightlines',len(buttons)*2,'blocked',Counter(failures).most_common(8))
    assert not failures


if __name__=='__main__':
    batches=bake()
    stats=Counter(k.split()[1] for k in batches)
    print(stats)
    assert stats==dict(Post=78,Rock=35,Wand=32,Marker=9,Trunk=8)
    assert sum(map(len,batches.values()))==242482
    contacts(batches)
    probes(batches)
    print('PASS generated colliders, repeated install, invalid states, main and side routes, arrivals, rungs, spur, controls. No PhysX.')
