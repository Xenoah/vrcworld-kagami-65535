// Editor only. Use the actual near geometry even if a different LOD is rendered.
using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class KagamiTerrain
{
    internal static bool Solid(string id)
    {
        return id.StartsWith("Skirt",StringComparison.Ordinal) ||
               id.StartsWith("Berm",StringComparison.Ordinal) ||
               id.StartsWith("Rampart",StringComparison.Ordinal) ||
               id.StartsWith("Ridge",StringComparison.Ordinal);
    }

    static MeshFilter[] FindGround(Transform root)
    {
        var all=root.GetComponentsInChildren<MeshFilter>(true);
        var parts=all.Where(x=>Solid(x.name)).ToArray();
        if(parts.Length!=76 || parts.Select(x=>x.name.Split('_')[0]).Distinct().Count()!=76 ||
           parts.Count(x=>x.name.StartsWith("Skirt"))!=32 || parts.Count(x=>x.name.StartsWith("Ridge"))!=39 ||
           parts.Count(x=>x.name.StartsWith("Berm"))!=3 || parts.Count(x=>x.name.StartsWith("Rampart"))!=2 ||
           all.Count(x=>x.name.StartsWith("Deck_"))!=32 || all.Count(x=>x.name.StartsWith("Byway"))!=3 ||
           all.Count(x=>x.name.StartsWith("Pass"))!=4)
            throw new InvalidOperationException("Expected the complete KAGAMI route 3 relief.");
        foreach(var f in parts)
        {
            if(f.sharedMesh==null || f.sharedMesh.name!=f.name || !f.gameObject.activeInHierarchy)
                throw new InvalidOperationException("Unexpected terrain geometry: "+f.name);
            var c=f.GetComponent<Collider>();
            var mc=c as MeshCollider;
            if(c && (!mc || mc.sharedMesh!=f.sharedMesh || mc.convex || mc.isTrigger || !mc.enabled))
                throw new InvalidOperationException("Existing collider needs review: "+f.name);
        }
        return parts;
    }

    internal static int Install(Transform root,bool undo)
    {
        var parts=FindGround(root);
        int added=0;
        foreach(var f in parts)
        {
            if(f.GetComponent<MeshCollider>())continue;
            MeshCollider c;
#if UNITY_EDITOR
            if(undo)c=Undo.AddComponent<MeshCollider>(f.gameObject);
            else
#endif
            c=f.gameObject.AddComponent<MeshCollider>();
            c.sharedMesh=f.sharedMesh;
            added++;
        }
        return added;
    }

    internal static void Check(Transform root)
    {
        foreach(var f in FindGround(root))
            if(!f.GetComponent<MeshCollider>())
                throw new InvalidOperationException("Missing ground: "+f.name);
        foreach(var f in root.GetComponentsInChildren<MeshFilter>(true))
            if((f.name.StartsWith("MidSkirt") || f.name.StartsWith("FarSkirt") ||
                f.name.StartsWith("MidRidge") || f.name.StartsWith("FarRidge") ||
                f.name=="Lake") && f.GetComponent<Collider>())
                throw new InvalidOperationException("Unexpected duplicate or water collision: "+f.name);
    }

    // No scene recreation, no CP or pipeline edits, no asset deletion and no automatic save.
    [MenuItem("Tools/Kagami/Apply M40 to current scene")]
    public static void Upgrade()
    {
        if(EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling)
            throw new InvalidOperationException("Wait for edit mode and compilation.");
        var scene=SceneManager.GetActiveScene();
        var root=scene.GetRootGameObjects().Single(o=>o.name=="01   Relief + walkway").transform;
        var log=scene.GetRootGameObjects().SelectMany(o=>o.GetComponentsInChildren<KagamiLog>(true)).Single();
        if(log.stations==null || log.stations.Length!=33 ||
            Vector3.Distance(log.stations[0].position,new Vector3(-73.06925f,-3199.88f,-6214.9914f))>.01f ||
            Mathf.Abs(log.stations[32].position.y-904.62f)>.01f)
            throw new InvalidOperationException("Select the existing KAGAMI 65535 route 3 scene.");
#if UNITY_EDITOR
        if(SceneManager.sceneCount!=1 || string.IsNullOrEmpty(scene.path))
            throw new InvalidOperationException("Open only the saved KAGAMI scene.");
        Undo.IncrementCurrentGroup();
        int group=Undo.GetCurrentGroup();
        Undo.SetCurrentGroupName("Kagami M40");
        try
        {
#endif
            int count=Install(root,true);
            Check(root);
            Debug.Log("Kagami M40: added "+count+" terrain colliders. Run Verify generated trail before saving.");
#if UNITY_EDITOR
            Undo.CollapseUndoOperations(group);
        }
        catch
        {
            Undo.RevertAllDownToGroup(group);
            throw;
        }
#endif
    }

    // Sample triangle interiors along both sides. Raycast the named collider so
    // the deeper hillside cannot conceal a missing shoulder or a flipped face.
    internal static int Probe()
    {
        int probes=0;
        foreach(var root in SceneManager.GetActiveScene().GetRootGameObjects())
        foreach(var c in root.GetComponentsInChildren<MeshCollider>(true))
        {
            bool bank=c.name.StartsWith("Skirt");
            if(!bank && !c.name.StartsWith("Berm") && !c.name.StartsWith("Rampart"))continue;
            var v=c.sharedMesh.vertices;
            var t=c.sharedMesh.triangles;
            int count=0;
            for(int i=0;i<t.Length;i+=3)
            {
                if(bank && t[i]%7!=0 && t[i+1]%7!=0 && t[i+2]%7!=0)continue;
                var a=v[t[i]];var b=v[t[i+1]];var d=v[t[i+2]];
                if(Vector3.Cross(b-a,d-a).normalized.y<.58f)continue;
                var p=c.transform.TransformPoint(a+((b-a)+(d-a))*(1f/3f));
                RaycastHit hit;
                if(!c.Raycast(new Ray(p+Vector3.up*.25f,Vector3.down),out hit,.5f) ||
                   Mathf.Abs(p.y-hit.point.y)>.02f)
                    throw new InvalidOperationException("Terrain ray: "+c.name+" at "+p);
                count++;
            }
            if(count<(bank?1200:200))throw new InvalidOperationException("Insufficient terrain support: "+c.name);
            probes+=count;
        }
        return probes;
    }
}
