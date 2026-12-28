using System;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEditor;
using UnityEngine.SceneManagement;
using VRC.SDK3.Components;
using Object = UnityEngine.Object;

// Run from a clean VCC Worlds project with no other scene loaded.
public static class KagamiAudit
{
    static void Require(bool ok,string failure)
    {
        if (!ok) throw new InvalidOperationException("Kagami verification: "+failure);
    }
    static T[] All<T>() where T : Component
    {
        var scene=SceneManager.GetActiveScene();
        return scene.GetRootGameObjects().SelectMany(root=>root.GetComponentsInChildren<T>(true)).ToArray();
    }
    static bool Exact(Vector3 a,Vector3 b)
    {
        return a.x==b.x && a.y==b.y && a.z==b.z;
    }
    public static void CheckBindings()
    {
        KagamiTerrain.Check(SceneManager.GetActiveScene().GetRootGameObjects().Single(o=>o.name=="01   Relief + walkway").transform);
#if UNITY_EDITOR
        var reliefRoot=SceneManager.GetActiveScene().GetRootGameObjects().Single(o=>o.name=="01   Relief + walkway").transform;
        KagamiLeaves.Verify(reliefRoot);
        KagamiMeadow.Verify(reliefRoot);
        KagamiObstacle.Verify(reliefRoot);
        KagamiSun.Verify(reliefRoot);
#endif
        var desc=All<VRCSceneDescriptor>().Single();
        Require(desc.spawns.Length==1 && desc.spawns[0].name=="CP00" && desc.spawnRadius==0 &&
                Mathf.Abs(desc.RespawnHeightY+3300)<.01f,"entry point");
        var log=All<KagamiLog>().Single();
        Require(log.stations.Length==33 && log.stations[0]==desc.spawns[0] && log.stations.All(x=>x!=null),"station table");
        var camera=desc.ReferenceCamera ? desc.ReferenceCamera.GetComponent<Camera>() : null;
        Require(camera && camera.farClipPlane>=13800f && camera.nearClipPlane<=.1f,"reference camera range");
        var camps=new[]{2449f,2757f,3167f,3667f,4219f,4809f,5425f,6028f,6553.5f};
        for(int i=0;i<camps.Length;i++)
            Require(Mathf.Abs(log.stations[4*i].position.y+5648.88f-camps[i])<.002f,"R3 camp height CP"+4*i);
        var gates=All<KagamiGate>().OrderBy(x=>x.number).ToArray();
        Require(gates.Length==33,"gate count");
        for(int i=0;i<33;i++)
        {
            var box=gates[i].GetComponent<BoxCollider>();
            Require(gates[i].number==i && gates[i].log==log && box && box.enabled && box.isTrigger,"gate "+i);
            Require(Vector3.Distance(box.transform.position,log.stations[i].position+Vector3.up*2)<.003f &&
                    Vector3.Dot(box.transform.forward,log.stations[i].forward)>.999f,"gate alignment "+i);
        }
        var clouds=All<MeshRenderer>().Where(r=>r.name.StartsWith("Cloud") &&
            (r.name.EndsWith("_DCEAF6") || r.name.EndsWith("_DFEAF2"))).ToArray();
        Require(clouds.Length==7 && clouds.Select(r=>r.sharedMaterial).Distinct().Count()==1,"cloud inventory");
        foreach(var bank in clouds)
        {
            var mf=bank.GetComponent<MeshFilter>();
            Require(mf && mf.sharedMesh!=null && bank.sharedMaterial &&
                bank.sharedMaterial.shader && bank.sharedMaterial.shader.name=="Kagami/Cloud" &&
                bank.shadowCastingMode==UnityEngine.Rendering.ShadowCastingMode.Off &&
                !bank.GetComponent<Collider>(),"cloud shader "+bank.name);
            var uv=mf.sharedMesh.uv;
            int width=bank.name.StartsWith("CloudBelt")?125:20;
            int height=width==125?37:55;
            Require(uv.Length==width*height,"cloud grid "+bank.name);
            string message="cloud UV "+bank.name;
            for(int j=0;j<uv.Length;j++)
                Require(Mathf.Abs(uv[j].x*(width-1)-j%width)<.0001f &&
                    Mathf.Abs(uv[j].y*(height-1)-j/width)<.0001f,message);
        }
        var atlas=All<KagamiAtlas>().Single();
        Require(atlas.log==log && atlas.pocket && !atlas.pocket.activeSelf && atlas.pointer && atlas.reading && atlas.guide,"personal map");
        var weather=All<KagamiClimate>().Single();
        Require(weather.drift && !weather.drift.activeSelf && weather.chart==atlas.pocket &&
            weather.flakes && weather.flakes==weather.drift.GetComponent<ParticleSystemRenderer>() &&
            weather.flakes.sharedMaterial && weather.flakes.sharedMaterial.shader &&
            weather.flakes.sharedMaterial.shader.name=="Kagami/Flurry" &&
            weather.drift.GetComponentsInChildren<Collider>(true).Length==0,"local flurries");
        var party=All<KagamiParty>().Single();
        Require(atlas.party==party && party.panel && party.panel.transform.parent==atlas.pocket.transform &&
            !party.panel.activeSelf && atlas.sheet==atlas.pocket.GetComponent<MeshRenderer>() && atlas.sheet.enabled &&
            atlas.partyHint && atlas.partyHint.transform.parent==atlas.pocket.transform,"relief controls");
        Require(party.pins.Length==128 && party.pins.Distinct().Count()==128 && party.accents.Length==3 &&
            party.names.Length==3 && party.locations.Length==3 && party.stations.SequenceEqual(log.stations),"relief capacity");
        var pivot=party.focus.parent;
        Require(pivot && pivot.parent==party.panel.transform && Vector3.Distance(pivot.localScale,Vector3.one*.00005f)<1e-9f,
            "relief scale");
        var marks=party.pins.Concat(party.accents).Concat(new[]{party.focus,party.self}).ToArray();
        Require(marks.Distinct().Count()==133 && marks.All(t=>t && t.parent==pivot && !t.gameObject.activeSelf &&
            t.GetComponent<MeshFilter>().sharedMesh.name=="Party mark" &&
            t.GetComponent<MeshRenderer>().sharedMaterial.shader.name=="Kagami/Relief"),"relief marker bindings");
        var captions=party.names.Concat(party.locations).Concat(new[]{party.title,party.detail});
        Require(captions.Distinct().Count()==8 && captions.All(t=>t && !t.richText && string.IsNullOrEmpty(t.text)),
            "relief label safety");
        var parts=pivot.GetComponentsInChildren<MeshFilter>(true);
        Require(parts.Length==135 && parts.Single(f=>f.name=="Relief").sharedMesh.vertices.Length==59*227 &&
            parts.Single(f=>f.name=="Itinerary").sharedMesh.vertices.Length==5362,"relief geometry");
        Require(atlas.descent && atlas.descent!=atlas.guide &&
            atlas.descent.transform.parent==atlas.pocket.transform && atlas.guide.transform.parent==atlas.pocket.transform &&
            Mathf.Abs(atlas.descent.transform.localPosition.y-atlas.guide.transform.localPosition.y+.062f)<.001f &&
            atlas.pocket.GetComponentsInChildren<Collider>(true).Length==0,"downhill reading");
        Require(atlas.forkBand && atlas.forkLabel && atlas.forkLabel.transform.parent==atlas.forkBand.transform &&
            atlas.forkBand.transform.parent==atlas.pocket.transform &&
            Vector3.Distance(atlas.forkBand.transform.localPosition,new Vector3(0,.302f,0))<.0001f &&
            atlas.forkBand.GetComponentsInChildren<MeshRenderer>(true).Length==2,"fork reading");
        Require(atlas.bearing && atlas.bearing.parent==atlas.pocket.transform &&
            atlas.bearing.childCount==4 && atlas.bearing.GetComponentsInChildren<Collider>(true).Length==0 &&
            atlas.bearing.GetComponentsInChildren<MeshRenderer>(true).Length==4,"chart heading");
        Require(atlas.course.Length==2681 && atlas.sideRemaining.Length==280 && atlas.sideCP.SequenceEqual(new[]{11,14,25,17,19}),"course samples");
        for(int i=0;i<33;i++)
            Require(Vector3.Distance(atlas.course[75*i]+Vector3.up*.12f,log.stations[i].position)<.01f,"chart registration "+i);
        // Match the coarse test in KagamiAtlas.Match. No segment in
        // a rejected block may approach within the 6 m guidance range.
        for(int trail=-1;trail<5;trail++)
        {
            int begin=trail<0?0:2401+56*trail;
            int end=begin+(trail<0?2400:55);
            float radius=trail<0?31f:39f;
            for(int first=begin;first<end;first+=5)
            {
                var centre=atlas.course[first+2];
                for(int j=first;j<=first+5;j++)
                {
                    Require((atlas.course[j]-centre).sqrMagnitude<radius*radius,"map block "+first);
                    if(j>first)Require((atlas.course[j]-atlas.course[j-1]).sqrMagnitude>1f,"short chart segment "+j);
                }
            }
        }
        Require(atlas.destination.Length==9 && atlas.warpKeys!=null && atlas.warpKeys.Length==9 && atlas.available.Length==9 && atlas.targetPins.Length==9,"map tables");
        for(int k=0;k<9;k++)
        {
            var key=atlas.warpKeys[k];
            Require(key && key.mode==9 && key.camp==k && key.atlas==atlas,"warp prompt target "+k);
            Require(atlas.destination[k] && atlas.available[k] && atlas.targetPins[k],"portal "+k);
            for(int m=7;m<=10;m++)
                Require(All<KagamiControl>().Count(b=>b.atlas==atlas && b.mode==m && b.camp==k)==1,"portal controls");
        }
        var link=All<KagamiSignal>().Single();
        Require(link.log==log && link.lamps.Length==9 && link.lamps.All(x=>x!=null) && link.distant.Length==9 &&
                link.distant.All(x=>x!=null) && link.chime && link.sight && link.receiver && link.summit,"signal");
        Require(link.keys!=null && link.keys.Length==4,"signal keys");
        for(int k=0;k<4;k++)
            Require(link.keys[k] && link.keys[k].mode==k && link.keys[k].signal==link &&
                All<KagamiControl>().Count(b=>b.mode==k)==1,"signal key "+k);
        foreach(var disc in new[]{link.test,link.departure,link.arrival,link.replyFlash})
            Require(disc && !disc.activeSelf && !disc.GetComponent<Collider>() &&
                    disc.GetComponent<MeshRenderer>().sharedMaterial.shader.name=="Kagami/Signal","signal disc");
        var lake=log.stations[0].position+Vector3.up*1.58f;
        var ridge=log.stations[32].TransformPoint(-22.24f,3.33f,-37.21f);
        var axis=(ridge-lake).normalized;
        Require(Mathf.Abs(Vector3.Distance(ridge,lake)-13055.594f)<.01f,"R3 optical range");
        foreach(var disc in new[]{link.departure,link.test})
            Require(Vector3.Distance(disc.transform.position,lake+axis*720)<.01f,"outgoing optical axis");
        foreach(var disc in new[]{link.arrival,link.replyFlash})
            Require(Vector3.Distance(disc.transform.position,ridge-axis*675)<.01f,"return optical axis");
        var hydro=All<KagamiHydro>().Single();
        Require(hydro.rotor.childCount>0 && hydro.lamps.Length==3 && hydro.meter && hydro.gate && hydro.needle,"turbine");
        var labs=All<KagamiInstrument>().OrderBy(x=>x.checkpoint).ToArray();
        Require(labs.Length==6,"intermediate exhibits");
        Require(labs[4].pathLamp && labs[4].direct && labs[4].relay && labs[4].tone,"radio visual and audio paths");
        for(int i=0;i<6;i++)Require(labs[i].checkpoint==8+i*4 && labs[i].actuator && labs[i].display,"lab "+i);
        Require(All<KagamiSound>().Single().beds.All(x=>x.clip),"sound clips");
        var floors=All<MeshCollider>().Where(x=>x.name.StartsWith("Deck_")).OrderBy(x=>x.name).ToArray();
        Require(floors.Length==32,"deck count");
        Require(log.landings.Length==4 && log.landings.All(t=>t!=null),"four dismounts");
        for(int n=0;n<4;n++)
        {
            var button=All<KagamiControl>().Single(t=>t.mode==11+n);
            Require(button.crossing==log,"ladder reference");
        }
        Require(log.foothold && log.rungOrigin && log.rungDisplay && !log.foothold.gameObject.activeSelf,"stowed foothold");
        var plate=All<BoxCollider>().Single(s=>s.name=="Foot plate");
        Require(plate.transform.parent==log.foothold && plate.enabled && !plate.isTrigger &&
            Vector3.Distance(plate.transform.localScale,new Vector3(1.32f,.07f,1.32f))<.0001f,"foot plate");
        foreach(int mode in new[]{15,16})
            Require(All<KagamiControl>().Single(t=>t.mode==mode).crossing==log,"step access");
        Require(All<MeshCollider>().Count(x=>x.name.StartsWith("Pass") && x.enabled && !x.convex)==4,"climb approaches");
        Require(All<BoxCollider>().Count(x=>x.name=="Ice crossing" && x.enabled && !x.isTrigger)==1,"rung support");
        foreach(string trail in new[]{"11","14","25"})
        {
            var fork=All<MeshCollider>().Single(x=>x.name.StartsWith("Byway"+trail+"_"));
            Require(fork.sharedMesh!=null && !fork.convex && fork.sharedMesh.vertices.Length==442,"fork "+trail);
        }
        foreach(var deck in All<MeshCollider>())
        {
            var mesh=deck.sharedMesh;
            if(!(mesh.name.StartsWith("Deck_") || mesh.name.StartsWith("Byway") || mesh.name.StartsWith("Pass")))continue;
            var mat=deck.GetComponent<MeshRenderer>().sharedMaterial;
            Require(mat.shader.name=="Kagami/Landscape" && mat.IsKeywordEnabled("KAGAMI_PATH"),"trail material");
            Require(deck.GetComponent<MeshFilter>().sharedMesh==mesh,"trail renderer and walking surface");
            var uv=mesh.uv;
            Require(uv.Length==mesh.vertices.Length && uv.Length%2==0,"trail coordinates");
            for(int i=0;i<uv.Length;i+=2)
                Require(uv[i].x==-1f && uv[i+1].x==1f && uv[i].y>=.13f && uv[i].y<=1.00001f &&
                        uv[i].y==uv[i+1].y,"trail profile "+mesh.name);
        }
        CheckTargets(log,floors);
        var covers=log.stations.Concat(log.landings).ToArray();
        Require(covers.Length==37 && weather.shelter!=null && weather.shelter.Length==covers.Length,"shelters");
        for(int i=0;i<covers.Length;i++)
            Require(Vector3.Distance(weather.shelter[i],covers[i].position)<.001f,"shelter "+i);
    }

    // Reconstruct the arrival from the end edge of the actual collider.
    // Checking a gate against its own parent cannot detect a shared yaw error.
    static void CheckTargets(KagamiLog log,MeshCollider[] floors)
    {
        var paths=All<MeshCollider>().Where(x=>x.name.StartsWith("Pass")).ToArray();
        for(int k=0;k<37;k++)
        {
            bool cp=k<33;
            int j=k-33;
            string key=cp?"Deck_"+Math.Min(k,31).ToString("00"):(j<2?"Pass17":"Pass19")+(j%2==0?"A":"B");
            var floor=cp?floors[Math.Min(k,31)]:paths.Single(p=>p.name.StartsWith(key+"_"));
            Transform marker=cp?log.stations[k]:log.landings[j];
            Require(floor.name.StartsWith(key) && floor.enabled && !floor.isTrigger &&
                !floor.convex && floor.gameObject.activeInHierarchy,"arrival surface "+k);
            var vertices=floor.sharedMesh.vertices;
            int start=cp?(k==32?vertices.Length-2:0):(j%2==0?vertices.Length-2:0);
            var a=floor.transform.TransformPoint(vertices[start]);
            var b=floor.transform.TransformPoint(vertices[start+1]);
            var along=Vector3.Cross((b-a).normalized,Vector3.up);
            if(!cp)along=along*(j<2?-1f:1f)*(j%2==0?-1f:1f);
            Vector3 target=(a+b)*.5f+Vector3.up*.12f+along*(cp?0:2.71f);
            Require(marker.gameObject.activeInHierarchy && Vector3.Distance(target,marker.position)<.004f,
                "arrival datum "+k);
            Require(Vector3.Dot(marker.forward,along)>.99998f,"arrival bearing "+k);
        }
    }

    // The actual Unity command deliberately tests the first physical hit.
    // A level, non-trigger support 12 cm below each teleport is mandatory.
    static int ArrivalProbes(KagamiLog log)
    {
        int count=0;
        foreach(var marker in log.stations.Concat(log.landings))
        {
            bool pass=marker.name.StartsWith("Dismount ");
            foreach(float x in new[]{-.32f,0f,.32f})
            foreach(float z in new[]{-.32f,0f,.32f})
            {
                var origin=marker.TransformPoint(x,.45f,z);
                RaycastHit hit;
                Require(Physics.Raycast(origin,Vector3.down,out hit,1f,~0,QueryTriggerInteraction.Ignore),
                    "arrival unsupported "+marker.name);
                var name=hit.collider.name;
                bool expected=pass?name.StartsWith(marker.name.Substring(9)+"_"):
                    (name.StartsWith("Deck_") || (name=="Apron" && (marker==log.stations[0] || marker==log.stations[32])));
                Require(expected && hit.normal.y>.999f && Mathf.Abs(marker.position.y-.12f-hit.point.y)<.005f,
                    "arrival support "+marker.name+" at "+origin);
                Require(!Physics.CheckCapsule(hit.point+.40f*Vector3.up,hit.point+1.60f*Vector3.up,.32f,~0,QueryTriggerInteraction.Ignore),
                    "arrival blocked "+marker.name+" at "+origin);
                count++;
            }
        }
        Require(count==333,"arrival probes");
        return count;
    }

    // Follow all optional paths on the generated MeshColliders. The cliff lip
    // deliberately contains a guard and a wall. Stop before that final metre
    // on each side and verify the two actual dismounts separately in Verify().
    static int SidePaths()
    {
        var paths=All<MeshCollider>().Where(x=>x.name.StartsWith("Byway") || x.name.StartsWith("Pass")).ToArray();
        Require(paths.Length==7,"side paths");
        int count=0;
        foreach(var floor in paths)
        {
            Require(floor.enabled && floor.gameObject.activeInHierarchy && !floor.isTrigger && !floor.convex,"path disabled "+floor.name);
            var v=floor.sharedMesh.vertices;
            int rows=v.Length/2;
            bool bottom=floor.name.StartsWith("Pass19A_"),top=floor.name.StartsWith("Pass19B_");
            Require(rows==(floor.name.StartsWith("Pass17")?109:bottom||top?111:221),"path topology "+floor.name);
            for(int k=0;k<rows-1;k++)
            {
                Vector3 a=floor.transform.TransformPoint((v[2*k]+v[2*k+1])*.5f);
                Vector3 b=floor.transform.TransformPoint((v[2*k+2]+v[2*k+3])*.5f);
                int steps=Mathf.CeilToInt(Vector3.Distance(a,b)*4);
                for(int n=0;n<steps;n++)
                {
                    Vector3 p=Vector3.Lerp(a,b,(n+.5f)/steps);
                    RaycastHit hit;
                    Require(floor.Raycast(new Ray(p+Vector3.up,Vector3.down),out hit,2f) &&
                            hit.normal.y>.91f && Mathf.Abs(hit.point.y-p.y)<.14f,"side path floor "+floor.name+" row "+k);
                    if ((bottom && k==rows-2 && Vector3.Distance(b,p)<1f) ||
                        (top && k==0 && Vector3.Distance(a,p)<1f)) continue;
                    Require(!Physics.CheckCapsule(hit.point+.4f*Vector3.up,hit.point+1.6f*Vector3.up,.32f,~0,
                            QueryTriggerInteraction.Ignore),"side path clearance "+floor.name+" row "+k);
                    count++;
                }
            }
        }
        var crossing=All<BoxCollider>().Single(x=>x.name=="Ice crossing");
        for(int i=0;i<93;i++)
        {
            Vector3 sample=crossing.transform.TransformPoint(0,.067f,(i-46)*.1f);
            RaycastHit hit;
            Require(crossing.Raycast(new Ray(sample+Vector3.up,Vector3.down),out hit,1.1f) &&
                    Mathf.Abs(hit.point.y-sample.y)<.005f,"ladder support "+i);
            Require(!Physics.CheckCapsule(hit.point+.4f*Vector3.up,hit.point+1.6f*Vector3.up,.32f,~0,
                    QueryTriggerInteraction.Ignore),"ladder corridor "+i);
            count++;
        }
        return count;
    }

    [MenuItem("Tools/Kagami/Verify generated trail")]
    public static void Verify()
    {
        CheckBindings();
        var log=All<KagamiLog>().Single();
        var link=All<KagamiSignal>().Single();
        var hydro=All<KagamiHydro>().Single();
        var labs=All<KagamiInstrument>();
        var floors=All<MeshCollider>().Where(x=>x.name.StartsWith("Deck_")).OrderBy(x=>x.name).ToArray();
        Physics.SyncTransforms();
        int terrainProbes=KagamiTerrain.Probe();
        int arrivals=ArrivalProbes(log);
        Vector3 left=Vector3.zero,right=Vector3.zero;
        int hits=0,clearance=0;
        for(int j=0;j<32;j++)
        {
            var floor=floors[j];
            Require(floor.enabled && floor.gameObject.activeInHierarchy && !floor.isTrigger && !floor.convex,"floor disabled "+j);
            Vector3[] v=floor.sharedMesh.vertices;
            Require(v.Length==602 && floor.sharedMesh.triangles.Length==1800,"topology "+j);
            if(j!=0) Require(Exact(left,v[0]) && Exact(right,v[1]),"seam "+j);
            left=v[600];right=v[601];
            for(int k=0;k<300;k++)
            {
                Vector3 a=(v[k*2]+v[k*2+1])*.5f;
                Vector3 b=(v[k*2+2]+v[k*2+3])*.5f;
                for(int n=0;n<10;n++)
                {
                    Vector3 pt=floor.transform.TransformPoint(Vector3.Lerp(a,b,(n+.5f)*.1f));
                    RaycastHit hit;
                    if(!floor.Raycast(new Ray(pt+Vector3.up,Vector3.down),out hit,2f) || hit.normal.y<.91f || Mathf.Abs(pt.y-hit.point.y)>.12f)
                        throw new InvalidDataException("Deck ray at CP"+j+" + "+(k*2.5f+n*.25f)+" m");
                    if(k<11 || k>=289)
                    {
                        var across=(v[k*2+1]-v[k*2]).normalized;
                        foreach(float side in new[]{-.95f,0f,.95f})
                        {
                            var q=hit.point+side*across;
                            if(Physics.CheckCapsule(q+.44f*Vector3.up,q+1.60f*Vector3.up,.32f,~0,QueryTriggerInteraction.Ignore))
                                throw new InvalidDataException("Station clearance CP"+j+" at "+q);
                            clearance++;
                        }
                    }
                    hits++;
                }
            }
        }
        int paths=SidePaths(), controlRays=0;
        var actions=All<KagamiControl>().Cast<Component>().Concat(labs.Cast<Component>())
            .Concat(new Component[]{log,hydro,link,All<KagamiSound>().Single()}).ToArray();
        Require(actions.Length==75,"interactables");
        foreach(var action in actions)
        {
            var button=action.GetComponent<BoxCollider>();
            Require(button && button.enabled && !button.isTrigger,"interact collider "+action.name);
            var p=button.bounds.center;
            var observer=p+(action==link?1.26f:-1.26f)*action.transform.forward;
            RaycastHit support;
            Require(Physics.Raycast(observer+Vector3.up,Vector3.down,out support,4f,~0,QueryTriggerInteraction.Ignore),
                    "approach floor "+action.name);
            var q=support.point;
            Require(support.collider.name.StartsWith("Deck_") || support.collider.name=="Apron" ||
                    support.collider.name=="Spur C" || support.collider.name.StartsWith("Pass"),"wrong approach floor "+action.name);
            Require(!Physics.CheckCapsule(q+.4f*Vector3.up,q+1.6f*Vector3.up,.32f,~0,QueryTriggerInteraction.Ignore),
                    "approach blocked "+action.name);
            foreach(float height in new[]{1.1f,1.65f})
            {
                var eye=q+Vector3.up*height;
                RaycastHit hit;
                Require(Physics.Raycast(eye,p-eye,out hit,1.9f,~0,QueryTriggerInteraction.Ignore) &&
                        hit.collider==button,"control not first collider "+action.name+" height "+height);
                controlRays++;
            }
        }
        foreach(var marker in log.landings)
        {
            RaycastHit floor;
            Require(Physics.Raycast(marker.position+Vector3.up,Vector3.down,out floor,1.2f,~0,QueryTriggerInteraction.Ignore) &&
                floor.collider.name.StartsWith("Pass"),"unsupported dismount");
            Require(!Physics.CheckCapsule(floor.point+Vector3.up*.4f,floor.point+Vector3.up*1.60f,.32f,~0,QueryTriggerInteraction.Ignore),
                "blocked dismount");
        }
        // Test the free shaft while the removable plate is stowed.
        for(int i=0;i<24;i++)
        {
            var foot=log.rungOrigin.position+Vector3.up*(.1815f+.30f*i);
            Require(!Physics.CheckCapsule(foot+.32f*Vector3.up,foot+1.68f*Vector3.up,.32f,~0,QueryTriggerInteraction.Ignore),"step "+i);
        }
        var decks=All<BoxCollider>().Where(b=>b.name.StartsWith("Spur ") || b.name=="Apron").ToArray();
        Require(decks.Length==5 && decks.All(b=>b.enabled && b.gameObject.activeInHierarchy && !b.isTrigger),"walkway support");
        var cp=log.stations[32];
        int spurHits=0;
        foreach(float lateral in new[]{-.85f,0f,.85f})
        {
            var elbow=new Vector3(-22+lateral,-.12f,2.2f+lateral);
            // Steer around the stone summit marker before entering the spur.
            var legs=new[]{
                new Vector3(lateral,-.12f,.1f),new Vector3(lateral,-.12f,5.35f+lateral),
                new Vector3(-11.6f+lateral,-.12f,5.35f+lateral),
                new Vector3(-11.6f+lateral,-.12f,elbow.z),elbow,new Vector3(elbow.x,-.12f,-37.1f)
            };
            for(int j=1;j<legs.Length;j++)
            {
                int n=Mathf.CeilToInt(Vector3.Distance(legs[j-1],legs[j])/.1f);
                for(int k=0;k<=n;k++)
                {
                    Vector3 p=cp.TransformPoint(Vector3.Lerp(legs[j-1],legs[j],k/(float)n));
                    bool support=false;
                    foreach(var floor in decks)
                    {
                        RaycastHit hit;
                        if(floor.Raycast(new Ray(p+Vector3.up,Vector3.down),out hit,1.1f) && Mathf.Abs(p.y-hit.point.y)<.005f)
                        { support=true;break; }
                    }
                    Require(support,"missing lookout floor at "+p);
                    Require(!Physics.CheckCapsule(p+Vector3.up*.4f,p+Vector3.up*1.6f,.32f,~0,QueryTriggerInteraction.Ignore),
                            "lookout clearance at "+p);
                    spurHits++;
                }
            }
        }
        Debug.Log("Kagami geometry pass: "+terrainProbes+" terrain rays, "+arrivals+" arrival probes, "+clearance+" clearance checks, "+controlRays+" interaction rays, "+paths+" side path checks, "+spurHits+" lookout rays, "+hits+" PhysX rays, 31 seams, 33 gates, 9 exhibits. Test the player and networking in Build & Test.");
    }

    public static void GenerateAndVerify()
    {
        if(!Application.isBatchMode) throw new InvalidOperationException("Use Tools/Kagami in interactive mode");
        KagamiLayout.Create();
        Verify();
    }
}
