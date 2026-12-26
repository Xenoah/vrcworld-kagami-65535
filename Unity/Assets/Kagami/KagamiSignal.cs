using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.Udon.Common.Interfaces;
using VRC.SDK3.UdonNetworkCalling;

[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class KagamiSignal : UdonSharpBehaviour
{
    public KagamiLog log;
    public AudioSource chime;
    public GameObject[] lamps;
    public GameObject[] distant;
    public GameObject test;
    public GameObject ack;
    public GameObject departure;
    public GameObject arrival;
    public GameObject replyFlash;
    public Transform sight;
    public TextMesh summit;
    public TextMesh receiver;
    [UdonSynced] private double sent;
    [UdonSynced] private int serial;
    [UdonSynced] private int reply;
    private int yaw = -1;
    private int pitch = 1;
    private bool running;
    private bool opened;
    private bool demo;
    private bool aligned;

    private void Start()
    {
        Aim();
        SendCustomEventDelayedSeconds(nameof(_Test), 3.0f);
    }

    public void _Test()
    {
        if (serial!=0) return;
        demo = true;
        test.SetActive(true);
        receiver.text = "TEST LIGHT\nOPEN RECEIVER";
        SendCustomEventDelayedSeconds(nameof(_TestOff), 2f);
    }

    public void _TestOff()
    {
        test.SetActive(false);
        if (demo && serial==0) receiver.text = opened ? "READY    CP00 - CP32" : "OPEN RECEIVER";
        demo = false;
    }

    public void _Horizontal() { if (running) return; yaw = yaw==2 ? -2 : yaw+1; Aim(); }
    public void _Vertical() { if (running) return; pitch = pitch==2 ? -2 : pitch+1; Aim(); }
    public void _Assist() { if (running) return; yaw=0; pitch=0; Aim(); }
    private void Aim()
    {
        bool locked = yaw==0 && pitch==0;
        if (locked && !aligned && chime!=null && !chime.isPlaying) chime.Play();
        aligned=locked;
        InteractionText=locked ? "鏡湖へ信号を送る" : "X・Y または ASSIST で照準を調整";
        sight.localPosition = new Vector3(.105f*yaw, .105f*pitch, -.028f);
        summit.text = (yaw==0 && pitch==0) ? "LAKE LOCKED\nTOUCH MIRROR" : "ALIGN   X " + yaw + "   Y " + pitch;
    }
    public override void Interact()
    {
        if (running) return;
        if (!log.AtSummit()) { summit.text="CROSS CP32 FIRST"; return; }
        if (yaw!=0 || pitch!=0) { Aim(); return; }
        SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Transmit), serial);
    }
    public void _Receive()
    {
        opened=true;
        if (running && reply==serial) return;
        double dt=Networking.GetServerTimeInSeconds()-sent;
        if (serial>0 && dt>=6.4 && dt<15.0 && reply!=serial)
            SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Acknowledge), serial);
        else receiver.text = "OPEN   CP00 - CP32\nREPLY AFTER LIGHT";
    }

    [NetworkCallable(maxEventsPerSecond: 3)]
    public void Transmit(int priorSequence)
    {
        // A queued request sent before the last round must never start a new one.
        if (!Networking.IsOwner(gameObject) || priorSequence!=serial) return;
        double now=Networking.GetServerTimeInSeconds();
        if (serial>0 && now-sent<15.0 && now-sent>=-1.0) return;
        serial++; sent=now;
        RequestSerialization();
        Begin();
    }

    [NetworkCallable(maxEventsPerSecond: 3)]
    public void Acknowledge(int receivedSequence)
    {
        // Only a reply to this transmission can illuminate the blue target.
        if (!Networking.IsOwner(gameObject) || receivedSequence!=serial || serial<=0 || serial==reply) return;
        double dt=Networking.GetServerTimeInSeconds()-sent;
        if (dt<6.4 || dt>=15.0) return;
        reply=serial;
        RequestSerialization();
        Begin();
    }

    public override void OnDeserialization() { Begin(); }
    private void Begin()
    {
        if (serial==0) return;
        _TestOff();
        if (!running) _Sample();
    }
    public void _Sample()
    {
        double dt=Networking.GetServerTimeInSeconds()-sent;
        for(int i=0; i<lamps.Length; i++)
        {
            bool lit=serial>0 && dt>=i*.8 && dt<i*.8+2.4;
            lamps[i].SetActive(lit);
            distant[i].SetActive(lit);
        }
        bool live=serial>0 && dt>=-1 && dt<15.0;
        bool human=live && serial==reply;
        departure.SetActive(live && dt>=0 && dt<2.4);
        arrival.SetActive(live && !human && dt>=6.4 && dt<8.8);
        replyFlash.SetActive(human);
        ack.SetActive(human);
        if (!live)
        {
            receiver.text=opened ? "READY   CP00 - CP32" : "OPEN RECEIVER";
            Aim();
        }
        else
        {
            summit.text=serial==reply ? "BLUE  /  HUMAN REPLY" : dt>=8.8 ? "WHITE  /  AUTO RECEIVE" : "TRANSMITTING";
            receiver.text=serial==reply ? "REPLY SENT" : dt>=6.4 ? "SIGNAL   /   REPLY" : "INCOMING";
        }
        running=live;
        if (running) SendCustomEventDelayedSeconds(nameof(_Sample), .10f);
    }
}
