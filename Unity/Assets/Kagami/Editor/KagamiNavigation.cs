using TMPro;
using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UdonSharpEditor;

public static partial class KagamiLayout
{
    static Mesh Sheet(string title,float width)
    {
        float a=width*.5f,b=width*.25f;
        var m=new Mesh {name=title};
        m.vertices=new[]{new Vector3(-a,-b,0),new Vector3(a,-b,0),new Vector3(a,b,0),new Vector3(-a,b,0)};
        m.uv=new[]{new Vector2(0,0),new Vector2(1,0),new Vector2(1,1),new Vector2(0,1)};
        m.triangles=new[]{0,2,1,0,3,2};
        m.RecalculateBounds();m.RecalculateNormals();
        AssetDatabase.CreateAsset(m,dest+"/"+title+".asset");
        return m;
    }

    static Vector3 Centre(Vector3[] points,int i)
    {
        return (points[2*i]+points[2*i+1])*.5f;
    }

    // 10 m along the main walk, then 56 samples per optional path.
    // Each half of a crossing ends on the actual edge. Retain the break
    // between halves so the two vertically stacked ledges cannot blur.
    static void Trace(KagamiAtlas atlas,Dictionary<string,Vector3[]> walks)
    {
        var line=new Vector3[2401+5*56];
        for(int cp=0;cp<32;cp++)
        {
            var deck=walks["Deck_"+cp.ToString("00")];
            if(deck.Length!=602)throw new InvalidDataException("Invalid deck length");
            for(int i=0;i<=75;i++)line[cp*75+i]=Centre(deck,4*i);
        }
        var ids=new[]{11,14,25,17,19};
        var remaining=new float[280];
        for(int k=0;k<5;k++)
        {
            int start=2401+k*56;
            for(int j=0;j<56;j++)
            {
                if(k<3)line[start+j]=Centre(walks["Byway"+ids[k]],j*4);
                else
                {
                    var part=walks["Pass"+ids[k]+(j<28?"A":"B")];
                    line[start+j]=Centre(part,((part.Length/2-1)*(j%28)+13)/27);
                }
            }
            float d=100f+Vector3.Distance(line[start+55],line[ids[k]*75+65]);
            for(int j=55;j>=0;j--)
            {
                remaining[k*56+j]=d;
                if(j>0)d+=Vector3.Distance(line[start+j],line[start+j-1]);
            }
        }
        atlas.course=line;
        atlas.sideCP=ids;
        atlas.sideRemaining=remaining;
    }

    static GameObject Navigation(Transform[] pts,Transform misc,KagamiLog log,Dictionary<string,Vector3[]> walks)
    {
        var bytes=File.ReadAllBytes(Source+"Atlas.bytes");
        if(bytes.Length!=2048*1024*4) throw new InvalidDataException("Route atlas size");
        var image=new Texture2D(2048,1024,TextureFormat.RGBA32,true,false);
        image.name="Route atlas";image.wrapMode=TextureWrapMode.Clamp;
        image.filterMode=FilterMode.Trilinear;image.anisoLevel=4;
        image.SetPixelData<byte>(bytes,0);image.Apply(true,false);
        AssetDatabase.CreateAsset(image,dest+"/Atlas.asset");
        var unlit=Shader.Find("Unlit/Texture");
        if(!unlit)throw new InvalidDataException("Missing unlit atlas shader");
        var ink=new Material(unlit);
        ink.SetTexture("_MainTex",image);
        AssetDatabase.CreateAsset(ink,dest+"/Atlas.mat");
        var board=Sheet("Camp chart",2.68f);
        var field=Sheet("Field chart",1.08f);
        var root=Node("09   Personal navigation",misc,Vector3.zero);
        var atlas=root.AddUdonSharpComponent<KagamiAtlas>();
        atlas.log=log;
        Trace(atlas,walks);
        atlas.destination=new TMP_Text[9];
        atlas.warpKeys=new KagamiControl[9];
        atlas.available=new GameObject[9];
        atlas.targetPins=new Transform[9];
        var navy=Paint("122F38");var bronze=Paint("A36739");
        var coral=Paint("FF691D",true);var mint=Paint("97F6EB",true);
        string[] names={"PREV","NEXT","WARP","MAP"};
        for(int i=0;i<9;i++)
        {
            var t=pts[4*i];
            float x=i==8?6.12f:i==0?-3.68f:-3.59f;
            float z=i==0?8.35f:5.88f;
            var stand=Node("Portal "+(4*i),t,t.TransformPoint(x,0,z)).transform;
            LocalBox(stand,"Portal plinth",new Vector3(0,1.206f,0),new Vector3(2.94f,2.652f,.17f),navy,true);
            LocalBox(stand,"Portal cap",new Vector3(0,2.544f,0),new Vector3(3.05f,.064f,.238f),bronze);
            LocalBox(stand,"Portal sill",new Vector3(0,.27f,-.096f),new Vector3(2.94f,.045f,.045f),bronze);
            var chart=Node("Camp chart",stand,stand.TransformPoint(0,1.802f,-.097f));
            chart.AddComponent<MeshFilter>().sharedMesh=board;
            chart.AddComponent<MeshRenderer>().sharedMaterial=ink;
            Vector3 p=t.position;
            var here=new Vector3(p.z*2.68f/13920f,(.035f-p.x/13920f)*2.68f,-.02f);
            LocalBox(chart.transform,"You are here",here,new Vector3(.048f,.048f,.023f),coral);
            atlas.targetPins[i]=LocalBox(chart.transform,"Selected camp",Vector3.zero,new Vector3(.037f,.037f,.017f),mint).transform;
            atlas.destination[i]=Label(stand,"LOADING",new Vector3(0,.958f,-.10f),.0195f);
            atlas.available[i]=LocalBox(stand,"Travel ready",new Vector3(.334f,.389f,-.099f),new Vector3(.57f,.051f,.027f),mint);
            atlas.available[i].SetActive(false);
            for(int m=0;m<4;m++)
            {
                var key=LocalBox(stand,"Portal "+names[m],new Vector3((m-1.5f)*.66f,.631f,-.147f),
                    new Vector3(.602f,.282f,.136f),m==2?Paint("9D4028"):m==3?Paint("276D68"):bronze,true);
                Label(key.transform,names[m],Vector3.back*.076f,.019f);
                var button=key.AddUdonSharpComponent<KagamiControl>();
                button.mode=7+m;button.atlas=atlas;button.camp=i;
                if(m==2)atlas.warpKeys[i]=button;
                UdonSharpEditorUtility.CopyProxyToUdon(button);
            }
        }
        atlas.pocket=Node("Field chart",root.transform,Vector3.zero);
        atlas.pocket.AddComponent<MeshFilter>().sharedMesh=field;
        atlas.sheet=atlas.pocket.AddComponent<MeshRenderer>();
        atlas.sheet.sharedMaterial=ink;
        atlas.pointer=LocalBox(atlas.pocket.transform,"Position",Vector3.zero,new Vector3(.016f,.016f,.006f),coral).transform;
        // A high-contrast open arrow leaves the exact location square
        // exposed. Use an unscaled pivot so the tips turn without shear.
        atlas.bearing=Node("View direction",atlas.pocket.transform,Vector3.zero).transform;
        for(int side=-1;side<=1;side+=2)
        {
            var outer=LocalBox(atlas.bearing,"Arrow rim",new Vector3(.022f,side*.005f,side*.0005f),
                new Vector3(.019f,.009f,.002f),navy);
            var inner=LocalBox(atlas.bearing,"Arrow face",new Vector3(.022f,side*.005f,-.003f+side*.0005f),
                new Vector3(.0155f,.0048f,.0015f),mint);
            var angle=Quaternion.Euler(0,0,-45*side);
            outer.transform.localRotation=angle;
            inner.transform.localRotation=angle;
        }
        var bar=LocalBox(atlas.pocket.transform,"Position strip",new Vector3(0,-.302f,0),new Vector3(1.08f,.064f,.006f),navy);
        atlas.reading=Label(bar.transform,"",Vector3.back*.006f,.0071f);
        var info=LocalBox(atlas.pocket.transform,"Trail strip",new Vector3(0,-.365f,0),new Vector3(1.08f,.062f,.006f),Paint("17615C"));
        atlas.guide=Label(info.transform,"",Vector3.back*.006f,.0067f);
        var down=LocalBox(atlas.pocket.transform,"Descent strip",new Vector3(0,-.427f,0),new Vector3(1.08f,.062f,.006f),Paint("224568"));
        atlas.descent=Label(down.transform,"",Vector3.back*.006f,.0067f);
        atlas.forkBand=Node("Fork notice",atlas.pocket.transform,Vector3.zero);
        atlas.forkBand.transform.localPosition=new Vector3(0,.302f,0);
        var fork=LocalBox(atlas.forkBand.transform,"Fork strip",Vector3.zero,new Vector3(1.08f,.064f,.006f),Paint("803B18"));
        atlas.forkLabel=Label(fork.transform,"",Vector3.back*.006f,.0064f);
        atlas.forkBand.SetActive(false);
        PartyChart(atlas,pts,walks);
        atlas.pocket.SetActive(false);
        UdonSharpEditorUtility.CopyProxyToUdon(atlas);
        return atlas.pocket;
    }
}
