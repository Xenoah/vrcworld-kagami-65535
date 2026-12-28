// Editor only. One draw per visible 50 m patch, shared across both verges.
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class KagamiMeadow
{
    const string Group="05   Alpine meadow";
    internal const string Path="Kagami/Meadow";
    const int Bands=14, Patches=15;
    static readonly Vector3 Up=Vector3.up;
    static Vector3 Ray(float t){return new Vector3(Mathf.Cos(t),0,Mathf.Sin(t));}
    static float Unit(System.Random r){return (float)r.NextDouble();}

    // Conservative projection of every paired walking strip. Occupancy tests
    // include the whole shoot, the maximum wind displacement and a margin.
    sealed class Walk
    {
        struct Span {public Vector3 a,d; public float length2,buffer;}
        readonly Dictionary<long,List<Span>> cells=new Dictionary<long,List<Span>>();
        static int Bin(float p){return Mathf.FloorToInt(p/16f);}
        static long Key(int x,int z){return ((long)x<<32) | unchecked((uint)z);}
        public Walk(MeshFilter[] all)
        {
            int paths=0;
            foreach(var part in all){
                if(!part.name.StartsWith("Deck_") && !part.name.StartsWith("Pass") && !part.name.StartsWith("Byway"))continue;
                paths++;
                var v=part.sharedMesh.vertices;
                for(int j=0;j<v.Length;j++)v[j]=part.transform.TransformPoint(v[j]);
                for(int j=2;j<v.Length;j+=2){
                    Vector3 a=.5f*(v[j-2]+v[j-1]),b=.5f*(v[j]+v[j+1]);
                    a.y=b.y=0;
                    float radius=.5f*Mathf.Max((v[j-2]-v[j-1]).magnitude,(v[j]-v[j+1]).magnitude)+.32f;
                    var span=new Span{a=a,d=b-a,length2=Mathf.Max(.0001f,(b-a).sqrMagnitude),buffer=radius*radius};
                    for(int x=Bin(Mathf.Min(a.x,b.x)-radius);x<=Bin(Mathf.Max(a.x,b.x)+radius);x++)
                    for(int z=Bin(Mathf.Min(a.z,b.z)-radius);z<=Bin(Mathf.Max(a.z,b.z)+radius);z++){
                        long key=Key(x,z);
                        if(!cells.TryGetValue(key,out var items))cells.Add(key,items=new List<Span>());
                        items.Add(span);
                    }
                }
            }
            if(paths!=39)throw new InvalidOperationException("Check main and alternate walks before planting.");
        }
        public bool Free(Vector3 p)
        {
            if(!cells.TryGetValue(Key(Bin(p.x),Bin(p.z)),out var items))return true;
            p.y=0;
            foreach(var s in items){
                var q=p-s.a;
                float t=Mathf.Clamp01(Vector3.Dot(q,s.d)/s.length2);
                if((q-t*s.d).sqrMagnitude<s.buffer)return false;
            }
            return true;
        }
    }

    sealed class Batch
    {
        readonly List<Vector3> vertices=new List<Vector3>();
        readonly List<Color32> tint=new List<Color32>();
        readonly List<Vector2> uv=new List<Vector2>(),traits=new List<Vector2>();
        readonly List<int> ids=new List<int>();
        readonly bool mid;
        float phase;
        public int Count {get{return vertices.Count;}}
        public Batch(bool reduced){mid=reduced;}
        void Add(Vector3 p,float x,float t,Color color,float flex,int kind)
        {
            vertices.Add(p);color.a=Mathf.Clamp01(flex);tint.Add(color);
            uv.Add(new Vector2(x,t));traits.Add(new Vector2(kind,phase));
        }
        void Face(int a,int b,int c){ids.Add(a);ids.Add(b);ids.Add(c);}
        // A narrow ribbon with a bent cross-section and a true pointed apex.
        void Blade(Vector3 root,Vector3 bend,Vector3 tip,Vector3 width,Color color,int kind,float flex,float end)
        {
            int k=Count;
            var foot=width*(mid?1.13f:kind==0?.73f:.14f);
            Add(root-foot,-1,0,color,flex,kind);Add(root+foot,1,0,color,flex,kind);
            if(!mid){
                float f=Mathf.Lerp(flex,end,.39f);
                Add(bend-width,-1,.55f,color,f,kind);
                Add(bend+width+Up*(.27f*width.magnitude),1,.55f,color,f,kind);
                Face(k,k+1,k+2);Face(k+1,k+3,k+2);k+=2;
            }
            Add(tip,0,1,color,end,kind);Face(k,k+1,k+2);
        }
        void Stalk(Vector3 root,Vector3 head,Color tintColor,float flex)
        {
            for(int j=0;j<(mid?1:2);j++){
                var w=Ray(phase+j*1.5708f)*(mid?.0035f:.0018f);
                int k=Count;
                Add(root-w,-1,0,tintColor,0,5);Add(root+w,1,0,tintColor,0,5);
                Add(head-w,-1,1,tintColor,flex,5);Add(head+w,1,1,tintColor,flex,5);
                Face(k,k+1,k+2);Face(k+1,k+3,k+2);
            }
        }
        public void Plant(Vector3 p,float seed,float wind,float height,int form,Color leaf,Color bloom)
        {
            phase=wind;
            bool rosette=form==1 || form==2;
            float angle=seed*6.283185f,flex=Mathf.Min(1,height*2.25f);
            Vector3 basePoint=p-.012f*Up;
            int blades=mid?4:rosette?10:8;
            for(int j=0;j<blades;j++){
                float theta=angle+2.39996f*j;
                var dir=Ray(theta);
                float age=(float)j/blades;
                float curl=.5f+.5f*Mathf.Cos(theta*2.12f);
                float rise=rosette?.047f+.06f*age:height*(.38f+.39f*age+.23f*curl);
                float reach=rosette?.126f-.081f*age:.067f+.091f*(1-age);
                var tip=basePoint+dir*reach+Up*rise;
                var bend=basePoint+dir*(reach*(rosette?.54f:.31f))+Up*(rise*(.61f+.14f*curl));
                float w=rosette?.019f+.007f*curl:.005f+.006f*curl;
                var color=leaf*(.73f+.27f*age+.12f*curl);
                Blade(basePoint,bend,tip,Ray(theta+1.57f)*w,color,rosette?1:0,0,rosette?.083f:flex);
            }
            if(form==0 || form==1)return;
            var head=p+Up*height+Ray(angle)*(.16f*height);
            Stalk(basePoint,head,leaf,flex);
            if(form==3){
                // Glumes climb in alternating pairs along the upper rachis.
                int n=mid?3:9;
                for(int j=0;j<n;j++){
                    float a=angle+j*2.84f,t=.71f+.27f*j/n;
                    var foot=Vector3.Lerp(basePoint,head,t);
                    var tip=foot+Ray(a)*(.023f*(1.43f-t))+Up*(height*(mid?.14f:.098f));
                    Blade(foot,Vector3.Lerp(foot,tip,.49f),tip,Ray(a+1.57f)*(mid?.012f:.0056f),
                        new Color(.92f,.738f,.376f),4,flex*t,flex);
                }
                return;
            }
            // Five petals rise around a conical pollen disc. All joints have
            // the same phase and flex, so the flower remains attached in wind.
            float r=.032f+.017f*seed;
            int centre=Count;
            Add(head+Up*.009f,0,.5f,new Color(1,.81f,.094f),flex,3);
            for(int j=0;j<5;j++){
                var edge=Ray(angle+1.256637f*j);
                Add(head+edge*(.34f*r),0,0,new Color(.98f,.49f,.066f),flex,3);
            }
            for(int j=0;j<5;j++){
                Face(centre,centre+1+j,centre+1+(j+1)%5);
                float a=angle+1.256637f*j+.6283f;
                var dir=Ray(a);
                var tip=head+r*(dir+Up*(.27f+.18f*Mathf.Cos(a)));
                Blade(head,head+r*(.69f*dir+.27f*Up),tip,Ray(a+1.57f)*(.39f*r),bloom,2,flex,flex);
            }
        }
        public Renderer Save(Transform parent,Material material,string folder,string key)
        {
            if(Count<1 || Count>65000)throw new InvalidOperationException("Check meadow count "+Count);
            var mesh=new Mesh{name=key};
            mesh.SetVertices(vertices);mesh.SetColors(tint);mesh.SetUVs(0,uv);mesh.SetUVs(1,traits);
            mesh.SetTriangles(ids,0);mesh.RecalculateNormals();mesh.RecalculateBounds();
            var b=mesh.bounds;b.Expand(.16f);mesh.bounds=b;
            AssetDatabase.CreateAsset(mesh,folder+"/"+key+".asset");
            var obj=new GameObject(key);
            obj.transform.SetParent(parent,false);
            obj.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=obj.AddComponent<MeshRenderer>();
            renderer.sharedMaterial=material;
            renderer.shadowCastingMode=mid?ShadowCastingMode.Off:ShadowCastingMode.TwoSided;
            renderer.receiveShadows=true;
            renderer.lightProbeUsage=LightProbeUsage.Off;
            renderer.reflectionProbeUsage=ReflectionProbeUsage.Off;
            return renderer;
        }
    }

    // Select one triangle from the first metre of shoulder. The two verges
    // use opposite diagonals. Weight the singleton corner explicitly.
    static Vector3 Sample(Vector3[] v,int[] indices,int face,Vector3 origin,float along,float offset)
    {
        int a=indices[face],b=indices[face+1],c=indices[face+2];
        if(a%7==b%7){int t=a;a=c;c=t;}
        else if(a%7==c%7){int t=a;a=b;b=t;}
        if(b%7!=c%7 || a%7+b%7!=1)throw new InvalidOperationException("Unexpected shoulder edge.");
        float weight=a%7==1?offset:1-offset;
        return Vector3.Lerp(Vector3.Lerp(v[b]-origin,v[c]-origin,along),v[a]-origin,weight);
    }

    internal static void Install(Transform terrain,string directory,bool undo)
    {
        if(terrain.Find(Group)){Verify(terrain);return;}
        var shader=Shader.Find(Path);
        if(!shader || !shader.isSupported || ShaderUtil.ShaderHasError(shader))
            throw new InvalidOperationException("Import Kagami/Meadow before planting.");
        var all=terrain.GetComponentsInChildren<MeshFilter>(true);
        var walk=new Walk(all);
        var banks=all.Where(m=>m.name.StartsWith("Skirt",StringComparison.Ordinal))
            .OrderBy(m=>m.name,StringComparer.Ordinal).Take(Bands).ToArray();
        if(banks.Length!=Bands || banks.Any(b=>b.sharedMesh.vertexCount!=4214))
            throw new InvalidOperationException("Expected 14 near banks.");
        var folder=AssetDatabase.GUIDToAssetPath(AssetDatabase.CreateFolder(directory,"MeadowPatches"));
        if(string.IsNullOrEmpty(folder))throw new InvalidOperationException("Cannot create meadow assets.");
        var material=new Material(shader);
        AssetDatabase.CreateAsset(material,folder+"/Meadow.mat");
        var group=new GameObject(Group).transform;
        if(undo)Undo.RegisterCreatedObjectUndo(group.gameObject,"Plant flower meadows");
        group.SetParent(terrain,false);
        int plants=0,flowers=0,spikes=0,nearCount=0,midCount=0;
        for(int cp=0;cp<Bands;cp++){
            var bank=banks[cp];
            Vector3[] v=bank.sharedMesh.vertices;
            var triangles=bank.sharedMesh.triangles;
            if(triangles.Length!=21600)throw new InvalidOperationException("Unexpected near bank mesh.");
            for(int patch=0;patch<Patches;patch++){
                var origin=v[(20*patch+10)*7];
                var rng=new System.Random(65535+cp*509+patch*23);
                var near=new Batch(false);var mid=new Batch(true);
                for(int side=0;side<2;side++)
                for(int row=20*patch;row<20*(patch+1);row++){
                    if(row<10 || row>=290)continue;
                    int face=(300*side+row)*36+(rng.Next(2)*3);
                    float elevation=5649f+bank.transform.TransformPoint(v[triangles[face]]).y;
                    bool high=elevation>=3500f;
                    float chance=high?.44f:elevation<3050f?.66f:.9f;
                    if(Unit(rng)>chance && near.Count!=0)continue;
                    float location=.24f+.52f*Unit(rng);
                    int groupSize=high?1+rng.Next(2):1+rng.Next(3);
                    for(int j=0;j<groupSize;j++){
                        float along=location+.17f*(Unit(rng)*2-1);
                        float edge=.44f+.5f*Unit(rng);
                        var p=Sample(v,triangles,face,origin,along,edge);
                        var world=bank.transform.TransformPoint(origin+p);
                        if(!walk.Free(world))continue;
                        float h=world.y+5649f;
                        float seed=Unit(rng),roll=Unit(rng);
                        int kind=high?(roll<.37f?2:1):(roll<.14f?2:roll<.19f?1:roll<(h<3050f?.34f:.57f)?3:0);
                        var lower=Color.Lerp(new Color(.21f,.36f,.064f),new Color(.58f,.69f,.185f),seed);
                        var golden=Color.Lerp(new Color(.41f,.48f,.144f),new Color(.85f,.69f,.27f),seed);
                        var alpine=Color.Lerp(new Color(.15f,.33f,.21f),new Color(.49f,.64f,.39f),seed);
                        var leaf=Color.Lerp(Color.Lerp(lower,golden,Mathf.InverseLerp(2920,3240,h)),
                            alpine,Mathf.InverseLerp(3410,3630,h));
                        var cream=new Color(1,.957f,.831f);
                        var violet=new Color(.535f,.396f,.944f);
                        var yellow=new Color(1,.746f,.077f);
                        var bloom=h<3050f?(seed<.66f?cream:yellow):high?(seed<.5f?cream:violet):(seed<.57f?violet:yellow);
                        float height=(.75f+.25f*Unit(rng))*(high?.174f:kind==3?.48f:kind==2?.32f:.359f);
                        float wind=world.x*.58f+world.z*.34f+seed*.38f;
                        near.Plant(p,seed,wind,height,kind,leaf,bloom);
                        mid.Plant(p,seed,wind,height,kind,leaf,bloom);
                        plants++;if(kind==2)flowers++;if(kind==3)spikes++;
                    }
                }
                var key="Meadow_"+cp.ToString("00")+"_"+patch.ToString("00");
                var node=new GameObject(key).transform;
                node.SetParent(group,false);
                node.position=bank.transform.TransformPoint(origin);
                node.rotation=bank.transform.rotation;
                var r0=near.Save(node,material,folder,key+"_Near");
                var r1=mid.Save(node,material,folder,key+"_Mid");
                var lod=node.gameObject.AddComponent<LODGroup>();
                lod.SetLODs(new[]{new LOD(.39f,new[]{r0}),new LOD(.14f,new[]{r1})});
                lod.localReferencePoint=Vector3.zero;lod.size=19f;
                nearCount+=near.Count;midCount+=mid.Count;
            }
        }
        Debug.Log("Kagami meadow plants "+plants+" flowers "+flowers+" panicles "+spikes+
            " vertices near "+nearCount+" mid "+midCount);
        Verify(terrain);
    }

    internal static void Verify(Transform terrain)
    {
        var group=terrain.Find(Group);
        if(!group || !group.gameObject.activeSelf || group.GetComponentsInChildren<Collider>(true).Length!=0)
            throw new InvalidOperationException("Check meadow hierarchy and colliders.");
        var lods=group.GetComponentsInChildren<LODGroup>(true);
        var renderers=group.GetComponentsInChildren<MeshRenderer>(true);
        if(lods.Length!=Bands*Patches || renderers.Length!=lods.Length*2 ||
           renderers.Select(r=>r.sharedMaterial).Distinct().Count()!=1 ||
           !renderers[0].sharedMaterial || renderers[0].sharedMaterial.shader.name!=Path)
            throw new InvalidOperationException("Check meadow batches.");
        foreach(var lod in lods){
            var levels=lod.GetLODs();
            if(levels.Length!=2 || levels.Any(l=>l.renderers.Length!=1 || !l.renderers[0]) ||
               levels[0].screenRelativeTransitionHeight<=levels[1].screenRelativeTransitionHeight ||
               levels[1].screenRelativeTransitionHeight<=0)
                throw new InvalidOperationException("Invalid meadow LOD "+lod.name);
            if(levels[0].renderers[0].shadowCastingMode!=ShadowCastingMode.TwoSided ||
               levels[1].renderers[0].shadowCastingMode!=ShadowCastingMode.Off ||
               levels.Any(l=>!l.renderers[0].receiveShadows))
                throw new InvalidOperationException("Check meadow shadows "+lod.name);
            var a=levels[0].renderers[0].GetComponent<MeshFilter>().sharedMesh;
            var b=levels[1].renderers[0].GetComponent<MeshFilter>().sharedMesh;
            if(!a || !b || a.vertexCount<=b.vertexCount || b.vertexCount==0)
                throw new InvalidOperationException("Invalid meadow mesh "+lod.name);
        }
    }
}
#endif
