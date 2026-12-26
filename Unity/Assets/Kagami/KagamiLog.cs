using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.SDK3.Persistence;

// One instance in the scene. No positional saves, and no automatic warp on entry.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiLog : UdonSharpBehaviour
{
    public Transform[] stations;
    public Transform[] landings;
    private int recovery=-1;
    public TextMesh board;
    public GameObject resumeLamp;
    private bool ready;
    private int unlocked;
    private int current;
    private float groundedY;
    private bool hasGround;
    // Route 2 has different physical gates and elevations. Leave the previous
    // record intact and start this route with an independent CP sequence.
    private const string Key = "kagami_route2_6553p5_highest";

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
        if (index < 0 || index >= stations.Length || index > unlocked + 1) return;
        current = index;
        recovery=-1;
        if (index <= unlocked) return;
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

    public bool _Travel(int index)
    {
        if (!ready || index<0 || index>unlocked || index%4!=0 || index>=stations.Length) return false;
        if (!Utilities.IsValid(stations[index]) || !Utilities.IsValid(Networking.LocalPlayer)) return false;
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
        if (!Utilities.IsValid(player) || landings==null || landings.Length!=4 || from<0 || from>=4) return;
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
        Transform t = stations[current];
        if (recovery>=0 && landings!=null && recovery<landings.Length) t=landings[recovery];
        if (!Utilities.IsValid(t) || !Utilities.IsValid(Networking.LocalPlayer)) return;
        hasGround = false;
        Networking.LocalPlayer.SetVelocity(Vector3.zero);
        Networking.LocalPlayer.TeleportTo(t.position, t.rotation);
    }

    public override void OnPlayerRespawn(VRCPlayerApi player)
    {
        if (player.isLocal) { current = 0; recovery=-1; hasGround = false; }
    }

    private void Start() { if (!ready) InteractionText="登山記録を読み込み中"; CheckFooting(); }

    public void CheckFooting()
    {
        VRCPlayerApi p = Networking.LocalPlayer;
        if (Utilities.IsValid(p))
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
