using TMPro;
using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

// Personal comfort controls. The rigid walking surface and checkpoint triggers are never children.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiClimate : UdonSharpBehaviour
{
    public GameObject drift;
    public GameObject chart;
    public Vector3[] shelter;
    public Renderer flakes;
    private Material localSnow;
    private float lastWeight=-1f;
    private bool sheltered;
    public GameObject[] optional;
    public TMP_Text[] notices;
    private bool snow=true;
    private bool vista=true;

    private void Start() { Refresh(); _Follow(); }
    public void _Snow()
    {
        snow=!snow;
        if(!snow) drift.SetActive(false);
        Refresh();
    }
    public void _Vista()
    {
        vista=!vista;
        for(int i=0;i<optional.Length;i++) optional[i].SetActive(vista);
        Refresh();
    }
    private void Refresh()
    {
        string state=(snow?"SNOW AUTO":"SNOW OFF")+(vista?"   /   FULL":"   /   LIGHT");
        for(int i=0;i<notices.Length;i++) notices[i].text=state;
    }

    private float Weight(Vector3 q)
    {
        // Positions are baked from the same 33 anchors and 4 dismounts as the map.
        float altitude=q.y+5649f;
        if(altitude<=4188f || altitude>=6400f) return 0f;
        double clock=Networking.GetServerTimeInSeconds()%160.0;
        if(clock<0.0) clock+=160.0;
        if(clock<=0.0 || clock>=54.0) return 0f;

        float near=1600f;
        for(int i=0;i<shelter.Length;i++)
        {
            float d=(shelter[i]-q).sqrMagnitude;
            if(d<near) near=d;
        }
        // Stop within 16 m. Re-arm outside 19 m, even on a noisy boundary.
        if(near<=256f) sheltered=true;
        if(near>=361f) sheltered=false;
        if(sheltered) return 0f;
        float clearance=Mathf.InverseLerp(256f,1600f,near);
        float band=Mathf.Clamp01(Mathf.Min(altitude-4188f,6400f-altitude)/60f);
        float phase=(float)clock;
        float envelope=Mathf.Clamp01(Mathf.Min(phase/6f,(54f-phase)/8f));
        return clearance*band*envelope;
    }

    public void _Follow()
    {
        VRCPlayerApi p=Networking.LocalPlayer;
        float weight=0f;
        if(snow && Utilities.IsValid(p) && !chart.activeSelf)
        {
            Vector3 q=p.GetPosition();
            weight=Weight(q);
            if(weight>0f)
            {
                drift.transform.position=q+new Vector3(-1.3f,6f,0);
                // Instantiate this sole particle renderer material once on the local client.
                if(localSnow==null) localSnow=flakes.material;
                if(lastWeight!=weight)
                {
                    localSnow.SetFloat("_Visibility",weight);
                    lastWeight=weight;
                }
            }
        }
        bool active=weight>0f;
        if(drift.activeSelf!=active) drift.SetActive(active);
        SendCustomEventDelayedSeconds(nameof(_Follow),.4f);
    }
}
