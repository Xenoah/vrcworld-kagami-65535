using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

// Personal comfort controls. The rigid walking surface and checkpoint triggers are never children.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiClimate : UdonSharpBehaviour
{
    public GameObject drift;
    public GameObject[] optional;
    public TextMesh[] notices;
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

    public void _Follow()
    {
        VRCPlayerApi p=Networking.LocalPlayer;
        if(Utilities.IsValid(p))
        {
            Vector3 q=p.GetPosition();
            // Cloud shadows and flurries are local visual cues only. Leave the top and stalls calm.
            float altitude=q.y+5649f;
            bool active=snow && altitude>5160 && altitude<8610;
            if(active)
            {
                double phase=Networking.GetServerTimeInSeconds()%160.0;
                active=phase<54.0;
                drift.transform.position=q+new Vector3(-1.3f,6f,0);
            }
            if(drift.activeSelf!=active) drift.SetActive(active);
        }
        SendCustomEventDelayedSeconds(nameof(_Follow),.4f);
    }
}
