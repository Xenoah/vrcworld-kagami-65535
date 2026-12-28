// Temporary Editor test. Place in an Editor folder to run with -executeMethod KagamiM43Check.Apply.
using System;
using System.Linq;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using Object=UnityEngine.Object;

public static class KagamiM43Check
{
    static string ReadArg(string arg)
    {
        var a=Environment.GetCommandLineArgs();
        int i=Array.IndexOf(a,arg);
        if(i<0 || i+1>=a.Length)throw new ArgumentException(arg);
        return a[i+1];
    }
    static void Require(bool b,string s) { if(!b)throw new InvalidOperationException(s); }
    static T[] All<T>() where T:Component {
        return SceneManager.GetActiveScene().GetRootGameObjects().SelectMany(g=>g.GetComponentsInChildren<T>(true)).ToArray();
    }
    static void Shaders() {
        int errors=0;
        foreach(var p in AssetDatabase.FindAssets("t:Shader",new[]{"Assets/Kagami"})) {
            var s=AssetDatabase.LoadAssetAtPath<Shader>(AssetDatabase.GUIDToAssetPath(p));
            var m=new Material(s);
            bool ok=m.SetPass(0);
            if(s.name=="Kagami/Meadow" || s.name=="Kagami/Leaf")ok&=m.passCount>=2 && m.SetPass(1);
            if(s.name=="Kagami/Landscape"){
                foreach(string keyword in new[]{"KAGAMI_PATH","KAGAMI_SHORE","KAGAMI_FIRN"}){
                    m.EnableKeyword(keyword);
                    ok&=m.SetPass(0);m.DisableKeyword(keyword);
                }
            }
            Debug.Log("[K43] "+s.name+" supported="+s.isSupported+" pass="+ok);
            foreach(var msg in ShaderUtil.GetShaderMessages(s))
                Debug.Log("[K43] "+msg.severity+" "+s.name+" "+msg.line+" "+msg.message);
            if(!s.isSupported || !ok || ShaderUtil.ShaderHasError(s))errors++;
            Object.DestroyImmediate(m);
        }
        Require(errors==0,"Kagami shader errors "+errors);
    }
    static void Capture(string name,Vector3 eye,Vector3 target,float angle)
    {
        var go=new GameObject("Leaf test camera");
        go.hideFlags=HideFlags.HideAndDontSave;
        var cam=go.AddComponent<Camera>();
        var old=RenderTexture.active;
        var rt=RenderTexture.GetTemporary(1920,1080,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,4);
        var img=new Texture2D(1920,1080,TextureFormat.RGB24,false);
        try {
            cam.transform.position=eye;
            cam.transform.rotation=Quaternion.LookRotation(target-eye);
            cam.fieldOfView=angle;cam.nearClipPlane=.025f;cam.farClipPlane=14500;
            cam.allowHDR=false;cam.allowMSAA=true;
            cam.stereoTargetEye=StereoTargetEyeMask.None;
            cam.targetTexture=rt;
            cam.Render();
            RenderTexture.active=rt;
            img.ReadPixels(new Rect(0,0,1920,1080),0,0);img.Apply();
            var png=img.EncodeToPNG();
            File.WriteAllBytes(System.IO.Path.Combine(ReadArg("-kOut"),name+".png"),png);
            Debug.Log("[K43] captured "+name+" bytes "+png.Length);
        }
        finally {cam.targetTexture=null;RenderTexture.active=old;RenderTexture.ReleaseTemporary(rt);Object.DestroyImmediate(img);Object.DestroyImmediate(go);}
    }
    static void CheckTerrain()
    {
        var block=All<MeshCollider>().Where(c=>c.name.StartsWith("Obstacle ")).ToArray();
        Require(block.Length==162,"Trail collider batches");
        int hits=0;
        foreach(var c in block){
            var v=c.sharedMesh.vertices;
            var t=c.sharedMesh.triangles;
            int count=0;
            for(int j=0;j<t.Length && count<3;j+=3){
                var a=v[t[j]];var b=v[t[j+1]];var d=v[t[j+2]];
                var normal=Vector3.Cross(b-a,d-a).normalized;
                if(Mathf.Abs(normal.y)>.65f || normal.sqrMagnitude<.99f)continue;
                var n=c.transform.TransformDirection(normal);
                var mid=c.transform.TransformPoint(a+((b-a)+(d-a))*(1f/3f));
                RaycastHit hit;
                if(c.Raycast(new Ray(mid+n*.038f,-n),out hit,.08f) && (hit.point-mid).sqrMagnitude<.0001f)count++;
            }
            Require(count==3,"Missing PhysX side ray "+c.name);
            hits+=count;
        }
        Debug.Log("[K43] "+hits+" lateral PhysX hits on "+block.Length+" obstacle batches");
        var meadow=All<MeshFilter>().Where(f=>f.name.StartsWith("Meadow_") && f.name.EndsWith("_Near")).ToArray();
        Require(meadow.Length==210,"Meadow missing");
        var deck=All<MeshCollider>().Where(d=>d.name.StartsWith("Deck_")).OrderBy(d=>d.name).ToArray();
        Debug.Log("[K43] near meadow vertices "+meadow.Sum(f=>f.sharedMesh.vertexCount)+" shadow distance "+QualitySettings.shadowDistance+" shadow mode "+QualitySettings.shadows);
        foreach(int cp in new[]{1,6,9,11,13}){
            var f=meadow.Single(m=>m.name=="Meadow_"+cp.ToString("00")+"_07_Near");
            var v=f.sharedMesh.vertices;
            var u=f.sharedMesh.uv2;
            var p=deck[cp].sharedMesh.vertices;
            var b=(p[300]+p[301])*.5f;
            var heading=((p[304]+p[305])*.5f-b).normalized;
            foreach(int type in new[]{0,2,4}){
                int ix=Enumerable.Range(0,v.Length).Where(j=>Mathf.Abs(u[j].x-type)<.1f)
                    .OrderBy(j=>Vector3.Distance(b,f.transform.TransformPoint(v[j]))).DefaultIfEmpty(-1).First();
                if(ix<0)continue;
                var pos=f.transform.TransformPoint(v[ix]);
                var radial=(b-pos);radial.y=0;radial.Normalize();
                string name=(type==2?"Bloom":type==4?"Seed":"Grass")+cp;
                Capture(name,pos+radial*.46f+Vector3.up*(type==0?.24f:.155f),pos+Vector3.up*(type==0?.104f:0),43);
                if(type==2)Capture("Flower"+cp,pos+radial*.131f+Vector3.up*.145f,pos,42);
            }
            var eye=b+Vector3.up*1.59f;
            Capture("Ramble"+cp,eye,eye+heading*7-Vector3.up*1.25f,63);
        }
        foreach(int cp in new[]{3,12,17,21,27,31}){
            var v=deck[cp].sharedMesh.vertices;
            var b=(v[300]+v[301])*.5f;
            var f=(v[310]+v[311])*.5f-b;f.y=0;f.Normalize();
            var side=Vector3.Cross(f,Vector3.up);
            var eye=b+Vector3.up*1.59f;
            Capture("Valley"+cp,eye,eye+side+.35f*f-.16f*Vector3.up,52);
            Capture("Crest"+cp,eye,eye-side+.55f*f-.09f*Vector3.up,53);
        }
    }

    static void Review()
    {
        var near=All<MeshFilter>().Where(m=>m.name.StartsWith("Leaves_") && m.name.EndsWith("_Near")).ToArray();
        var mid=All<MeshFilter>().Where(m=>m.name.StartsWith("Leaves_") && m.name.EndsWith("_Mid")).ToArray();
        Require(near.Length==165 && mid.Length==165,"leaf LOD count");
        int blades=0;
        float clearance=1000;
        var decks=All<MeshCollider>().Where(d=>d.name.StartsWith("Deck_")).OrderBy(d=>d.name).ToArray();
        var strips=decks.Select(d=>d.sharedMesh.vertices).ToArray();
        foreach(var filter in near){
            var mesh=filter.sharedMesh;
            int cp=int.Parse(filter.name.Split('_')[1]);
            int row=int.Parse(filter.name.Split('_')[2])*20+10;
            var points=mesh.vertices;
            Require(points.Length%28==0 && mesh.uv.Length==points.Length && mesh.uv2.Length==points.Length,"leaf attributes");
            Require(points.Length==mid.Single(m=>m.transform.parent==filter.transform.parent).sharedMesh.vertexCount*28/10,"LOD mismatch");
            blades+=points.Length/28;
            for(int k=0;k<points.Length;k+=28){
                foreach(int j in new[]{0,10,16,18,26}){
                    var p=filter.transform.TransformPoint(points[k+j]);
                    var v=strips[cp];
                    float best=1e6f;
                    float margin=-1;
                    for(int r=row-10;r<row+10;r++){
                        var a=.5f*(v[r*2]+v[r*2+1]);
                        var d=.5f*(v[r*2+2]+v[r*2+3])-a;
                        Vector3 q=p-a;
                        q.y=0;d.y=0;
                        float t=Mathf.Clamp01(Vector3.Dot(q,d)/d.sqrMagnitude);
                        float distance=(q-t*d).magnitude;
                        float width=.5f*Mathf.Lerp((v[2*r]-v[2*r+1]).magnitude,(v[2*r+2]-v[2*r+3]).magnitude,t);
                        if(distance<best){best=distance;margin=distance-width;}
                    }
                    clearance=Mathf.Min(margin,clearance);
                }
            }
        }
        Debug.Log("[K43] blades "+blades+" sampled margin "+clearance+" m, near triangles "+near.Sum(m=>m.sharedMesh.triangles.Length/3)+" mid "+mid.Sum(m=>m.sharedMesh.triangles.Length/3));
        Require(clearance>.17f,"Blade too close to walk");
        CheckTerrain();
        var bc=strips[0];var basePos=(bc[0]+bc[1])*.5f;
        Capture("Title",basePos+new Vector3(3.04f,1.68f,2.64f),basePos+new Vector3(3.04f,1.90f,4.42f),36);
        var summit=All<KagamiLog>().Single().stations[32];
        Capture("Summit",summit.TransformPoint(3.14f,1.48f,-2.24f),summit.TransformPoint(3.14f,1.40f,.08f),38);
        Capture("Shore",basePos+new Vector3(2,1.52f,-7),basePos+new Vector3(15,-2,-30),53);
        var path=strips[1];
        Capture("Ground",.5f*(path[300]+path[301])+Vector3.up*.155f,.5f*(path[300]+path[301])+Vector3.forward*.16f,35);
    }
    // Optional local SDK build. Run without -quit. Never publish or start a client.
    public static async void InspectAndBuild()
    {
        if(!Application.isBatchMode)throw new InvalidOperationException("Batch check only.");
        try {
            Apply();
            Require(EditorApplication.ExecuteMenuItem("VRChat SDK/Show Control Panel"),"SDK panel not available");
            await System.Threading.Tasks.Task.Delay(8500);
            VRC.SDK3.Editor.IVRCSdkWorldBuilderApi builder;
            Require(VRCSdkControlPanel.TryGetBuilder<VRC.SDK3.Editor.IVRCSdkWorldBuilderApi>(out builder),"SDK world builder could not open");
            Debug.Log("[K43] SDK Build requested");
            string output=await builder.Build();
            Require(!String.IsNullOrEmpty(output) && File.Exists(output),"World bundle not produced");
            Debug.Log("[K43] SDK build only bytes "+new FileInfo(output).Length);
            EditorApplication.Exit(0);
        } catch(Exception ex) {
            Debug.LogError("[K43] Validation stopped "+ex.GetType().Name+" "+ex.Message);
            EditorApplication.Exit(2);
        }
    }

    public static void Apply()
    {
        var sc=EditorSceneManager.OpenScene(ReadArg("-kScene"),OpenSceneMode.Single);
        Debug.Log("[K43] "+sc.path+" GPU "+SystemInfo.graphicsDeviceName);
        Shaders();
        UdonSharp.Compiler.UdonSharpCompilerV1.CompileSync();
        Require(!UdonSharp.UdonSharpProgramAsset.AnyUdonSharpScriptHasError(),"UdonSharp compile failed");
        Debug.Log("[K43] UdonSharp recompiled");
        KagamiTerrain.Upgrade();
        if(Environment.GetCommandLineArgs().Contains("-kRegrow"))KagamiLeaves.Regrow();
        var assets=All<MeshFilter>().Length;
        KagamiTerrain.Upgrade();Require(assets==All<MeshFilter>().Length,"Duplicate foliage");
        Physics.SyncTransforms();
        Review();
        Shaders();
        KagamiAudit.Verify();
        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(sc);
        Require(EditorSceneManager.SaveScene(sc),"Failed to save");
        Debug.Log("[K43] SAVED "+sc.path);
    }
}
