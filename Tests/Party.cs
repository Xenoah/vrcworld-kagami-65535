// Run via Tests/import_entry.py --party. Every name and pose is synthetic.
#if LAYOUT
using TMPro;
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Globalization;
using UnityEngine;
using VRC.SDKBase;
using VRC.SDK3.Persistence;
using VRC.Udon.Common;

public static class KagamiPartyCheck
{
    static KagamiAtlas map;
    static KagamiParty party;
    static VRCPlayerApi me;
    static Transform pivot;
    static T[] All<T>() where T:Component
    {
        return GameObject.objects.SelectMany(g=>g.components.OfType<T>()).ToArray();
    }
    static void Test(bool ok,string reason)
    {
        if(!ok)throw new InvalidDataException(reason);
    }
    static void Call(string name)
    {
        typeof(KagamiAtlas).GetMethod(name,BindingFlags.NonPublic|BindingFlags.Instance).Invoke(map,null);
    }
    static void Key(KeyCode key)
    {
        Input.pressed=key==KeyCode.J;
        Input.party=key==KeyCode.P;
        Input.next=key==KeyCode.N;
        Input.page=key==KeyCode.B;
        Call("Update");
        Input.pressed=Input.party=Input.next=Input.page=false;
    }
    static void Grip(HandType hand,float duration)
    {
        var e=new UdonInputEventArgs{handType=hand};
        Time.time+=.05f;
        map.InputGrab(true,e);
        Time.time+=duration;
        map.InputGrab(false,e);
    }
    static VRCPlayerApi Mock(string name,int id,int cp)
    {
        return new VRCPlayerApi{displayName=name,playerId=id,pos=map.course[cp*75],facing=Quaternion.identity};
    }
    static void Cleared()
    {
        Test(!party.panel.activeSelf && !party.focus.gameObject.activeSelf && !party.self.gameObject.activeSelf &&
            party.pins.Concat(party.accents).All(p=>!p.gameObject.activeSelf && p.localPosition.sqrMagnitude==0),"inactive and cleared");
        Test(party.names.Concat(party.locations).All(t=>t.text=="") && party.title.text=="" && party.detail.text=="","empty captions");
        Test(map.sheet.enabled && map.bearing.gameObject.activeSelf && map.pointer.gameObject.activeSelf,"2D restored");
        var list=(VRCPlayerApi[])typeof(KagamiParty).GetField("players",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(party);
        Test(list.All(p=>p==null),"API references cleared");
    }
    // Export the actual C# mesh buffers and UI state in pocket coordinates.
    static void Geometry()
    {
        using(var w=new BinaryWriter(File.Create("relief.bin")))
        {
            foreach(string name in new[]{"Relief","Itinerary"})
            {
                var f=All<MeshFilter>().Single(o=>o.name==name);
                Test(f.transform.parent==pivot,"common pivot");
                var m=f.sharedMesh;
                w.Write(m.vertices.Length);w.Write(m.triangles.Length);
                foreach(var v in m.vertices){w.Write(v.x);w.Write(v.y);w.Write(v.z);}
                foreach(int index in m.triangles)w.Write(index);
                if(name=="Itinerary")
                {
                    for(int i=0;i<map.course.Length;i++)
                        Test(Vector3.Distance((m.vertices[2*i]+m.vertices[2*i+1])*.5f,map.course[i])<.001f,"ribbon "+i);
                }
                else
                {
                    int checkedCount=0;
                    foreach(var tile in All<MeshFilter>().Where(x=>x.name.StartsWith("Ridge")))
                        foreach(var v in tile.sharedMesh.vertices)
                        {
                            int x=Mathf.RoundToInt(v.x)+1740,z=Mathf.RoundToInt(v.z)+6780;
                            if(x%60!=0 || z%60!=0)continue;
                            Test(Vector3.Distance(v,m.vertices[z/60*59+x/60])<.001f,"terrain coordinate");
                            checkedCount++;
                        }
                    Test(checkedCount>=13393,"terrain coverage");
                }
            }
        }
    }
    static void Export(string filename)
    {
        var root=map.pocket.transform;
        using(var writer=new StreamWriter(filename))
        {
            foreach(var g in GameObject.objects.Where(g=>g.visible && g.transform.Within(root)))
            {
                var r=g.GetComponent<MeshRenderer>();
                if(!r || !r.enabled)continue;
                var t=g.transform;
                var text=g.GetComponent<TMP_Text>();
                var filter=g.GetComponent<MeshFilter>();
                string kind=text?"text":filter?filter.sharedMesh.name:"box";
                var local=root.InverseTransformPoint(t.position);
                var rot=root.rotation.inv*t.rotation;
                writer.WriteLine(String.Join("\t",kind,g.name,local,rot.u,rot.v,rot.w,t.scale,
                    text?"FFFFFF":r.sharedMaterial.color.hex,text?text.fontSize/64f:0,text?text.text:"-"));
            }
        }
    }
    public static void Main(string[] args)
    {
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        KagamiLayout.Create();
        KagamiAudit.CheckBindings();
        map=All<KagamiAtlas>().Single();
        party=map.party;
        pivot=party.focus.parent;
        Geometry();
        me=Mock("Asahi",42,0);
        me.isLocal=true;
        Networking.LocalPlayer=me;
        var ice=Mock("Nagi",73,16);
        var peak=Mock("Yuki",290,32);
        var walk=Mock("Sora",12,8);
        var hill=Mock("Kite",69,24);
        VRCPlayerApi.people=new[]{me,ice,peak,walk,hill};
        PlayerData.saved=4;
        map.log.OnPlayerRestored(me);
        Call("Start");
        party.OnPlayerJoined(peak);
        map._Pulse();Key(KeyCode.P);
        Test(VRCPlayerApi.queries==0 && !map.pocket.activeSelf,"opt in only");
        int objects=GameObject.objects.Count;
        Key(KeyCode.J);
        Test(map.pocket.visible && !party.panel.visible && VRCPlayerApi.queries==0,"J opens original");
        Key(KeyCode.P);
        Test(party.panel.visible && !map.sheet.enabled && !map.bearing.gameObject.visible && !map.pointer.gameObject.visible,"P shows relief");
        Test(party.title.text.Contains("YOU") && party.detail.text.Contains("2449.0 m") && party.self.gameObject.visible,"base altitude");
        Test(party.pins.Count(t=>t.gameObject.visible)==5 && party.names[0].text=="Nagi" && party.locations[1].text.Contains("6553.5 m"),"previews");
        Key(KeyCode.N);
        Test(party.title.text=="Nagi" && party.detail.text.Contains("4219.0 m"),"next");
        Export("crew.tsv");
        Key(KeyCode.N);
        Test(party.title.text=="Yuki" && party.detail.text.Contains("6553.5 m"),"summit");
        Test(Math.Abs(Vector3.Distance(party.self.position,party.focus.position)-Vector3.Distance(me.pos,peak.pos)/20000f)<1e-5f,"isotropic distance");
        var saved=peak.pos;
        for(int i=0;i<map.course.Length;i++)
        {
            peak.pos=map.course[i];
            map._Pulse();
            Test(party.focus.gameObject.visible && Vector3.Distance(party.focus.localPosition,peak.pos)<.001f,"course position "+i);
            Test(Vector3.Distance(party.focus.position,pivot.TransformPoint(peak.pos))<1e-5f,"pivot");
        }
        peak.pos=saved;
        Vector3 before;
        map._Pulse();
        before=party.focus.position;
        peak.pos+=Vector3.up*100;
        map._Pulse();
        var rise=pivot.localRotation*(party.focus.localPosition-saved).product(pivot.localScale);
        Test(Math.Abs(rise.magnitude-.005f)<1e-7f && party.detail.text.Contains("6653.5 m"),"local height");
        // At the lake, 6.2 km from world zero, one float Z step is 0.488 mm.
        float difference=Vector3.Distance(party.focus.position,before+rise);
        Console.WriteLine("World-space height residual at CP00, mm: "+difference*1000);
        Test(difference<.00062f,"far-origin height rounding");
        peak.pos=me.pos;
        ice.pos=me.pos;
        map._Pulse();
        Test(party.detail.text.Contains("+2 WITHIN") && party.title.text=="Yuki" && party.self.gameObject.visible &&
            Vector3.Distance(party.focus.position,party.self.position)==0,"coincident names without coordinate offsets");
        Export("group.tsv");
        VRCPlayerApi.people=new[]{peak,ice,me,walk,hill};
        map._Pulse();
        Test(party.title.text=="Yuki","focus follows instance ID");
        foreach(Vector3 p in new[]{new Vector3(1741,0,0),new Vector3(-1741,0,0),new Vector3(0,0,6781),
            new Vector3(0,0,-6781),new Vector3(0,-3601,0),new Vector3(0,1251,0),new Vector3(float.NaN,0,0),
            new Vector3(0,float.PositiveInfinity,0),new Vector3(0,0,float.NegativeInfinity)})
        {
            peak.pos=p;map._Pulse();
            Test(!party.focus.gameObject.activeSelf && !party.pins[0].gameObject.activeSelf &&
                party.detail.text.Contains("OFF MAP") && !party.detail.text.Contains("CP"),"invalid positions");
        }
        peak.pos=saved;
        peak.displayName="<size=90>雪\n峰</size>\t老人";
        map._Pulse();
        Test(!party.title.richText && party.title.text.Contains("雪 峰") && !party.title.text.Contains("\t"),"literal single line");
        peak.displayName=new string('W',64);
        map._Pulse();
        Test(party.title.fontSize/64f<.003f && party.title.text.Length==64,"long name");
        VRCPlayerApi.people=new[]{me,null,ice,walk,hill};
        party.OnPlayerLeft(null);
        Test(!party.focus.gameObject.visible && party.title.text=="","immediate exit cleanup");
        map._Pulse();
        Test(party.title.text.Contains("YOU") && party.pins.Count(t=>t.gameObject.visible)==4,"fallback after leave");
        var late=Mock("Minato",932,20);
        VRCPlayerApi.people=new[]{me,late};
        party.OnPlayerJoined(late);
        map._Pulse();
        Test(party.names[0].text=="Minato" && party.names[1].text=="" && party.pins.Count(t=>t.gameObject.visible)==2,"join without stale slots");
        Key(KeyCode.P);Cleared();
        int q=VRCPlayerApi.queries;
        party.OnPlayerJoined(late);party.OnPlayerLeft(ice);map._Pulse();
        Test(q==VRCPlayerApi.queries,"no queries while hidden");
        Key(KeyCode.J);
        me.headset=true;
        Grip(HandType.LEFT,.06f);Grip(HandType.LEFT,.07f);
        Grip(HandType.RIGHT,.09f);
        Test(party.panel.visible,"VR toggle");
        Grip(HandType.RIGHT,.1f);
        Test(party.title.text=="Minato","VR next");
        Grip(HandType.RIGHT,1.15f);Cleared();
        Grip(HandType.RIGHT,.09f);
        map.OnPlayerRespawn(me);Cleared();
        me.headset=false;
        Key(KeyCode.J);Key(KeyCode.P);
        me.pos+=Vector3.forward*3.1f;
        map._Pulse();Cleared();
        me.pos=map.course[0];
        Key(KeyCode.J);Key(KeyCode.P);
        foreach(int count in new[]{1,4,80,128})
        {
            var people=Enumerable.Range(0,count).Select(i=>Mock("Guest "+i,200+i,i%33)).ToArray();
            people[0]=me;
            for(int i=1;i<count;i++)people[i].pos=map.course[i*2400/count];
            VRCPlayerApi.people=people;
            map._Pulse();
            Test(party.pins.Count(t=>t.gameObject.visible)==count,"pool count");
            if(count==80)Export("crowd.tsv");
            for(int i=0;i<count;i++)
            {
                Test(party.detail.text.Contains("#"+people[i].playerId+" ") && party.title.text.Contains(people[i].displayName),"cycle "+i);
                Key(KeyCode.N);
            }
            if(count>4)
            {
                Key(KeyCode.B);
                Test(party.title.text=="Guest 4","page jump");
                me.headset=true;
                Grip(HandType.RIGHT,.7f);
                Test(party.title.text=="Guest 8","VR page jump");
                me.headset=false;
                Key(KeyCode.P);Key(KeyCode.P);
            }
        }
        int calls=VRCPlayerApi.samples;
        VRCPlayerApi.people=new VRCPlayerApi[129];
        map._Pulse();
        Test(VRCPlayerApi.samples==calls && party.detail.text=="OVER CAPACITY" && !party.pins.Any(t=>t.gameObject.visible),"overflow guard");
        VRCPlayerApi.people=new VRCPlayerApi[0];
        map._Pulse();
        Test(party.detail.text=="WAITING FOR PLAYERS","zero");
        Key(KeyCode.J);Cleared();
        VRCPlayerApi.people=new[]{me,late};
        foreach(var button in All<KagamiControl>().Where(k=>k.mode==10))
        {
            me.pos=button.transform.position;
            button.Interact();
            Key(KeyCode.P);
            Test(party.panel.visible,"camp "+button.camp);
            button.Interact();Cleared();
        }
        Test(PlayerData.saved==4 && PlayerData.writes==0 && me.warps==0 && GameObject.objects.Count==objects,"no progress, transport or new objects");
        var warp=map.warpKeys[0];
        me.pos=warp.transform.position;
        Key(KeyCode.J);Key(KeyCode.P);
        warp.Interact();Cleared();
        Test(me.warps==1 && PlayerData.saved==4 && PlayerData.writes==0,"successful portal closes map");
        var ladder=All<KagamiControl>().Single(b=>b.mode==15);
        me.pos=map.log.landings[2].position;me.grounded=true;
        ladder.Interact();
        Test(map.log._Flight()!=0,"board the ladder");
        me.headset=true;
        Key(KeyCode.J);Key(KeyCode.P);Grip(HandType.RIGHT,.1f);
        Test(map.pocket.visible && !party.panel.visible && !map.partyHint.visible,"ladder takes priority");
        Console.WriteLine("PASS 13,393 relief samples and 2,681 ribbon and foot positions, 1:20,000 XYZ, CP00/16/32 and +100 m.");
        Console.WriteLine("PASS J/P/N/B, VR grips, 9 MAP keys, overlap, reorder, join/leave, name safety, 9 bad coordinates, warp, ladder, respawn, distance.");
        Console.WriteLine("PASS 0, 1, 4, 80, 128, 129 participants, every selection, constant object count, no writes, no hidden polling. Offline C# stand-ins only.");
    }
}
#endif
