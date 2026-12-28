using TMPro;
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

public static partial class KagamiLayout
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
            if (!glow)
            {
                bool brass=hex=="CFDEE4"||hex=="CA873D"||hex=="FFCC7B"||hex=="A5F1FA";
                m.SetFloat("_Glossiness",brass ? .78f:hex=="2A8089" ? .89f:.15f);
                m.SetFloat("_Metallic",brass ? .76f:.02f);
            }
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

    static TMP_Text Label(Transform t, string words, Vector3 delta, float scale)
    {
        var o=Node("Label",t.parent,t.position+t.rotation*delta);o.transform.rotation=t.rotation;
        var txt=o.AddComponent<TextMeshPro>();
        txt.font=TMP_Settings.defaultFontAsset;
        txt.isOrthographic=false;
        txt.fontSize=64f*scale;
        txt.richText=false;
        txt.parseCtrlCharacters=false;
        txt.enableWordWrapping=false;
        txt.alignment=TextAlignmentOptions.Center;
        txt.rectTransform.sizeDelta=new Vector2(160f*scale,26f*scale);
        txt.text=words;
        return txt;
    }

    static GameObject LocalBox(Transform reference, string name, Vector3 at, Vector3 size, Material material, bool solid=false)
    {
        return Block(name,reference,reference.TransformPoint(at),reference.rotation,size,material,solid);
    }

    static void Button(Transform station, Vector3 at, string label, int action, KagamiSignal signal, KagamiHydro hydro)
    {
        var go=LocalBox(station,label,at,new Vector3(.54f,.24f,.13f),Paint("92552B"),true);
        Label(go.transform,label,Vector3.back*.074f,.017f);
        var control=go.AddUdonSharpComponent<KagamiControl>();
        control.signal=signal;control.hydro=hydro;control.mode=action;
        if (signal) signal.keys[action]=control;
        UdonSharpEditorUtility.CopyProxyToUdon(control);
    }

    static void BuildHydro(Transform t, List<Transform> blades)
    {
        var panel=LocalBox(t,"Open sluice",new Vector3(2.25f,1.05f,-2.65f),new Vector3(1.4f,.94f,.12f),Paint("183744"),true);
        var hydro=panel.AddUdonSharpComponent<KagamiHydro>();
        hydro.meter=Label(panel.transform,"0 L/s",Vector3.back*.07f,.018f);
        var rotor=Node("Waterwheel shaft",t,t.TransformPoint(4.8f,1.39f,0f)).transform;
        rotor.rotation=t.rotation;
        foreach(var blade in blades) blade.SetParent(rotor,true);
        if (blades.Count==0) throw new InvalidDataException("Missing turbine geometry");
        hydro.rotor=rotor;
        hydro.lamps=new GameObject[3];
        for(int i=0;i<3;i++)
        {
            var lamp=LocalBox(t,"25 W / "+i,new Vector3(-5.28f,2.61f,-7+7*i),new Vector3(.34f,.39f,.34f),Paint("FFE794",true));
            lamp.SetActive(false);hydro.lamps[i]=lamp;
        }
        var slide=Node("Gate guide",t,t.TransformPoint(6.47f,.37f,-.15f)).transform;
        hydro.gate=LocalBox(slide,"Sluice",Vector3.zero,new Vector3(.13f,.86f,2.3f),Paint("9B6847")).transform;
        var axle=Node("Power delta",t,t.TransformPoint(2.25f,1.61f,-2.75f)).transform;
        hydro.needle=Node("Needle",axle,axle.position).transform;
        LocalBox(hydro.needle,"Pointer",Vector3.up*.115f,new Vector3(.027f,.23f,.04f),Paint("FD9B27",true));
        LocalBox(t,"Console base",new Vector3(2.25f,.27f,-2.65f),new Vector3(.22f,.78f,.22f),Paint("4A5555"));
        Button(t,new Vector3(3.29f,1.0f,-2.65f),"LOAD",4,null,hydro);
        UdonSharpEditorUtility.CopyProxyToUdon(hydro);
    }

    static void Lookout(Transform t)
    {
        // The visible walking boards are in the shared geometry. These colliders
        // meet at the same datum as CP32, with 2 cm overlap at each junction.
        Action<string,Vector3,Vector3> solid=(name,point,size)=>{
            var box=Node(name,t,t.TransformPoint(point)).AddComponent<BoxCollider>();
            box.size=size;
        };
        solid("Spur A",new Vector3(-18f,-.22f,2.2f),new Vector3(12.8f,.2f,3.62f));
        solid("Spur B",new Vector3(-22f,-.22f,-15.8f),new Vector3(4.8f,.2f,32.42f));
        solid("Spur C",new Vector3(-22f,-.22f,-35f),new Vector3(11.2f,.2f,6.02f));
        solid("Summit marker",new Vector3(-4f,1.2f,2f),new Vector3(1.5f,2.65f,1.5f));
        solid("View guard",new Vector3(-22f,.819f,-37.94f),new Vector3(11.2f,1.878f,.09f));
        solid("West rail",new Vector3(-24.22f,.39f,-14.1f),new Vector3(.12f,1.04f,35.9f));
        solid("East rail",new Vector3(-19.77f,.39f,-15.8f),new Vector3(.12f,1.04f,32.4f));
        solid("North rail",new Vector3(-19f,.39f,3.81f),new Vector3(10,1.04f,.12f));
        solid("Return rail",new Vector3(-16.82f,.39f,.56f),new Vector3(5.75f,1.04f,.12f));
        foreach(int side in new[]{-1,1})
        {
            solid("Lookout side",new Vector3(-22+5.44f*side,.39f,-35f),new Vector3(.12f,1.04f,5.9f));
            solid("Lookout shoulder",new Vector3(-22+3.84f*side,.39f,-32.13f),new Vector3(3.28f,1.04f,.12f));
        }
        solid("Tripod base",new Vector3(-19.85f,.33f,-35.86f),new Vector3(1.28f,.9f,1.28f));
        solid("Signal desk",new Vector3(-18.12f,.69f,-35.48f),new Vector3(1.61f,1.60f,.29f));
        solid("Mirror wayfinding",new Vector3(-9,.94f,3.52f),new Vector3(2.2f,2.12f,.2f));
        var sign=LocalBox(t,"Mirror walk",new Vector3(-9,1.1f,3.52f),new Vector3(2.2f,.65f,.14f),Paint("173545"));
        Label(sign.transform,"<   SIGNAL MIRROR   50 m",Vector3.back*.084f,.019f);
        foreach(float x in new[]{-9.85f,-8.15f})
            LocalBox(t,"Mirror walk support",new Vector3(x,.43f,3.54f),new Vector3(.085f,1.13f,.07f),Paint("54422B"));
        var welcome=LocalBox(t,"Summit",new Vector3(-4f,1.56f,1.72f),new Vector3(1.72f,.69f,.12f),Paint("173545"));
        Label(welcome.transform,"SUMMIT   6553.5 m\n<   RETURN SIGNAL",Vector3.back*.074f,.019f);
    }

    static GameObject Disc(Transform root,string key,Vector3 viewer,Vector3 point,bool blue)
    {
        var shader=Shader.Find("Kagami/Signal");
        if(!shader)throw new InvalidDataException("Missing signal shader");
        var mat=new Material(shader);
        mat.SetVector("_Observer",new Vector4(viewer.x,viewer.y,viewer.z,0));
        if(blue)
        {
            mat.SetColor("_Core",new Color(.67f,.96f,1f));
            mat.SetColor("_Band",new Color(.17f,.69f,1f));
        }
        AssetDatabase.CreateAsset(mat,dest+"/"+key+".mat");
        var o=GameObject.CreatePrimitive(PrimitiveType.Quad);
        Object.DestroyImmediate(o.GetComponent<Collider>());
        o.name=key;o.transform.SetParent(root,false);o.transform.position=point;
        // Conservative bounds cover the entire stereo billboard, even at the view edge.
        o.transform.localScale=Vector3.one*30f;
        var r=o.GetComponent<MeshRenderer>();
        r.sharedMaterial=mat;r.receiveShadows=false;
        r.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        o.SetActive(false);
        return o;
    }

    static void BuildLink(Transform[] pts,GameObject[] lamps,Transform misc,KagamiLog log)
    {
        var start=pts[0];var end=pts[32];
        Lookout(end);
        var trigger=Node("Summit | transmit",end,end.TransformPoint(-19.85f,1.46f,-35.86f));
        trigger.AddComponent<BoxCollider>().size=new Vector3(1f,1f,.64f);
        var signal=trigger.AddUdonSharpComponent<KagamiSignal>();
        signal.log=log;signal.lamps=lamps;
        signal.keys=new KagamiControl[4];
        signal.distant=new GameObject[9];
        for(int i=0;i<9;i++)
        {
            var t=pts[32-4*i];
            var offset=i==0?new Vector3(-22.24f,3.33f,-37.21f):i==8?new Vector3(4.03f,1.406f,10.945f):new Vector3(-3f,18f,0f);
            var beacon=LocalBox(t,"Ridge beacon",offset,Vector3.one*(i==8?.103f:.36f),Paint("FFD69B",true));
            beacon.SetActive(false);signal.distant[i]=beacon;
        }
        var endpoint=end.TransformPoint(-22.24f,3.33f,-37.21f);
        var lake=start.position+Vector3.up*1.58f;
        var direction=(endpoint-lake).normalized;
        signal.test=Disc(misc,"AlignmentCheck",lake,lake+direction*720f,false);
        signal.departure=Disc(misc,"SummitFlash",lake,lake+direction*720f,false);
        signal.arrival=Disc(misc,"LakeFlash",endpoint,endpoint-direction*675f,false);
        signal.replyFlash=Disc(misc,"LakeReply",endpoint,endpoint-direction*675f,true);
        var desk=LocalBox(end,"Alignment",new Vector3(-18.12f,1.26f,-35.25f),new Vector3(1.61f,.86f,.12f),Paint("173545"));
        desk.transform.Rotate(0,180,0);
        signal.summit=Label(desk.transform,"AIM",new Vector3(0,.22f,-.07f),.015f);
        var guide=Node("Reticle",end,desk.transform.position+desk.transform.rotation*new Vector3(0,-.115f,-.07f)).transform;
        guide.rotation=desk.transform.rotation;
        LocalBox(guide,"Lake target",Vector3.zero,new Vector3(.24f,.018f,.012f),Paint("EDF7FF",true));
        LocalBox(guide,"Lake target vertical",Vector3.zero,new Vector3(.018f,.24f,.012f),Paint("EDF7FF",true));
        signal.sight=LocalBox(guide,"Pointer",Vector3.zero,new Vector3(.061f,.061f,.016f),Paint("FF851B",true)).transform;
        signal.ack=LocalBox(guide,"Blue return",new Vector3(-.51f,0,0),new Vector3(.12f,.24f,.04f),Paint("52BFFF",true));
        signal.ack.SetActive(false);
        for(int i=0;i<3;i++) Button(guide,new Vector3((i-1)*.55f,-.54f,0),i==0?"X":i==1?"Y":"ASSIST",i,signal,null);
        Button(start,new Vector3(2.76f,.853f,10.42f),"OPEN",3,signal,null);
        var panel=LocalBox(start,"Receiver",new Vector3(2.76f,1.381f,10.53f),new Vector3(1.58f,.64f,.11f),Paint("173545"));
        signal.receiver=Label(panel.transform,"OPEN RECEIVER",Vector3.back*.066f,.019f);
        Museum(pts,signal);
    }

    static void GuardFurniture(Transform[] pts)
    {
        foreach(var p in new[]{new Vector3(-8.5f,1.45f,8.5f),new Vector3(8.1f,.72f,7.8f),new Vector3(10.2f,.72f,2.1f)})
        {
            var b=Node("Camp boundary",pts[0],pts[0].TransformPoint(p)).AddComponent<BoxCollider>();
            b.size=p.x<0?new Vector3(6.3f,3.28f,5.5f):new Vector3(3.4f,1.7f,3.9f);
        }
        // Supports beside the register and on the pier. Anchor to floor,
        // 12 cm below the respawn transform. Never use the visible flag as a wall.
        var camp=pts[0];
        foreach(var p in new[]{new Vector3(-5.90f,1.83f,3.70f),new Vector3(6.4f,1.68f,11.5f)})
        {
            var b=Node("Camp banner",camp,camp.TransformPoint(p)).AddComponent<BoxCollider>();
            b.size=new Vector3(.118f,2*(p.y+.12f),.118f);
        }
        foreach(float x in new[]{-4f,4f})
            foreach(float z in new[]{-4f,6f,12f})
            {
                var p=(x<0 && z==6f)?new Vector3(-5.64f,.48f,5.12f):new Vector3(x,.48f,z);
                var b=Node("Camp lantern",camp,camp.TransformPoint(p)).AddComponent<BoxCollider>();
                b.size=new Vector3(.32f,1.2f,.32f);
            }
        var rail=Node("Camp lake rail",pts[0],pts[0].TransformPoint(0,.34f,-7.67f)).AddComponent<BoxCollider>();
        rail.size=new Vector3(27.2f,.94f,.13f);
        var stop=Node("Turbine boundary",pts[4],pts[4].TransformPoint(5.02f,1.39f,0)).AddComponent<BoxCollider>();
        stop.size=new Vector3(3.44f,3f,4.93f);
    }

    // Keep the nine colours of each ice field together. Independent
    // cutoffs by tint could leave a bright rim with its base missing.
    static void IceBands(Transform parent,string title,List<Renderer> layers,float reach,int expected=9)
    {
        if(layers.Count!=expected)throw new InvalidDataException("Missing ice colour band");
        var bounds=layers[0].bounds;
        var group=Node(title,parent,Vector3.zero);
        foreach(var r in layers)
        {
            bounds.Encapsulate(r.bounds);
            r.transform.SetParent(group.transform,true);
        }
        var lod=group.AddComponent<LODGroup>();
        lod.localReferencePoint=group.transform.InverseTransformPoint(bounds.center);
        lod.size=2f;
        lod.SetLODs(new[]{new LOD(1f/(reach+bounds.extents.magnitude),layers.ToArray())});
    }

    static void ConfigureVisibility(GameObject go,string name)
    {
        // Keep collision, checkpoint functions and the terrain independent of visual culling.
        var renderer=go.GetComponent<MeshRenderer>();
        if(name.StartsWith("Cloud"))
        {
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows=false;
        }
        if(name.StartsWith("Massif")||name.StartsWith("Ridge")||name.StartsWith("Skirt"))
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        if(name.StartsWith("Scarp")||name.StartsWith("IceCut")||name.StartsWith("Cross")||name.StartsWith("Rampart")||name.StartsWith("Markers_")||name.StartsWith("Pier")||name.StartsWith("Lookout")||name.StartsWith("Meadow")||name.StartsWith("Glacier")||name.StartsWith("Mount")||name.StartsWith("Board")||name.StartsWith("Guides")||name.StartsWith("Rest")||name.StartsWith("BC_")||name.StartsWith("Falls_")||name.StartsWith("Peak_")||name.StartsWith("Lab"))
        {
            var level=go.AddComponent<LODGroup>();
            float reach=name.StartsWith("Cross")?120f:(name.StartsWith("Glacier")||name.StartsWith("Meadow"))?180f:name.StartsWith("Board")?75f:name.StartsWith("Rest")?90f:350f;
            var b=renderer.bounds;
            level.localReferencePoint=go.transform.InverseTransformPoint(b.center);
            level.size=2f;
            level.SetLODs(new[]{new LOD(1f/(reach+b.extents.magnitude),new Renderer[]{renderer})});
        }
    }

    [MenuItem("Tools/Kagami/Create new trail study")]
    public static void Create()
    {
        if(EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling)
            throw new InvalidOperationException("Wait until edit mode and compilation are complete.");
        if(!File.Exists(Source+"Park.bytes") || !File.Exists(Source+"Stations.csv") || !File.Exists(Source+"Views.bytes") || !File.Exists(Source+"Strata.bytes") || !File.Exists(Source+"Gravel.bytes") || !File.Exists(Source+"Bough.bytes") || !File.Exists(Source+"Sedge.bytes") || !File.Exists(Source+"Firn.bytes") || !File.Exists(Source+"Atlas.bytes"))
            throw new FileNotFoundException("Place Kagami directly inside Assets before running.");
        // Check before asking to switch scenes or creating output assets.
        if(!Resources.Load<TMP_Settings>("TMP Settings") || !TMP_Settings.defaultFontAsset)
            throw new InvalidOperationException("Import TMP Essential Resources and assign the default font in TMP Settings.");
        if(!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        dest=AssetDatabase.GUIDToAssetPath(AssetDatabase.CreateFolder("Assets","KagamiStudy"));
        palette.Clear();terrainField=null;boughField=null;firnField=null;
        var geo=Node("01   Relief + walkway",null,Vector3.zero).transform;
        var cp=Node("02   Stations",null,Vector3.zero).transform;
        var misc=Node("03   Signals",null,Vector3.zero).transform;
        var passes=new Dictionary<string,Vector3[]>();
        var walks=new Dictionary<string,Vector3[]>();
        var towers=new List<Renderer>();
        var crevasse=new List<Renderer>();
        var chips=new List<Renderer>();
        var blades=new List<Transform>();
        var names=new HashSet<string>();
        using(var r=new BinaryReader(File.OpenRead(Source+"Park.bytes")))
        {
            if (Encoding.ASCII.GetString(r.ReadBytes(4))!="KAG1") throw new InvalidDataException();
            while(r.BaseStream.Position < r.BaseStream.Length)
            {
                var name=Encoding.ASCII.GetString(r.ReadBytes(40)).TrimEnd('\0');
                if (!names.Add(name)) throw new InvalidDataException("Duplicate asset name: "+name);
                var color=Encoding.ASCII.GetString(r.ReadBytes(6));
                int n=r.ReadInt32(), nt=r.ReadInt32();
                if(n<1||n>200000||nt<1||nt>400000) throw new InvalidDataException();
                var verts=new Vector3[n];
                for(int i=0;i<n;i++) verts[i]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                var tris=new int[nt*3];
                for(int i=0;i<tris.Length;i++) tris[i]=r.ReadInt32();
                var mesh=new Mesh { name=name, indexFormat=n<65535?UnityEngine.Rendering.IndexFormat.UInt16:UnityEngine.Rendering.IndexFormat.UInt32 };
                mesh.vertices=verts;mesh.triangles=tris;mesh.RecalculateNormals();mesh.RecalculateBounds();
                if(name.StartsWith("Cloud")) CloudUV(mesh,n);
                if(Trail(name)) TrailProfile(mesh,verts,color);
                if(Rushes(name,color)) SedgeUV(mesh,n);
                if(Needles(name,color)) FoldUV(mesh,n);
                AssetDatabase.CreateAsset(mesh,dest+"/"+name+".asset");
                var go=Node(name,geo,Vector3.zero);
                go.AddComponent<MeshFilter>().sharedMesh=mesh;
                go.AddComponent<MeshRenderer>().sharedMaterial=Surface(name,color);
                if(name.StartsWith("Rotor_")) blades.Add(go.transform);
                bool facet=color=="2C627C"||color=="438AA9"||color=="5CABC5"||
                    color=="6EC5D9"||color=="84CDD9"||color=="9AD5E3"||
                    color=="BEE5EF"||color=="E7F6FC"||color=="ACECF0";
                if(facet && name.StartsWith("Lab16_"))towers.Add(go.GetComponent<MeshRenderer>());
                else if(facet && name.StartsWith("Glacier_"))chips.Add(go.GetComponent<MeshRenderer>());
                else if(name.StartsWith("IceCut17_"))crevasse.Add(go.GetComponent<MeshRenderer>());
                else ConfigureVisibility(go,name);
                if(name.StartsWith("Ridge"))walks.Add(name,verts);
                if(name.StartsWith("Pass"))passes.Add(name.Split('_')[0],verts);
                if(name.StartsWith("Deck_") || name.StartsWith("Byway") || name.StartsWith("Pass"))
                {
                    go.AddComponent<MeshCollider>().sharedMesh=mesh;
                    walks.Add(name.StartsWith("Deck_")?name:name.Split('_')[0],verts);
                }
            }
        }
        IceBands(geo,"CP17 Crevasse",crevasse,305f,10);
        IceBands(geo,"CP16 Seracs",towers,339f);
        IceBands(geo,"CP16 Fragments",chips,177f);
        ObjectBands(geo);
        KagamiTerrain.Install(geo,false);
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
                Block("Apron",geo,p+(i==0?-1:1)*dir*4f-Vector3.up*.11f,t.rotation,new Vector3(28,.22f,8.02f),Paint("9D7047"),true).GetComponent<MeshRenderer>().enabled=false;
            float boardX=i==0?-4.60f:(i==32?3.14f:-3.14f), boardZ=i==0?3.70f:.08f;
            var board=Node("Board support",t,t.TransformPoint(boardX,.89f,boardZ)).AddComponent<BoxCollider>();
            board.size=new Vector3(2.13f,2.03f,.19f);
            if(i>0 && i<32)
            {
                var seat=Node("Bench",t,t.TransformPoint(-3.84f,.35f,-1.14f)).AddComponent<BoxCollider>();
                seat.size=new Vector3(.69f,.94f,1.96f);
                var guard=Node("Rest rail",t,t.TransformPoint(-4.37f,.47f,-.1f)).AddComponent<BoxCollider>();
                guard.size=new Vector3(.16f,1.18f,4.8f);
                var flag=Node("Rest banner",t,t.TransformPoint(-3.94f,1.87f,1.6f)).AddComponent<BoxCollider>();
                flag.size=new Vector3(.117f,3.98f,.117f);
            }
            if(i%4==0)
            {
                var lamp=Block("Relay "+(i/4),misc,t.TransformPoint(boardX,2.076f,boardZ),t.rotation,new Vector3(.49f,.164f,.176f),orange,false);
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
        var kiosk=Block("Resume",misc,start.position+new Vector3(3.04f,1.34f,4.30f),start.rotation,new Vector3(1.62f,.74f,.22f),navy,true);
        var log=kiosk.AddUdonSharpComponent<KagamiLog>();
        log.stations=pts;log.board=Label(kiosk.transform,"LOADING...",Vector3.back*.12f,.020f);
        log.resumeLamp=Block("Ready",misc,kiosk.transform.position+Vector3.up*.47f,Quaternion.identity,new Vector3(1.3f,.1f,.1f),orange,false);
        log.resumeLamp.SetActive(false);
        Crossings(passes,misc,log);
        UdonSharpEditorUtility.CopyProxyToUdon(log);
        for(int i=0;i<33;i++)
        {
            var t=pts[i];var go=Node("Gate",t,t.position+Vector3.up*2);go.transform.rotation=t.rotation;
            var col=go.AddComponent<BoxCollider>();col.isTrigger=true;col.size=new Vector3(i==0||i==32?30:16,6,2);
            var gate=go.AddUdonSharpComponent<KagamiGate>();gate.log=log;gate.number=i;
            UdonSharpEditorUtility.CopyProxyToUdon(gate);
        }
        BuildHydro(pts[4],blades);
        BuildLink(pts,lamps,misc,log);
        GuardFurniture(pts);
        var weather=Weather(pts,geo,misc,log.landings);
        weather.chart=Navigation(pts,misc,log,walks);
        UdonSharpEditorUtility.CopyProxyToUdon(weather);
        AssetDatabase.SaveAssets();
        if (!EditorSceneManager.SaveScene(scene,dest+"/Kagami.unity")) throw new IOException("Scene save failed.");
        Selection.activeTransform=start;
        if(SceneView.lastActiveSceneView!=null) SceneView.lastActiveSceneView.LookAt(start.position+Vector3.forward*8,Quaternion.Euler(18,0,0),14);
        Debug.Log("Kagami: saved "+dest+"/Kagami.unity. Verify with ClientSim and Build & Test.");
    }
}
