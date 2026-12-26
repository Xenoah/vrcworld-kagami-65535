using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.SDK3.Persistence;

// One instance in the scene. No positional saves, and no automatic warp on entry.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiLog : UdonSharpBehaviour
{
    public Transform[] stations;
    public TextMesh board;
    public GameObject resumeLamp;
    private bool ready;
    private int unlocked;
    private int current;
    private float groundedY;
    private bool hasGround;
    private const string Key = "kagami_route1_highest";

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
        ReturnToStation();
        return true;
    }

    public bool AtSummit()
    {
        return current == 32 && unlocked == 32;
    }

    public override void Interact()
    {
        if (ready && unlocked > 0) { current = unlocked; ReturnToStation(); }
    }
    private void ReturnToStation()
    {
        Transform t = stations[current];
        if (!Utilities.IsValid(t) || !Utilities.IsValid(Networking.LocalPlayer)) return;
        hasGround = false;
        Networking.LocalPlayer.SetVelocity(Vector3.zero);
        Networking.LocalPlayer.TeleportTo(t.position, t.rotation);
    }

    public override void OnPlayerRespawn(VRCPlayerApi player)
    {
        if (player.isLocal) { current = 0; hasGround = false; }
    }

    private void Start() { if (!ready) InteractionText="登山記録を読み込み中"; CheckFooting(); }

    public void CheckFooting()
    {
        VRCPlayerApi p = Networking.LocalPlayer;
        if (Utilities.IsValid(p))
        {
            float y = p.GetPosition().y;
            if (p.IsPlayerGrounded()) { groundedY = y; hasGround = true; }
            else if (hasGround && y < groundedY - 6f) ReturnToStation();
        }
        SendCustomEventDelayedSeconds(nameof(CheckFooting), 0.2f);
    }
}
