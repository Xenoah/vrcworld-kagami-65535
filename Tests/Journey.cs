// Offline only. Replay the exact packaged strip edges against the generated
// trigger boxes. Grounded poses are input samples, not simulated PhysX.
#if LAYOUT
using System;
using System.IO;
using System.Linq;
using System.Globalization;
using System.Reflection;
using UnityEngine;
using VRC.SDKBase;
using VRC.SDK3.Persistence;

public static class KagamiJourney
{
    static T[] All<T>() where T:Component
    {
        return GameObject.objects.SelectMany(g=>g.components.OfType<T>()).ToArray();
    }
    static void Require(bool ok,string message)
    {
        if(!ok)throw new InvalidDataException(message);
    }
    static KagamiLog log;
    static VRCPlayerApi user;
    static KagamiGate[] gate;
    static Vector3[] origin,radius;
    static Quaternion[] rotation;
    static KagamiControl[] keys;
    static MeshCollider[] strips;
    static bool[] inside;
    static int events,visits,steps,crosses;
    static float offset,largest;
    static double length,stationLength;
    static Vector3 last;
    static bool begun;
    static void Sample(Vector3 point)
    {
        if(begun)
        {
            float jump=Vector3.Distance(last,point);
            Require(jump<=.321f,"gap between floor samples");
            length+=jump;largest=Math.Max(largest,jump);
        }
        begun=true;last=user.pos=point;visits++;
        int before=user.warps;
        // Only trigger from spatial overlap. The expected itinerary never
        // picks which callback should fire. Probe at one metre above feet.
        var chest=point+Vector3.up;
        for(int k=0;k<gate.Length;k++)
        {
            var d=chest-origin[k];
            if(d.sqrMagnitude>300f){inside[k]=false;continue;}
            var t=rotation[k]*d;
            var r=radius[k];
            bool overlap=Math.Abs(t.x)<=r.x && Math.Abs(t.y)<=r.y && Math.Abs(t.z)<=r.z;
            if(overlap && !inside[k])
            {
                gate[k].OnPlayerTriggerEnter(user);
                int expected=events<=32?events:64-events;
                Require(k==expected,"out-of-order gate "+k+" instead of "+expected);
                Require(log._Highest()==Math.Min(events,32) && PlayerData.saved==Math.Min(events,32),"record");
                events++;
            }
            inside[k]=overlap;
        }
        log.CheckFooting();
        Require(user.warps==before && PlayerData.writes==Math.Min(events-1,32),"unexpected return or progress write");
    }
    static void Walk(Vector3 dest)
    {
        if(!begun){Sample(dest);return;}
        Vector3 a=last;
        int n=Math.Max(1,(int)Math.Ceiling(Vector3.Distance(a,dest)/.32f));
        for(int i=1;i<=n;i++)Sample(i==n?dest:Vector3.Lerp(a,dest,(float)i/n));
    }
    static Vector3[] Strip(string id)
    {
        var floor=strips.Single(m=>m.name==id || m.name.StartsWith(id+"_"));
        return floor.sharedMesh.vertices.Select(p=>floor.transform.TransformPoint(p)).ToArray();
    }
    static Vector3 Point(Vector3[] p,int j,float drift)
    {
        var a=p[j*2];var b=p[j*2+1];
        return (a+b)*.5f+(b-a).normalized*drift;
    }
    static double CrossXZ(Vector3 a,Vector3 b) { return (double)a.x*b.z-(double)a.z*b.x; }
    static void Trace(Vector3[] p,int from,int to,float drift)
    {
        int dir=from<to?1:-1;
        Walk(Point(p,from,drift));
        for(int i=from;i!=to;i+=dir)
        {
            // Split on the shared diagonal of the actual two floor
            // triangles. Each subsegment remains on one face.
            int l=Math.Min(i,i+dir);
            int n=2*l;
            Vector3 origin=Point(p,l,drift);
            Vector3 direction=Point(p,l+1,drift)-origin;
            Vector3 diagonal=p[n+2]-p[n+1];
            // The midpoint of a diagonal is generally off the intended
            // line when the path curves or flares. Intersect in plan and
            // take height from the actual diagonal.
            float cross=(float)(CrossXZ(origin-p[n+1],direction)/CrossXZ(diagonal,direction));
            stationLength+=direction.magnitude;
            Require(cross>0 && cross<1,"outside strip");
            Walk(Vector3.Lerp(p[n+1],p[n+2],cross));
            Walk(Point(p,i+dir,drift));
        }
    }

    static void Crossing(int cp,bool up,bool flight)
    {
        int start=(cp==17?0:2)+(up?0:1);
        int end=start+(up?1:-1);
        var a=Strip("Pass"+cp+(up?"A":"B"));
        var b=Strip("Pass"+cp+(up?"B":"A"));
        // Join the centre of the straight, level approach at the pad
        // between cross-sections 1 and 2. Do not backtrack to the lip.
        Trace(a,up?0:a.Length/2-1,up?a.Length/2-3:2,0);
        Walk(log.landings[start].position-Vector3.up*.12f);
        int before=user.warps;
        int credit=PlayerData.writes;
        bool climb=flight && cp==19;
        var key=keys.Single(k=>k.mode==(climb?13:11)+start);
        key.Interact();
        if(climb)
        {
            var update=typeof(KagamiLog).GetMethod("Update",BindingFlags.Instance|BindingFlags.NonPublic);
            for(int j=1;j<=24;j++)
            {
                Require(log._Flight()==(up?j:j-25) && log.foothold.gameObject.activeSelf,"ladder stops");
                Time.time+=.25f;
                user.pos=log.foothold.position;
                Input.step=true;update.Invoke(log,null);Input.step=false;
                steps++;
            }
        }
        Require(log._Flight()==0 && user.warps==before+(climb?25:1),"crossing input");
        Require(PlayerData.writes==credit && Vector3.Distance(user.pos,log.landings[end].position)<.001f,"landing");
        crosses++;
        // Do not count a selected transfer as a step on the walking surface.
        begun=false;
        Walk(user.pos-Vector3.up*.12f);
        Trace(b,up?2:b.Length/2-3,up?b.Length/2-1:0,0);
    }

    static void Leg(int cp,bool up,bool side,bool flight)
    {
        var main=Strip("Deck_"+cp.ToString("00"));
        int first=up?0:300,lastIndex=300-first;
        if(!side || !(cp==11 || cp==14 || cp==17 || cp==19 || cp==25))
        {
            Trace(main,first,lastIndex,offset);
            return;
        }
        int cut=up?40:260;
        Trace(main,first,cut,0);
        if(cp==17 || cp==19) Crossing(cp,up,flight);
        else Trace(Strip("Byway"+cp),up?0:220,up?220:0,0);
        Trace(main,300-cut,lastIndex,0);
    }
    static void Round(KagamiLog model,int path,float drift)
    {
        user=Networking.LocalPlayer=new VRCPlayerApi{isLocal=true,grounded=true};
        log=new KagamiLog{stations=model.stations,landings=model.landings,rungOrigin=model.rungOrigin,
            foothold=model.foothold,rungDisplay=model.rungDisplay};
        foreach(var g in gate)g.log=log;
        foreach(var b in keys)b.crossing=log;
        PlayerData.saved=PlayerData.writes=0;
        PlayerData.available=true;
        log.OnPlayerRestored(user);
        events=0;inside=new bool[33];begun=false;length=stationLength=0;
        offset=drift;
        for(int i=0;i<32;i++) Leg(i,true,path>0,path==2);
        Require(log.AtSummit() && events==33 && PlayerData.writes==32,"summit");
        double ascent=length;
        if(drift==0 && path==0)
        {
            Console.WriteLine("Centre knots "+stationLength.ToString("F3")+" m, triangulated surface "+ascent.ToString("F3")+" m.");
            Require(Math.Abs(stationLength-24000)<.02,"2.5 m centre knots");
            Require(Math.Abs(ascent-24000.502)<.05,"triangle traversal");
        }
        for(int i=31;i>=0;i--) Leg(i,false,path>0,path==2);
        Require(!log.AtSummit() && events==65 && PlayerData.writes==32 && log._Highest()==32,"base return");
        Require(Math.Abs(length-2*ascent)<.1,"return length");
        Require(user.warps==(path==0?0:path==1?4:52),"manual transfers only");
        Console.WriteLine("Path "+path+" offset "+drift+" m, ascent on foot "+ascent.ToString("F2")+" m, 65 entries, 32 writes, "+user.warps+" selected relocations.");
    }
    // Use the same real trigger boxes, without running the walking counters
    // for manually selected transfers. This is separate from all five walks.
    static void Arrival(int expected)
    {
        int hits=0;
        for(int i=0;i<gate.Length;i++)
        {
            Vector3 q=rotation[i]*(user.pos+Vector3.up-origin[i]);
            Vector3 r=radius[i];
            if(Math.Abs(q.x)>r.x || Math.Abs(q.y)>r.y || Math.Abs(q.z)>r.z) continue;
            Require(i==expected,"unexpected overlap on transfer");
            gate[i].OnPlayerTriggerEnter(user);
            hits++;
        }
        Require(hits==1,"one destination trigger");
    }
    static void ReturnTrips(KagamiLog model)
    {
        var atlas=All<KagamiAtlas>().Single();
        var next=All<KagamiControl>().Single(b=>b.mode==8 && b.camp==0);
        user=Networking.LocalPlayer=new VRCPlayerApi{isLocal=true,grounded=true};
        log=new KagamiLog{stations=model.stations};
        atlas.log=log;
        typeof(KagamiAtlas).GetMethod("Start",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(atlas,null);
        for(int k=4;k<=32;k+=4)
        {
            log=new KagamiLog{stations=model.stations};
            atlas.log=log;
            foreach(var g in gate) g.log=log;
            PlayerData.saved=k-1;
            PlayerData.writes=0;
            log.OnPlayerRestored(user);
            atlas._Pulse();
            user.pos=next.transform.position;
            if(k>4) next.Interact();
            Require(atlas.destination[0].text.EndsWith("NEW"),"unvisited camp at best+1");
            Time.time+=1;
            atlas.warpKeys[0].Interact();
            Arrival(k);
            user.grounded=true;log.CheckFooting();
            user.grounded=false;user.pos.y-=6.25f;log.CheckFooting();
            Arrival(k);
            user.grounded=true;
            Require(!log.AtSummit() && PlayerData.writes==0 && PlayerData.saved==k-1,"no credit on arrival or recovery");
            var back=atlas.warpKeys[k/4];
            user.pos=back.transform.position;
            Time.time+=1;
            back.Interact();
            Arrival(0);
            Require(atlas.destination[0].text.EndsWith("VISIT"),"return board remembers local visit");
            user.pos=next.transform.position+Vector3.up*10;
            Time.time+=1;
            log.Interact();
            Arrival(k-1);
            Require(log._Highest()==k-1 && PlayerData.saved==k-1 && PlayerData.writes==0,"resume honours last earned point");
        }
        Require(user.warps==32,"eight outward trips, falls, returns and resumes");
        Console.WriteLine("PASS 8 best+1 portal trips via real controls, 32 single gate overlaps, fall recovery, return, resume, zero writes.");
    }
    public static void Main()
    {
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        KagamiLayout.Create();
        KagamiAudit.CheckBindings();
        var model=All<KagamiLog>().Single();
        gate=All<KagamiGate>().OrderBy(g=>g.number).ToArray();
        Require(gate.Length==33 && gate.Select((g,i)=>g.number==i).All(v=>v),"gate inventory");
        var boxes=gate.Select(g=>g.GetComponent<BoxCollider>()).ToArray();
        Require(boxes.All(b=>b.enabled && b.isTrigger && b.transform.scale.x>0),"triggers");
        radius=boxes.Select(b=>b.size.product(b.transform.scale)*.5f).ToArray();
        Require(radius.All(r=>r.sqrMagnitude<300),"coarse gate test");
        rotation=boxes.Select(b=>b.transform.rotation.inv).ToArray();
        origin=boxes.Select(b=>b.transform.position).ToArray();
        keys=All<KagamiControl>().Where(k=>k.mode>=11 && k.mode<=16).ToArray();
        strips=All<MeshCollider>();
        var trueCentre=origin[14];
        origin[14]+=rotation[14].inv.u*38;
        bool rejected=false;
        try { Round(model,0,0); }
        catch(InvalidDataException ex) { rejected=ex.Message=="out-of-order gate 15 instead of 14"; }
        finally { origin[14]=trueCentre; }
        Require(rejected && PlayerData.saved==13 && PlayerData.writes==13,"missed gate must prevent credit");
        Console.WriteLine("PASS displaced CP14 prevented credit at CP15. Restored before journey measurements.");
        visits=0;largest=0;
        foreach(float drift in new[]{0,-1.10f,1.10f})Round(model,0,drift);
        Round(model,1,0);
        Round(model,2,0);
        Require(steps==48 && crosses==8 && visits>750000,"coverage");
        Console.WriteLine("PASS five round trips, 325 spatial gate entries, 160 writes, 8 manual crossings and 48 ladder stops.");
        Console.WriteLine(visits+" floor samples, largest step "+largest.ToString("F4")+" m. Not a physics, speed or SDK test.");
        ReturnTrips(model);
    }
}
#endif
