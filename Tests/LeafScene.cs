// Temporary Editor test. Place in an Editor folder to run with -executeMethod KagamiM42Check.Apply.
using System;
using System.Linq;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using Object=UnityEngine.Object;

public static class KagamiM42Check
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
            if(s.name=="Kagami/Landscape"){
                foreach(string keyword in new[]{"KAGAMI_PATH","KAGAMI_SHORE","KAGAMI_FIRN"}){
                    m.EnableKeyword(keyword);
                    ok&=m.SetPass(0);m.DisableKeyword(keyword);
                }
            }
            Debug.Log("[K42] "+s.name+" supported="+s.isSupported+" pass="+ok);
            foreach(var msg in ShaderUtil.GetShaderMessages(s))
                Debug.Log("[K42] "+msg.severity+" "+s.name+" "+msg.line+" "+msg.message);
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
            Debug.Log("[K42] captured "+name+" bytes "+png.Length);
        }
        finally {cam.targetTexture=null;RenderTexture.active=old;RenderTexture.ReleaseTemporary(rt);Object.DestroyImmediate(img);Object.DestroyImmediate(go);}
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
        Debug.Log("[K42] blades "+blades+" sampled margin "+clearance+" m, near triangles "+near.Sum(m=>m.sharedMesh.triangles.Length/3)+" mid "+mid.Sum(m=>m.sharedMesh.triangles.Length/3));
        Require(clearance>.17f,"Blade too close to walk");
        foreach(int cp in new[]{1,5,9}){
            var f=near.Single(m=>m.name=="Leaves_"+cp.ToString("00")+"_07_Near");
            var verts=f.sharedMesh.vertices;
            int k=Enumerable.Range(0,verts.Length/28).OrderByDescending(j=>verts[j*28+17].y).First();
            var center=f.transform.TransformPoint(verts[k*28+17]);
            var dir=f.transform.TransformPoint(verts[k*28+26])-f.transform.TransformPoint(verts[k*28+11]);
            var right=f.transform.TransformDirection((verts[k*28+18]-verts[k*28+16]).normalized);
            var normal=Vector3.Cross(right,dir.normalized).normalized;
            if(normal.y<0)normal=-normal;
            Capture("Leaf"+cp,center+normal*.19f+right*.064f-dir.normalized*.08f,center,.39f*80);
            Capture("Spray"+cp,center+new Vector3(.30f,.12f,-.36f),center-Vector3.up*.13f,47);
            Capture("Crown"+cp,center+normal*.118f+right*.045f-dir.normalized*.073f,center,38);
            Capture("Side"+cp,center+new Vector3(-.19f,-.06f,.143f),center-Vector3.up*.05f,44);
            var deck=strips[cp];var b=(deck[300]+deck[301])*.5f;
            var eye=b+Vector3.up*1.57f;
            Capture("Walk"+cp,eye,Vector3.Lerp(center,b,.32f),61);
        }
        var bc=strips[0];var basePos=(bc[0]+bc[1])*.5f;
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
            Debug.Log("[K42] SDK Build requested");
            string output=await builder.Build();
            Require(!String.IsNullOrEmpty(output) && File.Exists(output),"World bundle not produced");
            Debug.Log("[K42] SDK build only bytes "+new FileInfo(output).Length);
            EditorApplication.Exit(0);
        } catch(Exception ex) {
            Debug.LogError("[K42] Validation stopped "+ex.GetType().Name+" "+ex.Message);
            EditorApplication.Exit(2);
        }
    }

    public static void Apply()
    {
        var sc=EditorSceneManager.OpenScene(ReadArg("-kScene"),OpenSceneMode.Single);
        Debug.Log("[K42] "+sc.path+" GPU "+SystemInfo.graphicsDeviceName);
        Shaders();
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
        Debug.Log("[K42] SAVED "+sc.path);
    }
}
