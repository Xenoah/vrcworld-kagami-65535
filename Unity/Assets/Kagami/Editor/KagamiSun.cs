// M43. A coarse directional depth map for the static skyline. No runtime
// camera, extra light, global quality override or per-frame CPU work.
#if UNITY_EDITOR || KAGAMI_SUN_TEST
using System;
#if UNITY_EDITOR
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
#endif

public static class KagamiSun
{
    internal const int Size=2048;
    const float Low=-8192f,Step=17.5f;
    internal struct Point
    {
        public float u,v,y;
        public Point(float x,float height,float z)
        {
            // Project along the scene's fixed morning sun (35, -50, 0).
            u=(x-1.094025f*height+14336f)/Step-.5f;
            v=(z+.917996f*height+20224f)/Step-.5f;
            y=height;
        }
    }
    internal static bool Casts(string name)
    {
        return name.StartsWith("Massif") || name.StartsWith("Ridge") || name.StartsWith("Skirt") ||
               name.StartsWith("Horizon") || name.StartsWith("Crags") || name.StartsWith("Backbank") ||
               name.StartsWith("Scarp") || name.StartsWith("IceCut") || name.StartsWith("Glacier") ||
               name.StartsWith("Deck_") || name.StartsWith("Rampart") || name.StartsWith("Berm");
    }
    internal static void Triangle(ushort[] raster,Point a,Point b,Point c)
    {
        int x0=Math.Max(0,(int)Math.Ceiling(Math.Min(a.u,Math.Min(b.u,c.u))));
        int x1=Math.Min(Size-1,(int)Math.Floor(Math.Max(a.u,Math.Max(b.u,c.u))));
        int z0=Math.Max(0,(int)Math.Ceiling(Math.Min(a.v,Math.Min(b.v,c.v))));
        int z1=Math.Min(Size-1,(int)Math.Floor(Math.Max(a.v,Math.Max(b.v,c.v))));
        if(x0>x1 || z0>z1)return;
        float bx=b.u-a.u,bz=b.v-a.v,cx=c.u-a.u,cz=c.v-a.v;
        float det=bx*cz-bz*cx;
        if(Math.Abs(det)<1e-8f)return;
        float inv=1f/det;
        for(int z=z0;z<=z1;z++)
        for(int x=x0;x<=x1;x++)
        {
            float s=((x-a.u)*cz-(z-a.v)*cx)*inv;
            float t=((z-a.v)*bx-(x-a.u)*bz)*inv;
            if(s<0 || t<0 || s+t>1f)continue;
            int cell=z*Size+x;
            float h=a.y+(b.y-a.y)*s+(c.y-a.y)*t;
            int q=(int)((h-Low)*6f+.5f);
            if(q>raster[cell])raster[cell]=(ushort)Math.Min(q,65535);
        }
    }
#if UNITY_EDITOR
    static Texture2D Skyline(Transform terrain,string directory)
    {
        var raster=new ushort[Size*Size];
        int count=0;
        foreach(var f in terrain.GetComponentsInChildren<MeshFilter>(true))
        {
            if(!Casts(f.name) || !f.sharedMesh)continue;
            var mesh=f.sharedMesh;
            var xyz=mesh.vertices;
            var points=new Point[xyz.Length];
            var matrix=f.transform.localToWorldMatrix;
            for(int i=0;i<xyz.Length;i++){
                var p=matrix.MultiplyPoint3x4(xyz[i]);
                points[i]=new Point(p.x,p.y,p.z);
            }
            var idx=mesh.triangles;
            for(int j=0;j<idx.Length;j+=3)
                Triangle(raster,points[idx[j]],points[idx[j+1]],points[idx[j+2]]);
            count+=idx.Length/3;
        }
        if(count<1000000)throw new InvalidOperationException("Incomplete mountain mesh set");
        var depth=new Texture2D(Size,Size,TextureFormat.R16,false,true){
            name="Dawn silhouette",filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp,anisoLevel=0};
        depth.SetPixelData(raster,0);
        depth.Apply(false,false);
        AssetDatabase.CreateAsset(depth,AssetDatabase.GenerateUniqueAssetPath(directory+"/DawnDepth.asset"));
        Debug.Log("Kagami static sun: "+count+" triangles, 2048 x 2048, 8 MiB R16.");
        return depth;
    }
    static Light Sun(Transform terrain)
    {
        return terrain.gameObject.scene.GetRootGameObjects().Single(g=>g.name=="Dawn").GetComponent<Light>();
    }
    internal static void Install(Transform terrain,string directory,bool undo)
    {
        var sun=Sun(terrain);
        if(!sun || sun.type!=LightType.Directional)throw new InvalidOperationException("Missing Dawn");
        if(undo)Undo.RecordObject(sun,"Kagami sunlight");
        sun.shadows=LightShadows.Soft;
        sun.shadowStrength=.83f;
        sun.shadowBias=.024f;
        sun.shadowNormalBias=.29f;
        sun.shadowResolution=LightShadowResolution.High;
        var renderers=terrain.GetComponentsInChildren<MeshRenderer>(true);
        var land=renderers.Where(r=>r.sharedMaterial && r.sharedMaterial.shader.name=="Kagami/Landscape").ToArray();
        var depth=land.Select(r=>r.sharedMaterial.GetTexture("_DawnDepth") as Texture2D)
            .FirstOrDefault(tex=>tex && tex.width==Size && tex.height==Size && tex.format==TextureFormat.R16);
        if(!depth)depth=Skyline(terrain,directory);
        var swaps=new Dictionary<Material,Material>();
        foreach(var r in land)
        {
            var m=r.sharedMaterial;
            if(m.GetTexture("_DawnDepth")==depth && m.GetFloat("_DawnWeight")>0f)continue;
            if(!swaps.TryGetValue(m,out var lit)){
                // Preserve shared assets referenced by an earlier scene.
                lit=new Material(m);
                lit.SetTexture("_DawnDepth",depth);
                lit.SetFloat("_DawnWeight",.68f);
                AssetDatabase.CreateAsset(lit,AssetDatabase.GenerateUniqueAssetPath(directory+"/Sun_"+m.name+".mat"));
                swaps.Add(m,lit);
            }
            if(undo)Undo.RecordObject(r,"Kagami mountain shadows");
            r.sharedMaterial=lit;
        }
        foreach(var r in renderers)
        {
            if(!r.sharedMaterial)continue;
            string shader=r.sharedMaterial.shader.name;
            if(shader=="Kagami/Cloud" || shader=="Kagami/Signal" || shader=="Kagami/AlpineWater" ||
                shader=="Kagami/Flurry" || shader.StartsWith("Unlit/"))continue;
            string id=r.name;
            bool leaf=shader=="Kagami/Leaf";
            bool distant=id.StartsWith("Mid") || id.StartsWith("Far") || id.StartsWith("Horizon") ||
                id.StartsWith("Massif") || id.StartsWith("Ridge") || id.StartsWith("Backbank") ||
                id.StartsWith("Crags") || id.StartsWith("Skirt") || id.StartsWith("Deck_") ||
                id.EndsWith("_Mid");
            bool caster=!distant && (leaf || shader=="Kagami/Sedge" || shader=="Kagami/Bough" ||
                shader=="Kagami/Workshop" || id.StartsWith("Flora") || id.StartsWith("BC_") ||
                id.StartsWith("Scarp") || id.StartsWith("Glacier") || id.StartsWith("IceCut"));
            if(shader=="Kagami/Meadow")continue;
            var mode=caster ? ShadowCastingMode.On : ShadowCastingMode.Off;
            if(r.receiveShadows && r.shadowCastingMode==mode)continue;
            if(undo)Undo.RecordObject(r,"Kagami local shadows");
            r.receiveShadows=true;
            r.shadowCastingMode=mode;
        }
        Verify(terrain);
    }
    internal static void Verify(Transform terrain)
    {
        var sun=Sun(terrain);
        if(!sun || sun.shadows==LightShadows.None)throw new InvalidOperationException("No directional shadow.");
        var renderers=terrain.GetComponentsInChildren<MeshRenderer>(true);
        var lit=renderers.Where(r=>r.sharedMaterial && r.sharedMaterial.shader.name=="Kagami/Landscape").ToArray();
        if(lit.Length<100 || lit.Any(r=>!r.receiveShadows || r.sharedMaterial.GetFloat("_DawnWeight")<=0))
            throw new InvalidOperationException("Missing receivers.");
        var map=lit.Select(r=>r.sharedMaterial.GetTexture("_DawnDepth")).Distinct().Single() as Texture2D;
        if(!map || map.width!=Size || map.height!=Size || map.format!=TextureFormat.R16)
            throw new InvalidOperationException("Missing shared depth.");
        if(renderers.Any(r=>(r.name.StartsWith("Massif") || r.name.StartsWith("Ridge") ||
            r.name.StartsWith("FarRidge")) && r.shadowCastingMode!=ShadowCastingMode.Off))
            throw new InvalidOperationException("Distant geometry in real time shadow pass.");
    }
#endif
}
#endif
