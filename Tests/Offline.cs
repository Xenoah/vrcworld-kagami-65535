using TMPro;
// Offline stand-ins only. Never copy this directory under Unity Assets.
// The tested implementations are the actual C# files in Unity/Assets/Kagami.
using System;
using System.Reflection;
using System.Linq;
using UnityEngine;
using VRC.SDKBase;
using VRC.SDK3.Persistence;

namespace TMPro
{
    #if LAYOUT
    public class TMP_FontAsset:UnityEngine.Object { public Material material=new Material(Shader.Find("TextMeshPro/Distance Field")); }
    public class TMP_Settings:UnityEngine.Object
    {
        public static TMP_FontAsset defaultFontAsset=new TMP_FontAsset();
    }
    public enum TextAlignmentOptions {Center}
    public class TextMeshPro:TMP_Text {}
    public class TMP_Text:UnityEngine.Component
    {
        public bool richText=true,parseCtrlCharacters=true,isOrthographic,enableWordWrapping;
        public TMP_FontAsset font;
        public TextAlignmentOptions alignment;
        public class Frame {public Vector2 sizeDelta;}
        public Frame rectTransform=new Frame();
    #else
    public class TMP_Text
    {
    #endif
        public float fontSize;
        public string text;
    }
}
namespace UnityEngine
{
    public enum Space { Self }
    public enum KeyCode { J,K,L,P,N,B }
    public static class Input { public static bool pressed,step,back,party,next,page; public static bool GetKeyDown(KeyCode code){return code==KeyCode.J?pressed:code==KeyCode.K?step:code==KeyCode.L?back:code==KeyCode.P?party:code==KeyCode.N?next:page;} }
    public struct Vector2 { public float x,y; public Vector2(float u,float v){x=u;y=v;} }
    #if !LAYOUT
    public class GameObject { public Transform transform=new Transform(); public bool active; public bool activeSelf {get{return active;}} public int switches; public void SetActive(bool value){active=value;switches++;} }
    public class Material
    {
        public float visibility;
        public void SetFloat(string key,float value)
        {
            if(key!="_Visibility" || value<=0 || value>1) throw new Exception("flurry opacity");
            visibility=value;
        }
    }
    public class Renderer { public Material material=new Material(); }
    public class MeshRenderer:Renderer {public bool enabled;}
    public class AudioClip {}
    public class AudioSource
    {
        public float volume;
        public bool isPlaying;
        public void Stop(){isPlaying=false;}
        public void Play(){ isPlaying=true; }
        public void PlayOneShot(AudioClip clip){}
    }

    public class Transform
    {
        public GameObject gameObject;
        public Quaternion rotation,localRotation;
        public Vector3 position,localPosition,localScale;
        public void Rotate(float x,float y,float z,Space s){}
    }
    #endif
    public partial struct Vector3
    {
        public float x,y,z;
        #if !LAYOUT
        public static float Dot(Vector3 a,Vector3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
        public static Vector3 operator *(Vector3 p,float n){return new Vector3(p.x*n,p.y*n,p.z*n);}
        public static Vector3 zero=new Vector3(),forward=new Vector3(0,0,1);
        #endif
        public Vector3(float a,float b,float c){x=a;y=b;z=c;}
        public static Vector3 operator +(Vector3 a,Vector3 b){return new Vector3(a.x+b.x,a.y+b.y,a.z+b.z);}
        public static Vector3 operator -(Vector3 a,Vector3 b){return new Vector3(a.x-b.x,a.y-b.y,a.z-b.z);}
        public static float Distance(Vector3 a,Vector3 b){return (float)Math.Sqrt((a-b).sqrMagnitude);}
        public float sqrMagnitude {get{return x*x+y*y+z*z;}}
    }
    #if !LAYOUT
    public struct Quaternion {
        public static Quaternion LookRotation(Vector3 v){return new Quaternion();}
        public static Quaternion LookRotation(Vector3 v,Vector3 up){return new Quaternion();}
        public static Vector3 operator *(Quaternion q,Vector3 v){return v;}
        public static Quaternion Euler(float x,float y,float z){return new Quaternion();} }
    #endif
    public static class Time { public static float deltaTime=.01f,time; }
    public static class Mathf
    {
        public static float Abs(float x){return Math.Abs(x);}
        public static int CeilToInt(float x){return (int)Math.Ceiling(x);}
        public static float Min(float a,float b){return Math.Min(a,b);}
        public static float Clamp01(float a){return Math.Min(1f,Math.Max(0f,a));}
        public static float InverseLerp(float a,float b,float x){return Clamp01((x-a)/(b-a));}
        public static int Max(int a,int b){return Math.Max(a,b);}
        public static int Min(int a,int b){return Math.Min(a,b);}
        public static int RoundToInt(float a){return (int)Math.Round(a);}
        public static int FloorToInt(float a){return (int)Math.Floor(a);}
        public static float MoveTowards(float a,float b,float step){return a+Math.Sign(b-a)*Math.Min(Math.Abs(b-a),step);}
    }
}
namespace VRC.SDKBase
{
    public static class Utilities { public static bool IsValid(object o){return o!=null;} }
    public class VRCPlayerApi
    {
        public int playerId;
        public string displayName;
        public static VRCPlayerApi[] people=new VRCPlayerApi[0];
        public static int queries,samples;
        public static int GetPlayerCount(){queries++;return people.Length;}
        public static VRCPlayerApi[] GetPlayers(VRCPlayerApi[] result)
        {
            samples++;
            Array.Copy(people,result,people.Length);
            return result;
        }
        public bool isLocal,grounded; public Vector3 pos; public int warps; public Quaternion facing;
        public bool headset;
        public float jumpImpulse;
        public int jumpWrites;
        public float GetJumpImpulse(){return jumpImpulse;}
        public void SetJumpImpulse(float value)
        {
            if(!isLocal)throw new Exception("non-local jump write");
            jumpImpulse=value;jumpWrites++;
        }
        public Vector3 velocity;
        public void SetVelocity(Vector3 value){velocity=value;}
        public bool IsUserInVR(){return headset;}
        public enum TrackingDataType {Head}
        public struct TrackingData {public Vector3 position;public Quaternion rotation;}
        public Quaternion GetRotation(){return facing;}
        public bool independentHead;
        public Quaternion trackedHead;
        public TrackingData GetTrackingData(TrackingDataType type){return new TrackingData{position=pos+new Vector3(0,1.60f,0),rotation=independentHead?trackedHead:facing};}
        public bool IsPlayerGrounded(){return grounded;}
        public Vector3 GetPosition(){return pos;}
        public void TeleportTo(Vector3 dest,Quaternion q){pos=dest;facing=q;warps++;}
    }
    public static class Networking
    {
        public static VRCPlayerApi LocalPlayer=new VRCPlayerApi{isLocal=true};
        public static double now;
        public static bool owner=true;
        public static bool IsOwner(GameObject go){return owner;}
        public static double GetServerTimeInSeconds(){return now;}
    }
}
namespace VRC.SDK3.Persistence
{
    public static class PlayerData
    {
        public static int saved,reads,writes;
        public static bool available=true;
        public static bool TryGetInt(VRCPlayerApi p,string key,out int value){if(key!="kagami_route3_6553p5_highest")throw new Exception("wrong progress key");reads++;value=saved;return available;}
        public static void SetInt(string key,int value){if(key!="kagami_route3_6553p5_highest")throw new Exception("wrong progress key");saved=value;writes++;}
    }
}
namespace VRC.SDK3.UdonNetworkCalling
{
    public class NetworkCallableAttribute:Attribute {public NetworkCallableAttribute(int maxEventsPerSecond=5){}}
}
namespace VRC.Udon.Common {
    public enum HandType {LEFT,RIGHT}
    public struct UdonInputEventArgs {public HandType handType;}
}
namespace VRC.Udon.Common.Interfaces { public enum NetworkEventTarget {Owner} }
namespace UdonSharp
{
    public enum BehaviourSyncMode {None,Manual}
    public class UdonBehaviourSyncModeAttribute:Attribute {public UdonBehaviourSyncModeAttribute(BehaviourSyncMode mode){}}
    public class UdonSyncedAttribute:Attribute {}
    public class UdonSharpBehaviour
    #if LAYOUT
        : Component
    #endif
    {
        #if !LAYOUT
        public Transform transform=new Transform();
        public GameObject gameObject=new GameObject();
        #endif
        public string InteractionText {get;set;}
        public virtual void OnPlayerJoined(VRCPlayerApi p){}
        public virtual void OnPlayerLeft(VRCPlayerApi p){}
        public virtual void OnPlayerRestored(VRCPlayerApi p){}
        public virtual void OnPlayerRespawn(VRCPlayerApi p){}
        public virtual void OnPlayerTriggerEnter(VRCPlayerApi p){}
        public virtual void OnDeserialization(){}
        public virtual void InputGrab(bool pressed,VRC.Udon.Common.UdonInputEventArgs args){}
        public virtual void Interact(){}
        public int serializations;
        public void RequestSerialization(){serializations++;}
        public int samples;
        public void SendCustomEventDelayedSeconds(string name,float delay)
        {
            if(name=="_Sample" && delay==.1f) samples++;
        }
        public void SendCustomNetworkEvent(VRC.Udon.Common.Interfaces.NetworkEventTarget target,string name)
        { GetType().GetMethod(name).Invoke(this,null); }
        public static bool hold;
        public static int heldCount;
        public static string heldMethod;
        public static int heldSequence;
        public void SendCustomNetworkEvent(VRC.Udon.Common.Interfaces.NetworkEventTarget target,string name,object arg)
        {
            if (target!=VRC.Udon.Common.Interfaces.NetworkEventTarget.Owner || !(arg is int)) throw new Exception("owner and sequence required");
            if (hold) {heldCount++;heldMethod=name;heldSequence=(int)arg;return;}
            GetType().GetMethod(name).Invoke(this,new object[]{arg});
        }
    }
}

 #if !LAYOUT
public class Offline
{
    static int checks;
    static void Check(bool truth,string title){if(!truth) throw new Exception(title);checks++;}
    static GameObject[] Lights(int n){return Enumerable.Range(0,n).Select(i=>new GameObject()).ToArray();}
    static KagamiSignal Link()
    {
        var link=new KagamiSignal{lamps=Lights(9),distant=Lights(9),departure=new GameObject(),arrival=new GameObject(),replyFlash=new GameObject(),summit=new TMP_Text(),receiver=new TMP_Text(),ack=new GameObject(),sight=new Transform(),test=new GameObject()};
        link.keys=Enumerable.Range(0,4).Select(i=>new KagamiControl{signal=link,mode=i}).ToArray();
        return link;
    }
    static void Transfer(object from,object to)
    {
        foreach(var f in from.GetType().GetFields(BindingFlags.Instance|BindingFlags.NonPublic))
            if (f.GetCustomAttributes(typeof(UdonSharp.UdonSyncedAttribute),false).Length!=0) f.SetValue(to,f.GetValue(from));
    }

    static void StartLink(KagamiSignal link)
    {
        const BindingFlags flags=BindingFlags.Instance|BindingFlags.NonPublic;
        typeof(KagamiSignal).GetMethod("Start",flags).Invoke(link,null);
        foreach(var key in link.keys) typeof(KagamiControl).GetMethod("Start",flags).Invoke(key,null);
    }

    static void LightSequence()
    {
        int late=0,ticks=0,toggles=0;
        var demo=Link();StartLink(demo);demo._Test();demo.keys[3].Interact();
        Check(demo.test.active && demo.keys[3].InteractionText.Contains("試験") &&
            !demo.ack.active && demo.serializations==0,"alignment test is local");
        demo._TestOff();
        Check(!demo.test.active && demo.keys[3].InteractionText.Contains("受信待ち"),"wait for real light");
        foreach(double clock in new[]{.013,200.0,1700000000.001})
        foreach(int replyAt in new[]{-1,6399,6400,8800,14999,15000})
        {
            Networking.now=clock; Networking.owner=true;
            var sender=Link();StartLink(sender);sender._Assist();sender.Transmit(0);
            var visitor=Link();StartLink(visitor);visitor._Test();
            var outputs=visitor.lamps.Concat(visitor.distant).Concat(new[]{visitor.departure,visitor.arrival,visitor.replyFlash,visitor.ack}).ToArray();
            bool manual=false;
            var instants=Enumerable.Range(0,151).Select(i=>i*100).Concat(new[]{6399,6401,8799,8801,14999}).OrderBy(i=>i);
            foreach(int ms in instants)
            {
                Networking.now=clock+ms/1000.0;
                if (ms==replyAt)
                {
                    sender.keys[3].Interact();
                    manual=ms>=6400 && ms<15000;
                }
                Check(sender.serializations==(manual?2:1),"exact owner interval");
                Networking.owner=false;
                Transfer(sender,visitor);visitor.OnDeserialization();
                int queued=visitor.samples,flips=outputs.Sum(l=>l.switches);
                visitor.OnDeserialization();visitor._TestOff();
                Check(visitor.samples==queued && outputs.Sum(l=>l.switches)==flips,"repeat delivery is idempotent");
                Check(queued==1,"one pending tick during repeated snapshots");
                // Alternate Start before/after first packet at every time sample.
                var join=Link();
                if(late%2==0)StartLink(join);
                Transfer(sender,join);join.OnDeserialization();
                if(late%2!=0)StartLink(join);
                late++;
                Check(join.samples==(ms<15000?1:0),"one timer or expired snapshot");
                foreach(var p in new[]{visitor,join})
                {
                    bool live=ms<15000,blue=manual && live;
                    for(int lamp=0;lamp<9;lamp++)
                    {
                        bool lit=ms>=800*lamp && ms<800*lamp+2400;
                        Check(p.lamps[lamp].active==lit && p.distant[lamp].active==lit,"relay timing");
                    }
                    Check(!p.test.active && p.departure.active==(ms<2400) &&
                        p.arrival.active==(!blue && ms>=6400 && ms<8800) &&
                        p.replyFlash.active==blue && p.ack.active==blue,"paired signal state");
                    string open=!live?"受光器を開く":blue?"手動返信済み":ms<6400?"信号を待":"山頂へ手動返信";
                    string send=!live?"照準を調整":blue?"青点灯":ms<6400?"送信中":ms<8800?"鏡湖に到着":"自動受信";
                    Check(p.keys[3].InteractionText.Contains(open) && p.InteractionText.Contains(send),"endpoints "+ms+" "+send);
                    Check(p.keys.Take(3).All(k=>k.InteractionText.Contains("通信終了後")==live),"reticle lockout prompts");
                    ticks++;
                }
                Networking.owner=true;
            }
            int switches=outputs.Sum(l=>l.switches);
            Check(switches==(manual?44:40)-(replyAt==6400?2:0),"only transitions touch GameObjects");
            toggles+=switches;
        }
        Console.WriteLine("PASS "+late+" late starts, "+ticks+" paired light and key samples, "+toggles+" output transitions across 18 rounds.");
    }

    static void DelayedSignal(KagamiLog summitVisit)
    {
        // A deterministic owner queue. Transfer copies only the annotated fields.
        // This deliberately changes owner and reorders selected requests.
        var owner=Link();var summit=Link();var receiver=Link();
        summit.log=summitVisit;
        Networking.now=200;Networking.owner=false;
        UdonSharp.UdonSharpBehaviour.hold=true;
        summit._Assist();summit.Interact();
        var first=UdonSharp.UdonSharpBehaviour.heldSequence;
        Check(UdonSharp.UdonSharpBehaviour.heldCount==1 &&
            UdonSharp.UdonSharpBehaviour.heldMethod=="Transmit" && first==0,"initial packet binds previous round");
        Networking.owner=true;owner.Transmit(first);owner.Transmit(first);
        Check(owner.serializations==1,"owner deduplicates concurrent sends");
        Transfer(owner,receiver);Transfer(owner,summit);Networking.owner=false;
        receiver.OnDeserialization();summit.OnDeserialization();
        summit._Assist();summit._Vertical();summit._Horizontal();
        Check(summit.summit.text=="TRANSMITTING","reticle does not cover active readout");
        Networking.now=206.399;receiver._Receive();
        Check(UdonSharp.UdonSharpBehaviour.heldCount==1,"no acknowledgement before arrival");
        Networking.now=206.401;receiver._Receive();
        int holdReply=UdonSharp.UdonSharpBehaviour.heldSequence;
        Check(UdonSharp.UdonSharpBehaviour.heldMethod=="Acknowledge" && holdReply==1,"return round encoded");
        Networking.owner=true;Networking.now=215;owner._Sample();owner.Acknowledge(holdReply);
        Check(owner.serializations==1 && !owner.replyFlash.active,"exact timeout");
        var successor=Link();Transfer(owner,successor);successor.OnDeserialization();
        successor.Transmit(first);
        Check(successor.serializations==0,"delayed transmit cannot start round two");
        successor.Transmit(holdReply);
        Networking.now=225;successor._Sample();
        successor.Acknowledge(holdReply);successor._Sample();
        Check(successor.serializations==1 && successor.summit.text.Contains("AUTO") &&
              !successor.ack.active && !successor.replyFlash.active,"old reply cannot turn a later round blue");
        var joined=Link();Transfer(successor,joined);joined.OnDeserialization();
        Check(!joined.ack.active && !joined.replyFlash.active && joined.summit.text.Contains("AUTO"),"late join without reply");
        Networking.owner=false;Transfer(successor,receiver);receiver.OnDeserialization();receiver._Sample();
        receiver._Receive();
        int current=UdonSharp.UdonSharpBehaviour.heldSequence;
        Check(current==2 && UdonSharp.UdonSharpBehaviour.heldCount==3,"current reply identifies round two");
        successor.Acknowledge(current);
        Check(successor.serializations==1,"only owner may accept reply");
        Networking.owner=true;successor.Acknowledge(current);successor.Acknowledge(current);
        successor._Sample();Transfer(successor,joined);joined.OnDeserialization();joined._Sample();
        Check(successor.serializations==2 && joined.ack.active && joined.replyFlash.active,"current reply propagates once");
        Networking.now=230;joined._Sample();
        Check(!joined.replyFlash.active && !joined.ack.active,"end of second round");
        UdonSharp.UdonSharpBehaviour.hold=false;
        Console.WriteLine("PASS two signal rounds with reordered requests, owner transfer, late join, duplicate reply and timeouts.");
    }

    static void JumpChecks()
    {
        var original=Networking.LocalPlayer;
        var start=typeof(KagamiLog).GetMethod("Start",BindingFlags.NonPublic|BindingFlags.Instance);
        foreach(bool vr in new[]{false,true})
        {
            var p=Networking.LocalPlayer=new VRCPlayerApi{isLocal=true,headset=vr,grounded=true};
            var visitor=new VRCPlayerApi();
            var log=new KagamiLog();
            start.Invoke(log,null);
            Check(p.jumpImpulse==3f && p.jumpWrites==1,"jump at spawn before persistence");
            log.OnPlayerJoined(p);
            log.OnPlayerJoined(visitor);
            log.OnPlayerRespawn(visitor);
            Check(p.jumpWrites==1 && visitor.jumpWrites==0,"local only, duplicate notification");
            p.grounded=false;p.pos.y=.45f;p.velocity=new Vector3(0,2,0);
            log.CheckFooting();
            Check(p.warps==0 && p.velocity.y==2 && p.jumpWrites==1,"airborne motion untouched");
            p.jumpImpulse=0;
            log.CheckFooting();
            Check(p.jumpImpulse==0,"do not continuously overwrite locomotion");
            log.OnPlayerRespawn(p);
            Check(p.jumpImpulse==3f && p.jumpWrites==2 && p.warps==0,"respawn restores jumping");
            p.jumpImpulse=4.25f;
            log.OnPlayerRespawn(p);
            start.Invoke(new KagamiLog(),null);
            Check(p.jumpImpulse==4.25f && p.jumpWrites==2,"preserve custom jump strength");
            var late=new KagamiLog();
            Networking.LocalPlayer=null;
            start.Invoke(late,null);
            late.OnPlayerJoined(visitor);
            Networking.LocalPlayer=p;p.jumpImpulse=0;
            late.CheckFooting();
            Check(p.jumpImpulse==3f && p.jumpWrites==3,"delayed local player");
            p.jumpImpulse=0;
            var joined=new KagamiLog();
            joined.OnPlayerJoined(p);
            Check(p.jumpImpulse==3f && p.jumpWrites==4,"local join before Start");
        }
        Networking.LocalPlayer=original;
        Console.WriteLine("PASS jump initialization on desktop and VR mocks, respawn, late local, custom impulse and remote isolation.");
    }

    static void Sightseeing()
    {
        var previous=Networking.LocalPlayer;
        var p=Networking.LocalPlayer=new VRCPlayerApi{isLocal=true,grounded=true};
        var cp=Enumerable.Range(0,33).Select(i=>new Transform{position=new Vector3(0,i*100,0)}).ToArray();
        int walks=0;
        for(int best=0;best<32;best++)
        {
            var log=new KagamiLog{stations=cp};
            PlayerData.saved=best;PlayerData.writes=0;
            log.OnPlayerRestored(p);
            Check(log._Travel(32),"unvisited summit");
            p.pos=cp[0].position;
            log.Reach(0); // stale trigger before the pose has been updated
            p.pos=cp[32].position;
            Time.time+=.5f;
            log.Reach(0); // stale trigger after a portal transfer
            log.Reach(32);log.Reach(32);
            var signal=Link();signal.log=log;signal._Assist();signal.Interact();
            Check(signal.serializations==0 && signal.summit.text.Contains("VISIT ONLY") &&
                signal.InteractionText.Contains("順番"),"a summit visit does not enable transmissions");
            Check(!log.AtSummit() && log._Highest()==best && PlayerData.writes==0,"no summit by travel");
            for(int i=31;i>best;i--)
            {
                p.pos=cp[i].position;p.grounded=true;
                log.Reach(i);log.CheckFooting();
                p.grounded=false;p.pos.y-=6.2f;
                log.CheckFooting();
                Check(Vector3.Distance(p.pos,cp[i].position)<.001f,"recover to an unearned gate");
                log.Reach(i);
                Check(log._Highest()==best && PlayerData.writes==0,"descending must not grant best+1");
                if(i%4==0)Check((log._Visits()&(1<<(i/4)))!=0,"passing an unearned camp");
                walks++;
            }
            p.pos=cp[best].position;log.Reach(best);
            p.pos=cp[best+1].position;log.Reach(best+1);
            Check(PlayerData.saved==best+1 && PlayerData.writes==1,"resume walking after descent");
            var fresh=new KagamiLog{stations=cp};
            p.pos=cp[0].position;fresh.OnPlayerRestored(p);
            Check(fresh._Visits()==0 && fresh._Highest()==best+1,"only the earned record survives rejoin");
            Check(fresh._Travel(32),"return to summit");
            fresh.OnPlayerRespawn(p);p.pos=cp[0].position;fresh.Interact();
            Check(p.pos.y==cp[best+1].position.y && PlayerData.writes==1,"resume ignores sightseeing");
        }
        PlayerData.saved=PlayerData.writes=PlayerData.reads=0;
        Networking.LocalPlayer=previous;
        Console.WriteLine("PASS 32 summit excursions, "+walks+" unearned downhill recoveries, gate re-entry, hiking, rejoin and resume.");
    }

    public static void Main()
    {
        JumpChecks();
        Sightseeing();
        var p=Networking.LocalPlayer;
        var log=new KagamiLog{stations=Enumerable.Range(0,33).Select(i=>new Transform{position=new Vector3(0,i*100,0)}).ToArray(),board=new TMP_Text(),resumeLamp=new GameObject()};
        var gate=new KagamiGate{log=log,number=1};
        gate.OnPlayerTriggerEnter(new VRCPlayerApi());
        log.Reach(2);log.Interact();
        Check(PlayerData.writes==0 && PlayerData.reads==0 && p.warps==0 && !log.resumeLamp.active,"pre-restore");
        gate.OnPlayerTriggerEnter(p);
        Check(!log.resumeLamp.active && log.board.text==null,"wait for restoration");
        log.OnPlayerRestored(p);
        Check(PlayerData.saved==1 && PlayerData.writes==1,"pending progress");
        log.Reach(3);Check(PlayerData.saved==1,"no skipping");
        for(int i=2;i<=5;i++)log.Reach(i);
        log.Reach(4);p.grounded=true;p.pos=new Vector3(0,420,0);log.CheckFooting();p.grounded=false;
        p.pos.y=414;log.CheckFooting();Check(p.warps==0,"threshold");
        p.pos.y=413;log.CheckFooting();Check(p.pos.y==400 && PlayerData.saved==5,"downhill recovery");
        log.OnPlayerRespawn(p);log.Interact();Check(p.pos.y==500,"resume");
        for(int i=6;i<=32;i++)log.Reach(i);
        Check(PlayerData.saved==32,"all stations in order");
        var again=new KagamiLog{stations=log.stations};
        p.pos.y=-3200;again.OnPlayerRestored(p);Check(p.pos.y==-3200,"never auto-teleport");
        again.Interact();Check(p.pos.y==again.stations[32].position.y,"synthetic summit after rejoin");
        PlayerData.saved=33;var bad=new KagamiLog{stations=log.stations};bad.OnPlayerRestored(p);int warps=p.warps;
        bad.Interact();Check(p.warps==warps,"reject corrupt save");
        var hub=Link();Networking.now=100;hub.log=bad;hub.chime=new AudioSource();
        hub._Assist();hub.Interact();Check(hub.serializations==0 && hub.summit.text=="CROSS CP32 FIRST","visit summit before transmission");
        hub.log=again;hub._Horizontal();hub.chime.isPlaying=false;
        hub.Interact();Check(hub.serializations==0,"misaligned mirror cannot send");
        hub._Assist();hub.Interact();hub.Interact();Check(hub.serializations==1,"simultaneous relay");
        Check(hub.chime.isPlaying,"alignment sound");
        hub.chime.isPlaying=false;
        Check(hub.departure.active && !hub.arrival.active && !hub.replyFlash.active,"outgoing at the lake");
        var automatic=Link();Transfer(hub,automatic);
        var late=Link();Transfer(hub,late);Networking.now+=6;late.OnDeserialization();
        Check(!late.lamps[0].active && late.lamps[5].active && late.lamps[7].active && !late.lamps[8].active,"late join");
        late._Receive();Check(late.serializations==0,"arrival required");
        Networking.now=106.5;automatic.OnDeserialization();
        Check(automatic.arrival.active && !automatic.departure.active && !automatic.replyFlash.active && !automatic.ack.active,"warm arrival without a reply");
        late._Receive();late._Receive();late._Sample();
        Check(late.ack.active && late.serializations==1,"one manual reply");
        Check(late.replyFlash.active && !late.arrival.active,"blue replaces amber");
        Networking.now=108.81;automatic._Sample();
        Check(!automatic.arrival.active && !automatic.replyFlash.active && !automatic.ack.active && automatic.summit.text.Contains("AUTO"),"no blue for automatic receive");
        late._Sample();Check(late.lamps.All(l=>!l.active),"lights expire");
        Networking.now=110;late._Sample();automatic._Sample();
        Check(late.replyFlash.active && late.ack.active && !late.arrival.active &&
              late.summit.text.Contains("HUMAN") && !automatic.replyFlash.active &&
              !automatic.ack.active && !automatic.arrival.active &&
              automatic.summit.text.Contains("AUTO"),"paired summit readouts ten seconds after sending");
        Networking.now=115;late._Sample();Check(!late.ack.active && !late.replyFlash.active,"reply expires");
        hub._Sample();Check(!hub.chime.isPlaying,"timeout should not play alignment cue");
        DelayedSignal(again);LightSequence();Networking.now=115;
        hub.log.OnPlayerRespawn(p);hub.Interact();Check(hub.serializations==1,"respawn clears current location");
        Networking.owner=false;late.Transmit(1);Check(late.serializations==1,"nonowner cannot mutate");
        Networking.owner=true;late.Transmit(1);Check(late.serializations==2,"new owner can send");
        var hydro=new KagamiHydro{lamps=Lights(3),rotor=new Transform(),gate=new Transform(),needle=new Transform(),meter=new TMP_Text()};
        string[] power={"29.4 W","58.9 W","88.3 W","0.0 W"};
        for(int j=0;j<4;j++)
        {
            hydro.Interact();
            Check(hydro.lamps.Count(l=>l.active)==(j+1)%4 && hydro.meter.text.Contains(power[j]),"flow step "+j);
        }
        hydro.Advance();hydro.Advance();hydro.Load();Check(hydro.lamps.Count(l=>l.active)==1,"load limit");
        foreach(int cp in new[]{8,12,16,20,24,28})
        {
            var lab=new KagamiInstrument{checkpoint=cp,actuator=new Transform(),reveal=new GameObject(),display=new TMP_Text(),tone=new AudioSource()};
            for(int j=0;j<3;j++) lab.Interact();
            Check(cp==12?lab.display.text.Contains("2 PEAKS"):lab.reveal.active,"instrument "+cp);
        }
        var visitor=new KagamiHydro{lamps=Lights(3),rotor=new Transform(),gate=new Transform(),needle=new Transform(),meter=new TMP_Text()};
        Transfer(hydro,visitor);visitor.OnDeserialization();
        Check(visitor.meter.text==hydro.meter.text && visitor.InteractionText==hydro.InteractionText && visitor.lamps.Count(l=>l.active)==1,"turbine late join");
        Networking.owner=false;
        visitor.Advance();visitor.Load();
        Check(visitor.meter.text==hydro.meter.text && visitor.serializations==0,"hydrate without writes");
        Networking.owner=true;visitor.Advance();
        Check(visitor.meter.text.Contains("88.3 W") && visitor.serializations==1,"turbine owner change");
        var mix=new KagamiSound{stations=log.stations,radio=new AudioSource(),chime=new AudioSource(),display=new TMP_Text(),beds=Enumerable.Range(0,5).Select(i=>new AudioSource()).ToArray()};
        p.pos=new Vector3(0,-3200,0);
        for(int i=0;i<15;i++)mix._Listen();
        Check(mix.beds[0].volume>.11f,"lake ambience in motion");
        mix.Interact();mix.Interact();
        Check(mix.beds.All(b=>b.volume==0),"immediate silence while playing");
        mix._Listen();
        Check(mix.radio.volume==0 && mix.chime.volume==0 && mix.beds.All(b=>b.volume==0),"local mute");
        var climate=new KagamiClimate{drift=new GameObject(),chart=new GameObject(),flakes=new Renderer(),shelter=new Vector3[]{new Vector3(200,-840,0)},optional=Lights(4),notices=new[]{new TMP_Text()}};
        p.pos.y=-840; Networking.now=161;climate._Follow();
        Check(climate.drift.active,"mountain flurry");
        climate._Snow();climate._Follow();
        Check(!climate.drift.active,"snow off");
        climate._Snow();p.pos.y=904.5f;climate._Follow();
        Check(!climate.drift.active,"summit stays calm");
        climate._Vista();climate._Vista();Check(climate.optional.All(o=>o.active),"vista restoration");
        Console.WriteLine("PASS "+checks+" offline assertions. SDK, Udon VM, real time and network transport not exercised.");
    }
}
#endif
