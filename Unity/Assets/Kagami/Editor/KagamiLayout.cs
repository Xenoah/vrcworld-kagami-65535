using System;
using System.Collections.Generic;
using System.IO;
using System.Globalization;
using System.Text;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UdonSharpEditor;
using VRC.SDK3.Components;
using Object = UnityEngine.Object;

public static class KagamiLayout
{
    const string Source = "Assets/Kagami/Editor/";
    static string dest;
    static readonly Dictionary<string,Material> palette = new Dictionary<string,Material>();

    static Material Paint(string hex, bool glow=false)
    {
        string key = (glow ? "Glow" : "Stone") + hex;
        if (!palette.TryGetValue(key, out var m))
        {
            ColorUtility.TryParseHtmlString("#"+hex, out Color c);
            m = new Material(Shader.Find(glow ? "Unlit/Color" : "Standard"));
            m.color = c;
            if (!glow) m.SetFloat("_Glossiness",.12f);
            AssetDatabase.CreateAsset(m, dest + "/" + key + ".mat");
            palette[key] = m;
        }
        return m;
    }

    static GameObject Node(string title, Transform parent, Vector3 pos)
    {
        var o = new GameObject(title);
        o.transform.SetParent(parent,false);
        o.transform.position = pos;
        return o;
    }

    static GameObject Block(string title, Transform parent, Vector3 pos, Quaternion q, Vector3 size, Material mat, bool floor)
    {
        var o=GameObject.CreatePrimitive(PrimitiveType.Cube);
        o.name=title; o.transform.SetParent(parent,false); o.transform.position=pos;
        o.transform.rotation=q; o.transform.localScale=size; o.GetComponent<Renderer>().sharedMaterial=mat;
        if (!floor) Object.DestroyImmediate(o.GetComponent<Collider>());
        return o;
    }

    static TextMesh Label(Transform t, string words, Vector3 delta, float scale)
    {
        var o=Node("Label",t.parent,t.position+t.rotation*delta);o.transform.rotation=t.rotation;
        var txt=o.AddComponent<TextMesh>();
        txt.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf"); o.GetComponent<MeshRenderer>().sharedMaterial=txt.font.material; txt.fontSize=64;txt.characterSize=scale;txt.anchor=TextAnchor.MiddleCenter;
        txt.alignment=TextAlignment.Center;txt.text=words;return txt;
    }

    [MenuItem("Tools/Kagami/Create new trail study")]
    public static void Create()
    {
        if(EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling)
            throw new InvalidOperationException("Wait until edit mode and compilation are complete.");
        if(!File.Exists(Source+"Park.bytes") || !File.Exists(Source+"Stations.csv"))
            throw new FileNotFoundException("Place Kagami directly inside Assets before running.");
        if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        dest=AssetDatabase.GUIDToAssetPath(AssetDatabase.CreateFolder("Assets","KagamiStudy"));
        palette.Clear();
        var geo=Node("01   Relief + walkway",null,Vector3.zero).transform;
        var cp=Node("02   Stations",null,Vector3.zero).transform;
        var misc=Node("03   Signals",null,Vector3.zero).transform;
        using(var r=new BinaryReader(File.OpenRead(Source+"Park.bytes")))
        {
            if (Encoding.ASCII.GetString(r.ReadBytes(4))!="KAG1") throw new InvalidDataException();
            while(r.BaseStream.Position < r.BaseStream.Length)
            {
                var name=Encoding.ASCII.GetString(r.ReadBytes(40)).TrimEnd('\0');
                var color=Encoding.ASCII.GetString(r.ReadBytes(6));
                int n=r.ReadInt32(), nt=r.ReadInt32();
                if(n<1||n>200000||nt<1||nt>400000) throw new InvalidDataException();
                var verts=new Vector3[n];
                for(int i=0;i<n;i++) verts[i]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                var tris=new int[nt*3];
                for(int i=0;i<tris.Length;i++) tris[i]=r.ReadInt32();
                var mesh=new Mesh { name=name, indexFormat=UnityEngine.Rendering.IndexFormat.UInt32 };
                mesh.vertices=verts;mesh.triangles=tris;mesh.RecalculateNormals();mesh.RecalculateBounds();
                AssetDatabase.CreateAsset(mesh,dest+"/"+name+".asset");
                var go=Node(name,geo,Vector3.zero);
                go.AddComponent<MeshFilter>().sharedMesh=mesh;
                go.AddComponent<MeshRenderer>().sharedMaterial=Paint(color);
                if(name.StartsWith("Deck_")) go.AddComponent<MeshCollider>().sharedMesh=mesh;
            }
        }
        var rows=File.ReadAllLines(Source+"Stations.csv");
        if (rows.Length!=34) throw new InvalidDataException();
        var pts=new Transform[33];
        var lamps=new GameObject[9];
        var navy=Paint("14384C");var orange=Paint("FD9B27",true);
        for(int i=0;i<33;i++)
        {
            var a=Array.ConvertAll(rows[i+1].Split(','),s=>float.Parse(s,CultureInfo.InvariantCulture));
            var p=new Vector3(a[1],a[2],a[3]);var dir=new Vector3(a[5],0,a[6]);
            var t=Node("CP"+i.ToString("00"),cp,p+Vector3.up*.12f).transform;
            t.rotation=Quaternion.LookRotation(dir);pts[i]=t;
            if(i==0||i==32)
                Block("Apron",geo,p+(i==0?-1:1)*dir*4f-Vector3.up*.11f,t.rotation,new Vector3(28,.22f,8.02f),Paint("9D7047"),true);
            var sign=Block("Progress",t,p+Vector3.up*1.45f-t.right*3f,t.rotation,new Vector3(1.65f,.77f,.09f),navy,false);
            Label(sign.transform,string.Format("CP {0:00}   /   {1:0} m\n{2:0.00} km",i,a[4],a[0]/1000f),Vector3.back*.058f,.022f).transform.SetParent(t,true);
            if(i%4==0)
            {
                var lamp=Block("Relay "+(i/4),misc,p+Vector3.up*2.12f-t.right*3f,t.rotation,Vector3.one*.44f,orange,false);
                lamp.SetActive(false);lamps[8-i/4]=lamp;
            }
        }
        var start=pts[0];
        var desc=Node("VRCWorld",null,start.position).AddComponent<VRCSceneDescriptor>();
        desc.spawns=new[]{start}; desc.spawnRadius=0;desc.RespawnHeightY=-3300f;
        var cam=Node("Reference camera",null,start.position+Vector3.up*1.6f).AddComponent<Camera>();
        cam.farClipPlane=14500;cam.nearClipPlane=.05f;cam.tag="MainCamera";desc.ReferenceCamera=cam.gameObject;
        var sun=Node("Dawn",null,Vector3.zero).AddComponent<Light>();
        sun.type=LightType.Directional;sun.transform.rotation=Quaternion.Euler(35,-50,0);
        sun.color=new Color(1f,.87f,.76f);sun.intensity=1.1f;
        RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.ambientLight=new Color(.59f,.67f,.76f);
        RenderSettings.fog=true;RenderSettings.fogMode=FogMode.Linear;RenderSettings.fogStartDistance=250;RenderSettings.fogEndDistance=13800;
        RenderSettings.fogColor=new Color(.65f,.78f,.9f);
        var kiosk=Block("Resume",misc,start.position+new Vector3(2,1.2f,3),start.rotation,new Vector3(1.55f,.85f,.22f),navy,true);
        var log=kiosk.AddUdonSharpComponent<KagamiLog>();
        log.stations=pts;log.board=Label(kiosk.transform,"LOADING...",Vector3.back*.12f,.021f);
        log.resumeLamp=Block("Ready",misc,kiosk.transform.position+Vector3.up*.54f,Quaternion.identity,new Vector3(1.3f,.1f,.1f),orange,false);
        log.resumeLamp.SetActive(false);
        UdonSharpEditorUtility.CopyProxyToUdon(log);
        for(int i=0;i<33;i++)
        {
            var t=pts[i];var go=Node("Gate",t,t.position+Vector3.up*2);go.transform.rotation=t.rotation;
            var col=go.AddComponent<BoxCollider>();col.isTrigger=true;col.size=new Vector3(i==0||i==32?30:16,6,2);
            var gate=go.AddUdonSharpComponent<KagamiGate>();gate.log=log;gate.number=i;
            UdonSharpEditorUtility.CopyProxyToUdon(gate);
        }
        var end=pts[32];
        var trigger=Node("Summit | send to lake",misc,end.position+new Vector3(2.8f,1.22f,-.03f));
        trigger.AddComponent<BoxCollider>().size=Vector3.one*1.1f;
        var signal=trigger.AddUdonSharpComponent<KagamiSignal>();signal.lamps=lamps;
        UdonSharpEditorUtility.CopyProxyToUdon(signal);
        AssetDatabase.SaveAssets();
        if (!EditorSceneManager.SaveScene(scene,dest+"/Kagami.unity")) throw new IOException("Scene save failed.");
        Selection.activeTransform=start;
        if(SceneView.lastActiveSceneView!=null) SceneView.lastActiveSceneView.LookAt(start.position+Vector3.forward*8,Quaternion.Euler(18,0,0),14);
        Debug.Log("Kagami: saved "+dest+"/Kagami.unity. Verify with ClientSim and Build & Test.");
    }
}


