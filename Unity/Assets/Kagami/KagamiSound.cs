using TMPro;
using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

// Local soundscape. Quiet layers crossfade while the climber travels.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiSound : UdonSharpBehaviour
{
    public Transform[] stations;
    public AudioSource[] beds;
    public TMP_Text display;
    public AudioSource radio;
    public AudioSource chime;
    private int mode;
    private float gain=1f;
    private float[] targets=new float[5];

    private void Start()
    {
        InteractionText="自分の環境音を小さくする";
        for (int i=0;i<beds.Length;i++) beds[i].volume=0f;
        _Listen();
    }
    public override void Interact()
    {
        mode=(mode+1)%3;
        gain=mode==0?1f:mode==1 ? .4f:0f;
        display.text=mode==0?"AUDIO   /   ON":mode==1?"AUDIO   /   LOW":"AUDIO   /   OFF";
        InteractionText=mode==0?"自分の環境音を小さくする":mode==1?"自分の環境音を消す":"自分の環境音を戻す";
        if (mode==1)
            for(int i=0;i<beds.Length;i++) beds[i].volume*=.4f;
        if (mode==2)
        {
            for(int i=0;i<beds.Length;i++)
            {
                beds[i].volume=0f;
                beds[i].Stop();
            }
            radio.Stop();
            chime.Stop();
        }
        radio.volume=.16f*gain;
        chime.volume=.14f*gain;
    }
    public void _Listen()
    {
        VRCPlayerApi p=Networking.LocalPlayer;
        if (mode!=2 && Utilities.IsValid(p))
        {
            Vector3 q=p.GetPosition();
            float nearest=9999999f;
            for(int i=0;i<stations.Length;i++)
                nearest=Mathf.Min(nearest,(q-stations[i].position).sqrMagnitude);
            // Lower the bed around conversations at every checkpoint.
            // Use squared distances and a smooth fade from 10 to 26 metres.
            float u=Mathf.InverseLerp(100f,676f,nearest);
            float mix=.5f+.5f*u*u*(3f-2f*u);
            float y=q.y+5649f;
            float waterfall=Mathf.Clamp01(1f-Vector3.Distance(q,stations[4].position)/135f);
            targets[0]=mix*.13f*(1f-Mathf.InverseLerp(2453f,2604f,y));
            targets[1]=mix*.17f*waterfall;
            targets[2]=mix*.085f*Mathf.InverseLerp(2539f,2789f,y)*(1f-Mathf.InverseLerp(3194f,3668f,y));
            targets[3]=mix*.105f*Mathf.InverseLerp(3912f,4156f,y)*(1f-Mathf.InverseLerp(4265f,4515f,y));
            targets[4]=mix*.075f*Mathf.InverseLerp(3040f,3611f,y)*(1f-.78f*Mathf.InverseLerp(6432f,6553.5f,y));
            for(int i=0;i<beds.Length;i++)
            {
                AudioSource source=beds[i];
                float before=source.volume;
                float after=Mathf.MoveTowards(before,gain*targets[i],.012f);
                source.volume=after;
                if(before<=0f && after>0f) source.Play();
                if(before>0f && after<=0f) source.Stop();
            }
        }
        SendCustomEventDelayedSeconds(nameof(_Listen),.45f);
    }
}
