using TMPro;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.SDK3.Persistence;
using VRC.Udon.Common;

// One instance in the scene. No positional saves, and no automatic warp on entry.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiLog : UdonSharpBehaviour
{
    public Transform[] stations;
    public Transform[] landings;
    private int recovery=-1;
    public TMP_Text board;
    public GameObject resumeLamp;
    private bool ready;
    private int unlocked;
    // current is the local fall destination. It can be above the walking
    // record on a sightseeing trip. The nine visit bits end with the session.
    private int current;
    private int visits;
    private float arrivalGuard;
    private float groundedY;
    private bool hasGround;
    private bool jumpInitialized;
    // Route 3 moves the gates but keeps the elevations. Leave each earlier
    // record intact and start this route with an independent CP sequence.
    private const string Key = "kagami_route3_6553p5_highest";

    // Opt-in, local-only rung traversal. Never immobilise a player, alter
    // gravity, move a solid underneath them, or advance a trail gate here.
    public Transform rungOrigin;
    public Transform foothold;
    public TMP_Text rungDisplay;
    private int rungFrom=-1;
    private int rungIndex;
    private float nextRung;
    private float gripStart=-1f;

    // Positive numbers ascend, negative numbers descend. Zero means away.
    public int _Flight()
    {
        return rungFrom<0?0:rungFrom==2?rungIndex+1:-(rungIndex+1);
    }

    private void Stow()
    {
        if (rungFrom<0) return;
        rungFrom=-1;
        gripStart=-1f;
        hasGround=false;
        if (Utilities.IsValid(foothold)) foothold.gameObject.SetActive(false);
    }

    // A release or an L key can arrive after another relocation but before
    // the next Update. A stale cancel must not take over the new position.
    private bool StillOnFlight(VRCPlayerApi p)
    {
        if (rungFrom<0) return false;
        if (!Utilities.IsValid(p) || !Utilities.IsValid(foothold) ||
            (p.GetPosition()-foothold.position).sqrMagnitude>100f)
        {
            Stow();
            recovery=-1;
            return false;
        }
        return true;
    }

    private void LeaveFlight(int pad)
    {
        if (!StillOnFlight(Networking.LocalPlayer)) return;
        Stow();
        recovery=pad;
        ReturnToStation();
    }

    private void PlaceRung(VRCPlayerApi p,bool first)
    {
        // Rubber caps on the 24 rungs are 31.5 mm above the axes.
        Vector3 pos=rungOrigin.position+new Vector3(0f,.1815f+.30f*rungIndex,0f);
        foothold.gameObject.SetActive(false);
        foothold.position=pos;
        bool last=rungFrom==2?rungIndex==23:rungIndex==0;
        string action=last?"EXIT":"NEXT";
        string controls=p.IsUserInVR()?"R TAP   "+action+"\nHOLD 0.8s   BACK":"K   "+action+"\nL   BACK";
        rungDisplay.text=(rungFrom==2?"UP   ":"DOWN   ")+(rungIndex+1)+" / 24\n"+controls;
        p.SetVelocity(Vector3.zero);
        p.TeleportTo(pos+new Vector3(0f,.045f,0f),first?foothold.rotation:p.GetRotation());
        foothold.gameObject.SetActive(true);
        nextRung=Time.time+.18f;
        hasGround=false;
    }

    public void _Board(int from)
    {
        VRCPlayerApi p=Networking.LocalPlayer;
        if (rungFrom>=0 || (from!=2 && from!=3) || !Utilities.IsValid(p) || !p.IsPlayerGrounded()) return;
        if (landings==null || landings.Length!=4 || !Utilities.IsValid(landings[2]) ||
            !Utilities.IsValid(landings[3]) || !Utilities.IsValid(foothold) ||
            !Utilities.IsValid(rungOrigin) || !Utilities.IsValid(rungDisplay)) return;
        if (Vector3.Distance(landings[from].position,p.GetPosition())>3f) return;
        recovery=from;
        rungFrom=from;
        rungIndex=from==2?0:23;
        gripStart=-1f;
        PlaceRung(p,true);
    }

    private bool OnStep(VRCPlayerApi p)
    {
        if (!StillOnFlight(p)) return false;
        Vector3 d=p.GetPosition()-foothold.position;
        if (Time.time<nextRung) return false;
        if (d.x*d.x+d.z*d.z>.28f*.28f || d.y<-.15f || d.y>.42f)
        {
            LeaveFlight(rungFrom);
            return false;
        }
        return true;
    }

    private void Advance()
    {
        VRCPlayerApi p=Networking.LocalPlayer;
        if (!OnStep(p)) return;
        rungIndex+=rungFrom==2?1:-1;
        if (rungIndex<0 || rungIndex>23) LeaveFlight(5-rungFrom);
        else PlaceRung(p,false);
    }

    private void Update()
    {
        if (rungFrom<0) return;
        if (Input.GetKeyDown(KeyCode.L)) { LeaveFlight(rungFrom); return; }
        if (!OnStep(Networking.LocalPlayer)) return;
        if (Input.GetKeyDown(KeyCode.K)) Advance();
    }

    public override void InputGrab(bool value,UdonInputEventArgs args)
    {
        if (rungFrom<0 || args.handType!=HandType.RIGHT) return;
        VRCPlayerApi p=Networking.LocalPlayer;
        if (!Utilities.IsValid(p) || !p.IsUserInVR()) return;
        if (value)
        {
            if (gripStart<0f) gripStart=Time.time;
            return;
        }
        if (gripStart<0f) return;
        float held=Time.time-gripStart;
        gripStart=-1f;
        if (held>=.8f) LeaveFlight(rungFrom);
        else Advance();
    }

    public override void OnPlayerRestored(VRCPlayerApi player)
    {
        if (!player.isLocal || ready) return;
        int saved;
        if (!PlayerData.TryGetInt(player, Key, out saved) || saved < 0 || saved >= stations.Length) saved = 0;
        unlocked = Mathf.Max(unlocked, saved);
        ready = true;
        if (unlocked > saved) PlayerData.SetInt(Key, unlocked);
        RefreshBoard();
    }

    private void RefreshBoard()
    {
        if (!ready) return;
        InteractionText=unlocked>0 ? "CP "+unlocked+" から再開する" : "橙の道標に沿って登山を開始";
        if (board != null)
            board.text = unlocked > 0 ? "RESUME  /  CP " + unlocked + "\n" + (unlocked * 750) + " m" : "START  /  24 km\nFOLLOW ORANGE";
        if (resumeLamp != null) resumeLamp.SetActive(unlocked > 0);
    }

    public void Reach(int index)
    {
        if (index<0 || index>=stations.Length) return;
        bool excursion=current>unlocked;
        if (!excursion && index>unlocked+1) return;
        if (visits!=0)
        {
            // A delayed trigger at the previous site cannot end an excursion.
            // The widest gates reach 15 m sideways. Allow for the avatar.
            // During the first few frames the local pose may still be the
            // origin. Only the destination's own overlap is relevant then.
            if (Time.time<arrivalGuard && index!=current) return;
            VRCPlayerApi player=Networking.LocalPlayer;
            if (!Utilities.IsValid(player) || !Utilities.IsValid(stations[index]) ||
                !(Vector3.Distance(player.GetPosition(),stations[index].position)<18f)) return;
        }
        Stow();
        current=index;
        recovery=-1;
        if (excursion && index%4==0) visits|=1<<(index/4);
        // The landing itself fires a gate, sometimes repeatedly after falls.
        // Even CP31 -> CP32 or a downhill crossing of best+1 is not a climb.
        // Stepping back onto any earned CP re-arms normal walking for the
        // NEXT gate. Respawn, resume and a return portal also set current.
        if (excursion || index<=unlocked) return;
        unlocked = index;
        if (ready) PlayerData.SetInt(Key, unlocked);
        RefreshBoard();
    }

    // Only the sequential gate path can advance the saved level. The
    // portal may move the recovery point but never edits the highest level.
    public int _Highest()
    {
        return ready ? unlocked : -1;
    }

    public int _Visits()
    {
        return visits;
    }

    public bool _Travel(int index)
    {
        if (!ready || index<0 || index>32 || index%4!=0 || index>=stations.Length) return false;
        if (!Utilities.IsValid(stations[index]) || !Utilities.IsValid(Networking.LocalPlayer)) return false;
        visits|=1<<(index/4);
        arrivalGuard=Time.time+.35f;
        current=index;
        recovery=-1;
        ReturnToStation();
        return true;
    }

    // A rung button only moves the local player between the two adjacent
    // landing pads. Both directions leave the gate sequence untouched.
    public void _Cross(int from)
    {
        VRCPlayerApi player=Networking.LocalPlayer;
        if (rungFrom>=0 || !Utilities.IsValid(player) || landings==null || landings.Length!=4 || from<0 || from>=4) return;
        int target=from%2==0?from+1:from-1;
        if (!Utilities.IsValid(landings[from]) || !Utilities.IsValid(landings[target])) return;
        if (Vector3.Distance(landings[from].position,player.GetPosition())>3f) return;
        recovery=target;
        ReturnToStation();
    }

    public bool AtSummit()
    {
        return current == 32 && unlocked == 32;
    }

    public override void Interact()
    {
        if (ready && unlocked > 0) { current = unlocked; recovery=-1; ReturnToStation(); }
    }
    private void ReturnToStation()
    {
        Stow();
        Transform t = stations[current];
        if (recovery>=0 && landings!=null && recovery<landings.Length) t=landings[recovery];
        if (!Utilities.IsValid(t) || !Utilities.IsValid(Networking.LocalPlayer)) return;
        hasGround = false;
        Networking.LocalPlayer.SetVelocity(Vector3.zero);
        Networking.LocalPlayer.TeleportTo(t.position, t.rotation);
    }

    // Our generated VRCWorld is a bare descriptor. Match the SDK prefab's
    // jump impulse when unset, without overriding a custom positive value.
    private void EnableJump(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || !player.isLocal) return;
        if (player.GetJumpImpulse() <= 0f) player.SetJumpImpulse(3f);
        jumpInitialized = true;
    }

    public override void OnPlayerJoined(VRCPlayerApi player)
    {
        EnableJump(player);
    }

    public override void OnPlayerRespawn(VRCPlayerApi player)
    {
        if (!Utilities.IsValid(player) || !player.isLocal) return;
        EnableJump(player);
        Stow(); current = 0; recovery=-1; hasGround = false;
    }

    private void Start() { if (!ready) InteractionText="登山記録を読み込み中"; CheckFooting(); }

    public void CheckFooting()
    {
        VRCPlayerApi p = Networking.LocalPlayer;
        // Start calls this immediately. Retry only until LocalPlayer exists.
        if (!jumpInitialized) EnableJump(p);
        if (rungFrom<0 && Utilities.IsValid(p))
        {
            float y = p.GetPosition().y;
            if (p.IsPlayerGrounded())
            {
                groundedY = y; hasGround = true;
                // Walking the bridge also arms the nearer pad. Do not
                // move the player or award a CP merely for entering it.
                if (landings!=null)
                    for (int i=0;i<landings.Length;i++)
                        if (Utilities.IsValid(landings[i]) && Vector3.Distance(p.GetPosition(),landings[i].position)<2.45f)
                            recovery=i;
            }
            else if (hasGround && y < groundedY - 6f) ReturnToStation();
        }
        SendCustomEventDelayedSeconds(nameof(CheckFooting), 0.2f);
    }
}
