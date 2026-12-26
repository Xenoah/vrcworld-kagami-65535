using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;
using VRC.SDK3.UdonNetworkCalling;

[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class KagamiSignal : UdonSharpBehaviour
{
    public GameObject[] lamps;
    [UdonSynced] private double sent;
    [UdonSynced] private int serial;
    private int shown;

    public override void Interact()
    {
        SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Transmit));
    }

    [NetworkCallable]
    public void Transmit()
    {
        if (!Networking.IsOwner(gameObject)) return;
        double now = Networking.GetServerTimeInSeconds();
        if (serial > 0 && now >= sent && now - sent < 15.0) return;
        serial++;
        sent = now;
        RequestSerialization();
        Begin();
    }

    public override void OnDeserialization() { Begin(); }
    private void Begin()
    {
        if (serial == 0 || shown == serial) return;
        shown = serial;
        Sample();
    }

    public void Sample()
    {
        double elapsed = Networking.GetServerTimeInSeconds() - sent;
        for (int i = 0; i < lamps.Length; i++)
        {
            double dt = elapsed - i * 0.8;
            lamps[i].SetActive(dt >= 0 && dt < 2.4);
        }
        if (elapsed >= -2 && elapsed < lamps.Length * 0.8 + 2.5)
            SendCustomEventDelayedSeconds(nameof(Sample), 0.1f);
    }
}
