// Mono only. In-memory stand-ins for the placement API. No Unity scene is saved.
#if KAGAMI_MEADOW_TEST
using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace UnityEditor {
    static class AssetDatabase {
        public static string CreateFolder(string root,string folder){return root+"/"+folder;}
        public static string GUIDToAssetPath(string p){return p;}
        public static void CreateAsset(object o,string p){}
    }
    static class ShaderUtil {public static bool ShaderHasError(Shader s){return false;}}
    static class Undo {public static void RegisterCreatedObjectUndo(GameObject g,string title){}}
}
namespace UnityEngine.Rendering {
    public enum ShadowCastingMode {Off,TwoSided}
    public enum LightProbeUsage {Off}
    public enum ReflectionProbeUsage {Off}
}
namespace UnityEngine {
    public static class Debug {public static void Log(string s){Console.WriteLine(s);}}
    public static class Mathf {
        public static float Min(float x,float y){return Math.Min(x,y);}
        public static float Max(float x,float y){return Math.Max(x,y);}
        public static float Clamp01(float x){return Max(0,Min(1,x));}
        public static float Cos(float x){return (float)Math.Cos(x);}
        public static float Sin(float x){return (float)Math.Sin(x);}
        public static int FloorToInt(float x){return (int)Math.Floor(x);}
        public static float InverseLerp(float a,float b,float t){return Clamp01((t-a)/(b-a));}
        public static float Lerp(float a,float b,float t){return a+Clamp01(t)*(b-a);}
    }
    public struct Vector2 {public float x,y;public Vector2(float u,float v){x=u;y=v;}}
    public struct Vector3 {
        public float x,y,z;
        public Vector3(float a,float b,float c){x=a;y=b;z=c;}
        public static Vector3 zero=new Vector3(),up=new Vector3(0,1,0);
        public static Vector3 operator +(Vector3 a,Vector3 b){return new Vector3(a.x+b.x,a.y+b.y,a.z+b.z);}
        public static Vector3 operator -(Vector3 a,Vector3 b){return new Vector3(a.x-b.x,a.y-b.y,a.z-b.z);}
        public static Vector3 operator *(Vector3 a,float k){return new Vector3(a.x*k,a.y*k,a.z*k);}
        public static Vector3 operator *(float k,Vector3 a){return a*k;}
        public static Vector3 Lerp(Vector3 a,Vector3 b,float t){return a+(b-a)*Mathf.Clamp01(t);}
        public static float Dot(Vector3 a,Vector3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
        public float sqrMagnitude {get{return Dot(this,this);}}
        public float magnitude {get{return (float)Math.Sqrt(sqrMagnitude);}}
    }
    public struct Color {
        public float a;
        public Color(float x,float y,float z){a=1;}
        public static Color operator *(Color a,float t){return a;}
        public static Color Lerp(Color a,Color b,float t){return a;}
    }
    public struct Color32 {
        public byte a;
        public static implicit operator Color32(Color c){return new Color32{a=(byte)Math.Round(c.a*255)};}
    }
    public class Object {public static implicit operator bool(Object o){return o!=null;}}
    public class GameObject:Object {
        public string name;public bool activeSelf=true;
        public Transform transform;
        public List<Component> parts=new List<Component>();
        public GameObject(string id){name=id;transform=AddComponent<Transform>();}
        public T AddComponent<T>() where T:Component,new(){var t=new T{gameObject=this};parts.Add(t);return t;}
    }
    public class Component:Object {
        public GameObject gameObject;
        public Transform transform {get{return gameObject.transform;}}
        public string name {get{return gameObject.name;}}
        public T GetComponent<T>(){return gameObject.parts.OfType<T>().SingleOrDefault();}
        public T[] GetComponentsInChildren<T>(bool all){
            return gameObject.parts.OfType<T>().Concat(transform.kids.SelectMany(t=>t.GetComponentsInChildren<T>(true))).ToArray();
        }
    }
    public class Transform:Component {
        public Vector3 position;public int rotation;
        public List<Transform> kids=new List<Transform>();
        public void SetParent(Transform t,bool inherit){t.kids.Add(this);}
        public Vector3 TransformPoint(Vector3 local){return local+position;}
        public Transform Find(string id){return kids.SingleOrDefault(t=>t.name==id);}
    }
    public class Shader:Object {public string name;public bool isSupported=true;public static Shader Find(string p){return new Shader{name=p};}}
    public class Material:Object {public Shader shader;public Material(Shader s){shader=s;}}
    public class Renderer:Component {
        public Material sharedMaterial;public ShadowCastingMode shadowCastingMode;public bool receiveShadows;
        public LightProbeUsage lightProbeUsage;public ReflectionProbeUsage reflectionProbeUsage;
    }
    public class MeshRenderer:Renderer {}
    public class Collider:Component {}
    public struct Bounds {public void Expand(float amount){}}
    public class Mesh:Object {
        public string name;public int[] triangles;public Vector3[] vertices;public Vector2[] uv,uv2;public Color32[] colors;
        public Bounds bounds;public int vertexCount {get{return vertices.Length;}}
        public void SetVertices(List<Vector3> data){vertices=data.ToArray();}
        public void SetColors(List<Color32> data){colors=data.ToArray();}
        public void SetUVs(int n,List<Vector2> data){if(n==0)uv=data.ToArray();else uv2=data.ToArray();}
        public void SetTriangles(List<int> data,int submesh){triangles=data.ToArray();}
        public void RecalculateNormals(){} public void RecalculateBounds(){}
    }
    public class MeshFilter:Component {public Mesh sharedMesh;}
    public class LOD {
        public Renderer[] renderers;public float screenRelativeTransitionHeight;
        public LOD(float t,Renderer[] levels){screenRelativeTransitionHeight=t;renderers=levels;}
    }
    public class LODGroup:Component {
        LOD[] levels;public Vector3 localReferencePoint;public float size;
        public void SetLODs(LOD[] input){levels=input;}
        public LOD[] GetLODs(){return levels;}
    }
}

class MeadowModel {
    static void Main(string[] args){
        var terrain=new GameObject("01   Relief + walkway").transform;
        using(var r=new BinaryReader(File.OpenRead(args[0]))){
            if(new string(r.ReadChars(4))!="KAG1")throw new Exception("Park header");
            while(r.BaseStream.Position<r.BaseStream.Length){
                string id=new string(r.ReadChars(40)).TrimEnd('\0');
                r.ReadBytes(6);
                int n=r.ReadInt32(),k=3*r.ReadInt32();
                if(!(id.StartsWith("Skirt")||id.StartsWith("Deck_")||id.StartsWith("Pass")||id.StartsWith("Byway"))){
                    r.BaseStream.Position+=n*12+k*4;continue;
                }
                var g=new GameObject(id);g.transform.SetParent(terrain,false);
                var m=g.AddComponent<MeshFilter>().sharedMesh=new Mesh{vertices=new Vector3[n],triangles=new int[k]};
                for(int i=0;i<n;i++)m.vertices[i]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                for(int i=0;i<k;i++)m.triangles[i]=r.ReadInt32();
            }
        }
        KagamiMeadow.Install(terrain,"Memory",false);
        KagamiMeadow.Install(terrain,"Memory",true);
        KagamiMeadow.Verify(terrain);
        var groups=terrain.GetComponentsInChildren<LODGroup>(true);
        if(groups.Length!=210)throw new Exception("Unexpected batch count");
        using(var w=new BinaryWriter(File.Create(args[1]))){
            foreach(var lod in groups){
                foreach(var level in lod.GetLODs()){
                    var m=level.renderers[0].GetComponent<MeshFilter>().sharedMesh;
                    w.Write(m.vertexCount);w.Write(m.triangles.Length);
                    w.Write(lod.transform.position.x);w.Write(lod.transform.position.y);w.Write(lod.transform.position.z);
                    for(int i=0;i<m.vertexCount;i++){
                        w.Write(m.vertices[i].x);w.Write(m.vertices[i].y);w.Write(m.vertices[i].z);
                        w.Write(m.uv[i].x);w.Write(m.uv[i].y);w.Write(m.uv2[i].x);w.Write(m.uv2[i].y);
                        w.Write((float)m.colors[i].a);
                    }
                    foreach(int index in m.triangles)w.Write(index);
                }
            }
        }
    }
}
#endif
