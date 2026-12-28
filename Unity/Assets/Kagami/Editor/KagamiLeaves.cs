// Editor-only planting. The result is a shared material and ordinary meshes.
// All vertices are local to a small patch, even 6 km from the Unity origin.
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;

public static class KagamiLeaves
{
    const string Group="04   Alpine understory";
    const int Bands=11, Segments=15;
    const int DefaultSeed=65535;
    internal const string Path="Kagami/Leaf";
    sealed class Dice
    {
        uint state;
        public Dice(uint v) { state=v; }
        public float Unit()
        {
            unchecked
            {
                state+=0x9e3779b9u;
                uint h=state;
                h=(h^(h>>16))*0x7feb352du;
                h=(h^(h>>15))*0x846ca68bu;
                return ((h^(h>>16))>>8)*(1f/16777216f);
            }
        }
        public float Between(float a,float b) {return Mathf.Lerp(a,b,Unit());}
    }

    sealed class Geometry
    {
        public readonly List<Vector3> v=new List<Vector3>();
        readonly List<Vector2> uv=new List<Vector2>();
        readonly List<Vector2> phase=new List<Vector2>();
        readonly List<Color32> tint=new List<Color32>();
        readonly List<int> indices=new List<int>();
        public int leaves;

        public void Add(Vector3 p,Vector2 coords,Vector2 data,Color pigment,float movement)
        {
            v.Add(p); uv.Add(coords); phase.Add(data);
            pigment.a=Mathf.Clamp01(movement);
            tint.Add(pigment);
        }
        void Quad(int a,int b,int c,int d)
        {
            indices.Add(a);indices.Add(b);indices.Add(c);
            indices.Add(a);indices.Add(c);indices.Add(d);
        }
        public void Twig(Vector3 a,Vector3 b,float radius,float end,Color color,
                         Vector2 data,float flex,float tip,bool simple)
        {
            var axis=(b-a).normalized;
            var x=Vector3.Cross(axis,Mathf.Abs(axis.x)<.85f?Vector3.right:Vector3.forward).normalized;
            var y=Vector3.Cross(axis,x);
            int offset=v.Count;
            int sides=simple?2:3;
            for(int j=0;j<sides;j++)
            {
                float t=6.283185f*j/sides;
                var outward=x*Mathf.Cos(t)+y*Mathf.Sin(t);
                Add(a+outward*radius,new Vector2(3,0),data,color,flex);
                Add(b+outward*end,new Vector2(3,1),data,color,tip);
            }
            for(int j=0;j<(simple?1:sides);j++){
                int first=offset+2*j,next=offset+2*((j+1)%sides);
                Quad(first,next,next+1,first+1);
            }
        }
        public void Blade(Vector3 root,Vector3 axis,Vector3 width,Vector3 up,float len,float halfWidth,
                          float sweep,float curl,float twist,float fold,float kind,Color pigment,
                          Vector2 data,float flex,bool simple)
        {
            leaves++;
            int offset=v.Count;
            // Each row is a midrib and two separately curved margins.
            // The simpler LOD retains stem, attachment and apex positions.
            int rows=simple?2:5;
            int cols=simple?2:3;
            for(int j=0;j<=rows;j++)
            {
                float t=(float)j/rows;
                var mid=root+len*(axis*t+width*(sweep*t*t)+up*(curl*(1.1f*t-1.8f*t*t)));
                float shape=Mathf.Max(0,Mathf.Sin(Mathf.PI*t));
                float curve=Mathf.Pow(shape,kind==1?.92f:.64f);
                float w=halfWidth*(.012f+curve*(1+(t-.5f)*(kind==0?-.52f:.36f)));
                float ripple=.085f*Mathf.Sin(11f*t+data.x*19.31f);
                float f=flex+t*(1-flex)*.81f;
                for(int k=0;k<cols;k++)
                {
                    float side=2f*k/(cols-1)-1;
                    var p=mid+w*(width*side*(1+side*ripple)+up*((fold+ripple)*Mathf.Abs(side)+twist*(t-.31f)*side));
                    Add(p,new Vector2(side,t),data,pigment,f);
                }
                if(j==0)continue;
                for(int k=0;k<cols-1;k++){
                    int i=offset+(j-1)*cols+k;
                    Quad(i,i+1,i+cols+1,i+cols);
                }
            }
        }
        public Mesh Make(string label)
        {
            if(v.Count==0 || v.Count>65000)throw new InvalidOperationException("Leaf patch size "+v.Count);
            var mesh=new Mesh{name=label};
            mesh.SetVertices(v);mesh.SetColors(tint);mesh.SetUVs(0,uv);mesh.SetUVs(1,phase);
            mesh.SetTriangles(indices,0);
            mesh.RecalculateNormals();mesh.RecalculateBounds();
            var b=mesh.bounds;b.Expand(.09f);mesh.bounds=b;
            return mesh;
        }
    }

    static Vector3 Radial(float angle) { return new Vector3(Mathf.Cos(angle),0,Mathf.Sin(angle)); }
    static void Shoot(Dice random, Geometry near, Geometry far,Vector3 basePoint,int kind,float size)
    {
        float baseAngle=random.Unit()*6.283185f,phase=random.Unit();
        int count=10+(int)(4*random.Unit());
        var lean=Radial(baseAngle);
        float reach=random.Between(.14f,.54f);
        float length=size*random.Between(.74f,1.16f);
        var last=basePoint-Vector3.up*.028f;
        var bark=new Color(.29f,.225f,.11f);
        var twig=new Color(.45f,.41f,.14f);
        float turn=random.Between(2.29f,2.50f);
        float prevFlex=0;
        for(int j=0;j<count;j++)
        {
            float t=(j+1f)/count;
            var node=basePoint+length*(Vector3.up*t+lean*(reach*(t-.18f*t*t))+
                       Radial(baseAngle+2.61f*t)*(.082f*t));
            float angle=baseAngle+j*turn+random.Between(-.25f,.25f);
            var outwards=Radial(angle);
            var side=Radial(angle+1.5707963f);
            var dir=(outwards+Vector3.up*(random.Between(-.44f,.37f)+.59f*t)).normalized;
            var normal=Vector3.Cross(side,dir).normalized;
            float len=length*random.Between(.237f,.346f)*(1.24f-.56f*t);
            float width=len*(kind==0?.35f:kind==1?.133f:.267f)*random.Between(.87f,1.13f);
            float sweep=random.Between(-.16f,.16f),curl=random.Between(.12f,.52f);
            float twist=random.Between(-.59f,.59f),fold=random.Between(.11f,.38f);
            float flex=.58f*t*t;
            float joint=flex+.033f;
            float hue=random.Unit();
            var root=node+dir*len*.18f;
            var data=new Vector2(hue,phase);
            Color pigment=Color.Lerp(kind==1?new Color(.25f,.39f,.21f):new Color(.13f,.29f,.064f),
                kind==1?new Color(.61f,.69f,.34f):new Color(.45f,.62f,.135f),
                Mathf.Clamp01(.54f*t+.51f*hue-.124f));
            if(kind==2 && random.Unit()<.29f)
                pigment=Color.Lerp(new Color(.56f,.127f,.043f),new Color(.84f,.39f,.09f),hue);
            for(int level=0;level<2;level++)
            {
                bool low=level==1;
                var g=low?far:near;
                float radius=length*.011f;
                g.Twig(last,node,radius*(1.16f-.83f*j/count),radius*(1.16f-.83f*t),
                    Color.Lerp(bark,twig,t),data,prevFlex,flex,low);
                if(!low)g.Twig(node,root,len*.018f,len*.011f,twig,data,flex,joint,true);
                g.Blade(low?node:root,dir,side,normal,low?len*1.18f:len,width*(low?1.12f:1f),
                    sweep,curl,twist,fold,kind,pigment,data,low?flex:joint,low);
            }
            prevFlex=flex;last=node;
        }
    }

    static Renderer Place(Transform parent,Geometry g,Material material,string folder,string key)
    {
        Mesh mesh=g.Make(key);
        AssetDatabase.CreateAsset(mesh,folder+"/"+key+".asset");
        var obj=new GameObject(key);
        obj.transform.SetParent(parent,false);
        obj.AddComponent<MeshFilter>().sharedMesh=mesh;
        var renderer=obj.AddComponent<MeshRenderer>();
        renderer.sharedMaterial=material;
        renderer.shadowCastingMode=key.EndsWith("_Near")?ShadowCastingMode.On:ShadowCastingMode.Off;
        renderer.receiveShadows=true;
        renderer.lightProbeUsage=LightProbeUsage.Off;
        renderer.reflectionProbeUsage=ReflectionProbeUsage.Off;
        return renderer;
    }

    internal static void Install(Transform terrain,string directory,bool undo)
    {
        var container=terrain.Find(Group);
        if(container!=null) { Verify(terrain);return; }
        var shader=Shader.Find(Path);
        if(!shader || !shader.isSupported || ShaderUtil.ShaderHasError(shader))
            throw new InvalidOperationException("Check the Kagami/Leaf shader before planting.");
        var banks=terrain.GetComponentsInChildren<MeshFilter>(true)
            .Where(g=>g.name.StartsWith("Skirt",StringComparison.Ordinal))
            .OrderBy(g=>g.name,StringComparer.Ordinal).Take(Bands).ToArray();
        if(banks.Length!=Bands || banks.Any(g=>g.sharedMesh.vertexCount!=4214))
            throw new InvalidOperationException("Unexpected near bank topology.");
        int seed=SessionState.GetInt("Kagami.LeafSeed",DefaultSeed);
        string folder=AssetDatabase.GUIDToAssetPath(AssetDatabase.CreateFolder(directory,"LeafPatches"));
        if(string.IsNullOrEmpty(folder))throw new InvalidOperationException("Cannot create LeafPatches.");
        var material=new Material(shader);
        material.SetFloat("_Seed",seed & 65535);
        AssetDatabase.CreateAsset(material,folder+"/AlpineLeaf.mat");
        container=new GameObject(Group).transform;
        if(undo)Undo.RegisterCreatedObjectUndo(container.gameObject,"Plant alpine leaves");
        container.SetParent(terrain,false);
        int total=0,shoots=0,tris=0,coarse=0;
        // One paired set of meshes per 50 m. Pick the same physical band
        // on either side of the actual path, excluding station platforms.
        for(int i=0;i<Bands;i++)
        {
            var bank=banks[i];
            var v=bank.sharedMesh.vertices;
            var tri=bank.sharedMesh.triangles;
            var rows=new List<int>[602];
            for(int r=0;r<rows.Length;r++)rows[r]=new List<int>();
            for(int k=0;k<tri.Length;k+=3){
                int a=tri[k],b=tri[k+1],c=tri[k+2];
                if(Mathf.Min(a%7,b%7,c%7)!=1 || Mathf.Max(a%7,b%7,c%7)!=2)continue;
                rows[Mathf.Min(a,b,c)/7].Add(k);
            }
            for(int patch=0;patch<Segments;patch++)
            {
                int row=patch*20+10;
                var random=new Dice(unchecked((uint)seed^((uint)(i*Segments+patch+1)*0xac564b05u)));
                var origin=v[row*7];
                var near=new Geometry();
                var far=new Geometry();
                int clumps=i<7?4:3;
                for(int j=0;j<clumps;j++)
                {
                    int side=(j+patch+i)%2;
                    int sample=301*side+row+(int)(random.Unit()*14)-7;
                    var options=rows[sample];
                    if(options.Count!=2)throw new InvalidOperationException("Expected two bank triangles "+sample);
                    int k=options[(int)(random.Unit()*2)];
                    int a=tri[k],b=tri[k+1],c=tri[k+2];
                    int species=i<7?(random.Unit()<.56f?0:1):(random.Unit()<.6f?2:1);
                    int stems=3+(int)(random.Unit()*3);
                    float height=random.Between(.38f,.68f)*(1f-.043f*i);
                    float along=random.Between(.25f,.75f);
                    for(int stem=0;stem<stems;stem++){
                        // Barycentric planting on the visible triangle, not a
                        // height approximation. Prefer the edge nearest the trail.
                        float w=random.Between(.012f,.082f);
                        float h=along+random.Between(-.12f,.12f);
                        int u=a,d=b,e=c;
                        if(a%7==2 && b%7==1){u=b;d=a;}
                        if(u%7==2 && e%7==1){int swap=u;u=e;e=swap;}
                        if(d%7==2 && e%7==1){int swap=d;d=e;e=swap;}
                        float t=d%7==1?h:random.Between(.018f,.073f);
                        var local=(v[u]-origin)+(v[d]-v[u])*t+(v[e]-v[u])*w;
                        Shoot(random,near,far,local,species,height);
                        shoots++;
                    }
                }
                string key="Leaves_"+i.ToString("00")+"_"+patch.ToString("00");
                var node=new GameObject(key).transform;
                node.SetParent(container,false);
                node.position=bank.transform.TransformPoint(origin);
                node.rotation=bank.transform.rotation;
                var r0=Place(node,near,material,folder,key+"_Near");
                var r1=Place(node,far,material,folder,key+"_Mid");
                var lod=node.gameObject.AddComponent<LODGroup>();
                lod.SetLODs(new[]{new LOD(.42f,new[]{r0}),new LOD(.118f,new[]{r1})});
                lod.localReferencePoint=Vector3.zero;
                lod.size=23f;
                total+=near.leaves;
                tris+=r0.GetComponent<MeshFilter>().sharedMesh.triangles.Length/3;
                coarse+=r1.GetComponent<MeshFilter>().sharedMesh.triangles.Length/3;
            }
        }
        Debug.Log("Kagami leaves seed "+seed+" shoots "+shoots+" blades "+total+
                  " triangles "+tris+" mid "+coarse+" groups "+(Bands*Segments));
        Verify(terrain);
    }

    internal static void Verify(Transform terrain)
    {
        var group=terrain.Find(Group);
        if(!group || !group.gameObject.activeSelf || group.GetComponentsInChildren<Collider>(true).Length!=0)
            throw new InvalidOperationException("Missing understory or unintended collider.");
        var all=group.GetComponentsInChildren<LODGroup>(true);
        var renderers=group.GetComponentsInChildren<MeshRenderer>(true);
        if(all.Length!=Bands*Segments || renderers.Length!=all.Length*2 ||
           renderers.Select(r=>r.sharedMaterial).Distinct().Count()!=1 ||
           renderers[0].sharedMaterial.shader.name!=Path)
            throw new InvalidOperationException("Check leaf batches.");
        foreach(var lod in all){
            var levels=lod.GetLODs();
            if(levels.Length!=2 || levels.Any(l=>l.renderers.Length!=1 || !l.renderers[0]) ||
               levels[0].screenRelativeTransitionHeight<=levels[1].screenRelativeTransitionHeight ||
               levels[1].screenRelativeTransitionHeight<=0)
                throw new InvalidOperationException("Check leaf LOD "+lod.name);
        }
    }

    // Explicit replacement is limited to this generated hierarchy. The old
    // mesh assets remain intact for previous scenes, backups and undo.
    [MenuItem("Tools/Kagami/Regrow generated leaves")]
    public static void Regrow()
    {
        var scene=UnityEngine.SceneManagement.SceneManager.GetActiveScene();
        if(EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling ||
           UnityEngine.SceneManagement.SceneManager.sceneCount!=1 || string.IsNullOrEmpty(scene.path))
            throw new InvalidOperationException("Open one saved Kagami scene in edit mode.");
        var terrain=scene.GetRootGameObjects().Single(o=>o.name=="01   Relief + walkway").transform;
        Verify(terrain);
        var old=terrain.Find(Group);
        if(old.childCount!=Bands*Segments || old.GetComponentsInChildren<Transform>(true).Length!=1+3*Bands*Segments ||
           old.GetComponentsInChildren<Component>(true).Any(o=>!(o is Transform || o is MeshFilter || o is MeshRenderer || o is LODGroup)))
            throw new InvalidOperationException("Modified hierarchy. Keep the existing planting.");
        Undo.IncrementCurrentGroup();
        int id=Undo.GetCurrentGroup();
        Undo.SetCurrentGroupName("Regrow alpine understory");
        try
        {
            Undo.RecordObject(old.gameObject,"Keep previous planting");
            old.name=Group+" (previous)";
            Install(terrain,scene.path.Substring(0,scene.path.LastIndexOf('/')),true);
            Undo.DestroyObjectImmediate(old.gameObject);
            Undo.CollapseUndoOperations(id);
        }
        catch { Undo.RevertAllDownToGroup(id);throw; }
    }

    [MenuItem("Tools/Kagami/Randomize leaf seed for next generation")]
    public static void Randomize()
    {
        int seed=Guid.NewGuid().GetHashCode() & 65535;
        SessionState.SetInt("Kagami.LeafSeed",seed);
        Debug.Log("Kagami leaf seed for future plantings in this Editor session: "+seed);
    }
}
#endif
