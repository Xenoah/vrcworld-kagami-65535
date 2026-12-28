#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

// Editor bake only. Keep the physics hierarchy outside all renderer LODGroups.
// The Park source stores each primitive in a contiguous range of vertex IDs.
// Reuse its actual surface, including the taper and lean of the 5-sided stems.
public static class KagamiObstacle
{
    const string Group="05   Trail obstacles";
    static readonly HashSet<string> Stone=new HashSet<string>{
        "435450","545B54","625D50","7493AE","BBD1DF","DAECF4", // scree
        "42789E","64B7CF","98D6E5" // three matching layers of ice outcrops
    };

    static string Kind(string band,string paint)
    {
        bool flora=band.StartsWith("Flora",StringComparison.Ordinal);
        if((flora || band=="BC") && paint=="553D32")return "Trunk";
        if(flora && Stone.Contains(paint) ||
           band=="BC" && (paint=="364C44" || paint=="45584B" || paint=="4D6150" || paint=="3F5148") ||
           band=="Peak" && (paint=="DCEEF6" || paint=="EBF6FF" || paint=="9FB3C9") ||
           band=="Falls" && (paint=="354841" || paint=="505C52" || paint=="364143" || paint=="2A4840"))
            return "Rock";
        if(band.StartsWith("Markers_",StringComparison.Ordinal) && (paint=="193340" || paint=="FB6929"))
            return "Marker";
        if(band.StartsWith("Guides",StringComparison.Ordinal) && paint=="193643")return "Wand";
        if(band=="Cross17" && paint=="CFDEE4")return "Post";
        // CP19 already has a physical cliff wall and upper barrier. Do not
        // duplicate them or put a collider across the local moving foot plate.
        if(band=="BC" || band=="Pier" || band=="Lookout" || band=="Falls" || band=="Peak" ||
           band.StartsWith("Board",StringComparison.Ordinal) || band.StartsWith("Mount",StringComparison.Ordinal) ||
           band.StartsWith("Lab",StringComparison.Ordinal) || band.StartsWith("Rest",StringComparison.Ordinal))
            if(paint=="884932" || paint=="193643" || paint=="384853")return "Post";
        return null;
    }

    sealed class Batch
    {
        public Vector3 pivot;
        public readonly List<Vector3> vertices=new List<Vector3>();
        public readonly List<int> triangles=new List<int>();
        public int pieces;

        public void Add(Vector3[] points,int first,int end,int[] indices,int a,int b)
        {
            if(pieces++==0)pivot=points[first];
            int shift=vertices.Count-first;
            for(int j=first;j<end;j++)vertices.Add(points[j]-pivot);
            for(int j=a;j<b;j++)triangles.Add(indices[j]+shift);
        }
    }

    // A box starts with the bottom and then the top quad, before its sides.
    // Link the entire index range before deciding where each primitive ends.
    static void Collect(Dictionary<string,Batch> plan,Transform root,MeshFilter source)
    {
        int split=source.name.LastIndexOf('_');
        if(split<0)return;
        string band=source.name.Substring(0,split);
        string kind=Kind(band,source.name.Substring(split+1));
        if(kind==null)return;
        var mesh=source.sharedMesh;
        if(mesh==null || mesh.name!=source.name || !source.gameObject.activeInHierarchy ||
           source.GetComponent<Collider>()!=null)
            throw new InvalidOperationException("Review obstacle source: "+source.name);
        var points=mesh.vertices;
        var indices=mesh.triangles;
        var last=new int[points.Length];
        for(int j=0;j<points.Length;j++)
            points[j]=root.InverseTransformPoint(source.transform.TransformPoint(points[j]));
        for(int j=0;j<indices.Length;j+=3)
        {
            int x=indices[j],y=indices[j+1],z=indices[j+2];
            int lo=Math.Min(x,Math.Min(y,z));
            last[lo]=Math.Max(last[lo],Math.Max(x,Math.Max(y,z)));
        }
        string id="Obstacle "+kind+" "+band;
        int cursor=0;
        for(int first=0,end=0;first<points.Length;first=end)
        {
            end=first+1;
            var min=points[first];var max=min;
            for(int k=first;k<end;k++)
            {
                end=Math.Max(end,last[k]+1);
                var p=points[k];
                min.x=Math.Min(min.x,p.x);min.y=Math.Min(min.y,p.y);min.z=Math.Min(min.z,p.z);
                max.x=Math.Max(max.x,p.x);max.y=Math.Max(max.y,p.y);max.z=Math.Max(max.z,p.z);
            }
            int a=cursor;
            while(cursor<indices.Length && indices[cursor]<end)
            {
                if(indices[cursor++]<first)throw new InvalidOperationException("Park ordering: "+source.name);
            }
            if(cursor==a || cursor%3!=0)throw new InvalidOperationException("Park component: "+source.name);
            var span=max-min;
            // Loose eight-vertex chips beside the walking line are visual
            // dressing. Keep the large fork boulders and every four-ring rock.
            if(kind=="Rock" && end-first==8 && span.y<.95f)continue;
            // Exclude horizontal rails, labels, benches and display housings.
            if((kind=="Post" || kind=="Wand") &&
               (span.y<.80f || span.x>.75f || span.z>.75f || span.y<1.6f*Math.Max(span.x,span.z)))continue;
            if(!plan.TryGetValue(id,out var batch))plan[id]=batch=new Batch();
            batch.Add(points,first,end,indices,a,cursor);
        }
        if(cursor!=indices.Length)throw new InvalidOperationException("Incomplete mesh: "+source.name);
    }

    static Dictionary<string,Batch> Plan(Transform terrain)
    {
        var plan=new Dictionary<string,Batch>();
        foreach(var f in terrain.GetComponentsInChildren<MeshFilter>(true).OrderBy(f=>f.name,StringComparer.Ordinal))
            Collect(plan,terrain,f);
        if(plan.Values.Any(b=>b.vertices.Count>=65535) ||
           plan.Where(x=>x.Key.StartsWith("Obstacle Trunk ")).Sum(x=>x.Value.pieces)!=958 ||
           plan.Where(x=>x.Key.StartsWith("Obstacle Marker ")).Sum(x=>x.Value.pieces)!=1924 ||
           plan.Where(x=>x.Key.StartsWith("Obstacle Rock ")).Sum(x=>x.Value.pieces)<2300 ||
           plan.Where(x=>x.Key.StartsWith("Obstacle Wand ")).Sum(x=>x.Value.pieces)<640)
            throw new InvalidOperationException("Expected KAGAMI near rocks, stems and trail markers.");
        return plan;
    }

    internal static int Install(Transform terrain,string directory,bool undo)
    {
        if(terrain.Find(Group)!=null){Verify(terrain);return 0;}
        var plan=Plan(terrain);
        string folder=AssetDatabase.GUIDToAssetPath(AssetDatabase.CreateFolder(directory,"ObstacleMeshes"));
        if(string.IsNullOrEmpty(folder))throw new InvalidOperationException("Cannot create ObstacleMeshes.");
        var holder=new GameObject(Group).transform;
        if(undo)Undo.RegisterCreatedObjectUndo(holder.gameObject,"Install trail obstacles");
        holder.SetParent(terrain,false);
        foreach(var item in plan)
        {
            var b=item.Value;
            var mesh=new Mesh{name=item.Key,vertices=b.vertices.ToArray(),triangles=b.triangles.ToArray()};
            mesh.RecalculateBounds();
            AssetDatabase.CreateAsset(mesh,folder+"/"+item.Key+".asset");
            var obj=new GameObject(item.Key);
            obj.transform.SetParent(holder,false);
            obj.transform.localPosition=b.pivot;
            obj.AddComponent<MeshCollider>().sharedMesh=mesh;
        }
        Verify(terrain);
        return plan.Count;
    }

    internal static void Verify(Transform terrain)
    {
        var holder=terrain.Find(Group);
        if(holder==null || !holder.gameObject.activeInHierarchy || holder.GetComponentsInChildren<LODGroup>(true).Length!=0)
            throw new InvalidOperationException("Missing static obstacle group.");
        var plan=Plan(terrain);
        var colliders=holder.GetComponentsInChildren<Collider>(true);
        if(holder.childCount!=plan.Count || colliders.Length!=plan.Count)
            throw new InvalidOperationException("Unexpected obstacle count.");
        int pieces=0,faces=0;
        foreach(var c in colliders)
        {
            var mc=c as MeshCollider;
            if(mc==null || mc.convex || !mc.enabled || mc.isTrigger || !mc.gameObject.activeInHierarchy ||
               mc.transform.parent!=holder || mc.sharedMesh==null || mc.sharedMesh.name!=mc.name ||
               !plan.TryGetValue(mc.name,out var batch))
                throw new InvalidOperationException("Invalid obstacle: "+c.name);
            plan.Remove(mc.name);
            var v=mc.sharedMesh.vertices;
            if(v.Length!=batch.vertices.Count || !mc.sharedMesh.triangles.SequenceEqual(batch.triangles))
                throw new InvalidOperationException("Obstacle topology: "+mc.name);
            for(int j=0;j<v.Length;j++)
            {
                var p=terrain.InverseTransformPoint(mc.transform.TransformPoint(v[j]));
                if(!((p-(batch.pivot+batch.vertices[j])).sqrMagnitude<.000004f))
                    throw new InvalidOperationException("Obstacle alignment: "+mc.name);
            }
            pieces+=batch.pieces;
            faces+=batch.triangles.Count/3;
        }
        Debug.Log("Kagami obstacles: "+pieces+" components, "+faces+" faces, "+colliders.Length+" static meshes.");
    }
}
#endif
