using TMPro;
using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UdonSharpEditor;

public static partial class KagamiLayout
{
    // Keep the actual Unity coordinates on all three axes. A single scaled
    // parent gives both stereo eyes the same rigid model, including the pins.
    static Mesh MapMesh(string name,Vector3[] v,int[] t,Vector2[] uv=null)
    {
        var m=new Mesh{name=name,vertices=v,triangles=t};
        if(uv!=null)m.uv=uv;
        m.RecalculateBounds();
        m.RecalculateNormals();
        AssetDatabase.CreateAsset(m,dest+"/"+name+".asset");
        return m;
    }

    static Mesh MapMountain(Dictionary<string,Vector3[]> source)
    {
        const int cols=59,rows=227;
        var points=new Vector3[cols*rows];
        var filled=new bool[points.Length];
        foreach(var tile in source)
        {
            if(!tile.Key.StartsWith("Ridge"))continue;
            foreach(var p in tile.Value)
            {
                int x=Mathf.RoundToInt(p.x)+1740;
                int z=Mathf.RoundToInt(p.z)+6780;
                if(x%60!=0 || z%60!=0)continue;
                int k=z/60*cols+x/60;
                if(filled[k] && Vector3.Distance(points[k],p)>.001f)
                    throw new InvalidDataException("Relief tile seam");
                points[k]=p;
                filled[k]=true;
            }
        }
        if(Array.IndexOf(filled,false)>=0)throw new InvalidDataException("Incomplete relief");
        var faces=new List<int>();
        for(int row=0;row<rows-1;row++)for(int col=0;col<cols-1;col++)
        {
            int a=row*cols+col;
            faces.AddRange(new[]{a,a+cols,a+1,a+1,a+cols,a+cols+1});
        }
        return MapMesh("Party relief",points,faces.ToArray());
    }

    static Mesh MapWalk(Vector3[] course)
    {
        var points=new Vector3[course.Length*2];
        var faces=new List<int>();
        for(int segment=0;segment<6;segment++)
        {
            int start=segment==0?0:2401+56*(segment-1);
            int end=start+(segment==0?2400:55);
            for(int k=start;k<=end;k++)
            {
                Vector3 tangent=course[Math.Min(k+1,end)]-course[Math.Max(k-1,start)];
                Vector3 edge=Vector3.Cross(Vector3.up,tangent).normalized*(segment==0?24f:17f);
                int a=k*2;
                points[a]=course[k]-edge;
                points[a+1]=course[k]+edge;
                if(k<end)faces.AddRange(new[]{a,a+2,a+1,a+1,a+2,a+3});
            }
        }
        return MapMesh("Party tracks",points,faces.ToArray());
    }

    static Material ReliefInk(int layer,string hex)
    {
        var shader=Shader.Find("Kagami/Relief");
        if(!shader)throw new InvalidDataException("Missing relief shader");
        ColorUtility.TryParseHtmlString("#"+hex,out Color color);
        var mat=new Material(shader){color=color,renderQueue=layer==0?2000:3000+layer};
        mat.SetFloat("_Layer",layer);
        mat.SetFloat("_Write",layer==0?1:0);
        AssetDatabase.CreateAsset(mat,dest+"/Cartography"+layer+".mat");
        return mat;
    }

    static Transform MapPart(Transform pivot,string name,Mesh mesh,Material ink,float diameter)
    {
        var part=Node(name,pivot,Vector3.zero);
        part.transform.localPosition=Vector3.zero;
        part.AddComponent<MeshFilter>().sharedMesh=mesh;
        var surface=part.AddComponent<MeshRenderer>();
        surface.sharedMaterial=ink;
        surface.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        surface.receiveShadows=false;
        if(diameter>0)
        {
            part.transform.rotation=Quaternion.identity;
            part.transform.localScale=Vector3.one*diameter;
            part.SetActive(false);
        }
        return part.transform;
    }

    static TMP_Text MapText(Transform panel,float x,float y,string text,float size)
    {
        var textMesh=Label(panel,text,new Vector3(x,y,-.007f),size);
        var namesFont=Resources.Load<TMP_FontAsset>("KagamiNameFont");
        if(namesFont)textMesh.font=namesFont;
        return textMesh;
    }

    static void PartyChart(KagamiAtlas atlas,Transform[] stations,Dictionary<string,Vector3[]> data)
    {
        var controller=Node("Instance chart",atlas.transform,Vector3.zero);
        var party=controller.AddUdonSharpComponent<KagamiParty>();
        atlas.party=party;
        party.stations=stations;
        var pocket=atlas.pocket.transform;
        var hint=Node("Map controls",pocket,Vector3.zero);
        atlas.partyHint=hint;
        var hintBar=LocalBox(hint.transform,"Controls",new Vector3(0,.362f,0),new Vector3(1.08f,.055f,.006f),Paint("153143",true));
        MapText(hintBar.transform,0,0,"P   3D   /   N   NEXT   /   B   +4     |     R GRIP   /   0.5s   +4   /   1.1s   BACK",.0043f);

        party.panel=Node("Live relief",pocket,Vector3.zero);
        var page=party.panel.transform;
        var panel=Paint("0B202D",true);
        var strip=Paint("133645",true);
        LocalBox(page,"Ocean",new Vector3(0,.003f,.168f),new Vector3(1.30f,.644f,.003f),panel);
        var top=LocalBox(page,"Focus",new Vector3(0,.219f,0),new Vector3(1.08f,.100f,.006f),strip);
        party.title=MapText(top.transform,0,.020f,"",.0064f);
        party.detail=MapText(top.transform,0,-.023f,"",.0046f);
        LocalBox(page,"Focus rule",new Vector3(0,.168f,0),new Vector3(1.08f,.004f,.005f),Paint("FFC64B",true));

        var pivot=Node("Terrain 1 in 20000",page,Vector3.zero).transform;
        pivot.localRotation=Quaternion.LookRotation(new Vector3(1,0,0),new Vector3(0,.47f,-.883f));
        pivot.localScale=Vector3.one*.00005f;
        pivot.localPosition=new Vector3(-.031f,.018f,-.085f)+pivot.localRotation*new Vector3(0,.070f,0);
        MapPart(pivot,"Relief",MapMountain(data),ReliefInk(0,"FFFFFF"),0);
        MapPart(pivot,"Itinerary",MapWalk(atlas.course),ReliefInk(1,"FF802C"),0);
        var quad=MapMesh("Party mark",new[]{new Vector3(-.5f,-.5f,0),new Vector3(.5f,-.5f,0),
            new Vector3(.5f,.5f,0),new Vector3(-.5f,.5f,0)},new[]{0,2,1,0,3,2},
            new[]{new Vector2(-1,-1),new Vector2(1,-1),new Vector2(1,1),new Vector2(-1,1)});
        var dot=ReliefInk(2,"FFFFFF");
        party.pins=new Transform[128];
        for(int i=0;i<party.pins.Length;i++)party.pins[i]=MapPart(pivot,"Player "+i,quad,dot,205);
        party.self=MapPart(pivot,"You",quad,ReliefInk(6,"22FFF3"),520);
        party.focus=MapPart(pivot,"Selected",quad,ReliefInk(7,"FFC64B"),745);
        string[] colors={"FF80B4","91F892","A898FF"};
        party.accents=new Transform[3];
        party.names=new TMP_Text[3];
        party.locations=new TMP_Text[3];
        for(int i=0;i<3;i++)
        {
            float dx=(i-1)*.36f;
            party.accents[i]=MapPart(pivot,"Next "+i,quad,ReliefInk(3+i,colors[i]),360);
            var card=LocalBox(page,"Climber "+i,new Vector3(dx,-.222f,0),new Vector3(.356f,.092f,.006f),strip);
            LocalBox(page,"Swatch "+i,new Vector3(dx,-.173f,0),new Vector3(.356f,.005f,.005f),Paint(colors[i],true));
            party.names[i]=MapText(card.transform,0,.018f,"",.0049f);
            party.locations[i]=MapText(card.transform,0,-.022f,"",.0038f);
        }
        var key=LocalBox(page,"Map key",new Vector3(-.343f,.133f,0),new Vector3(.392f,.055f,.006f),panel);
        MapText(key.transform,0,0,"YOU   /   CYAN      NORTH  >",.0047f);
        party.panel.SetActive(false);
        UdonSharpEditorUtility.CopyProxyToUdon(party);
    }
}
