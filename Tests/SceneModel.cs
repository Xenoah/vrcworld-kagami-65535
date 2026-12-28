using TMPro;
// Offline data extraction only. Do not install under Unity Assets.
// Run the production layout with a small in-memory scene graph. No engine,
// asset import, Udon compiler, text rasterisation or physics are emulated.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.SDK3.Components;
using VRC.SDK3.Persistence;

namespace UnityEngine.Rendering
{
    public enum ShadowCastingMode { On,Off }
    public enum AmbientMode { Flat }
    public enum IndexFormat { UInt16,UInt32 }
}
namespace UnityEngine
{
    public class Object
    {
        public static implicit operator bool(Object o){return o!=null;}
        public static void DestroyImmediate(Component c){c.gameObject.components.Remove(c);}
    }
    public class ScriptableObject:Object
    {
        public static T CreateInstance<T>() where T:ScriptableObject,new(){return new T();}
    }
    public class Component:Object
    {
        public GameObject gameObject;
        public string name {get{return gameObject.name;}}
        public Transform transform {get{return gameObject.transform;}}
        public T GetComponent<T>() where T:Component{return gameObject.GetComponent<T>();}
        public T[] GetComponentsInChildren<T>(bool active) where T:Component{return gameObject.GetComponentsInChildren<T>(active);}
    }
    public enum PrimitiveType {Cube,Quad}
    public class GameObject:Object
    {
        public static List<GameObject> objects=new List<GameObject>();
        public List<Component> components=new List<Component>();
        public string name;
        public Transform transform;
        public PrimitiveType? primitive;
        public bool activeSelf=true;
        public bool activeInHierarchy {get{return visible;}}
        public bool visible {get{return activeSelf && (!transform.parent || transform.parent.gameObject.visible);}}
        public GameObject(string key){name=key;objects.Add(this);transform=AddComponent<Transform>();}
        public T AddComponent<T>() where T:Component,new()
        {
            T c=new T();c.gameObject=this;components.Add(c);
            if(c is TMP_Text)AddComponent<MeshRenderer>().sharedMaterial=TMP_Settings.defaultFontAsset.material;
            if(c is ParticleSystem)AddComponent<ParticleSystemRenderer>();
            return c;
        }
        public T GetComponent<T>() where T:Component{return components.OfType<T>().FirstOrDefault();}
        public T[] GetComponentsInChildren<T>(bool includeInactive) where T:Component
        {
            return objects.Where(o=>(includeInactive||o.visible)&&o.transform.Within(transform)).SelectMany(o=>o.components.OfType<T>()).ToArray();
        }
        public static GameObject CreatePrimitive(PrimitiveType kind)
        {
            var o=new GameObject(kind.ToString()){primitive=kind};
            o.AddComponent<MeshRenderer>();o.AddComponent<BoxCollider>();return o;
        }
        public void SetActive(bool state){activeSelf=state;}
    }
    public partial struct Vector3
    {
        public static Vector3 down=new Vector3(0,-1,0);
        public static Vector3 Lerp(Vector3 a,Vector3 b,float t){return a+t*(b-a);}
        public static Vector3 zero=new Vector3(),one=new Vector3(1,1,1),up=new Vector3(0,1,0),forward=new Vector3(0,0,1),back=new Vector3(0,0,-1);
        public static Vector3 operator *(float n,Vector3 p){return p*n;}
        public static Vector3 operator *(Vector3 p,float n){return new Vector3(n*p.x,n*p.y,n*p.z);}
        public Vector3 product(Vector3 q){return new Vector3(x*q.x,y*q.y,z*q.z);}
        public Vector3 over(Vector3 q){return new Vector3(x/q.x,y/q.y,z/q.z);}
        public static int dotCalls;
        public static float Dot(Vector3 p,Vector3 q){dotCalls++;return p.x*q.x+p.y*q.y+p.z*q.z;}
        public static Vector3 Cross(Vector3 p,Vector3 q){return new Vector3(p.y*q.z-p.z*q.y,p.z*q.x-p.x*q.z,p.x*q.y-p.y*q.x);}
        public float magnitude {get{return (float)Math.Sqrt(sqrMagnitude);}}
        public Vector3 normalized {get{return this*(1f/magnitude);}}
        public override string ToString(){return x.ToString("R")+"\t"+y.ToString("R")+"\t"+z.ToString("R");}
    }
    public struct Vector4 {public Vector4(float a,float b,float c,float d){}}
    // Orthonormal column bases. All parents of placed colliders have unit scale.
    public struct Quaternion
    {
        public Vector3 u,v,w;
        public Quaternion(Vector3 a,Vector3 b,Vector3 c){u=a;v=b;w=c;}
        public static Quaternion identity=new Quaternion(new Vector3(1,0,0),Vector3.up,Vector3.forward);
        public static Quaternion LookRotation(Vector3 dir){return LookRotation(dir,Vector3.up);}
        public static Quaternion LookRotation(Vector3 dir,Vector3 axis)
        {
            var f=dir.normalized;var r=Vector3.Cross(axis,f).normalized;
            return new Quaternion(r,Vector3.Cross(f,r),f);
        }
        static Quaternion Axis(Vector3 d,float angle)
        {
            double theta=angle*Math.PI/180;
            float c=(float)Math.Cos(theta),s=(float)Math.Sin(theta);
            Func<Vector3,Vector3> rot=p=>c*p+s*Vector3.Cross(d,p)+(1-c)*Vector3.Dot(p,d)*d;
            return new Quaternion(rot(identity.u),rot(identity.v),rot(identity.w));
        }
        public static Quaternion Euler(float x,float y,float z){return Axis(identity.v,y)*Axis(identity.u,x)*Axis(identity.w,z);}
        public static Quaternion operator *(Quaternion a,Quaternion b){return new Quaternion(a*b.u,a*b.v,a*b.w);}
        public static Vector3 operator *(Quaternion a,Vector3 v){return v.x*a.u+v.y*a.v+v.z*a.w;}
        public Quaternion inv {get{return new Quaternion(new Vector3(u.x,v.x,w.x),new Vector3(u.y,v.y,w.y),new Vector3(u.z,v.z,w.z));}}
    }
    public class Transform:Component
    {
        public Transform parent;
        public int childCount {get{return GameObject.objects.Count(o=>o.transform.parent==this);}}
        public Vector3 forward {get{return rotation.w;}}
        public Vector3 localPosition,localScale=Vector3.one;
        public Quaternion localRotation=Quaternion.identity;
        public bool Within(Transform t){return this==t || (parent && parent.Within(t));}
        public void SetParent(Transform t,bool keep)
        {
            var p=position;var q=rotation;var size=scale;
            parent=t;
            if(keep){position=p;rotation=q;localScale=parent?size.over(parent.scale):size;}
        }
        public Vector3 scale {get{return parent?parent.scale.product(localScale):localScale;}}
        public Vector3 right {get{return rotation.u;}}
        public Quaternion rotation
        {
            get{return parent?parent.rotation*localRotation:localRotation;}
            set{localRotation=parent?parent.rotation.inv*value:value;}
        }
        public Vector3 position
        {
            get{return parent?parent.TransformPoint(localPosition):localPosition;}
            set{localPosition=parent?parent.InverseTransformPoint(value):value;}
        }
        public Vector3 TransformPoint(float a,float b,float c){return TransformPoint(new Vector3(a,b,c));}
        public Vector3 TransformPoint(Vector3 p){return position+rotation*p.product(scale);}
        public Vector3 InverseTransformPoint(Vector3 p){return (rotation.inv*(p-position)).over(scale);}
        public void Rotate(float x,float y,float z,Space s=Space.Self){localRotation=localRotation*Quaternion.Euler(x,y,z);}
    }
    // Deliberately fail if an offline test tries to run the Physics part of Verify.
    public struct Ray {public Ray(Vector3 origin,Vector3 direction){}}
    public struct RaycastHit {public Vector3 normal,point;public Collider collider;}
    public enum QueryTriggerInteraction {Ignore}
    public static class Physics
    {
        public static void SyncTransforms(){throw new NotSupportedException();}
        public static bool CheckCapsule(Vector3 a,Vector3 b,float r,int mask,QueryTriggerInteraction kind)
        {throw new NotSupportedException();}
        public static bool Raycast(Vector3 p,Vector3 d,out RaycastHit hit,float reach,int mask,QueryTriggerInteraction kind)
        {throw new NotSupportedException();}
    }
    public class Collider:Component
    {
        public bool isTrigger,enabled=true;
        public Bounds bounds {get{throw new NotSupportedException();}}
        public bool Raycast(Ray ray,out RaycastHit hit,float dist){throw new NotSupportedException();}
    }
    public class BoxCollider:Collider { public Vector3 size=Vector3.one; }
    public class MeshCollider:Collider { public Mesh sharedMesh;public bool convex; }
    public struct Bounds
    {
        public Vector3 low,high;
        public Vector3 center {get{return (low+high)*.5f;}}
        public Vector3 extents {get{return (high-low)*.5f;}}
        public void Add(Vector3 p)
        {
            low=new Vector3(Math.Min(low.x,p.x),Math.Min(low.y,p.y),Math.Min(low.z,p.z));
            high=new Vector3(Math.Max(high.x,p.x),Math.Max(high.y,p.y),Math.Max(high.z,p.z));
        }
        public void Encapsulate(Bounds b){Add(b.low);Add(b.high);}
    }
    public class Mesh
    {
        public string name;public Rendering.IndexFormat indexFormat;
        public Vector3[] vertices,normals;public Vector2[] uv,uv2;public int[] triangles;public Bounds bounds;
        public void RecalculateNormals()
        {
            // Supply conventional area-weighted input for the bank stitching
            // exercise. Keep this separate from testing Unity's own shading.
            if(!name.Contains("Skirt"))return;
            normals=new Vector3[vertices.Length];
            for(int i=0;i<triangles.Length;i+=3)
            {
                int a=triangles[i],b=triangles[i+1],c=triangles[i+2];
                var n=Vector3.Cross(vertices[b]-vertices[a],vertices[c]-vertices[a]);
                normals[a]+=n;normals[b]+=n;normals[c]+=n;
            }
            for(int i=0;i<normals.Length;i++)normals[i]=normals[i].normalized;
        }
        public void RecalculateBounds()
        {
            bounds.low=bounds.high=vertices[0];foreach(var v in vertices)bounds.Add(v);
            if(triangles.Any(n=>n<0||n>=vertices.Length))throw new Exception(name);
        }
    }
    public class MeshFilter:Component {public Mesh sharedMesh;}
    public class Renderer:Component
    {
        public Rendering.ShadowCastingMode shadowCastingMode;
        public Material sharedMaterial;public bool enabled=true,receiveShadows;
        private Material local;
        public int copies;
        public Material material
        {
            get
            {
                if(!local){local=new Material(sharedMaterial.shader);copies++;}
                return local;
            }
        }
        public Bounds bounds {get{return GetComponent<MeshFilter>().sharedMesh.bounds;}}
    }
    public class MeshRenderer:Renderer{}
    public class LOD
    {
        public float ratio;public Renderer[] draw;
        public LOD(float key,Renderer[] items){ratio=key;draw=items;}
    }
    public class LODGroup:Component
    {
        public Vector3 localReferencePoint;public float size;public LOD[] levels;
        public void SetLODs(LOD[] l){levels=l;}
    }
    public class Shader:Object
    {
        public string name;
        public static Shader Find(string n){return new Shader{name=n};}
    }
    public enum TextureFormat {RGBA32}
    public enum TextureWrapMode {Repeat,Clamp}
    public enum FilterMode {Trilinear}
    public class Texture2D:Object
    {
        public string name;public int anisoLevel,width,height;
        public TextureWrapMode wrapMode;
        public FilterMode filterMode;
        public byte[] uploaded;
        readonly int length;
        public Texture2D(int w,int h,TextureFormat type,bool mipmap,bool linear){length=w*h*4;width=w;height=h;}
        bool supplied;
        public static int generated;
        public void SetPixelData<T>(T[] data,int level) where T:struct
        {
            if(typeof(T)!=typeof(byte)||level!=0||data.Length!=length)throw new Exception("Expected RGBA32 mip zero");
            uploaded=(byte[])(object)data;
            supplied=true;
        }
        public void Apply(bool mipmaps,bool discard)
        {
            if(!mipmaps||!supplied)throw new Exception("Generate lower levels after writing the base");
            generated++;
        }
    }
    public class Material:Object
    {
        public int renderQueue;public Color color;public Shader shader;
        HashSet<string> keywords=new HashSet<string>();
        public Material(Shader s){shader=s;}
        public Material(Material other)
        {
            shader=other.shader;color=other.color;
            foreach(var kv in other.values)values[kv.Key]=kv.Value;
            foreach(var kv in other.maps)maps[kv.Key]=kv.Value;
        }
        public bool HasProperty(string key){return key=="_LakeReady" && shader.name=="Kagami/AlpineWater";}
        public Texture2D GetTexture(string key){return maps.ContainsKey(key)?maps[key]:null;}
        public void EnableKeyword(string name){keywords.Add(name);}
        public bool IsKeywordEnabled(string name){return keywords.Contains(name);}
        public Dictionary<string,Texture2D> maps=new Dictionary<string,Texture2D>();
        public void SetTexture(string key,Texture2D data){if(!data)throw new Exception(key);maps[key]=data;}
        readonly Dictionary<string,float> values=new Dictionary<string,float>();
        public void SetFloat(string x,float f){values[x]=f;}
        public float GetFloat(string x){return x=="_LakeReady" && !values.ContainsKey(x)?0f:values[x];}
        public void SetVector(string x,Vector4 v){}
        public void SetColor(string x,Color c){}
    }
    public struct Color
    {
        public string hex;
        public Color(float r,float g,float b){hex="FFFFFF";}
    }
    public static class ColorUtility
    {
        public static bool TryParseHtmlString(string h,out Color col){col=new Color{hex=h.Substring(1)};return true;}
    }
    public enum AudioRolloffMode {Linear}
    public class AudioClip:Object{}
    public class AudioSource:Component
    {
        public bool playOnAwake,loop,isPlaying;
        public AudioClip clip;public float volume,spatialBlend,minDistance,maxDistance,dopplerLevel;
        public AudioRolloffMode rolloffMode;
        public void Stop(){isPlaying=false;}
        public void Play(){isPlaying=true;}
        public void PlayOneShot(AudioClip c){if(!c)throw new Exception("Missing audio");}
    }
    public enum TextAlignment {Center}
    public enum TextAnchor {MiddleCenter}
    public class Font {public Material material=new Material((Shader)null);}
    public static class Resources
    {
        public static T Load<T>(string n) where T:class,new(){return n=="TMP Settings"?new T():null;}
        public static T GetBuiltinResource<T>(string n) where T:new(){return new T();}
    }
    public class Camera:Component { public string tag; public float nearClipPlane,farClipPlane; }
    public enum LightType {Directional}
    public class Light:Component {public LightType type;public Color color;public float intensity;}
    public enum FogMode {Linear}
    public static class RenderSettings
    {
        public static bool fog;public static float fogStartDistance,fogEndDistance;
        public static Rendering.AmbientMode ambientMode;public static FogMode fogMode;
        public static Color ambientLight,fogColor;
    }
    public static class Application {public static bool isBatchMode=true;}
    public static class Debug { public static void Log(string s){} }
    public enum ParticleSystemSimulationSpace {World}
    public enum ParticleSystemShapeType {Box}
    public class ParticleSystemRenderer:Renderer{}
    public class ParticleSystem:Component
    {
        public struct MinMaxCurve{public MinMaxCurve(float a,float b){}}
        public class Settings
        {
            public bool loop,playOnAwake,enabled; public int maxParticles;
            public float startLifetime,rateOverTime;public MinMaxCurve startSpeed,startSize;
            public ParticleSystemShapeType shapeType;public ParticleSystemSimulationSpace simulationSpace;
            public Vector3 scale;
        }
        public Settings main=new Settings(),shape=new Settings(),emission=new Settings();
    }
}
namespace UnityEngine.SceneManagement
{
    public class Scene
    {
        public string path="Assets/KagamiStudy/Kagami.unity";
        public GameObject[] GetRootGameObjects(){return GameObject.objects.Where(go=>!go.transform.parent).ToArray();}
    }
    public static class SceneManager { public static int sceneCount=1; public static Scene GetActiveScene(){return new Scene();} }
}
namespace VRC.SDK3.Components
{
    public class VRCSceneDescriptor:Component
    {
        public Transform[] spawns;public float spawnRadius,RespawnHeightY;public GameObject ReferenceCamera;
    }
}
namespace UdonSharp
{
    public class UdonSharpProgramAsset:ScriptableObject {public UnityEditor.MonoScript sourceCsScript;}
}
namespace UnityEditor
{
    public class MonoScript
    {
        public Type scriptType;
        public Type GetClass(){return scriptType;}
    }
    public class MenuItem:Attribute {public MenuItem(string n){}}
    public static class EditorApplication {public static bool isPlayingOrWillChangePlaymode,isCompiling;}
    public static class Undo
    {
        public static void RecordObject(object o,string what){}
        public static T AddComponent<T>(GameObject o) where T:Component,new(){return o.AddComponent<T>();}
        public static int GetCurrentGroup(){return 0;}
        public static void IncrementCurrentGroup(){}
        public static void SetCurrentGroupName(string name){}
        public static void CollapseUndoOperations(int g){}
        public static void RevertAllDownToGroup(int g){}
    }
    public static class EditorUtility {public static void SetDirty(object asset){}}
    public static class AssetDatabase
    {
        public static string CreateFolder(string a,string b){folders.Add(a+"/"+b);return a+"/"+b;}
        public static string GUIDToAssetPath(string s){return s;}
        // Tiny in-memory registry for the same Prepare menu as a fresh import.
        static readonly Dictionary<string,object> registry=new Dictionary<string,object>();
        static readonly HashSet<string> folders=new HashSet<string>();
        public static bool IsValidFolder(string path){return folders.Contains(path);}
        public static string GenerateUniqueAssetPath(string path)
        {
            if(paths.Contains(path))
            {
                string ext=Path.GetExtension(path);
                for(int n=1;n<20;n++) {
                    string alt=path.Substring(0,path.Length-ext.Length)+" "+n+ext;
                    if(!paths.Contains(alt))return alt;
                }
                throw new Exception("duplicate asset "+path);
            }
            return path;
        }
        public static void Refresh(){}
        public static string[] FindAssets(string filter,string[] roots=null)
        {
            if(filter=="t:UdonSharpProgramAsset")
                return registry.Keys.Where(k=>registry[k] is UdonSharpProgramAsset).ToArray();
            if(filter!="t:MonoScript") throw new Exception(filter);
            var files=Directory.GetFiles(roots.Single(),"*.cs",SearchOption.AllDirectories);
            foreach(var key in files)
                if(!registry.ContainsKey(key))
                    registry[key]=new MonoScript{scriptType=typeof(KagamiLog).Assembly.GetType(Path.GetFileNameWithoutExtension(key))};
            return files;
        }
        public static T LoadAssetAtPath<T>(string path) where T:class,new()
        {
            if(registry.ContainsKey(path))return registry[path] as T;
            return File.Exists(path)?new T():null;
        }
        public static HashSet<string> paths=new HashSet<string>();
        public static string GetAssetPath(object o)
        {
            return registry.FirstOrDefault(kv=>kv.Value==o).Key ?? "";
        }
        public static void CreateAsset(object o,string path)
        {
            if(o==null||!paths.Add(path))throw new Exception(path);
            if(o is UdonSharpProgramAsset || o is Material)registry.Add(path,o);
        }
        public static void SaveAssets(){}
    }
    public class SceneView
    {
        public static SceneView lastActiveSceneView;
        public void LookAt(Vector3 pos,Quaternion rotation,float size){}
    }
    public static class Selection {public static Transform activeTransform;}
}
namespace UnityEditor.SceneManagement
{
    public enum NewSceneSetup {EmptyScene}
    public enum NewSceneMode {Single}
    public static class EditorSceneManager
    {
        public static bool SaveCurrentModifiedScenesIfUserWantsTo(){return true;}
        public static object NewScene(NewSceneSetup a,NewSceneMode b){return new object();}
        public static bool SaveScene(object s,string path){return true;}
    }
}
namespace UdonSharpEditor
{
    public static class UdonSharpEditorUtility
    {
        public static T AddUdonSharpComponent<T>(this GameObject o) where T:Component,new(){return o.AddComponent<T>();}
        public static void CopyProxyToUdon(object o){}
    }
}
public class SceneTest
{
    static T[] All<T>() where T:Component
    {
        return GameObject.objects.SelectMany(go=>go.components.OfType<T>()).ToArray();
    }
    static void Assert(bool match,string reason){if(!match)throw new InvalidDataException(reason);}
    static void Export(string file,Transform subtree=null)
    {
        using(var w=new StreamWriter(file))
        {
            // World coordinates, world rotation basis and box size in metres.
            foreach(var o in GameObject.objects)
            {
                if(subtree && !o.transform.Within(subtree))continue;
                if(!o.visible && o.name=="Foot plate")continue;
                var b=o.GetComponent<BoxCollider>();
                var m=o.GetComponent<TMP_Text>();
                var r=o.GetComponent<MeshRenderer>();
                var u=o.GetComponent<UdonSharpBehaviour>();
                bool draw=o.visible && r && r.enabled && o.primitive==PrimitiveType.Cube;
                bool chart=o.visible && (o.name=="Camp chart" || o.name=="Field chart");
                if(!b&&!draw&&!(m&&o.visible)&&!chart)continue;
                var p=o.transform;
                var size=b?p.scale.product(b.size):p.scale;
                if(chart)size=o.name=="Camp chart"?new Vector3(2.68f,1.34f,.001f):p.scale.product(new Vector3(1.08f,.54f,.001f));
                string kind=chart?"atlas":m?"text":b&&b.isTrigger?"trigger":b&&u?"button":b?"solid":"detail";
                w.WriteLine(String.Join("\t",kind,o.name,p.position,p.rotation.u,p.rotation.v,p.rotation.w,size,
                    chart?"FFFFFF":draw?r.sharedMaterial.color.hex:"-",m?m.text.Replace("\n","|"):"-",m?m.fontSize/64f*(subtree?p.scale.y:1f):0));
            }
        }
    }
    static void Budget(string file)
    {
        using(var log=new StreamWriter(file))
        {
            var seen=new HashSet<Renderer>();
            foreach(var group in All<LODGroup>())
            {
                var center=group.transform.TransformPoint(group.localReferencePoint);
                foreach(var tier in group.levels)
                {
                    int tris=0;
                    foreach(var r in tier.draw)
                    {
                        Assert(seen.Add(r),"Repeated LOD membership "+r.name);
                        tris+=r.GetComponent<MeshFilter>().sharedMesh.triangles.Length/3;
                    }
                    log.WriteLine(String.Join("\t",group.name,center,group.size,tier.ratio,tris,tier.draw.Length));
                }
            }
            // The personal relief is inactive except in the opt-in player view.
            var relief=All<KagamiParty>().Single().panel.transform;
            var fixedMeshes=All<MeshRenderer>().Where(r=>r.GetComponent<MeshFilter>()&&!seen.Contains(r)&&!r.transform.Within(relief)).ToArray();
            log.WriteLine(String.Join("\t","Always",Vector3.zero,1,0,
                fixedMeshes.Sum(r=>r.GetComponent<MeshFilter>().sharedMesh.triangles.Length/3),fixedMeshes.Length));
        }
    }
    // Test fresh local sessions against the generated gates, station poses
    // and the actual log implementation. Persistence and teleport transport
    // are recorder doubles. No state is written outside this process.
    static void CheckAtlas(KagamiAtlas atlas,KagamiControl[] actions,KagamiLog session,KagamiGate[] gates,string chartFile)
    {
        var player=Networking.LocalPlayer;
        var p=session.stations;
        int tried=0,accepted=0,firstVisits=0,repeatVisits=0,earned=0;
        string[] titles={"鏡湖","裏見の滝","風の草原","白雲デッキ","氷河の書庫","星見峠","雷鳥無線局","測量の鞍部","鏡影岳山頂"};
        int labels=0;
        var grip=new VRC.Udon.Common.UdonInputEventArgs{handType=VRC.Udon.Common.HandType.LEFT};
        var right=new VRC.Udon.Common.UdonInputEventArgs{handType=VRC.Udon.Common.HandType.RIGHT};
        PlayerData.available=true;
        for(int saved=0;saved<=32;saved++)
        {
            PlayerData.saved=saved;PlayerData.writes=0;
            var log=new KagamiLog{stations=p};
            atlas.log=log;
            atlas._Pulse();
            Assert(!log._Travel(0) && log._Highest()==-1,"locked until restore");
            for(int i=0;i<9;i++) Assert(atlas.destination[i].text.Contains("LOADING") && !atlas.available[i].activeSelf,"empty until ready");
            Assert(atlas.warpKeys.Length==9 && atlas.warpKeys.All(b=>b.InteractionText=="登山記録を読み込み中"),"loading prompts");
            int beforeLoad=player.warps;
            foreach(var warp in atlas.warpKeys)
            {
                player.pos=warp.transform.position;
                warp.Interact();
            }
            Assert(player.warps==beforeLoad && log._Visits()==0,"no travel or visit before restoration");
            log.OnPlayerRestored(player);
            atlas.warpKeys[8].Interact();
            atlas._Pulse();
            Assert(player.warps==beforeLoad && log._Visits()==0,"loading input must never be queued");
            int visits=0;
            Assert(!log._Travel(-4) && !log._Travel(36) && !log._Travel(1),"reject invalid or intermediate slot");
            for(int camp=0;camp<9;camp++)
            {
                var choose=actions.Single(a=>a.mode==8 && a.camp==camp);
                var previous=actions.Single(a=>a.mode==7 && a.camp==camp);
                var confirm=actions.Single(a=>a.mode==9 && a.camp==camp);
                var map=actions.Single(a=>a.mode==10 && a.camp==camp);
                player.pos=confirm.transform.position;
                // A previous arrival primes the destination's return key.
                // Exercise PREV until this station is selected.
                for(int n=0;n<9;n++)
                {
                    previous.Interact();
                    if(atlas.destination[camp].text.Contains("HERE")) break;
                }
                Assert(atlas.destination[camp].text.Contains("HERE") && !atlas.available[camp].activeSelf,"home camp");
                choose.Interact();
                for(int slot=0;slot<9;slot++)
                {
                    int k=((camp+1+slot)%9)*4;
                    player.pos=confirm.transform.position;
                    int before=player.warps;
                    Time.time+=.5f;
                    bool can=k!=camp*4;
                    bool visited=(visits&(1<<(k/4)))!=0;
                    string state=!can?"HERE":k<=saved?"DONE":visited?"VISIT":"NEW";
                    Assert(atlas.destination[camp].text.EndsWith(state) && atlas.available[camp].activeSelf==can,"travel display");
                    Assert(atlas.destination[camp].text.Contains(">  CP"+(k<10?"0":"")+k+" "),"target CP");
                    string prompt="CP"+k.ToString("00")+" "+titles[k/4]+(!can?" ／ 現在地":
                        k<=saved?" へ移動 ／ 到達済み":visited?" へ移動 ／ 今回訪問済み・記録対象外":" へ移動 ／ 未訪問・記録対象外");
                    if(saved==32 && slot==0)
                        typeof(KagamiControl).GetMethod("Start",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).Invoke(confirm,null);
                    Assert(atlas.warpKeys[camp]==confirm && confirm.InteractionText==prompt,"warp hint "+camp+" "+prompt);
                    labels++;
                    if(k==32)Assert(atlas.destination[camp].text.Contains("6553.5 m"),"portal summit decimetres");
                    Vector3 pin=atlas.targetPins[camp].localPosition;
                    Assert(Mathf.Abs(pin.x-p[k].position.z*2.68f/13920)<.0001f &&
                           Mathf.Abs(pin.y-(.035f-p[k].position.x/13920)*2.68f)<.0001f,"portal map projection");
                    player.pos=confirm.transform.position+Vector3.up*4;
                    confirm.Interact();
                    Assert(player.warps==before && log._Visits()==visits,"distant WARP ignored");
                    player.pos=confirm.transform.position;
                    confirm.Interact();
                    Assert(player.warps==before+(can?1:0),"explicit travel to any other camp");
                    if(can)
                    {
                        accepted++;
                        if(k<=saved) earned++;
                        else if(visited) repeatVisits++;
                        else firstVisits++;
                        visits|=1<<(k/4);
                        Assert(Vector3.Distance(player.pos,p[k].position)<.001f && player.velocity.sqrMagnitude==0,"arrival and momentum");
                        Assert(log._Visits()==visits && atlas.destination[k/4].text.Contains(">  CP"+(4*camp).ToString("00")+" ") &&
                            atlas.available[k/4].activeSelf,"local visit and return destination");
                        // Simulate a repeated button press before the client has moved the avatar.
                        player.pos=confirm.transform.position;
                        confirm.Interact();
                        Assert(player.warps==before+1,"duplicate WARP ignored");
                        player.pos=p[k].position;
                        gates[k].log=log;gates[k].OnPlayerTriggerEnter(player);
                        Assert(log.AtSummit()==(k==32 && saved==32),"portal cannot unlock summit");
                        player.grounded=true;log.CheckFooting();
                        player.grounded=false;player.pos.y-=6.12f;log.CheckFooting();
                        Assert(Vector3.Distance(player.pos,p[k].position)<.001f && player.warps==before+2,"fall after transfer");
                        gates[k].OnPlayerTriggerEnter(player);
                        gates[k].log=session;
                        player.grounded=true;
                    }
                    Assert(log._Highest()==saved && PlayerData.saved==saved && PlayerData.writes==0,"no portal progress");
                    player.pos=choose.transform.position;
                    int stable=player.warps;choose.Interact();
                    Assert(player.warps==stable,"selection cannot warp");
                    tried++;
                }
                player.pos=map.transform.position;player.facing=p[4*camp].rotation;
                map.Interact();Assert(atlas.pocket.activeSelf,"local field chart via kiosk");
                map.Interact();Assert(!atlas.pocket.activeSelf,"kiosk close");
                player.pos=map.transform.position+Vector3.up*8;
                map.Interact();Assert(!atlas.pocket.activeSelf,"distant kiosk rejected");
            }
        }
        Assert(labels==2673 && accepted==2376 && firstVisits==144 && repeatVisits==1008 && earned==1224,
               "all Japanese portal states");
        Console.WriteLine("PASS 2673 Japanese destination prompts, 297 loading labels and nine delayed starts.");
        Console.WriteLine("PASS 144 first visits, 1008 repeat visits, 1224 earned destinations, 2376 return selectors and duplicate press guards.");
        atlas.log=session;atlas._Pulse();
        for(int k=0;k<33;k++)
        {
            player.pos=p[k].position-Vector3.up*.12f;
            player.facing=p[k].rotation;
            var update=typeof(KagamiAtlas).GetMethod("Update",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic);
            Input.pressed=true;update.Invoke(atlas,null);Input.pressed=false;
            var value=atlas.reading.text.Split('/')[1].Trim().Split(' ')[0];
            Assert(atlas.pocket.activeSelf && atlas.reading.text.StartsWith("NEAR CP"+(k<10?"0":"")+k+"    /") &&
                   Math.Abs(double.Parse(value,System.Globalization.CultureInfo.InvariantCulture)-(player.pos.y+5649))<.051,"personal CP and altitude");
            if(k==32)Assert(value=="6553.5","summit decimetres");
            Vector3 pin=atlas.pointer.localPosition;
            Assert(Mathf.Abs(pin.x-player.pos.z*1.08f/13920)<.0001f && Mathf.Abs(pin.y-(.035f-player.pos.x/13920)*1.08f)<.0001f,"personal projection");
            if(k==14) Export(chartFile,atlas.pocket.transform);
            // Independent head tracking on a stationary chart, including
            // looking down at the feet and looking vertically upwards.
            var paper=atlas.pocket.transform.rotation;
            var sheet=atlas.pocket.transform.position;
            var words=atlas.guide.text;
            var lower=atlas.descent.text;
            player.independentHead=true;
            foreach(int pitch in new[]{-90,-60,0,60,90})
            for(int azimuth=0;azimuth<360;azimuth+=15)
            {
                player.trackedHead=Quaternion.Euler(pitch,azimuth,0);
                update.Invoke(atlas,null);
                var d=(Math.Abs(pitch)==90?player.facing:player.trackedHead)*Vector3.forward;
                var mark=atlas.bearing.localRotation*new Vector3(1,0,0);
                Assert(Vector3.Dot(mark,new Vector3(d.z,-d.x,0).normalized)>.99999f,"head azimuth and vertical fallback");
                Assert(Vector3.Distance(sheet,atlas.pocket.transform.position)<.0001f &&
                       Vector3.Dot(paper.w,atlas.pocket.transform.forward)>.99999f && atlas.guide.text==words && atlas.descent.text==lower,
                       "the heading must not turn the paper or run a course search");
                Assert(Vector3.Distance(pin,atlas.pointer.localPosition)<.0001f &&
                       Vector3.Distance(pin-.005f*Vector3.forward,atlas.bearing.localPosition)<.0001f,
                       "heading stays attached to personal position");
            }
            player.independentHead=false;
            atlas._Pulse();
            var anchor=atlas.pocket.transform.position;
            player.pos+=Vector3.forward;
            atlas._Pulse();
            Assert(atlas.pocket.activeSelf && Vector3.Distance(anchor,atlas.pocket.transform.position)<.001f,"stable chart");
            player.pos+=Vector3.forward*2.1f;
            atlas._Pulse();Assert(!atlas.pocket.activeSelf,"walk away");
        }
        player.headset=true;
        Time.time=5;atlas.InputGrab(true,right);Time.time=5.1f;atlas.InputGrab(true,grip);
        atlas.InputGrab(false,grip);Assert(!atlas.pocket.activeSelf,"only left presses");
        Time.time=5.8f;atlas.InputGrab(true,grip);Assert(!atlas.pocket.activeSelf,"slow grip");
        Time.time=6f;atlas.InputGrab(true,grip);Assert(atlas.pocket.activeSelf,"second press");
        atlas.OnPlayerRespawn(new VRCPlayerApi());Assert(atlas.pocket.activeSelf,"remote menu ignored");
        atlas.OnPlayerRespawn(player);Assert(!atlas.pocket.activeSelf,"local menu clears chart");
        player.headset=false;
        Console.WriteLine("PASS 3960 independent yaw and pitch readings at 33 CPs, stable chart and vertical fallback.");
        int writesAtOpen=PlayerData.writes;
        int checks=0;
        int notices=0;
        int[] split={11,14,25,17,19};
        string[] names={"A","B","C","D ICE","E LADDER"};
        string[] turn={"AHEAD","LEFT","BEHIND","RIGHT"};
        for(int i=0;i<2400;i++)
        {
            player.pos=atlas.course[i];
            var facing=Quaternion.LookRotation(atlas.course[i+1]-player.pos);
            int next=1+i/75;
            for(int j=0;j<4;j++)
            {
                player.facing=facing*Quaternion.Euler(0,j*90,0);
                if(j==0)atlas._Toggle();else atlas._Pulse();
                string expected="MAIN   /   UP "+turn[j]+"   /   CP"+next.ToString("00")+" ~"+(10*(75-i%75))+" m";
                var face=player.facing*Vector3.forward;
                var heading=atlas.bearing.localRotation*new Vector3(1,0,0);
                Assert(Vector3.Dot(heading,new Vector3(face.z,-face.x,0).normalized)>.99999f,"chart pointer on main trail");
                var q=atlas.bearing.localPosition;
                Assert(Math.Abs(q.x)<.504f && Math.Abs(q.y)<.234f,"rotating pointer clears chart rim");
                int path=Array.IndexOf(split,i/75);
                int offset=i%75;
                bool up=offset<38;
                int gap=up?10-offset:offset-65;
                bool visible=path>=0 && gap>=-1 && gap<=6;
                Assert(atlas.forkBand.activeSelf==visible,"fork range "+i);
                if(visible)
                {
                    bool onRight=up==(path==0 || path==2 || path==4);
                    string label=(up?"FACING UP":"FACING DOWN")+"  /  "+names[path]+(onRight?" RIGHT":" LEFT")+"  /  "+(gap<=0?"HERE":"~"+(10*gap)+" m");
                    Assert(atlas.forkLabel.text==label,"fork prompt "+i+" "+label+" got "+atlas.forkLabel.text);
                    if(gap==1 && j==(up?0:2))
                    {
                        if(!up) { atlas._Toggle(); atlas._Toggle(); } // anchor the sheet facing downhill
                        string filename="fork"+(char)('A'+path)+(up?"up":"down")+".tsv";
                        Export(Path.Combine(Path.GetDirectoryName(chartFile),filename),atlas.pocket.transform);
                    }
                    notices++;
                }
                Assert(atlas.guide.text==expected,"main chart at "+i+" got "+atlas.guide.text+" expected "+expected);
                string opposite=i==0?"BASE CAMP    /    CP00    /    0 km":
                    "MAIN   /   DOWN "+turn[(j+2)%4]+"   /   CP"+((i-1)/75).ToString("00")+" ~"+(10*((i-1)%75+1))+" m";
                Assert(atlas.descent.text==opposite,"descent at "+i+" got "+atlas.descent.text+" expected "+opposite);
                checks++;
            }
            atlas._Toggle();
        }
        Assert(notices==320,"ten approaches in four headings");
        Console.WriteLine("PASS 9600 main map readings with 320 fork notices and 9280 blank headers.");
        for(int k=1;k<=32;k++)
        {
            int j=k*75;
            player.pos=atlas.course[j]*.75f+atlas.course[j-1]*.25f;
            atlas._Toggle();
            Assert(atlas.guide.text.EndsWith("CP"+k.ToString("00")+" <5 m"),"no early advance "+k+" "+atlas.guide.text);
            atlas._Toggle();
        }
        for(int k=0;k<=32;k++)
        {
            player.pos=p[k].position;
            atlas._Toggle();
            Assert(k>0?atlas.descent.text.EndsWith("CP"+(k-1).ToString("00")+" ~750 m"):atlas.descent.text.StartsWith("BASE CAMP"),"pad downhill "+k+" "+atlas.descent.text);
            Assert(k<32?atlas.guide.text.EndsWith("CP"+(k+1).ToString("00")+" ~750 m"):atlas.guide.text.StartsWith("SUMMIT"),"pad uphill "+k);
            atlas._Toggle();
            if(k==32)continue;
            int j=k*75;
            player.pos=atlas.course[j]*.75f+atlas.course[j+1]*.25f;
            atlas._Toggle();
            Assert(atlas.descent.text.EndsWith("CP"+k.ToString("00")+" <5 m"),"no early descent "+k+" "+atlas.descent.text);
            atlas._Toggle();
            player.pos=(atlas.course[j]+atlas.course[j+1])*.5f;
            atlas._Toggle();Assert(!atlas.descent.text.Contains("~0 m"),"no zero-length half step");atlas._Toggle();
        }
        player.pos=atlas.course[2400];
        atlas._Toggle();Assert(atlas.guide.text.StartsWith("SUMMIT"),"no CP33");atlas._Toggle();
        for(int k=0;k<5;k++)
        {
            int start=2401+56*k;
            string letter="ABCDE".Substring(k,1);
            double walked=100+Vector3.Distance(atlas.course[start],atlas.course[75*atlas.sideCP[k]+10]);
            for(int i=0;i<56;i++)
            {
                player.pos=atlas.course[start+i];
                atlas._Toggle();
                string text=atlas.guide.text;
                Assert(!atlas.forkBand.activeSelf,"no fork notice on side path");
                Assert(text.StartsWith(letter+" "),"fork location "+k+" "+i+" got "+text);
                if(k>=3 && (i==27 || i==28))
                    Assert(text.Contains(k==3?"ICE BRIDGE":"CLIFF LADDER"),"use indicator");
                else Assert(text.Contains("CP"+(atlas.sideCP[k]+1)),"rejoin destination "+text);
                if(i>0)walked+=Vector3.Distance(atlas.course[start+i-1],atlas.course[start+i]);
                string desc=atlas.descent.text;
                Assert(desc.Contains("DOWN") && desc.Contains("CP"+atlas.sideCP[k]),"wrong downhill junction "+desc);
                int back=int.Parse(desc.Split('~')[1].Split(' ')[0]);
                Assert(Math.Abs(walked-back)<=5.01,"side path reverse length "+k+" "+i+" "+walked+" "+back);
                if(i>0)Assert(atlas.sideRemaining[k*56+i-1]>atlas.sideRemaining[k*56+i],"descending metres");
                checks++;
                atlas._Toggle();
            }
        }
        player.pos=atlas.course[1400]+Vector3.up*10;
        atlas._Toggle();Assert(atlas.guide.text.StartsWith("CHECK MARKERS") && atlas.descent.text=="RETURN TO THE MARKED TRAIL","no advice away from path");atlas._Toggle();
        // Keep the chart open over small steps that straddle a gate.
        // No teleport, close or manual refresh between these readings.
        int edges=0;
        for(int i=1;i<32;i++)
        {
            int j=i*75;
            var origin=atlas.course[j];
            player.facing=p[i].rotation;
            player.pos=origin+(atlas.course[j-1]-origin)*.01f;
            atlas._Toggle();
            if(i==14)Export(Path.Combine(Path.GetDirectoryName(chartFile),"pre14.tsv"),atlas.pocket.transform);
            string gate="CP"+i.ToString("00")+" <5 m";
            Assert(atlas.guide.text.EndsWith(gate),"before gate "+i);
            player.pos=origin;
            atlas._Pulse();
            Assert(atlas.guide.text.EndsWith("CP"+(i+1).ToString("00")+" ~750 m") &&
                   atlas.descent.text.EndsWith("CP"+(i-1).ToString("00")+" ~750 m"),
                   "at gate "+i+" still reports "+atlas.guide.text+" and "+atlas.descent.text);
            player.pos=origin+(atlas.course[j+1]-origin)*.01f;
            atlas._Pulse();
            if(i==14)Export(Path.Combine(Path.GetDirectoryName(chartFile),"post14.tsv"),atlas.pocket.transform);
            Assert(atlas.descent.text.EndsWith(gate),"after gate "+i+" still reports "+atlas.descent.text);
            player.pos=origin+(atlas.course[j-1]-origin)*.01f;
            atlas._Pulse();
            Assert(atlas.guide.text.EndsWith(gate),"return over gate "+i);
            atlas._Toggle();
            edges++;
        }
        Console.WriteLine("PASS "+edges+" live chart gate crossings in both directions with 10 cm steps.");
        CheckMapBlocks(atlas);
        Assert(PlayerData.writes==writesAtOpen,"read-only map");
        Console.WriteLine("PASS "+checks+" downhill readings, 33 actual spawn pads, 32 reverse pre-gates and 32 half steps. Side distances accumulated independently.");
        Console.WriteLine("PASS "+checks+" trail readings, 32 pre-gate readings, head rotation, summit, off-trail and 4 crossing approaches.");
        Console.WriteLine("PASS "+tried+" camp choices, "+accepted+" returns with recovery, zero progress writes, 33 map poses, desktop and left grip handlers.");
    }

    // Compare the production search with exhaustive projection. Reflection
    // only belongs to the external Mono harness, never the Udon script.
    static void CheckMapBlocks(KagamiAtlas atlas)
    {
        var flags=System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic;
        var method=typeof(KagamiAtlas).GetMethod("Match",flags);
        var error=typeof(KagamiAtlas).GetField("error",flags);
        var leg=typeof(KagamiAtlas).GetField("leg",flags);
        var fraction=typeof(KagamiAtlas).GetField("fraction",flags);
        var course=atlas.course;
        int samples=0,complete=0,filtered=0,peak=0,near=0;
        for(int path=-1;path<5;path++)
        {
            int first=path<0?0:2401+56*path;
            int last=first+(path<0?2400:55);
            for(int j=first;j<last;j++)
            {
                int cp=(j+37)/75;
                int begin=path<0?Math.Max(0,(cp-1)*75):first;
                int end=path<0?Math.Min(2400,(cp+1)*75):last;
                var dir=course[j+1]-course[j];
                var right=new Vector3(dir.z,0,-dir.x);
                right=right.sqrMagnitude>.001f?right.normalized:Vector3.forward;
                foreach(float offset in new[]{0f,-.90f,.90f,-5.99f,5.99f,-6.01f,6.01f,-12f,12f})
                {
                    var here=course[j]+dir*.43f+right*offset;
                    float best=999999f,unit=0;
                    int index=-1;
                    for(int i=begin;i<end;i++)
                    {
                        if(path==4 && i==first+27)continue;
                        var a=course[i];
                        var delta=course[i+1]-a;
                        float t=Mathf.Clamp01(Vector3.Dot(here-a,delta)/delta.sqrMagnitude);
                        float gap=(here-(a+delta*t)).sqrMagnitude;
                        if(gap<best){index=i;best=gap;unit=t;}
                        complete++;
                    }
                    error.SetValue(atlas,999999f);
                    int before=Vector3.dotCalls;
                    method.Invoke(atlas,new object[]{here,begin,end,path});
                    int exact=Vector3.dotCalls-before;
                    filtered+=exact;peak=Math.Max(peak,exact);
                    float actual=(float)error.GetValue(atlas);
                    if(best<=36f)
                    {
                        near++;
                        Assert(actual==best && (int)leg.GetValue(atlas)==index &&
                            (float)fraction.GetValue(atlas)==unit,"projected map segment "+j);
                    }
                    else Assert(actual>36f,"map far state "+j);
                    samples++;
                }
            }
        }
        Assert(samples==24075 && near>10000 && complete>3000000 && filtered*6<complete,"map projection budget");
        Console.WriteLine("PASS "+samples+" block searches vs exhaustive matching. Near "+near+", exact projections "+complete+" to "+filtered+", peak "+peak+" per path. No Udon timing.");
    }

    static void CheckCrossings(KagamiLog original,KagamiControl[] keys)
    {
        var user=Networking.LocalPlayer;
        var order=original.landings;
        int cases=0;
        PlayerData.available=true;
        for(int from=0;from<4;from++)
        {
            var key=keys.Single(b=>b.mode==11+from);
            Assert(key.crossing==original && key.GetComponent<BoxCollider>(),"crossing hookup");
            int to=from%2==0?from+1:from-1;
            for(int saved=0;saved<=32;saved++)
            {
                PlayerData.saved=saved;PlayerData.writes=0;
                var log=new KagamiLog{stations=original.stations,landings=order};
                key.crossing=log;
                log.OnPlayerRestored(user);
                user.grounded=true;user.pos=original.stations[0].position;
                int start=user.warps;
                key.Interact();log._Cross(from);log._Cross(-1);log._Cross(4);
                Assert(user.warps==start,"remote or invalid ladder input");
                user.pos=order[from].position-Vector3.up*.12f;
                log.CheckFooting();
                Assert(user.warps==start,"no automatic transfer");
                user.grounded=false;user.pos.y-=6.125f;log.CheckFooting();
                Assert(user.warps==start+1 && Vector3.Distance(user.pos,order[from].position)<.001f,"foot approach and fall");
                user.grounded=true;
                user.pos=key.transform.position-1.26f*key.transform.forward-1.11f*Vector3.up;
                user.velocity=new Vector3(2,5,2);key.Interact();
                Assert(user.warps==start+2 && Vector3.Distance(user.pos,order[to].position)<.001f &&
                       user.velocity.sqrMagnitude==0 && Vector3.Distance(user.facing.w,order[to].forward)<.001f,"dismount");
                key.Interact();
                Assert(user.warps==start+2,"stale click ignored");
                log.CheckFooting();user.grounded=false;user.pos.y-=6.17f;log.CheckFooting();
                Assert(user.warps==start+3 && Vector3.Distance(user.pos,order[to].position)<.001f,"recover to far pad");
                user.grounded=true;
                if(saved%4==0){log.Reach(0);user.pos=original.stations[0].position;}
                if(saved%4==1){log.OnPlayerRespawn(user);user.pos=original.stations[0].position;}
                if(saved%4==2)Assert(log._Travel(0),"return to camp");
                if(saved%4==3)log.Interact();
                log.CheckFooting();user.grounded=false;user.pos.y-=7;log.CheckFooting();
                int expected=saved%4==3?saved:0;
                Assert(Vector3.Distance(user.pos,original.stations[expected].position)<.001f,"old pad cleared");
                Assert(log._Highest()==saved && PlayerData.saved==saved && PlayerData.writes==0,"no climbing credit");
                cases++;
            }
            key.crossing=original;
        }
        user.grounded=true;
        Console.WriteLine("PASS "+cases+" crossings and near/far fall returns, no gate credit or automatic transfers.");
    }

    static float SnowAt(KagamiClimate weather,Vector3 p)
    {
        Networking.LocalPlayer.pos=p;
        weather._Follow();
        if(!weather.drift.activeSelf)return 0;
        Assert(Vector3.Distance(weather.drift.transform.position,p+new Vector3(-1.3f,6,0))<.001f,"emitter placement");
        float weight=weather.flakes.material.GetFloat("_Visibility");
        Assert(weight>0 && weight<=1,"invalid weather weight");
        return weight;
    }
    static void CheckSnow(KagamiClimate weather,KagamiLog log,KagamiAtlas atlas,MeshCollider[] floors)
    {
        var user=Networking.LocalPlayer;
        var save=user.pos;
        double time=Networking.now;
        int writes=PlayerData.writes,warps=user.warps;
        bool open=atlas.pocket.activeSelf;
        atlas.pocket.SetActive(false);
        var ps=weather.drift.GetComponent<ParticleSystem>();
        Assert(ps.main.maxParticles==220 && ps.emission.rateOverTime==46 && ps.main.startLifetime==4.5f &&
               ps.main.simulationSpace==ParticleSystemSimulationSpace.World,"world space, particle cap and rate");
        Networking.now=25;
        var markers=log.stations.Concat(log.landings).ToArray();
        foreach(var s in markers)
            foreach(float x in new[]{-6f,0f,6f})foreach(float z in new[]{-6f,0f,6f})
                Assert(SnowAt(weather,s.TransformPoint(x,-.12f,z))==0,"snow over arrival");
        for(int i=0;i<=48;i++)
        {
            var bridge=Vector3.Lerp(log.landings[0].position,log.landings[1].position,i/48f);
            var step=log.rungOrigin.position+Vector3.up*(.15f*i);
            Assert(SnowAt(weather,bridge)==0 && SnowAt(weather,step)==0,"snow over span or ladder");
        }
        var origin=log.stations[20].position;
        var test=origin+new Vector3(84,0,0);
        for(int i=-800;i<=800;i++)
        {
            Networking.now=i*.4;
            double phase=(i%400+400)%400*.4;
            double expected=Math.Max(0,Math.Min(1,Math.Min(phase/6,(54-phase)/8)));
            Assert(Math.Abs(SnowAt(weather,test)-expected)<.00001,"server envelope "+i);
        }
        Networking.now=25;
        Assert(SnowAt(weather,origin)==0,"shelter");
        for(int i=0;i<32;i++)Assert(SnowAt(weather,origin+Vector3.forward*(16.1f+2.7f*(i%2)))==0,"noise inside");
        Assert(SnowAt(weather,origin+Vector3.forward*19.3f)>0,"leaving");
        for(int i=0;i<32;i++)Assert(SnowAt(weather,origin+Vector3.forward*(16.1f+2.7f*(i%2)))>0,"noise outside");
        Assert(SnowAt(weather,origin+Vector3.forward*15.9f)==0,"returning");
        for(int j=0;j<=120;j++)
        {
            var p=test;
            p.y=4188-5649+j*.5f;
            Assert(Math.Abs(SnowAt(weather,p)-j/120f)<.00001f,"base fade");
            p.y=6400-5649-j*.5f;
            Assert(Math.Abs(SnowAt(weather,p)-j/120f)<.00001f,"peak fade");
        }
        Assert(SnowAt(weather,test)==1,"open sky");
        Networking.LocalPlayer=null;weather._Follow();Networking.LocalPlayer=user;
        Assert(!weather.drift.activeSelf,"player unavailable");
        int tested=0,on=0,maps=0;
        foreach(var m in floors)
        {
            var v=m.sharedMesh.vertices;
            for(int j=0;j<v.Length;j+=2)
            {
                Vector3 here=.5f*(v[j]+v[j+1]);
                float a=SnowAt(weather,here);
                float altitude=here.y+5649;
                float nearest=markers.Min(s=>Vector3.Distance(here,s.position));
                if(altitude<=4188||altitude>=6400||nearest<=16)Assert(a==0,"quiet");
                if(altitude>=4248 && altitude<=6340 && nearest>=40)Assert(a==1,"open");
                if(a>0)
                {
                    on++;
                    atlas.pocket.SetActive(true);
                    Assert(SnowAt(weather,here)==0,"map in snow");
                    atlas.pocket.SetActive(false);
                    Assert(SnowAt(weather,here)==a,"restore after map");maps++;
                }
                tested++;
            }
        }
        Assert(tested>10600 && on>4000 && maps==on,"weather sampling");
        Assert(SnowAt(weather,test)==1,"snow at high elevation");
        weather._Snow();Assert(!weather.drift.activeSelf && SnowAt(weather,test)==0,"local off");
        weather._Vista();weather._Vista();Assert(SnowAt(weather,test)==0,"vista cannot unmute snow");
        weather._Snow();Assert(SnowAt(weather,test)==1,"manual auto");
        Assert(weather.flakes.copies==1 && weather.flakes.material!=weather.flakes.sharedMaterial,"one local material");
        Assert(user.warps==warps && PlayerData.writes==writes,"personal weather affected the hike");
        user.pos=save;Networking.now=time;atlas.pocket.SetActive(open);weather._Follow();
        Console.WriteLine("PASS 333 arrival probes, 98 bridge and step probes, 1601 phase and 242 height samples, 64 boundary jitters.");
        Console.WriteLine("PASS "+tested+" route sections, "+on+" open flurry reads and "+maps+" chart pauses. No Unity particle simulation.");
    }

    static void CheckSound(KagamiSound sound,MeshCollider[] floors)
    {
        var user=Networking.LocalPlayer;
        var previous=user.pos;
        var beds=sound.beds;
        Assert(beds.Length==5 && beds.All(b=>b.loop && b.clip && !b.playOnAwake && b.spatialBlend==0f),
            "local loops");
        Assert(sound.radio.spatialBlend==1f && sound.chime.spatialBlend==1f,"positional cues");
        var route=floors.Where(b=>b.name.StartsWith("Deck_")).OrderBy(b=>b.name).Select(b=>b.sharedMesh.vertices).ToArray();
        int maxVoices=0,total=0;
        var live=new int[5];
        for(int j=0;j<=9600;j++)
        {
            int deck=Math.Min(31,j/300);
            int at=2*(j-deck*300);
            user.pos=.5f*(route[deck][at]+route[deck][at+1]);
            var old=beds.Select(b=>b.volume).ToArray();
            sound._Listen();
            int voices=0;
            for(int i=0;i<beds.Length;i++)
            {
                var b=beds[i];
                Assert((b.volume>0f)==b.isPlaying && b.volume>=0 && b.volume<=.17f,"stop silent loops");
                Assert(Math.Abs(b.volume-old[i])<=.01201f,"fade too fast");
                if(b.isPlaying){ voices++;live[i]++; }
            }
            Assert(voices>=1 && voices<=3,"inhomogeneous mix at "+j);
            maxVoices=Math.Max(maxVoices,voices);
            total+=voices;
        }
        Assert(live.All(n=>n>5),"missing elevation band");
        for(int cp=0;cp<=32;cp+=4)
        {
            user.pos=sound.stations[cp].position;
            for(int j=0;j<18;j++)sound._Listen();
            var volume=beds.Select(b=>b.volume).ToArray();
            Assert(volume.Sum()>.006f && volume.Max()<=.08501f,"camp volume");
            sound.Interact();
            for(int i=0;i<5;i++)Assert(Math.Abs(beds[i].volume-.4f*volume[i])<.0001f,"attenuation");
            sound.Interact();sound._Listen();
            Assert(sound.display.text.Contains("OFF") && sound.radio.volume==0 && sound.chime.volume==0 &&
                   beds.All(b=>!b.isPlaying && b.volume==0),"immediate ambience mute");
            sound.Interact();
            for(int j=0;j<18;j++)sound._Listen();
            for(int i=0;i<5;i++)Assert(Math.Abs(beds[i].volume-volume[i])<.0001f,"restore volume");
        }
        user.pos=sound.stations[0].position;
        for(int j=0;j<18;j++)sound._Listen();
        Assert(beds[0].isPlaying && beds.Skip(1).All(b=>!b.isPlaying),"resumed lake after summit");
        user.pos=previous;
        Console.WriteLine("PASS 9601 ambient poses, "+total+" active source ticks, maximum "+maxVoices+
            " of 5 loops, all nine camp mixes, mute and restart. No audio engine.");
    }

    static void CheckFlight(KagamiLog original,KagamiControl[] keys,string root)
    {
        var user=Networking.LocalPlayer;
        var right=new VRC.Udon.Common.UdonInputEventArgs{handType=VRC.Udon.Common.HandType.RIGHT};
        var left=new VRC.Udon.Common.UdonInputEventArgs{handType=VRC.Udon.Common.HandType.LEFT};
        var update=typeof(KagamiLog).GetMethod("Update",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic);
        var plate=original.foothold;
        var datum=original.rungOrigin;
        var initial=original.landings;
        PlayerData.available=true;
        var atlas=All<KagamiAtlas>().Single();
        int stops=0,trips=0,faults=0,maps=0,stale=0;
        foreach(int from in new[]{2,3})
        {
            var key=keys.Single(b=>b.mode==13+from);
            Assert(key.crossing==original && key.GetComponent<BoxCollider>(),"rung control");
            var lips=initial[from];
            var start=key.transform.position-key.transform.forward*1.26f-Vector3.up*1.11f;
            foreach(bool vr in new[]{false,true})
            for(int saved=0;saved<33;saved++)
            {
                PlayerData.saved=saved;PlayerData.writes=0;
                var log=new KagamiLog{stations=original.stations,landings=initial,
                    rungOrigin=datum,foothold=plate,rungDisplay=original.rungDisplay};
                log.OnPlayerRestored(user);
                key.crossing=log;
                user.headset=vr;user.grounded=true;
                user.pos=original.stations[0].position;
                int first=user.warps;
                key.Interact();log._Board(from);log._Board(1);
                user.pos=start;user.grounded=false;key.Interact();
                Assert(user.warps==first && !plate.gameObject.activeSelf,"remote or midair boarding");
                user.grounded=true;
                key.Interact();
                atlas.log=log;
                var facing=plate.forward;
                for(int n=0;n<24;n++)
                {
                    int level=from==2?n:23-n;
                    var dest=datum.position+Vector3.up*(.1815f+.3f*level);
                    Assert(user.warps==first+n+1 && plate.gameObject.activeSelf &&
                        Vector3.Distance(dest,plate.position)<.001f &&
                        Vector3.Distance(dest+Vector3.up*.045f,user.pos)<.001f &&
                        Vector3.Distance(user.facing.w,facing)<.001f && user.velocity.sqrMagnitude==0 &&
                        log.rungDisplay.text.Contains((level+1)+" / 24"),"support, step count or facing");
                    string action=n==23?"EXIT":"NEXT";
                    string help=vr?"R TAP   "+action+"\nHOLD 0.8s   BACK":"K   "+action+"\nL   BACK";
                    Assert(log.rungDisplay.text==(from==2?"UP   ":"DOWN   ")+(level+1)+" / 24\n"+help,"device control legend");
                    if(from==3 && vr && level==11 && saved==0)Export(root+"/vrdown.tsv",plate);
                    if(from==2 && !vr && saved==0)Export(root+"/step"+n.ToString("00")+".tsv",plate);
                    user.pos=dest;
                    atlas._Pulse();
                    Assert(!atlas.pocket.activeSelf,"stale chart after climbing");
                    atlas._Toggle();
                    Assert(atlas.pocket.activeSelf && !atlas.forkBand.activeSelf && atlas.guide.text.Contains((from==2?"UP ":"DOWN ")+(level+1)+" OF 24") &&
                           Math.Abs(double.Parse(atlas.reading.text.Split('/')[1].Trim().Split(' ')[0],CultureInfo.InvariantCulture)-(dest.y+5649))<.051,
                           "rung map readout");
                    Assert(atlas.descent.text=="RETURN   /   L OR HOLD R GRIP 0.8 s","manual return reminder");
                    Assert(Math.Abs(atlas.pocket.transform.localScale.x-.715f)<.0001f,"rung chart size");
                    if(from==2 && !vr && saved==19 && level==11)Export(root+"/climbmap.tsv",atlas.pocket.transform);
                    maps++;
                    if(n==7){ user.facing=Quaternion.LookRotation(plate.right); facing=plate.right; }
                    user.pos=dest;log.CheckFooting();key.Interact();log._Cross(from);
                    Input.step=true;update.Invoke(log,null);Input.step=false;
                    Time.time+=2.11f;update.Invoke(log,null);
                    log.InputGrab(false,right);log.InputGrab(true,left);log.InputGrab(false,left);
                    if(!vr){log.InputGrab(true,right);log.InputGrab(false,right);}
                    Assert(user.warps==first+n+1,"duplicate, stale or idle advance");
                    if(vr)
                    {
                        log.InputGrab(true,right);Time.time+=.12f;log.InputGrab(false,right);
                    }
                    else { Input.step=true;update.Invoke(log,null);Input.step=false; }
                    stops++;
                }
                atlas._Pulse();
                Assert(!atlas.pocket.activeSelf && log._Flight()==0,"stale chart at landing");
                atlas._Toggle();
                Assert(atlas.pocket.activeSelf && atlas.guide.text.Contains("CLIFF LADDER") &&
                    atlas.pocket.transform.localScale.x==1f,"landing chart scale and hint");
                atlas._Toggle();
                var other=initial[5-from];
                Assert(user.warps==first+25 && !plate.gameObject.activeSelf &&
                       Vector3.Distance(user.pos,other.position)<.001f,"wrong exit");
                log.CheckFooting();user.grounded=false;user.pos.y-=6.3f;log.CheckFooting();
                Assert(user.warps==first+26 && Vector3.Distance(user.pos,other.position)<.001f,"far pad recovery");
                trips++;
                for(int fault=0;fault<6;fault++)
                {
                    user.pos=start;user.grounded=true;key.Interact();
                    Assert(plate.gameObject.activeSelf,"reboard");
                    // Exercise every rung in both directions, including an idle pause.
                    for(int i=0;i<saved%24;i++)
                    {
                        Time.time+=.25f;
                        Input.step=true;update.Invoke(log,null);Input.step=false;
                    }
                    int before=user.warps;
                    Time.time+=.30f;
                    if(fault==0 && vr) {log.InputGrab(true,right);Time.time+=1f;log.InputGrab(false,right);}
                    if(fault==0 && !vr) {Input.back=true;update.Invoke(log,null);Input.back=false;}
                    if(fault==1) {user.pos+=plate.right*.29f;update.Invoke(log,null);}
                    if(fault==2) {user.pos.y-=.31f;update.Invoke(log,null);}
                    if(fault==3) {user.pos=log.stations[0].position;log.OnPlayerRespawn(user);}
                    if(fault==4) {user.pos=log.stations[0].position;update.Invoke(log,null);}
                    if(fault==5) Assert(log._Travel(0),"camp exit");
                    log.InputGrab(false,right);Input.step=true;update.Invoke(log,null);Input.step=false;
                    Assert(!plate.gameObject.activeSelf && user.warps==before+(fault<3||fault==5?1:0) &&
                        Vector3.Distance(user.pos,fault<3?lips.position:original.stations[0].position)<.001f,"abort "+fault);
                    faults++;
                }
                // A separate long teleport can beat Update by one frame.
                // Neither the back key nor a pending grip release owns the new location.
                for(int attempt=0;attempt<2;attempt++)
                {
                    user.pos=start;user.grounded=true;key.Interact();
                    if(attempt!=0)Time.time+=.23f;
                    if(vr)log.InputGrab(true,right);
                    var elsewhere=log.stations[20].position;
                    user.pos=elsewhere;
                    int prior=user.warps;
                    if(vr){Time.time+=.83f;log.InputGrab(false,right);}
                    else{Input.back=true;update.Invoke(log,null);Input.back=false;}
                    Assert(log._Flight()==0 && !plate.gameObject.activeSelf && user.warps==prior &&
                        Vector3.Distance(user.pos,elsewhere)<.001f,"stale return over external teleport");
                    stale++;
                }
                Assert(log._Highest()==saved && PlayerData.saved==saved && PlayerData.writes==0,"step credit");
            }
            key.crossing=original;
        }
        atlas.log=original;atlas._Pulse();
        user.headset=false;user.grounded=true;
        Assert(stops==3168,"step legend count");
        Console.WriteLine("PASS 3168 local ladder legends, both devices and directions with final exit prompts.");
        Assert(stale==264,"return guard matrix");
        Console.WriteLine("PASS 264 delayed return inputs after a separate relocation, no stale warp.");
        Console.WriteLine("PASS "+maps+" ladder chart openings and automatic closures, height and direction readouts.");
        Console.WriteLine("PASS "+trips+" manual flights, "+stops+" rung stops, "+faults+" interruptions and no saved credit.");
    }

    static void CheckVisits(KagamiLog original,KagamiGate[] gates)
    {
        var player=Networking.LocalPlayer;
        var other=new VRCPlayerApi();
        var points=original.stations;
        var camp=points[0].position;
        int recoveries=0;
        for(int saved=0;saved<=32;saved++)
        {
            PlayerData.reads=PlayerData.writes=0;
            PlayerData.saved=saved;
            var visit=new KagamiLog{stations=points,board=original.board,resumeLamp=original.resumeLamp};
            player.pos=camp;player.grounded=true;player.warps=0;
            visit.OnPlayerRestored(other);
            visit.Interact();
            Assert(PlayerData.reads==0 && player.warps==0,"ignore remote restore");
            visit.OnPlayerRestored(player);
            visit.OnPlayerRestored(player);
            Assert(player.warps==0 && PlayerData.reads==1 && PlayerData.writes==0,"no automatic return");
            Assert(visit.resumeLamp.activeSelf==(saved>0) && !visit.AtSummit(),"local visit starts at lake");
            if(saved>0)Assert(visit.board.text.Contains("CP "+saved+"\n"),"resume destination");
            visit.Interact();
            var pos=points[saved].position;
            Assert(player.warps==(saved>0?1:0) && Vector3.Distance(player.pos,pos)<.001f,"chosen resume position");
            if(saved>0)
            {
                var target=points[saved].rotation*Vector3.forward;
                Assert(Vector3.Distance(player.facing*Vector3.forward,target)<.0001f,"resume facing");
            }
            Assert(visit.AtSummit()==(saved==32),"summit on request only");
            visit.OnPlayerRespawn(other);
            Assert(visit.AtSummit()==(saved==32),"remote respawn");
            int lower=Math.Max(0,saved-1);
            var next=gates[lower];next.log=visit;
            next.OnPlayerTriggerEnter(other);
            Assert(visit.AtSummit()==(saved==32),"ignore remote gate");
            player.pos=points[lower].position;player.grounded=true;
            next.OnPlayerTriggerEnter(player);next.log=original;
            visit.CheckFooting();
            var feet=player.pos;
            player.grounded=false;
            int before=player.warps;
            player.pos.y=feet.y-6f;
            visit.CheckFooting();
            Assert(player.warps==before,"six metres is not over the threshold");
            player.pos.y-=.1f;
            visit.CheckFooting();
            Assert(player.warps==before+1 && Vector3.Distance(player.pos,feet)<.001f,"return to latest crossed gate");
            visit.CheckFooting();
            Assert(player.warps==before+1 && PlayerData.saved==saved && PlayerData.writes==0,"retain highest unlock");
            visit.OnPlayerRespawn(player);
            player.pos=camp;
            Assert(!visit.AtSummit(),"menu respawn clears the current summit");
            visit.Interact();
            Assert(Vector3.Distance(player.pos,pos)<.001f,"optional restart after menu respawn");
            recoveries++;
        }
        foreach(int invalid in new[]{-1,33,int.MaxValue,16})
        {
            PlayerData.available=invalid!=16;
            PlayerData.saved=invalid;PlayerData.writes=0;
            var fresh=new KagamiLog{stations=points,board=original.board,resumeLamp=original.resumeLamp};
            player.pos=camp;player.warps=0;player.grounded=true;
            fresh.OnPlayerRestored(player);
            fresh.Interact();
            Assert(player.warps==0 && !fresh.resumeLamp.activeSelf && PlayerData.writes==0,"bad or absent key");
        }
        PlayerData.available=true;
        foreach(int saved in new[]{0,2,18,32})
        {
            var visit=new KagamiLog{stations=points,board=original.board,resumeLamp=original.resumeLamp};
            PlayerData.saved=saved;PlayerData.writes=0;player.warps=0;
            // Two real gates pass before the delayed restoration callback.
            for(int j=1;j<=2;j++)
            {
                gates[j].log=visit;
                player.pos=points[j].position;
                gates[j].OnPlayerTriggerEnter(player);
                gates[j].log=original;
            }
            Assert(PlayerData.writes==0,"no early overwrite");
            visit.OnPlayerRestored(player);
            Assert(PlayerData.saved==Math.Max(2,saved) && PlayerData.writes==(saved<2?1:0) &&
                player.warps==0 && !visit.AtSummit(),"merge prior unlock while walking");
            visit.Interact();
            Assert(Vector3.Distance(player.pos,points[Math.Max(2,saved)].position)<.001f,"merged destination");
        }
        Console.WriteLine("PASS "+recoveries+" saved levels, 33 downhill or base recoveries, 4 absent/invalid values and 4 delayed restores.");
        Console.WriteLine("Simulated callbacks and player poses. No SDK persistence, client movement or VRChat transport.");
    }
    static void CheckImportGuards()
    {
        var gate=All<KagamiGate>().Single(g=>g.number==14);
        var camera=All<VRCSceneDescriptor>().Single().ReferenceCamera.GetComponent<Camera>();
        var link=All<KagamiSignal>().Single();
        for(int k=0;k<4;k++)
        {
            var savedKey=link.keys[k];
            link.keys[k]=link.keys[(k+1)%4];
            ExpectBroken("signal key "+k);
            link.keys[k]=savedKey;
        }
        KagamiAudit.CheckBindings();
        Console.WriteLine("PASS four miswired optical controls detected and restored.");
        var summit=link.log.stations[32];
        var flash=link.replyFlash.transform;
        var saved=gate.transform.localPosition;
        gate.transform.localPosition=saved+.12f*Vector3.forward;
        ExpectBroken("gate alignment 14");
        gate.transform.localPosition=saved;
        var distance=camera.farClipPlane;
        camera.farClipPlane=9000;ExpectBroken("reference camera range");camera.farClipPlane=distance;
        saved=summit.localPosition;
        summit.localPosition=saved+.5f*Vector3.up;ExpectBroken("R3 camp height CP32");
        summit.localPosition=saved;
        saved=flash.localPosition;
        flash.localPosition=saved+.5f*Vector3.up;ExpectBroken("return optical axis");
        flash.localPosition=saved;
        // The gate is a child. Rotating both together checks the mesh-based
        // bearing test independently of the existing gate alignment test.
        var cp=link.log.stations[9];
        var q=cp.localRotation;
        cp.localRotation=q*Quaternion.Euler(0,180,0);ExpectBroken("arrival bearing 9");
        cp.localRotation=q;
        var pad=link.log.landings[3];
        saved=pad.localPosition;
        pad.localPosition=saved+.05f*Vector3.up;ExpectBroken("arrival datum 36");
        pad.localPosition=saved;
        q=pad.localRotation;
        pad.localRotation=q*Quaternion.Euler(0,180,0);ExpectBroken("arrival bearing 36");
        pad.localRotation=q;
        var floor=All<MeshCollider>().Single(m=>m.name=="Deck_20");
        floor.enabled=false;ExpectBroken("arrival surface 20");floor.enabled=true;
        KagamiAudit.CheckBindings();
        Console.WriteLine("PASS offline import rejected eight altered scenes and accepted restored references.");
        var atlas=All<KagamiAtlas>().Single();
        var originalChart=atlas.course[8];
        atlas.course[8]=originalChart+100f*Vector3.up;
        ExpectBroken("map block 5");atlas.course[8]=originalChart;
        var spur=atlas.course[2404];
        atlas.course[2404]=spur-100f*Vector3.up;
        ExpectBroken("map block 2401");atlas.course[2404]=spur;
        atlas.course[8]=atlas.course[7];
        ExpectBroken("short chart segment 8");atlas.course[8]=originalChart;
        KagamiAudit.CheckBindings();
        Console.WriteLine("PASS three damaged chart blocks detected and restored.");
        var down=atlas.descent;
        atlas.descent=atlas.guide;ExpectBroken("downhill reading");
        atlas.descent=down;
        saved=down.transform.localPosition;
        down.transform.localPosition=saved+Vector3.up*.062f;
        ExpectBroken("downhill reading");
        down.transform.localPosition=saved;
        KagamiAudit.CheckBindings();
        Console.WriteLine("PASS two additional downhill faults, shared text and overlaid rows, detected and restored.");
        var cloud=All<MeshFilter>().Single(m=>m.name=="CloudBelt01_DCEAF6").sharedMesh;
        var savedUV=cloud.uv;
        var changed=(Vector2[])savedUV.Clone();
        changed[0]=new Vector2(.5f,.5f);
        cloud.uv=changed;
        ExpectBroken("cloud UV CloudBelt01_DCEAF6");
        cloud.uv=savedUV;
        KagamiAudit.CheckBindings();
        Console.WriteLine("PASS corrupted cloud perimeter detected, then verified after restoration.");
        var band=atlas.forkBand.transform;
        var local=band.localPosition;
        band.localPosition=Vector3.zero;
        ExpectBroken("fork reading");band.localPosition=local;
        KagamiAudit.CheckBindings();
        var weather=All<KagamiClimate>().Single();
        weather.chart=weather.drift;
        ExpectBroken("local flurries");weather.chart=atlas.pocket;
        var point=weather.shelter[34];
        weather.shelter[34]=point+Vector3.up*.01f;
        ExpectBroken("shelter 34");weather.shelter[34]=point;
        KagamiAudit.CheckBindings();
        Console.WriteLine("PASS wrong chart and shifted snow shelter detected and restored.");
    }
    static void ExpectBroken(string target)
    {
        try { KagamiAudit.CheckBindings(); }
        catch(InvalidOperationException ex)
        {
            Assert(ex.Message=="Kagami verification: "+target,"unexpected failure "+ex.Message);
            return;
        }
        throw new InvalidDataException("missed corrupted fixture "+target);
    }
    static void CheckShoulders(Mesh[] meshes)
    {
        int joins=0, corners=0, boundaries=0;
        var previous=new Vector3[2];
        for(int s=0;s<32;s++)
        {
            string id=s.ToString("00");
            var deck=meshes.Single(x=>x.name=="Deck_"+id);
            Assert(deck.normals.Length==602,"deck normals");
            for(int side=0;side<2;side++)
            {
                if(s>0)
                {
                    Assert((previous[side]-deck.normals[side]).sqrMagnitude==0,"checkpoint normal");
                    boundaries++;
                }
                previous[side]=deck.normals[600+side];
            }
            foreach(string prefix in new[]{"","Mid","Far"})
            {
                int width=prefix==""?7:prefix=="Mid"?4:3;
                var bank=meshes.Single(x=>x.name.StartsWith(prefix+"Skirt"+id+"_"));
                for(int i=0;i<602;i++)
                {
                    int j=((i%2)*301+i/2)*width;
                    var normal=bank.normals[j];
                    Assert((normal-deck.normals[i]).sqrMagnitude==0 && normal.y>.94f &&
                        Mathf.Abs(normal.sqrMagnitude-1)<.00001f,"fixed bank normal");
                    Assert((deck.vertices[i]-bank.vertices[j]).sqrMagnitude==0,"bank edge position");
                    joins++;
                }
                var tri=bank.triangles;var p=bank.vertices;
                for(int i=0;i<tri.Length;i+=3)
                {
                    var face=Vector3.Cross(p[tri[i+1]]-p[tri[i]],p[tri[i+2]]-p[tri[i]]).normalized;
                    for(int j=i;j<i+3;j++)if(tri[j]%width==0)
                    {
                        Assert(Vector3.Dot(face,bank.normals[tri[j]])>.006f,"back-facing bank normal");
                        corners++;
                    }
                }
            }
        }
        Assert(joins==57792 && boundaries==62 && corners==172800,"shared trail edges");
        Console.WriteLine("PASS 57792 bank normals across three tiers, 62 section joins and 172800 front-facing edge corners.");
    }
    static void CheckMeshWidths()
    {
        var meshes=All<MeshFilter>().Select(f=>f.sharedMesh).Distinct().ToArray();
        long bytes=0;
        int count=0;
        foreach(var m in meshes)
        {
            bool compact=m.indexFormat==UnityEngine.Rendering.IndexFormat.UInt16;
            Assert(compact==(m.vertices.Length<65535),"mesh width "+m.name);
            if(compact)
            {
                Assert(m.triangles.Max()<65535,"index range");
                bytes+=2L*m.triangles.Length;
                count++;
            }
        }
        // Count and size independently from both source streams. The
        // two atlas sheets add four triangles reused across ten displays.
        // M39 adds a 59 x 227 grid, 2675 path spans and one reusable pin quad.
        int expected=5;long expectedBytes=24+6L*(58*226*2+2675*2+2);
        foreach(var file in new[]{"Park","Views"})
        using(var stream=new BinaryReader(File.OpenRead("Assets/Kagami/Editor/"+file+".bytes")))
        {
            Assert(new string(stream.ReadChars(4))=="KAG1","geometry file");
            while(stream.BaseStream.Position<stream.BaseStream.Length)
            {
                stream.ReadBytes(46);
                int n=stream.ReadInt32(),t=stream.ReadInt32();
                stream.BaseStream.Seek((n+t)*12L,SeekOrigin.Current);
                expectedBytes+=t*6L;expected++;
            }
            Assert(stream.BaseStream.Position==stream.BaseStream.Length,"whole stream");
        }
        Assert(count==meshes.Length && count==expected && bytes==expectedBytes,"compact geometry");
        CheckShoulders(meshes);
        var seen=new bool[291*1131];
        var normals=new Vector3[seen.Length];
        int patches=0,joins=0;
        foreach(var m in meshes.Where(x=>x.name.Contains("Ridge")))
        {
            patches++;
            Assert(m.normals.Length==m.vertices.Length,"surface shading");
            for(int i=0;i<m.vertices.Length;i++)
            {
                var v=m.vertices[i];var n=m.normals[i];
                int k=(int)((v.x+1740)/12)+291*(int)((v.z+6780)/12);
                Assert(Mathf.Abs(n.sqrMagnitude-1)<.00001f && n.y>.01f,"normal direction");
                if(seen[k]){Assert(Vector3.Distance(normals[k],n)==0,"surface normal seam");joins++;}
                else {seen[k]=true;normals[k]=n;}
            }
        }
        Assert(patches==117 && seen.All(v=>v) && joins>100000,"hill sample coverage");
        Console.WriteLine("PASS 117 hill meshes share the same lighting normals at "+joins+" repeated samples.");
        var rock=meshes.Where(m=>m.name.StartsWith("Massif_")).ToArray();
        var outer=new Dictionary<int,Vector3>();
        int shared=0;
        foreach(var m in rock)
        {
            Assert(m.normals.Length==m.vertices.Length,"massif shading");
            for(int i=0;i<m.vertices.Length;i++)
            {
                var point=m.vertices[i];
                var unit=m.normals[i];
                int key=(int)((point.x+5800)/40)+291*(int)((point.z+6600)/40);
                Assert(Mathf.Abs(unit.sqrMagnitude-1)<.00001f && unit.y>.01f,"massif direction");
                if(outer.ContainsKey(key))
                {
                    Assert(Vector3.Distance(outer[key],unit)==0,"massif seam");
                    shared++;
                }
                else outer.Add(key,unit);
            }
        }
        var materials=All<MeshRenderer>().Where(r=>r.name.StartsWith("Massif_")).Select(r=>r.sharedMaterial);
        Assert(rock.Length==10 && shared==2619 && outer.Count==97776 && materials.Distinct().Count()==1,"massif grid");
        Console.WriteLine("PASS 10 massif pieces, 97776 elevation samples, 2619 matching duplicate normals and one material.");
        Console.WriteLine("PASS "+count+" distinct 16-bit meshes, "+bytes+" bytes of raw indices in them. No driver measurement.");
    }

    static void CheckClouds()
    {
        var all=All<MeshRenderer>().Where(r=>r.name.StartsWith("Cloud") &&
            r.GetComponent<MeshFilter>() && r.GetComponent<MeshFilter>().sharedMesh!=null &&
            (r.name.EndsWith("_DFEAF2") || r.name.EndsWith("_DCEAF6"))).ToArray();
        Assert(all.Length==7 && all.Select(r=>r.sharedMaterial).Distinct().Count()==1,"cloud inventory");
        int samples=0;
        foreach(var bank in all)
        {
            var mesh=bank.GetComponent<MeshFilter>().sharedMesh;
            int width=bank.name.StartsWith("CloudBelt")?125:20;
            int height=width==125?37:55;
            Assert(bank.sharedMaterial.shader.name=="Kagami/Cloud" && !bank.GetComponent<Collider>() &&
                bank.shadowCastingMode==UnityEngine.Rendering.ShadowCastingMode.Off && !bank.receiveShadows,"cloud rendering");
            var uv=mesh.uv;
            Assert(uv.Length==width*height && uv.Length==mesh.vertices.Length,"cloud grid dimensions");
            for(int i=0;i<uv.Length;i++)
            {
                Assert(Math.Abs(uv[i].x*(width-1)-(i%width))<.0001 &&
                    Math.Abs(uv[i].y*(height-1)-(i/width))<.0001,"cloud grid boundary");
                samples++;
            }
        }
        Assert(samples==18275,"cloud grid coverage");
        Console.WriteLine("PASS 7 cloud banks, "+samples+" UVs, one shared material, no new texture, collider or shadow pass.");
    }
    public static void Main(string[] args)
    {
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        KagamiProgramAssets.Prepare();
        KagamiProgramAssets.Prepare();
        Assert(UnityEditor.AssetDatabase.FindAssets("t:UdonSharpProgramAsset").Length==10,"prepare all programs exactly once");
        KagamiLayout.Create();
        KagamiAudit.CheckBindings();
        CheckImportGuards();CheckMeshWidths();
        Assert(Texture2D.generated==8,"shared terrain and lake data");
        var lake=All<MeshRenderer>().Single(x=>x.name=="Lake");
        var freshLake=lake.sharedMaterial;
        Assert(freshLake.GetTexture("_LakeView").uploaded.SequenceEqual(File.ReadAllBytes("Assets/Kagami/Editor/LakeView.bytes")) &&
            freshLake.GetTexture("_LakeField").uploaded.SequenceEqual(File.ReadAllBytes("Assets/Kagami/Editor/LakeField.bytes")) &&
            freshLake.GetFloat("_LakeReady")==1 && freshLake.GetFloat("_Breeze")==1 && freshLake.GetFloat("_Falls")==0,
            "CP00 radiance and bed");
        Assert(All<MeshRenderer>().Where(x=>x.name.StartsWith("Falls_") && x.sharedMaterial.shader.name=="Kagami/AlpineWater")
            .Count(x=>x.sharedMaterial.GetFloat("_Falls")==1 && x.sharedMaterial.GetTexture("_LakeView")==null)==4,
            "Keep CP04 cascade materials separate");
        var heath=All<MeshRenderer>().Where(r=>r.name.EndsWith("_BFA153")).ToArray();
        Assert(heath.Length==5 && heath.Select(r=>r.sharedMaterial).Distinct().Count()==1,"sedge grouping");
        int clumps=0;
        foreach(var bed in heath)
        {
            var m=bed.GetComponent<MeshFilter>().sharedMesh;
            var mat=bed.sharedMaterial;
            Assert(mat.shader.name=="Kagami/Sedge" && !bed.GetComponent<Collider>() &&
                   mat.maps["_Sedge"].uploaded.SequenceEqual(File.ReadAllBytes("Assets/Kagami/Editor/Sedge.bytes")),"sedge atlas");
            Assert(m.uv.Length==m.vertices.Length && m.uv.Length%4==0 && m.triangles.Length*2==3*m.uv.Length,"tuft shape");
            for(int i=0;i<m.uv.Length;i++)
            {
                float x=(.5f+256*(i/4%2)+(i%4==1 || i%4==2?255:0))/512f;
                float y=(.5f+256*(i/8%2)+(i%4>1?255:0))/512f;
                Assert(m.uv[i].x==x && m.uv[i].y==y,"sedge UV");
            }
            clumps+=m.uv.Length/4;
        }
        Assert(clumps==1631,"heath inventory");
        Console.WriteLine("PASS 1631 sedge clumps. Five renderers, one atlas, no colliders.");
        CheckClouds();
        var outcrops=All<MeshRenderer>().Where(r=>r.name.StartsWith("Flora") &&
            r.sharedMaterial.shader.name=="Kagami/Landscape" && !r.name.EndsWith("_553D32")).ToArray();
        int blue=0;
        foreach(var face in outcrops)
        {
            var mat=face.sharedMaterial;
            bool ice=face.name.EndsWith("_42789E") || face.name.EndsWith("_64B7CF") || face.name.EndsWith("_98D6E5");
            Assert(mat.GetFloat("_Ice")== (ice?1:0) && mat.GetFloat("_Stone")== (ice?0:1),"scree surface");
            Assert(mat.GetFloat("_Scale")== (ice?1.31f:2.14f) && mat.GetFloat("_CullMode")==0,"strata scale");
            Assert(!face.GetComponent<MeshCollider>() && !mat.IsKeywordEnabled("KAGAMI_PATH"),"visual stones only");
            if(ice)blue++;
        }
        Assert(outcrops.Length==115 && blue==9 && outcrops.Select(x=>x.sharedMaterial).Distinct().Count()==9,"rock inventory");
        Console.WriteLine("PASS 106 scree and 9 layered ice meshes, 9 shared materials and no colliders.");
        var iceFaces=All<MeshRenderer>().Where(r=>r.sharedMaterial &&
            r.sharedMaterial.IsKeywordEnabled("KAGAMI_FIRN")).ToArray();
        Assert(iceFaces.Length==40 && iceFaces.Count(r=>r.name.StartsWith("IceCut17"))==10 &&
            iceFaces.Count(r=>r.name.StartsWith("Flora"))==9 && iceFaces.Count(r=>r.name.StartsWith("Lab16"))==9 &&
            iceFaces.Count(r=>r.name.StartsWith("Glacier"))==12,"ice placements");
        Assert(iceFaces.All(r=>r.sharedMaterial.GetFloat("_Ice")==1 &&
            !r.sharedMaterial.IsKeywordEnabled("KAGAMI_PATH") && !r.GetComponent<Collider>()),"ice field scope");
        foreach(var title in new[]{"CP16 Seracs","CP16 Fragments"})
        {
            var group=All<LODGroup>().Single(g=>g.name==title);
            var tier=group.levels.Single();
            Assert(group.size==2 && tier.draw.Length==9 && tier.draw.Distinct().Count()==9,"ice draw group");
            bool large=title=="CP16 Seracs";
            string zone=large?"Lab16_":"Glacier_";
            int sum=0;
            var center=group.transform.TransformPoint(group.localReferencePoint);
            foreach(var renderer in tier.draw)
            {
                var mesh=renderer.GetComponent<MeshFilter>().sharedMesh;
                Assert(renderer.name.StartsWith(zone) && renderer.sharedMaterial.IsKeywordEnabled("KAGAMI_FIRN"),"ice layer");
                sum+=mesh.triangles.Length/3;
                foreach(var pt in mesh.vertices)
                    Assert(Vector3.Distance(pt,center)+(large?339f:177f)<=1f/tier.ratio+.001f,"ice reach");
            }
            Assert(sum==(large?14560:8784),"whole seracs visible");
        }
        Console.WriteLine("PASS 2 CP16 groups keep all nine layers of each ice formation together.");
        var opening=All<LODGroup>().Single(g=>g.name=="CP17 Crevasse");
        var level=opening.levels.Single();
        var datum=opening.transform.TransformPoint(opening.localReferencePoint);
        Assert(opening.size==2 && level.draw.Distinct().Count()==10 && level.draw.Length==10,"whole ice cut");
        int wallCount=0;
        foreach(var stripe in level.draw)
        {
            Assert(stripe.name.StartsWith("IceCut17_") && !stripe.GetComponent<LODGroup>(),"one crevasse group");
            var wallMesh=stripe.GetComponent<MeshFilter>().sharedMesh;
            wallCount+=wallMesh.triangles.Length/3;
            foreach(var pt in wallMesh.vertices)
                Assert(Vector3.Distance(pt,datum)+305f<=1f/level.ratio+.001f,"wall visibility");
        }
        Assert(wallCount==1226,"both ice walls");
        Console.WriteLine("PASS one CP17 group for 10 crevasse bands, 1226 triangles.");
        var sheet=iceFaces.Select(r=>r.sharedMaterial.maps["_Field"]).Distinct().Single();
        Assert(sheet.wrapMode==TextureWrapMode.Repeat &&
            sheet.uploaded.SequenceEqual(File.ReadAllBytes("Assets/Kagami/Editor/Firn.bytes")),"ice field data");
        Console.WriteLine("PASS 40 ice meshes. One repeated firn field and no additional colliders.");
        var shoreRocks=All<MeshRenderer>().Where(r=>r.name.StartsWith("Foreshore") ||
            new[]{"BC_364C44","BC_45584B","BC_4D6150","BC_3F5148"}.Contains(r.name)).ToArray();
        Assert(shoreRocks.Length==6 && shoreRocks.Select(x=>x.sharedMaterial).Distinct().Count()==5,"shoreline inventory");
        foreach(var island in shoreRocks)
        {
            var mat=island.sharedMaterial;
            Assert(mat.maps.Count==1 && mat.maps["_Field"]==outcrops[0].sharedMaterial.maps["_Field"],"reuse terrain texture");
            Assert(mat.shader.name=="Kagami/Landscape" && mat.IsKeywordEnabled("KAGAMI_SHORE") &&
                !mat.IsKeywordEnabled("KAGAMI_PATH") && mat.GetFloat("_Ice")==0 &&
                mat.GetFloat("_Alpine")==0 && mat.GetFloat("_Stone")==0 && mat.GetFloat("_CullMode")==2,"shoreline material");
            Assert(mat.GetFloat("_Scale")== (island.name.StartsWith("BC_")?1.72f:.096f) &&
                !island.GetComponent<MeshCollider>(),"shoreline detail scale");
        }
        Assert(All<MeshRenderer>().Count(r=>r.sharedMaterial && r.sharedMaterial.IsKeywordEnabled("KAGAMI_SHORE"))==6,"shoreline scope");
        Console.WriteLine("PASS 6 shore meshes in 5 materials, no additional colliders or path keyword.");
        var foliage=All<MeshRenderer>().Where(r=>(r.name.StartsWith("Flora") || r.name.StartsWith("BC_")) &&
            r.sharedMaterial.shader.name=="Kagami/Bough").ToArray();
        int shoots=0,shore=0,islands=0;
        var maps=new HashSet<Material>();
        foreach(var tree in foliage)
        {
            var branch=tree.GetComponent<MeshFilter>().sharedMesh;
            var uv=branch.uv;
            Assert((branch.name.StartsWith("Flora") || branch.name.StartsWith("BC_")) && uv!=null && uv.Length==branch.vertices.Length,"branch texture coordinates");
            Assert(uv.Length%4==0 && branch.triangles.Length*2==uv.Length*3,"two triangles per limb");
            Assert(!tree.GetComponent<MeshCollider>(),"fir collision");
            for(int j=0;j<uv.Length;j++)Assert(uv[j].x==(j%4==0?.5f:.5f*(j%4-1)) && uv[j].y==(j%4==0?0:1),"limb UV");
            maps.Add(tree.sharedMaterial);
            if(branch.name.StartsWith("BC_")){shore+=uv.Length/4;islands++;}
            else shoots+=uv.Length/4;
        }
        Assert(shoots==21612 && maps.Count==8,"fir inventory");
        Assert(shore==21888 && islands==8 && foliage.Length-islands==56,"island fir inventory");
        Console.WriteLine("PASS 21888 lakeside boughs in 8 meshes, shared tints and no colliders.");
        Console.WriteLine("PASS "+shoots+" folded boughs in "+(foliage.Length-islands)+" meshes, 8 shared tints and no colliders.");
        Console.WriteLine("PASS terrain and chart texture byte counts and request to generate mipmaps. No GPU upload.");
        var log=All<KagamiLog>().Single();
        var gates=All<KagamiGate>().OrderBy(g=>g.number).ToArray();
        var signal=All<KagamiSignal>().Single();
        var hydro=All<KagamiHydro>().Single();
        var sound=All<KagamiSound>().Single();
        var controls=All<KagamiControl>();
        var local=Networking.LocalPlayer;
        var labs=All<KagamiInstrument>().OrderBy(l=>l.checkpoint).ToArray();
        var start=All<VRCSceneDescriptor>().Single().spawns.Single();
        typeof(KagamiLog).GetMethod("Start",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).Invoke(log,null);
        Assert(local.jumpImpulse==3f && local.jumpWrites==1 && local.warps==0,"jump at CP00");
        Console.WriteLine("PASS prepared ten Udon program entries twice without duplicates, CP00 jump impulse 3 (offline).");
        Assert(Mathf.Abs(log.stations[32].position.y-904.62f)<.001f &&
               Mathf.Abs(log.stations[0].position.y+3199.88f)<.001f,"new physical altitude anchors");
        Assert(start.name=="CP00" && log.stations.Length==33 && gates.Length==33,"entrance");
        using(var file=new StreamWriter(args[0]+"/arrivals.tsv"))
            foreach(var t in log.stations.Concat(log.landings))
                file.WriteLine(t.name+"\t"+t.position+"\t"+t.forward);
        var surfaces=All<MeshCollider>();
        var banks=surfaces.Where(m=>KagamiTerrain.Solid(m.name)).ToArray();
        Assert(surfaces.Length==115 && banks.Length==76 &&
            banks.All(c=>c.enabled && !c.isTrigger && !c.convex && c.gameObject.activeInHierarchy &&
                c.sharedMesh==c.GetComponent<MeshFilter>().sharedMesh),"near terrain colliders");
        Assert(banks.Sum(m=>m.sharedMesh.triangles.Length/3)==895016,"near terrain triangle count");
        // Exercise migration of a generated M39 scene, refusing incompatible
        // user colliders and then checking reapplication makes no duplicates.
        foreach(var c in banks) UnityEngine.Object.DestroyImmediate(c);
        var priorLake=new Material(freshLake.shader);
        priorLake.SetFloat("_Falls",0);
        UnityEditor.AssetDatabase.CreateAsset(priorLake,"Assets/KagamiStudy/PreviousWater.mat");
        lake.sharedMaterial=priorLake;
        var finishers=All<MeshRenderer>().Where(r=>r.sharedMaterial && r.sharedMaterial.shader.name=="Kagami/Workshop").ToArray();
        var freshPaints=finishers.Select(r=>r.sharedMaterial).Distinct().ToArray();
        var kinds=freshPaints.Select(m=>(int)m.GetFloat("_Finish")).Distinct().OrderBy(n=>n).ToArray();
        Assert(kinds.SequenceEqual(new[]{0,1,2,3,4}),"five Workshop finishes "+String.Join(",",kinds));
        var wood=finishers.Where(r=>r.sharedMaterial.GetFloat("_Finish")==1).Take(2).ToArray();
        var originalWood=new Material(Shader.Find("Standard"));
        UnityEditor.AssetDatabase.CreateAsset(originalWood,"Assets/KagamiStudy/Stone000001.mat");
        foreach(var r in wood)r.sharedMaterial=originalWood;
        var conflict=banks.Last().gameObject.AddComponent<BoxCollider>();
        bool refused=false;
        try { KagamiTerrain.Upgrade(); } catch(InvalidOperationException) { refused=true; }
        Assert(refused && All<MeshCollider>().Length==39,"preflight foreign collider");
        UnityEngine.Object.DestroyImmediate(conflict);
        Assert(lake.sharedMaterial==priorLake,"conflict left existing material intact");
        KagamiTerrain.Upgrade();
        var fitted=wood[0].sharedMaterial;
        Assert(fitted!=originalWood && wood.Length==2 && wood[1].sharedMaterial==fitted &&
            fitted.shader.name=="Kagami/Workshop" && fitted.GetFloat("_Finish")==0 &&
            originalWood.shader.name=="Standard","shared paint upgrade");
        var replacement=lake.sharedMaterial;
        KagamiTerrain.Upgrade();
        Assert(wood[0].sharedMaterial==fitted && wood[1].sharedMaterial==fitted,"no duplicate finishes");
        Console.WriteLine("PASS "+finishers.Length+" Workshop renderers, "+freshPaints.Length+" shared materials, 5 finishes, repeat upgrade.");
        Assert(lake.sharedMaterial==replacement && replacement!=priorLake && priorLake.GetTexture("_LakeView")==null &&
               replacement.GetTexture("_LakeField").uploaded.SequenceEqual(freshLake.GetTexture("_LakeField").uploaded) &&
               replacement.GetTexture("_LakeView").uploaded.SequenceEqual(freshLake.GetTexture("_LakeView").uploaded) &&
               Texture2D.generated==10,"lake upgrade exactly once");
        KagamiAudit.CheckBindings();
        Assert(All<MeshCollider>().Length==115,"migration idempotent");
        Console.WriteLine("PASS 76 near terrain colliders, existing scene upgrade twice, incompatible collider retained.");
        var floors=All<MeshCollider>().Where(m=>!KagamiTerrain.Solid(m.name)).ToArray();
        Assert(floors.Count(m=>m.sharedMesh.name.StartsWith("Deck_"))==32,"solid decks");
        Assert(floors.Length==39 && new[]{"11","14","25"}.All(k=>floors.Count(m=>m.sharedMesh.name.StartsWith("Byway"+k+"_"))==1),"solid forks");
        Assert(floors.Count(m=>m.sharedMesh.name.StartsWith("Pass"))==4,"ladder approaches");
        var footway=floors.Select(o=>o.GetComponent<MeshRenderer>().sharedMaterial).Distinct().Single();
        Assert(footway.IsKeywordEnabled("KAGAMI_PATH") && All<MeshRenderer>().Count(r=>r.sharedMaterial==footway)==39,
            "one walking material on exactly the 39 walk surfaces");
        var gravel=footway.maps["_Gravel"];
        var original=footway.maps["_Field"].uploaded;
        var pieces=File.ReadAllBytes("Assets/Kagami/Editor/Gravel.bytes");
        Assert(gravel.name=="Gravel" && gravel.wrapMode==TextureWrapMode.Repeat &&
            gravel.filterMode==FilterMode.Trilinear && gravel.anisoLevel==2,"trail gravel setup");
        Assert(All<MeshRenderer>().Count(r=>r.sharedMaterial.maps.ContainsKey("_Gravel"))==39,"gravel surfaces only");
        int paired=0;
        for(int i=0;i<512*512;i++)
        {
            if(gravel.uploaded[4*i]==original[4*i] && gravel.uploaded[4*i+3]==original[4*i+3] &&
              gravel.uploaded[4*i+1]==pieces[2*i] && gravel.uploaded[4*i+2]==pieces[2*i+1])paired++;
        }
        Assert(paired==262144,"gravel control channels");
        Console.WriteLine("PASS 262144 paired gravel texels, 39 floors and no new walk material.");
        using(var boots=new StreamWriter(args[0]+"/snowsteps.tsv"))
        using(var file=new StreamWriter(args[0]+"/treads.tsv"))
        {
            int count=0;
            foreach(var surface in floors.OrderBy(o=>o.sharedMesh.name,StringComparer.Ordinal))
            {
                var m=surface.sharedMesh;
                var uv=m.uv;
                Assert(uv.Length==m.vertices.Length,"complete path profile");
                bool snow=m.name=="Deck_27" || m.name=="Deck_28";
                if(snow)Assert(m.uv2!=null && m.uv2.Length==602,"spring snow trace");
                else Assert(m.uv2==null || m.uv2.Length==0,"unexpected step channel");
                for(int i=0;i<uv.Length;i+=2)
                {
                    Assert(uv[i].x==-1f && uv[i+1].x==1f && uv[i].y==uv[i+1].y,"signed tread");
                    file.WriteLine(m.name+"\t"+(i/2)+"\t"+uv[i].y.ToString("R",CultureInfo.InvariantCulture));
                    if(snow)
                    {
                        var a=m.uv2[i];var b=m.uv2[i+1];
                        Assert(a.x<0 && b.x>0 && a.y==b.y &&
                            Math.Abs((b.x-a.x)-Vector3.Distance(m.vertices[i],m.vertices[i+1]))<.0001f,"snow UV scale");
                        boots.WriteLine(m.name+"\t"+(i/2)+"\t"+a.x.ToString("R",CultureInfo.InvariantCulture)+
                            "\t"+b.x.ToString("R",CultureInfo.InvariantCulture)+"\t"+a.y.ToString("R",CultureInfo.InvariantCulture));
                    }
                    count+=2;
                }
            }
            Console.WriteLine("PASS 39 floors with shared trail material and "+count+" paired vertex coordinates.");
        }
        Assert(controls.Length==65 && labs.Length==6 && sound.beds.All(b=>b.clip),"wiring");
        local.pos=start.position;local.grounded=true;Networking.now=110;
        foreach(var behaviour in All<UdonSharpBehaviour>())
        {
            var init=behaviour.GetType().GetMethod("Start",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic);
            if(init!=null)init.Invoke(behaviour,null);
        }
        log.OnPlayerRestored(local);
        var actions=All<UdonSharpBehaviour>().Where(b=>b.GetComponent<BoxCollider>() &&
            !b.GetComponent<BoxCollider>().isTrigger).ToArray();
        Assert(actions.Length==75 && actions.All(b=>!string.IsNullOrEmpty(b.InteractionText) &&
            b.InteractionText.Any(c=>c>0x3000)),"Japanese interaction hints");
        Console.WriteLine("PASS 75 local interaction hints");
        var atlas=All<KagamiAtlas>().Single();
        atlas._Pulse();
        Export(args[0]+"/layout.tsv");
        Budget(args[0]+"/budget.tsv");
        // Enumerate independent detents side by side. Restore each initial
        // value before testing the normal walk and the final active pose.
        var states=new HashSet<string>();
        var levels=new HashSet<string>();
        var results=labs.Select(l=>new HashSet<string>()).ToArray();
        for(int k=0;k<25;k++)
        {
            var ice=labs[2];
            int sample=k%6;
            int flow=k%4, demand=new[]{3,1,2}[(k/4)%3];
            int lamps=Math.Min(flow,demand);
            Assert(hydro.lamps.Count(l=>l.visible)==lamps &&
                hydro.InteractionText=="水門 "+flow+" L/s　点灯 "+lamps+"/"+demand+" 灯 ／ "+(flow==3?"閉じる":"流量を増やす"),"sluice prompt");
            Assert(labs[0].reveal.visible==(sample==3) &&
                labs[0].InteractionText==(sample==3?"風上　風速 6 m/s ／ 60 度回す":
                    "風向計 "+sample*60+" 度 ／ 60 度回して風上を探す"),"vane prompt");
            Assert(labs[1].InteractionText=="雲の上の峰 "+(5-sample)+" 座 ／ "+(sample==5?"雲を下げる":"雲を上げる") &&
                labs[1].display.text.Contains((5-sample)+" PEAKS"),"model prompt");
            Assert(labs[5].rangeMeters==1979 && labs[5].reveal.visible==(sample==3) &&
                labs[5].InteractionText==(sample==3?"山頂まで直線 1979 m ／ 次の目盛りへ":
                    "測量器 "+(sample+1)+"/6 ／ 二つの照準を重ねる"),"range prompt");
            int bubbles=new[]{2,4,8,11,7,4}[sample];
            Assert(ice.checkpoint==16 && ice.display.text=="TRAPPED AIR   "+(sample+1)+"/6    "+bubbles+" BUBBLES" &&
                ice.InteractionText.Contains("氷の模型 "+(sample+1)+"/6　気泡 "+bubbles+" 個") &&
                ice.reveal.visible==(bubbles>=8) &&
                Math.Abs(ice.actuator.localPosition.x-(2.60f+.42f*sample))<.0001f,"core index "+k);
            var sky=labs[3];
            bool shaded=k%2!=0;
            var dots=sky.reveal.GetComponentsInChildren<MeshRenderer>(true);
            Assert(sky.checkpoint==20 && sky.reveal.visible==shaded && dots.Length==2 &&
                dots.All(q=>q.gameObject.visible==shaded && q.sharedMaterial.shader.name=="Unlit/Color") &&
                sky.reveal.GetComponentsInChildren<Collider>(true).Length==0 &&
                sky.InteractionText.Contains(shaded?"ミザールの左上にアルコル":"暗い星を探す") &&
                sky.display.text.Contains(shaded?"7 + 1":"7 STARS") &&
                Math.Abs(sky.actuator.localPosition.y-(shaded?2.19f:1.07f))<.0001f,"sky drum "+k);
            var radio=labs[4];
            bool relay=k%2!=0;
            Assert(radio.InteractionText.Contains("模擬信号") &&
                radio.InteractionText.Contains(relay?"受信して再送":"尾根の陰") &&
                radio.display.text.Contains(relay?"RELAY":"DIRECT") &&
                (radio.pathLamp.localPosition.y<1.6f)==relay,"silent radio indication");
            states.Add(signal.summit.text);
            levels.Add(hydro.meter.text);
            for(int i=0;i<labs.Length;i++) results[i].Add(labs[i].display.text);
            Export(args[0]+"/phase"+k.ToString("00")+".tsv");
            controls.Single(c=>c.mode==0).Interact();
            if(k%5==4)controls.Single(c=>c.mode==1).Interact();
            if(k==24)break;
            foreach(var lab in labs)lab.Interact();
            hydro.Interact();
            if(k%4==3)controls.Single(c=>c.mode==4).Interact();
        }
        Assert(states.Count==25 && levels.Count==12,"reticle and hydro states");
        Console.WriteLine("PASS 100 Japanese hints at CP04, CP08, CP12 and CP28, including wraparound.");
        Console.WriteLine("PASS 25 star chart poses and both unlit images of Alcor. No collider on the reveal.");
        Console.WriteLine("PASS 25 ice-core detents, six model windows and paired lights");
        int[] counts={6,6,6,2,2,2};
        for(int i=0;i<labs.Length;i++) Assert(results[i].Count==counts[i],"display phases "+labs[i].checkpoint);
        Console.WriteLine("PASS 25 aim positions, 12 flow/load combinations and six detents on each local instrument");
        for(int j=0;j<gates.Length;j++)
        {
            var gate=gates[j];local.pos=log.stations[j].position;
            Assert(gate.number==j && gate.log==log && gate.GetComponent<BoxCollider>().isTrigger,"gate "+j);
            gate.OnPlayerTriggerEnter(local);
            Assert(PlayerData.saved==j,"progress "+j);
        }
        atlas._Pulse();
        foreach(var button in controls.Where(c=>c.mode==5||c.mode==6))
        {
            var state=button.climate.notices[0].text;
            button.Interact();
            Assert(button.climate.notices.All(x=>x.text!=state),"linked comfort controls");
            button.Interact();
        }
        CheckSnow(All<KagamiClimate>().Single(),log,atlas,floors);
        CheckSound(sound,floors);
        sound.Interact();Assert(sound.display.text.Contains("LOW"),"personal volume");
        hydro.Interact();hydro.Interact();hydro.Interact();
        Assert(hydro.meter.text.Contains("88.3 W") && hydro.lamps.All(l=>l.visible),"hydro");
        controls.Single(c=>c.mode==4).Interact();
        Assert(hydro.lamps.Count(l=>l.visible)==1,"load");
        int[] phases={3,3,3,1,1,3};
        for(int i=0;i<labs.Length;i++)
        {
            var lab=labs[i];
            Assert(lab.checkpoint==8+i*4,"instrument order");
            for(int j=0;j<phases[i];j++) lab.Interact();
            Assert(i==1?lab.display.text.Contains("2 PEAKS"):lab.reveal.visible,"exhibit "+lab.checkpoint);
            Console.WriteLine("CP"+lab.checkpoint.ToString("00")+" "+lab.display.text);
        }
        foreach(int mode in new[]{0,1,2})controls.Single(c=>c.mode==mode).Interact();
        Assert(signal.summit.text.Contains("LOCKED"),"mirror assist");
        signal.Interact();Assert(signal.departure.visible,"departure");
        Networking.now+=6.5;signal._Sample();Assert(signal.arrival.visible && !signal.replyFlash.visible,"arrive");
        controls.Single(c=>c.mode==3).Interact();signal._Sample();
        Assert(signal.ack.visible && signal.replyFlash.visible && !signal.arrival.visible,"human reply");
        Assert(signal.InteractionText.Contains("手動返信") && signal.keys[3].InteractionText.Contains("返信済み") &&
            signal.keys.Take(3).All(k=>k.InteractionText.Contains("通信終了後")),"signal control state");
        Export(args[0]+"/active.tsv");
        CheckAtlas(atlas,controls,log,gates,args[0]+"/pocket.tsv");
        CheckCrossings(log,controls);
        CheckFlight(log,controls,args[0]);
        CheckVisits(log,gates);
        Console.WriteLine("PASS "+All<BoxCollider>().Length+" boxes, 33 gates and 9 science stations in the offline graph.");
        Console.WriteLine("No Unity import, SDK build, player physics, Udon translation or network transport.");
    }
}
