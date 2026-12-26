using TMPro;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;
using VRC.SDK3.UdonNetworkCalling;

[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class KagamiHydro : UdonSharpBehaviour
{
    public GameObject[] lamps;
    public Transform rotor;
    public Transform gate;
    public Transform needle;
    public TMP_Text meter;
    [UdonSynced] private int step;
    [UdonSynced] private int demand = 3;
    private float spin;
    private bool nearby;

    public override void Interact()
    {
        SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Advance));
    }

    public void _ChangeLoad()
    {
        SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Load));
    }

    [NetworkCallable(maxEventsPerSecond: 4)]
    public void Advance()
    {
        if (!Networking.IsOwner(gameObject)) return;
        step = (step + 1) % 4;
        RequestSerialization();
        Apply();
    }

    [NetworkCallable(maxEventsPerSecond: 4)]
    public void Load()
    {
        if (!Networking.IsOwner(gameObject)) return;
        demand = 1 + demand % 3;
        RequestSerialization();
        Apply();
    }

    public override void OnDeserialization() { Apply(); }
    private void Start() { Apply(); _Distance(); }

    public void _Distance()
    {
        VRCPlayerApi p = Networking.LocalPlayer;
        nearby = Utilities.IsValid(p) && (p.GetPosition()-transform.position).sqrMagnitude < 10000f;
        SendCustomEventDelayedSeconds(nameof(_Distance), 1f);
    }

    private void Apply()
    {
        // 1000 kg/m3 * 9.81 m/s2 * step/1000 m3/s * 5 m * 0.60
        float watts = 9.81f * step * 5f * .60f;
        int count = Mathf.Min(demand, Mathf.FloorToInt(watts/25f));
        for (int i=0; i<lamps.Length; i++) lamps[i].SetActive(i<count);
        int tenths = Mathf.RoundToInt(watts*10f);
        meter.text = "HEAD 5 m    EFF 60%\n" + step + " L/s   " + (tenths/10) + "." + (tenths%10) + " W\n"
                   + count + " / " + demand + "   x 25 W";
        InteractionText="水門 "+step+" L/s　点灯 "+count+"/"+demand+" 灯 ／ "+(step==3 ? "閉じる" : "流量を増やす");
        gate.localPosition = new Vector3(0f, .14f * step, 0f);
        needle.localRotation = Quaternion.Euler(0f, 0f, (25f*demand-watts)*.85f);
    }

    private void Update()
    {
        if (!nearby || (step==0 && spin==0f)) return;
        spin = Mathf.MoveTowards(spin, step * 29f, Time.deltaTime*44f);
        rotor.Rotate(0f,0f,spin*Time.deltaTime, Space.Self);
    }
}
