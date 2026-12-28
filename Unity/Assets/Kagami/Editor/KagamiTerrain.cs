// Editor only. Use the actual near geometry even if a different LOD is rendered.
using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class KagamiTerrain
{
    // Keep one shared material per generated paint swatch. Existing scenes
    // may share their original Standard materials, so never edit them in place.
    internal static Material Finish(string hex,Color color)
    {
        var shader=Shader.Find("Kagami/Workshop");
        if(!shader)throw new InvalidOperationException("Missing Kagami/Workshop shader.");
        var m=new Material(shader);
        m.color=color;
        int finish=0;
        switch(hex)
        {
            case "9B6245": case "AC7953": case "A26B48": case "B27D55": case "955B3D":
            case "884932": case "9B6847": case "54422B": case "9D7047":
                finish=1;break;
            case "384853": case "CA873D": case "FFCC7B": case "A5F1FA": case "CFDEE4":
            case "4A5555": case "FFD276":
                finish=2;break;
            case "ECD6A7": case "FA7E25": case "FF691D":
                finish=3;break;
            case "283A43":
                finish=4;break;
        }
        m.SetFloat("_Finish",finish);
        m.SetFloat("_Metallic",finish==2 ? .80f : 0f);
        m.SetFloat("_Glossiness",finish==1 ? .31f:finish==2 ? .62f:finish==3 ? .18f:finish==4 ? .26f:.35f);
        return m;
    }

    static int Refinish(Scene scene)
    {
        var folder=scene.path.Substring(0,scene.path.LastIndexOf('/')+1);
        var prefix=folder+"Stone";
        var paints=new System.Collections.Generic.Dictionary<Material,Material>();
        foreach(var r in scene.GetRootGameObjects().SelectMany(o=>o.GetComponentsInChildren<MeshRenderer>(true)))
        {
            var old=r.sharedMaterial;
            if(!old || !old.shader || old.shader.name!="Standard")continue;
            var path=AssetDatabase.GetAssetPath(old);
            if(!path.StartsWith(prefix,StringComparison.Ordinal) || !path.EndsWith(".mat") ||
               path.Length!=prefix.Length+10)continue;
            string hex=path.Substring(prefix.Length,6);
            if(hex.Any(c=>"0123456789ABCDEF".IndexOf(c)<0))continue;
            if(!paints.TryGetValue(old,out var fresh))
            {
                fresh=Finish(hex,old.color);
                AssetDatabase.CreateAsset(fresh,AssetDatabase.GenerateUniqueAssetPath(folder+"Finish"+hex+".mat"));
                paints.Add(old,fresh);
            }
            Undo.RecordObject(r,"Kagami materials");
            r.sharedMaterial=fresh;
        }
        return paints.Count;
    }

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

    static Renderer Lake(Transform root)
    {
        var renderer=root.GetComponentsInChildren<MeshRenderer>(true).Single(x=>x.name=="Lake");
        var m=renderer.sharedMaterial;
        if(!m || !m.shader || m.shader.name!="Kagami/AlpineWater" || m.GetFloat("_Falls")!=0 ||
           !m.HasProperty("_LakeReady"))
            throw new InvalidOperationException("Expected the CP00 AlpineWater material and M40 shader.");
        return renderer;
    }

    static void CheckWater(Material m)
    {
        var view=m.GetTexture("_LakeView") as Texture2D;
        var field=m.GetTexture("_LakeField") as Texture2D;
        if(m.GetFloat("_LakeReady")!=1 || !view || !field || view.width!=2048 ||
           view.height!=512 || field.width!=512 || field.height!=512 ||
           view.wrapMode!=TextureWrapMode.Repeat || field.wrapMode!=TextureWrapMode.Repeat)
            throw new InvalidOperationException("Check the M40 lake textures.");
    }

    static Texture2D Data(string name,int width)
    {
        byte[] pixels=System.IO.File.ReadAllBytes("Assets/Kagami/Editor/"+name+".bytes");
        if(pixels.Length!=width*512*4)throw new InvalidOperationException("Bad "+name+" data.");
        var texture=new Texture2D(width,512,TextureFormat.RGBA32,true,true);
        texture.name=name;
        texture.filterMode=FilterMode.Trilinear;
        texture.wrapMode=TextureWrapMode.Repeat;
        texture.anisoLevel=2;
        texture.SetPixelData<byte>(pixels,0);
        texture.Apply(true,false);
        return texture;
    }

    static void InstallWater(Transform root,bool undo)
    {
        var lake=Lake(root);
        var old=lake.sharedMaterial;
        if(old.GetFloat("_LakeReady")==1) { CheckWater(old);return; }
        // The old material may also be used by another scene. Leave it intact.
        var path=AssetDatabase.GetAssetPath(old);
        if(!path.StartsWith("Assets/") || !path.EndsWith(".mat"))
            throw new InvalidOperationException("Expected a saved lake material in Assets.");
        path=AssetDatabase.GenerateUniqueAssetPath(path.Substring(0,path.LastIndexOf('/')+1)+"LakeM40.mat");
        var view=Data("LakeView",2048);
        var field=Data("LakeField",512);
        var mat=new Material(old);
        mat.SetTexture("_LakeView",view);
        mat.SetTexture("_LakeField",field);
        mat.SetFloat("_LakeReady",1);
        mat.SetFloat("_Breeze",1);
        CheckWater(mat);
        string dir=path.Substring(0,path.LastIndexOf('/')+1);
        AssetDatabase.CreateAsset(view,AssetDatabase.GenerateUniqueAssetPath(dir+"LakeView.asset"));
        AssetDatabase.CreateAsset(field,AssetDatabase.GenerateUniqueAssetPath(dir+"LakeField.asset"));
        AssetDatabase.CreateAsset(mat,path);
        if(undo)Undo.RecordObject(lake,"Use CP00 lake capture");
        lake.sharedMaterial=mat;
    }

    internal static int Install(Transform root,bool undo)
    {
        var parts=FindGround(root);
        InstallWater(root,undo);
        int added=0;
        foreach(var f in parts)
        {
            if(f.GetComponent<MeshCollider>())continue;
            MeshCollider c;
            if(undo)c=Undo.AddComponent<MeshCollider>(f.gameObject);
            else
                c=f.gameObject.AddComponent<MeshCollider>();
            c.sharedMesh=f.sharedMesh;
            added++;
        }
        return added;
    }

    internal static void Check(Transform root)
    {
        CheckWater(Lake(root).sharedMaterial);
        foreach(var f in FindGround(root))
            if(!f.GetComponent<MeshCollider>())
                throw new InvalidOperationException("Missing ground: "+f.name);
        foreach(var f in root.GetComponentsInChildren<MeshFilter>(true))
            if((f.name.StartsWith("MidSkirt") || f.name.StartsWith("FarSkirt") ||
                f.name.StartsWith("MidRidge") || f.name.StartsWith("FarRidge") ||
                f.name=="Lake") && f.GetComponent<Collider>())
                throw new InvalidOperationException("Unexpected duplicate or water collision: "+f.name);
    }

#if UNITY_EDITOR
    // The two ivory inscriptions are part of Park, not TMP objects. Only
    // read their vertex/index arrays. Keep the other meshes and the old
    // shared assets intact so that undo and other scenes remain independent.
    internal static void InstallName(Scene scene,Transform root,string directory)
    {
        const string source="Assets/Kagami/Editor/";
        var ids=new[]{"Board00_FAECD0","Board32_FAECD0"};
        var all=root.GetComponentsInChildren<MeshFilter>(true);
        var boards=ids.Select(id=>all.Single(f=>f.name==id)).ToArray();
        var verts=new Vector3[2][];
        var tris=new int[2][];
        using(var r=new System.IO.BinaryReader(System.IO.File.OpenRead(source+"Park.bytes")))
        {
            if(System.Text.Encoding.ASCII.GetString(r.ReadBytes(4))!="KAG1")
                throw new System.IO.InvalidDataException("Unexpected park header.");
            while(r.BaseStream.Position<r.BaseStream.Length)
            {
                string name=System.Text.Encoding.ASCII.GetString(r.ReadBytes(40)).TrimEnd('\0');
                string color=System.Text.Encoding.ASCII.GetString(r.ReadBytes(6));
                int n=r.ReadInt32(),nt=r.ReadInt32();
                long size=12L*(n+(long)nt);
                if(n<1 || n>200000 || nt<1 || nt>400000 || size>r.BaseStream.Length-r.BaseStream.Position)
                    throw new System.IO.InvalidDataException("Invalid park block: "+name);
                int k=Array.IndexOf(ids,name);
                if(k<0) { r.BaseStream.Position+=size;continue; }
                if(verts[k]!=null || color!="FAECD0" || n>=65535)
                    throw new System.IO.InvalidDataException("Invalid inscription: "+name);
                verts[k]=new Vector3[n];
                for(int j=0;j<n;j++)
                {
                    var v=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                    if(!(v.sqrMagnitude<1e9f))throw new System.IO.InvalidDataException("Invalid inscription position.");
                    verts[k][j]=v;
                }
                tris[k]=new int[nt*3];
                for(int j=0;j<tris[k].Length;j++)
                {
                    int v=r.ReadInt32();
                    if(v<0 || v>=n)throw new System.IO.InvalidDataException("Invalid inscription index.");
                    tris[k][j]=v;
                }
            }
        }
        for(int k=0;k<2;k++)
            if(verts[k]==null || !boards[k].sharedMesh || !boards[k].sharedMesh.isReadable ||
               !boards[k].sharedMesh.name.StartsWith(ids[k],StringComparison.Ordinal) ||
               boards[k].GetComponent<MeshCollider>())
                throw new InvalidOperationException("Check the generated inscription: "+ids[k]);

        var atlas=scene.GetRootGameObjects().SelectMany(o=>o.GetComponentsInChildren<KagamiAtlas>(true)).Single();
        var charts=scene.GetRootGameObjects().SelectMany(o=>o.GetComponentsInChildren<MeshRenderer>(true))
            .Where(r=>r.name=="Camp chart" || r==atlas.sheet).ToArray();
        var old=atlas.sheet.sharedMaterial;
        if(charts.Length!=10 || !old || !old.shader || old.shader.name!="Unlit/Texture" ||
           charts.Any(r=>r.sharedMaterial!=old))
            throw new InvalidOperationException("Expected the shared material on all nine camp maps and the portable map.");
        var prior=old.GetTexture("_MainTex") as Texture2D;
        var pixels=System.IO.File.ReadAllBytes(source+"Atlas.bytes");
        if(pixels.Length!=2048*1024*4 || !prior || prior.width!=2048 || prior.height!=1024 ||
           !prior.isReadable || prior.format!=TextureFormat.RGBA32)
            throw new InvalidOperationException("Check the generated RGBA32 route atlas.");
        // The raw array also contains mip levels. Compare level zero only.
        bool updateMap=!prior.GetRawTextureData().Take(pixels.Length).SequenceEqual(pixels);
        for(int k=0;k<2;k++)
        {
            var previous=boards[k].sharedMesh;
            if(previous.vertices.SequenceEqual(verts[k]) && previous.triangles.SequenceEqual(tris[k]))continue;
            var mesh=new Mesh {name=ids[k]};
            mesh.vertices=verts[k];
            mesh.triangles=tris[k];
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            AssetDatabase.CreateAsset(mesh,AssetDatabase.GenerateUniqueAssetPath(directory+"/"+ids[k]+"_Name.asset"));
            Undo.RecordObject(boards[k],"Update 鏡影岳 inscription");
            boards[k].sharedMesh=mesh;
        }
        if(!updateMap)return;
        var image=new Texture2D(2048,1024,TextureFormat.RGBA32,true,false);
        image.name="Route atlas";
        image.wrapMode=TextureWrapMode.Clamp;
        image.filterMode=FilterMode.Trilinear;
        image.anisoLevel=4;
        image.SetPixelData<byte>(pixels,0);
        image.Apply(true,false);
        AssetDatabase.CreateAsset(image,AssetDatabase.GenerateUniqueAssetPath(directory+"/Atlas_Name.asset"));
        var ink=new Material(old);
        ink.SetTexture("_MainTex",image);
        AssetDatabase.CreateAsset(ink,AssetDatabase.GenerateUniqueAssetPath(directory+"/Atlas_Name.mat"));
        foreach(var chart in charts)
        {
            Undo.RecordObject(chart,"Update 鏡影岳 map");
            chart.sharedMaterial=ink;
        }
    }
#endif

    // No scene recreation, no CP or pipeline edits, no asset deletion and no automatic save.
    [MenuItem("Tools/Kagami/Apply M43 to current scene")]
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
        if(SceneManager.sceneCount!=1 || string.IsNullOrEmpty(scene.path))
            throw new InvalidOperationException("Open only the saved KAGAMI scene.");
        Undo.IncrementCurrentGroup();
        int group=Undo.GetCurrentGroup();
        Undo.SetCurrentGroupName("Kagami M43");
        try
        {
            int count=Install(root,true);
            int finishes=Refinish(scene);
#if UNITY_EDITOR
            var directory=scene.path.Substring(0,scene.path.LastIndexOf('/'));
            KagamiLeaves.Install(root,directory,true);
            KagamiMeadow.Install(root,directory,true);
            KagamiObstacle.Install(root,directory,true);
            KagamiSun.Install(root,directory,true);
            InstallName(scene,root,directory);
#endif
            Check(root);
            Debug.Log("Kagami M43: added "+count+" terrain colliders and "+finishes+" shared finishes. Run Verify generated trail before saving.");
            Undo.CollapseUndoOperations(group);
        }
        catch
        {
            Undo.RevertAllDownToGroup(group);
            throw;
        }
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
