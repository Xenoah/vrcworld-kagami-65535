using TMPro;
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
    public KagamiControl[] keys; // X, Y, ASSIST at CP32 and OPEN at CP00
    public GameObject[] lamps;
    public GameObject[] distant;
    public GameObject test;
    public GameObject ack;
    public GameObject departure;
    public GameObject arrival;
    public GameObject replyFlash;
    public Transform sight;
    public TMP_Text summit;
    public TMP_Text receiver;
    [UdonSynced] private double sent;
    [UdonSynced] private int serial;
    [UdonSynced] private int reply;
    private int yaw = -1;
    private int pitch = 1;
    private bool running;
    private bool opened;
    private bool demo;
    private bool aligned;
    private int shown = -1;
    private bool queued;

    private void Start()
    {
        // A late join may receive the round before the first local Start.
        if (serial>0) Refresh();
        else { Aim(); Indicate(opened?1:0); }
        SendCustomEventDelayedSeconds(nameof(_Test), 3.0f);
    }

    public void _Test()
    {
        if (serial!=0) return;
        demo = true;
        test.SetActive(true);
        Indicate(6);
        SendCustomEventDelayedSeconds(nameof(_TestOff), 2f);
    }

    public void _TestOff()
    {
        test.SetActive(false);
        demo = false;
        if (serial==0) Indicate(opened?1:0);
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
        if (!log.AtSummit())
        {
            bool visit=log._Highest()<32 && (log._Visits() & (1<<8))!=0;
            summit.text=visit?"VISIT ONLY\nHIKE TO CP32":"CROSS CP32 FIRST";
            InteractionText=visit?"CPを順番に通って登頂すると送信できます":"先に山頂の CP32 を通過";
            return;
        }
        if (yaw!=0 || pitch!=0) { Aim(); return; }
        SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Transmit), serial);
    }
    public void _Receive()
    {
        opened=true;
        if (serial<=0)
        {
            Indicate(demo ? 6 : 1);
            return;
        }
        // Use the same absolute boundaries as the owner and lamps, even
        // between two scheduled ticks. Opening early never queues a reply.
        Refresh();
        double now=Networking.GetServerTimeInSeconds();
        if (now>=sent+6.4 && now<sent+15.0 && reply!=serial)
            SendCustomNetworkEvent(NetworkEventTarget.Owner, nameof(Acknowledge), serial);
    }

    [NetworkCallable(maxEventsPerSecond: 3)]
    public void Transmit(int priorSequence)
    {
        // A queued request sent before the last round must never start a new one.
        if (!Networking.IsOwner(gameObject) || priorSequence!=serial) return;
        double now=Networking.GetServerTimeInSeconds();
        if (serial>0 && now<sent+15.0 && now>=sent-1.0) return;
        serial++; sent=now;
        RequestSerialization();
        Begin();
    }

    [NetworkCallable(maxEventsPerSecond: 3)]
    public void Acknowledge(int receivedSequence)
    {
        // Only a reply to this transmission can illuminate the blue target.
        if (!Networking.IsOwner(gameObject) || receivedSequence!=serial || serial<=0 || serial==reply) return;
        double now=Networking.GetServerTimeInSeconds();
        if (now<sent+6.4 || now>=sent+15.0) return;
        reply=serial;
        RequestSerialization();
        Begin();
    }

    public override void OnDeserialization() { Begin(); }
    private void Begin()
    {
        if (serial==0) return;
        if (demo) _TestOff();
        Refresh();
    }

    // 0 closed, 1 listening, 2 in flight, 3 arrival, 4 automatic,
    // 5 human, 6 test. A new snapshot refreshes immediately. It does
    // not start a second timer or continuously rebuild either text mesh.
    private void Indicate(int phase)
    {
        if (shown==phase) return;
        shown=phase;
        for (int i=0;i<4;i++) keys[i]._Optics(phase);
        if (phase==0 || phase==1 || phase==6)
        {
            receiver.text=phase==6 ? "TEST LIGHT\nOPEN RECEIVER" : phase==1 ? "READY   CP00 - CP32" : "OPEN RECEIVER";
            return;
        }
        summit.text=phase==5 ? "BLUE  /  HUMAN REPLY" : phase==4 ? "WHITE  /  AUTO RECEIVE" : "TRANSMITTING";
        receiver.text=phase==5 ? "REPLY SENT" : phase==2 ? "INCOMING" : "SIGNAL   /   REPLY";
        InteractionText=phase==5 ? "青点灯 ／ 鏡湖から手動返信あり" : phase==4 ? "自動受信 ／ 手動返信を待っています" :
            phase==3 ? "鏡湖に到着 ／ 手動返信を待っています" : "鏡湖へ送信中";
    }

    private void Light(GameObject lamp,bool lit)
    {
        if (lamp.activeSelf!=lit) lamp.SetActive(lit);
    }

    public void _Sample()
    {
        queued=false;
        Refresh();
    }

    private void Refresh()
    {
        double now=Networking.GetServerTimeInSeconds();
        bool live=serial>0 && now>=sent-1.0 && now<sent+15.0;
        bool received=live && now>=sent+6.4;
        bool human=received && serial==reply;
        for(int i=0; i<lamps.Length; i++)
        {
            bool lit=live && now>=sent+(i*8)/10.0 && now<sent+((i+3)*8)/10.0;
            Light(lamps[i],lit);
            Light(distant[i],lit);
        }
        Light(departure,live && now>=sent && now<sent+2.4);
        Light(arrival,received && !human && now<sent+8.8);
        Light(replyFlash,human);
        Light(ack,human);
        if (!live)
        {
            if (running || shown<0) Aim();
            Indicate(opened ? 1 : 0);
        }
        else Indicate(human ? 5 : !received ? 2 : now<sent+8.8 ? 3 : 4);
        running=live;
        if (running && !queued)
        {
            queued=true;
            SendCustomEventDelayedSeconds(nameof(_Sample), .10f);
        }
    }
}
