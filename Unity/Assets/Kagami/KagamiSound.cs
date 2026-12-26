using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

// Local soundscape. Two quiet layers crossfade while the climber travels.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiSound : UdonSharpBehaviour
{
    public Transform[] stations;
    public AudioSource[] beds;
    public TextMesh display;
    public AudioSource radio;
    public AudioSource chime;
    private int mode;
    private float gain=1f;
    private float[] targets=new float[5];

    private void Start()
    {
        InteractionText="自分の環境音を小さくする";
        for (int i=0;i<beds.Length;i++) { beds[i].volume=0f; beds[i].Play(); }
        _Listen();
    }
    public override void Interact()
    {
        mode=(mode+1)%3;
        gain=mode==0?1f:mode==1 ? .4f:0f;
        display.text=mode==0?"AUDIO   /   ON":mode==1?"AUDIO   /   LOW":"AUDIO   /   OFF";
        InteractionText=mode==0?"自分の環境音を小さくする":mode==1?"自分の環境音を消す":"自分の環境音を戻す";
        if(mode==2) for(int i=0;i<beds.Length;i++) beds[i].volume=0f;
        radio.volume=.16f*gain;
        chime.volume=.14f*gain;
    }
    public void _Listen()
    {
        VRCPlayerApi p=Networking.LocalPlayer;
        if (Utilities.IsValid(p))
        {
            Vector3 q=p.GetPosition();
            float nearest=9999999f;
            for(int i=0;i<stations.Length;i++)
                nearest=Mathf.Min(nearest,(q-stations[i].position).sqrMagnitude);
            float mix=nearest<225f ? .5f:1f;
            float y=q.y+5649f;
            float waterfall=Mathf.Clamp01(1f-Vector3.Distance(q,stations[4].position)/135f);
            targets[0]=mix*.13f*(1f-Mathf.InverseLerp(2453f,2604f,y));
            targets[1]=mix*.17f*waterfall;
            targets[2]=mix*.085f*Mathf.InverseLerp(2539f,2789f,y)*(1f-Mathf.InverseLerp(3194f,3668f,y));
            targets[3]=mix*.105f*Mathf.InverseLerp(3912f,4156f,y)*(1f-Mathf.InverseLerp(4265f,4515f,y));
            targets[4]=mix*.075f*Mathf.InverseLerp(3040f,3611f,y)*(1f-.78f*Mathf.InverseLerp(6432f,6553.5f,y));
            for(int i=0;i<beds.Length;i++) beds[i].volume=Mathf.MoveTowards(beds[i].volume,gain*targets[i],.012f);
        }
        SendCustomEventDelayedSeconds(nameof(_Listen),.45f);
    }
}
