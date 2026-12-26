using System.Collections.Generic;
using System;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;

public static partial class KagamiLayout
{
    static Texture2D terrainField, boughField, firnField;
    static bool Needles(string name,string hex)
    {
        return (name.StartsWith("Flora") || name.StartsWith("BC_")) && (hex=="123737" || hex=="1F5141" ||
            hex=="1B4241" || hex=="336047" || hex=="284840" || hex=="426A51" ||
            hex=="754225" || hex=="D68A32");
    }
    static void FoldUV(Mesh mesh,int n)
    {
        if(n%4!=0)throw new InvalidDataException("Broken bough cross section");
        var data=new Vector2[n];
        for(int i=0;i<n;++i)data[i]=new Vector2(i%4==0?.5f:.5f*(i%4-1),i%4==0?0f:1f);
        mesh.uv=data;
    }
    static Material Foliage(string hex)
    {
        string key="Fir"+hex;
        if(palette.TryGetValue(key,out var existing))return existing;
        if(!boughField)
        {
            var data=File.ReadAllBytes(Source+"Bough.bytes");
            if(data.Length!=256*256*4)throw new InvalidDataException("Bough detail size");
            boughField=new Texture2D(256,256,TextureFormat.RGBA32,true,true);
            boughField.name="Bough";
            boughField.wrapMode=TextureWrapMode.Clamp;
            boughField.filterMode=FilterMode.Trilinear;
            boughField.anisoLevel=2;
            boughField.SetPixelData<byte>(data,0);
            boughField.Apply(true,false);
            AssetDatabase.CreateAsset(boughField,dest+"/Bough.asset");
        }
        var shader=Shader.Find("Kagami/Bough");
        if(!shader)throw new InvalidDataException("Missing bough shader");
        var mat=new Material(shader);
        ColorUtility.TryParseHtmlString("#"+hex,out var c);
        mat.color=c;
        mat.SetTexture("_Bough",boughField);
        AssetDatabase.CreateAsset(mat,dest+"/"+key+".mat");
        palette[key]=mat;
        return mat;
    }
    static bool Rushes(string name,string hex)
    {
        return name.StartsWith("Flora") && hex=="BFA153";
    }
    static void SedgeUV(Mesh mesh,int n)
    {
        if(n%4!=0)throw new InvalidDataException("Incomplete sedge");
        var uv=new Vector2[n];
        for(int i=0;i<n;i+=4)
        {
            int cell=i/4%4;
            float x=(cell%2)*.5f, y=(cell/2)*.5f;
            // Inset half a texel to avoid crossing atlas seams at level 0.
            const float d=1f/1024f;
            uv[i]=new Vector2(x+d,y+d);
            uv[i+1]=new Vector2(x+.5f-d,y+d);
            uv[i+2]=new Vector2(x+.5f-d,y+.5f-d);
            uv[i+3]=new Vector2(x+d,y+.5f-d);
        }
        mesh.uv=uv;
    }
    static Material Heath()
    {
        const string key="Sedge";
        if(palette.TryGetValue(key,out var existing))return existing;
        var data=File.ReadAllBytes(Source+"Sedge.bytes");
        if(data.Length!=512*512*4)throw new InvalidDataException("Sedge tile size");
        var tile=new Texture2D(512,512,TextureFormat.RGBA32,true,false);
        tile.name=key;
        tile.wrapMode=TextureWrapMode.Clamp;
        tile.filterMode=FilterMode.Trilinear;
        tile.anisoLevel=2;
        tile.SetPixelData<byte>(data,0);
        tile.Apply(true,false);
        AssetDatabase.CreateAsset(tile,dest+"/Sedge.asset");
        var shader=Shader.Find("Kagami/Sedge");
        if(!shader)throw new InvalidDataException("Missing sedge shader");
        var mat=new Material(shader);
        mat.SetTexture("_Sedge",tile);
        AssetDatabase.CreateAsset(mat,dest+"/Sedge.mat");
        palette[key]=mat;
        return mat;
    }
    static bool Alpine(string name,string hex)
    {
        return name.Contains("Skirt") || name.Contains("Ridge") || name.StartsWith("Massif") ||
            name.StartsWith("Byway") || name.StartsWith("Pass") || name.StartsWith("Rampart") || name.StartsWith("Scarp") || name.StartsWith("Berm") || name.StartsWith("Crags") ||
            name.StartsWith("Horizon") || name.StartsWith("Backbank") ||
            (name.StartsWith("Deck_") && hex=="706E64");
    }
    static bool Trail(string name)
    {
        return name.StartsWith("Deck_") || name.StartsWith("Byway") || name.StartsWith("Pass");
    }
    // UV.x runs from -1 to 1 across each actual pair of floor vertices.
    // UV.y widens the compacted tread at camps and tapers on wild traverses.
    // The collider keeps the same mesh, winding and vertices.
    static void TrailProfile(Mesh mesh,Vector3[] points,string hex)
    {
        if(points.Length%2!=0)throw new InvalidDataException("Unpaired trail vertices");
        var uv=new Vector2[points.Length];
        bool saddle=mesh.name=="Deck_27" || mesh.name=="Deck_28";
        var boots=saddle?new Vector2[points.Length]:null;
        float compact=mesh.name.StartsWith("Deck_") && hex!="706E64"?.76f:.14f;
        for(int i=0;i<points.Length;i+=2)
        {
            float width=Vector3.Distance(points[i],points[i+1])*.5f;
            float widen=Mathf.Clamp01((width-2.7f)/1.9f);
            float amount=compact+(1f-compact)*widen*widen*(3f-2f*widen);
            uv[i]=new Vector2(-1f,amount);
            uv[i+1]=new Vector2(1f,amount);
            if(saddle)
            {
                // Metres from the wandering centre and progression in steps, per cross-section.
                // Keep two full floats. This procedural surface does not use a baked light map.
                int j=i/2;
                int cp=mesh.name=="Deck_27"?27:28;
                float offset=(float)(.208*Math.Sin(j*.124+cp)+.102*Math.Sin(j*.316));
                float phase=(float)(j*3.96+.46*Math.Sin(j*.33)+.28*Math.Sin(j*.074+cp));
                boots[i]=new Vector2(-width-offset,phase);
                boots[i+1]=new Vector2(width-offset,phase);
            }
        }
        mesh.uv=uv;
        if(saddle)mesh.uv2=boots;
    }
    static void EnsureTerrainField()
    {
        if(!terrainField)
        {
            var data=File.ReadAllBytes(Source+"Strata.bytes");
            if(data.Length!=512*512*4)throw new InvalidDataException("Terrain detail size");
            terrainField=new Texture2D(512,512,TextureFormat.RGBA32,true,true);
            terrainField.name="Strata";terrainField.wrapMode=TextureWrapMode.Repeat;
            terrainField.filterMode=FilterMode.Trilinear;terrainField.anisoLevel=2;
            // The file stores mip 0 only. Unity generates the remaining levels.
            terrainField.SetPixelData<byte>(data,0);
            terrainField.Apply(true,false);
            AssetDatabase.CreateAsset(terrainField,dest+"/Strata.asset");
        }
    }
    // A cloud has its own perimeter UVs. Do not infer them from its
    // world-space bounds: a curved shore needs the same fade at every edge.
    static void CloudUV(Mesh mesh,int count)
    {
        bool belt=mesh.name.StartsWith("CloudBelt");
        int width=belt?125:20;
        int height=belt?37:55;
        if(count!=width*height)throw new InvalidDataException("Cloud grid "+mesh.name);
        var uv=new Vector2[count];
        for(int i=0;i<count;i++)
            uv[i]=new Vector2((i%width)/(float)(width-1),(i/width)/(float)(height-1));
        mesh.uv=uv;
    }
    static Material Cloud()
    {
        const string key="CloudDeck";
        if(palette.TryGetValue(key,out var existing))return existing;
        EnsureTerrainField();
        var shader=Shader.Find("Kagami/Cloud");
        if(!shader)throw new InvalidDataException("Missing cloud shader");
        var mat=new Material(shader);
        mat.SetTexture("_Field",terrainField);
        AssetDatabase.CreateAsset(mat,dest+"/"+key+".mat");
        palette[key]=mat;
        return mat;
    }
    static Texture2D CompressedIce()
    {
        if(firnField)return firnField;
        var bytes=File.ReadAllBytes(Source+"Firn.bytes");
        if(bytes.Length!=512*512*4)throw new InvalidDataException("Ice detail size");
        firnField=new Texture2D(512,512,TextureFormat.RGBA32,true,true);
        firnField.name="Firn";
        firnField.wrapMode=TextureWrapMode.Repeat;
        firnField.filterMode=FilterMode.Trilinear;
        firnField.anisoLevel=2;
        firnField.SetPixelData<byte>(bytes,0);
        firnField.Apply(true,false);
        AssetDatabase.CreateAsset(firnField,dest+"/Firn.asset");
        return firnField;
    }
    static bool Lakeshore(string name,string hex)
    {
        return (name.StartsWith("BC_") && (hex=="364C44" || hex=="45584B" ||
            hex=="4D6150" || hex=="3F5148")) || (name.StartsWith("Foreshore") && hex=="405A4E");
    }
    static Material Ground(string name,string hex)
    {
        bool shore=Lakeshore(name,hex);
        bool flora=name.StartsWith("Flora");
        bool stone=flora && (hex=="435450" || hex=="545B54" || hex=="625D50" ||
            hex=="7493AE" || hex=="BBD1DF" || hex=="DAECF4");
        bool iceBank=flora && (hex=="42789E" || hex=="64B7CF" || hex=="98D6E5");
        bool leaves=name.StartsWith("Meadow") || name.StartsWith("Flora") || name.StartsWith("MidFlora");
        bool ice=iceBank || name.StartsWith("IceCut") || name.StartsWith("Glacier") || name.StartsWith("Lab16");
        bool path=Trail(name);
        bool slope=path||Alpine(name,hex);
        string key=path?"Footpath":(shore?"Shore":stone?"Scree":iceBank?"IceBank":leaves?"Grass":ice?"Serac":slope?"Relief":"Track")+hex;
        if(palette.TryGetValue(key,out var existing))return existing;
        EnsureTerrainField();
        var shader=Shader.Find("Kagami/Landscape");
        if(!shader)throw new InvalidDataException("Missing landscape shader");
        var mat=new Material(shader);
        ColorUtility.TryParseHtmlString("#"+hex,out var c);mat.color=c;
        mat.SetTexture("_Field",terrainField);
        if(path)
        {
            // Only the shared Footpath material uses this additional tile.
            // Keep red and alpha identical to Strata at the loose margins.
            var pixels=File.ReadAllBytes(Source+"Strata.bytes");
            var grains=File.ReadAllBytes(Source+"Gravel.bytes");
            if(pixels.Length!=512*512*4 || grains.Length!=512*512*2)
                throw new InvalidDataException("Gravel tile size");
            for(int j=0;j<512*512;j++)
            {
                pixels[4*j+1]=grains[2*j];
                pixels[4*j+2]=grains[2*j+1];
            }
            var grit=new Texture2D(512,512,TextureFormat.RGBA32,true,true);
            grit.name="Gravel";
            grit.wrapMode=TextureWrapMode.Repeat;
            grit.filterMode=FilterMode.Trilinear;
            grit.anisoLevel=2;
            grit.SetPixelData<byte>(pixels,0);
            grit.Apply(true,false);
            AssetDatabase.CreateAsset(grit,dest+"/Gravel.asset");
            mat.SetTexture("_Gravel",grit);
            mat.EnableKeyword("KAGAMI_PATH");
        }
        if(ice)
        {
            mat.SetTexture("_Field",CompressedIce());
            mat.EnableKeyword("KAGAMI_FIRN");
        }
        if(shore)mat.EnableKeyword("KAGAMI_SHORE");
        mat.SetFloat("_Ice",ice?1:0);
        mat.SetFloat("_Alpine",slope?1:0);
        mat.SetFloat("_Stone",stone?1:0);
        mat.SetFloat("_Scale",shore ? (name.StartsWith("BC_")?1.72f:.096f) : slope ? .073f : stone ? 2.14f : iceBank ? 1.31f : leaves ? .71f : ice ? .45f : 1.34f);
        mat.SetFloat("_CullMode",leaves?0:2);
        AssetDatabase.CreateAsset(mat,dest+"/"+key+".mat");
        palette[key]=mat;
        return mat;
    }

    static Material Surface(string name,string hex)
    {
        if(name.StartsWith("Cloud"))return Cloud();
        if(Rushes(name,hex))return Heath();
        if(Needles(name,hex))return Foliage(hex);
        if(Lakeshore(name,hex) || name.StartsWith("Deck_") || name.StartsWith("Meadow") || name.StartsWith("IceCut") || name.StartsWith("Glacier") ||
           Alpine(name,hex) || name.Contains("Flora") ||
           (name.StartsWith("Lab16") && (hex=="2C627C"||hex=="5CABC5"||hex=="438AA9"||hex=="6EC5D9"||
             hex=="ACECF0"||hex=="84CDD9"||hex=="9AD5E3"||hex=="BEE5EF"||hex=="E7F6FC")))
            return Ground(name,hex);
        bool stream=name.StartsWith("Falls_") && (hex=="87CEDE"||hex=="9CCFDE"||hex=="C3EBF5"||hex=="DAF5FF");
        if(name=="Lab20_B1DDEE")return Paint(hex,true);
        if(name!="Lake" && !stream)return Paint(hex,hex=="FFDB88"||hex=="FB6929"||hex=="FF691D");
        string key="Water"+hex;
        if(palette.TryGetValue(key,out var mat))return mat;
        var shader=Shader.Find("Kagami/AlpineWater");
        if(!shader)throw new InvalidDataException("Import the Kagami shader first");
        mat=new Material(shader);
        ColorUtility.TryParseHtmlString("#"+hex,out var c);
        mat.color=c;mat.SetFloat("_Falls",stream?1f:0f);
        AssetDatabase.CreateAsset(mat,dest+"/"+key+".mat");
        palette[key]=mat;
        return mat;
    }

    sealed class Band
    {
        public readonly List<Renderer>[] byLevel={new List<Renderer>(),new List<Renderer>(),new List<Renderer>()};
        public readonly Transform root;
        public Band(Transform parent,string key){ root=Node(key,parent,Vector3.zero).transform; }
    }
    // A tile's border must not get a different lighting normal when its
    // neighbour changes LOD. All hills share the shared 12 m height field.
    // Preserve lighting where the outer 40 m survey bands meet, too.
    static void HillNormals(Transform parent,bool outer)
    {
        const int width=291;
        int depth=outer?336:1131;
        float cell=outer?40f:12f;
        float west=outer?5800f:1740f;
        float south=outer?6600f:6780f;
        var field=new float[width*depth];
        var present=new bool[field.Length];
        var meshes=new List<Mesh>();
        foreach(var f in parent.GetComponentsInChildren<MeshFilter>(true))
        {
            var m=f.sharedMesh;
            if(outer?!m.name.StartsWith("Massif_"):!m.name.Contains("Ridge"))continue;
            meshes.Add(m);
            if(!outer && !m.name.StartsWith("Ridge"))continue;
            foreach(var p in m.vertices)
            {
                int index=Mathf.RoundToInt((p.x+west)/cell)+width*Mathf.RoundToInt((p.z+south)/cell);
                if(present[index] && field[index]!=p.y)throw new InvalidDataException("Mismatched hill edge");
                field[index]=p.y;
                present[index]=true;
            }
        }
        if(meshes.Count!=(outer?10:117) || Array.IndexOf(present,false)>=0)throw new InvalidDataException("Incomplete hill grid");
        var normals=new Vector3[field.Length];
        for(int z=0;z<depth;z++)
        for(int x=0;x<width;x++)
        {
            int left=Mathf.Max(0,x-1),right=Mathf.Min(width-1,x+1);
            int front=Mathf.Max(0,z-1),back=Mathf.Min(depth-1,z+1);
            float dx=(field[right+width*z]-field[left+width*z])/(cell*(right-left));
            float dz=(field[x+width*back]-field[x+width*front])/(cell*(back-front));
            normals[x+width*z]=new Vector3(-dx,1,-dz).normalized;
        }
        foreach(var m in meshes)
        {
            var points=m.vertices;
            var values=new Vector3[points.Length];
            for(int i=0;i<values.Length;i++)
            {
                var p=points[i];
                int index=Mathf.RoundToInt((p.x+west)/cell)+width*Mathf.RoundToInt((p.z+south)/cell);
                if(field[index]!=p.y)throw new InvalidDataException("Coarse hill edge drift");
                values[i]=normals[index];
            }
            m.normals=values;
            EditorUtility.SetDirty(m);
        }
    }

    // At a shared edge use the bisector of the trail and the first metre of
    // bank. All three scenery bands reuse the same lighting normal, even
    // though the two coarser bands omit this first row of vertices.
    static void ShoulderNormals(Transform parent)
    {
        const int rows=301, sections=32;
        var decks=new Mesh[sections];
        var banks=new Mesh[sections,3];
        foreach(var f in parent.GetComponentsInChildren<MeshFilter>(true))
        {
            var m=f.sharedMesh;
            string name=m.name;
            if(name.StartsWith("Deck_"))decks[int.Parse(name.Substring(5))]=m;
            int tier=name.StartsWith("Skirt")?0:name.StartsWith("MidSkirt")?1:name.StartsWith("FarSkirt")?2:-1;
            if(tier>=0)banks[int.Parse(name.Substring(tier==0?5:8,2)),tier]=m;
        }
        const int last=2*300*sections;
        var trail=new Vector3[last+2];
        for(int s=0;s<sections;s++)
        {
            if(decks[s]==null)throw new InvalidDataException("Incomplete trail");
            var p=decks[s].vertices;
            if(p.Length!=rows*2)throw new InvalidDataException("Cross-section count");
            int offset=600*s;
            if(s>0 && ((p[0]-trail[offset]).sqrMagnitude!=0 || (p[1]-trail[offset+1]).sqrMagnitude!=0))
                throw new InvalidDataException("Discontinuous trail");
            Array.Copy(p,0,trail,offset,p.Length);
        }
        for(int s=0;s<sections;s++)
        {
            var shared=new Vector3[rows*2];
            for(int tier=0;tier<3;tier++)
            {
                var m=banks[s,tier];
                if(m==null)throw new InvalidDataException("Missing bank");
                int width=tier==0?7:tier==1?4:3;
                var p=m.vertices;
                var shading=m.normals;
                if(p.Length!=width*rows*2 || shading.Length!=p.Length)throw new InvalidDataException(m.name);
                for(int i=0;i<rows*2;i++)
                {
                    int side=i%2, k=i+600*s;
                    int j=width*(side*rows+i/2);
                    if((trail[k]-p[j]).sqrMagnitude!=0)throw new InvalidDataException("Detached bank "+m.name);
                    if(tier==0)
                    {
                        var advance=trail[Mathf.Min(k+2,last+side)]-trail[Mathf.Max(side,k-2)];
                        var across=trail[k-side+1]-trail[k-side];
                        var outward=(side==0?-1f:1f)*(p[j+1]-p[j]);
                        var a=Vector3.Cross(advance,across).normalized;
                        var b=Vector3.Cross(advance,outward).normalized;
                        shared[i]=(a+b).normalized;
                        if(!(shared[i].y>.93f))throw new InvalidDataException("Shoulder gradient "+m.name);
                    }
                    shading[j]=shared[i];
                }
                m.normals=shading;
                EditorUtility.SetDirty(m);
            }
            decks[s].normals=shared;
            EditorUtility.SetDirty(decks[s]);
        }
    }

    static void ObjectBands(Transform parent)
    {
        // 750 m trail sections and 1080 m relief tiles retain independent scenery meshes.
        var groups=new Dictionary<string,Band>();
        var fine=parent.GetComponentsInChildren<MeshRenderer>(true);
        foreach(var mesh in fine)
        {
            var name=mesh.name;
            if(!name.StartsWith("Skirt") && !name.StartsWith("Ridge") && !name.StartsWith("Flora")) continue;
            string key=name.Split('_')[0];
            if(!groups.TryGetValue(key,out var band)) groups[key]=band=new Band(parent,key);
            mesh.transform.SetParent(band.root,true);
            band.byLevel[0].Add(mesh);
        }
        using(var r=new BinaryReader(File.OpenRead(Source+"Views.bytes")))
        {
            if(Encoding.ASCII.GetString(r.ReadBytes(4))!="KAG1") throw new InvalidDataException("Missing views header");
            while(r.BaseStream.Position<r.BaseStream.Length)
            {
                var name=Encoding.ASCII.GetString(r.ReadBytes(40)).TrimEnd('\0');
                string key=name.Substring(3).Split('_')[0];
                int tier=name.StartsWith("Mid")?1:2;
                string hex=Encoding.ASCII.GetString(r.ReadBytes(6));
                int n=r.ReadInt32(),nt=r.ReadInt32();
                if(!groups.ContainsKey(key) || n<1 || nt<1 || n>200000 || nt>400000)throw new InvalidDataException(name);
                var pos=new Vector3[n];
                for(int i=0;i<n;i++)pos[i]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                var tri=new int[nt*3];
                for(int i=0;i<tri.Length;i++) tri[i]=r.ReadInt32();
                var mesh=new Mesh{name=name,indexFormat=n<65535?IndexFormat.UInt16:IndexFormat.UInt32};
                mesh.vertices=pos;mesh.triangles=tri;mesh.RecalculateNormals();mesh.RecalculateBounds();
                AssetDatabase.CreateAsset(mesh,dest+"/"+name+".asset");
                var go=Node(name,groups[key].root,Vector3.zero);
                go.AddComponent<MeshFilter>().sharedMesh=mesh;
                var renderer=go.AddComponent<MeshRenderer>();renderer.sharedMaterial=Surface(name,hex);
                renderer.shadowCastingMode=ShadowCastingMode.Off;
                groups[key].byLevel[tier].Add(renderer);
            }
        }
        ShoulderNormals(parent);
        HillNormals(parent,false);
        HillNormals(parent,true);
        foreach(var pair in groups)
        {
            var band=pair.Value;
            bool plants=pair.Key.StartsWith("Flora");
            bool relief=pair.Key.StartsWith("Ridge");
            var b=band.byLevel[0][0].bounds;
            foreach(var renderer in band.byLevel[0]) b.Encapsulate(renderer.bounds);
            float radius=b.extents.magnitude;
            var lod=band.root.gameObject.AddComponent<LODGroup>();
            // Conservative margins cover the tile boundary, even when looking backwards.
            float span=100f;
            // The folded tips increase plant bounds by up to 3.04 m.
            // Reserve five metres of both vegetation margins for this
            // change. The rock, shoulder and hillside tiers are independent.
            float near=(relief?460f:plants?60f:70f)+radius;
            float medium=(relief?2180f:plants?345f:350f)+radius;
            var tiers=new List<LOD>();
            tiers.Add(new LOD(span/(2f*near),band.byLevel[0].ToArray()));
            if(band.byLevel[1].Count>0)tiers.Add(new LOD(span/(2f*medium),band.byLevel[1].ToArray()));
            if(!plants)
            {
                if(band.byLevel[2].Count==0) throw new InvalidDataException("Far mesh missing "+pair.Key);
                tiers.Add(new LOD(.0001f,band.byLevel[2].ToArray()));
            }
            lod.SetLODs(tiers.ToArray());
            lod.localReferencePoint=band.root.InverseTransformPoint(b.center);lod.size=span;
        }
    }
}
