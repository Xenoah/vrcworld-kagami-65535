using TMPro;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;

// One private view of the current instance. The map pivot transforms both
// terrain vertices and unmodified world-space foot positions, in metres.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiParty : UdonSharpBehaviour
{
    public GameObject panel;
    public Transform[] pins;
    public Transform self;
    public Transform focus;
    public Transform[] accents;
    public TMP_Text title;
    public TMP_Text detail;
    public TMP_Text[] names;
    public TMP_Text[] locations;
    public Transform[] stations;

    private VRCPlayerApi[] players = new VRCPlayerApi[128];
    private int selected = -1;
    private int used;
    private int loaded;
    private float joinedAt=-1f;

    private bool Inside(Vector3 p)
    {
        // Positive tests reject NaN as well as infinity. Never clamp an
        // out-of-bounds visitor to a false position on a mountain edge.
        return p.x>=-1740f && p.x<=1740f && p.z>=-6780f && p.z<=6780f
            && p.y>=-3600f && p.y<=1250f;
    }

    private string NameOf(VRCPlayerApi p)
    {
        string s=p.displayName;
        if (s==null || s.Length==0) return "Player "+p.playerId;
        // All labels also disable rich text in the Editor.
        return s.Replace("\n"," ").Replace("\r"," ").Replace("\t"," ");
    }

    private void Fit(TMP_Text label,string s,float size,int units)
    {
        if (label.text==s) return;
        label.text=s;
        label.fontSize=64f*size*Mathf.Min(1f,(float)units/Mathf.Max(1,s.Length));
    }

    private string Where(Vector3 p)
    {
        if (!Inside(p)) return "OFF MAP";
        int cp=0;
        float best=1e12f;
        for(int i=0;i<33;i++)
        {
            float d=(stations[i].position-p).sqrMagnitude;
            if(d<best){best=d;cp=i;}
        }
        int dm=Mathf.RoundToInt((p.y+5649f)*10f);
        return "CP"+(cp<10?"0":"")+cp+"   /   "+(dm/10)+"."+(dm%10)+" m";
    }

    private void Place(Transform marker,Vector3 p)
    {
        bool show=Inside(p);
        marker.localPosition=show?p:Vector3.zero;
        if(marker.gameObject.activeSelf!=show)marker.gameObject.SetActive(show);
    }

    private void Clear(Transform marker)
    {
        marker.localPosition=Vector3.zero;
        if(marker.gameObject.activeSelf)marker.gameObject.SetActive(false);
    }

    private void Empty()
    {
        for(int i=0;i<loaded;i++)players[i]=null;
        for(int i=0;i<used;i++)Clear(pins[i]);
        loaded=0;
        used=0;
        Clear(self);
        Clear(focus);
        title.text="";
        detail.text="";
        for(int i=0;i<3;i++)
        {
            Clear(accents[i]);
            names[i].text="";
            locations[i].text="";
        }
    }

    public void _Hide()
    {
        panel.SetActive(false);
        Empty();
        selected=-1;
    }

    public void _Show()
    {
        selected=-1;
        panel.SetActive(true);
        _Refresh(0);
    }

    public override void OnPlayerJoined(VRCPlayerApi player)
    {
        // Coalesce bursts. The next 350 ms map tick also catches arrivals
        // whose API was still invalid during the callback.
        if (panel.activeSelf && Time.time-joinedAt>=.25f)
        {
            joinedAt=Time.time;
            _Refresh(0);
        }
    }

    public override void OnPlayerLeft(VRCPlayerApi player)
    {
        // A leaving API can already be invalid, or still appear in the
        // list during this callback. Discard the view before re-enumerating.
        if (!panel.activeSelf) return;
        if (!Utilities.IsValid(player) || player.playerId==selected) selected=-1;
        Empty();
        detail.text="UPDATING";
    }

    public void _Refresh(int advance)
    {
        if (!panel.activeSelf) return;
        int count=VRCPlayerApi.GetPlayerCount();
        if (count<1 || count>players.Length)
        {
            Empty();
            selected=-1;
            detail.text=count<1?"WAITING FOR PLAYERS":"OVER CAPACITY";
            return;
        }
        VRCPlayerApi.GetPlayers(players);
        loaded=count;
        int n=0;
        int current=-1;
        int local=-1;
        for(int i=0;i<count;i++)
        {
            VRCPlayerApi p=players[i];
            if(!Utilities.IsValid(p))continue;
            if(p.playerId==selected)current=n;
            if(p.isLocal)local=n;
            players[n]=p;
            Place(pins[n],p.GetPosition());
            n++;
        }
        for(int i=n;i<used;i++)Clear(pins[i]);
        used=n;
        if(n==0) { Empty(); selected=-1; detail.text="UPDATING"; return; }
        if(local>=0 && pins[local].gameObject.activeSelf)Place(self,pins[local].localPosition);
        else Clear(self);
        if(current<0)current=local<0?0:local;
        current=(current+advance)%n;
        VRCPlayerApi chosen=players[current];
        selected=chosen.playerId;
        Vector3 at=chosen.GetPosition();
        Place(focus,at);
        int close=0;
        if(Inside(at))
        {
            for(int i=0;i<n;i++)
                if(i!=current && pins[i].gameObject.activeSelf && (pins[i].localPosition-at).sqrMagnitude<90000f)close++;
        }
        Fit(title,(chosen.isLocal?"YOU   /   ":"")+NameOf(chosen),.0064f,24);
        string detailLine=(current+1)+" / "+n+"    #"+selected+"    "+(Inside(at)?"NEAR ":"")+Where(at);
        if(close>0)detailLine+="    +"+close+" WITHIN 300 m";
        Fit(detail,detailLine,.0046f,48);
        for(int i=0;i<3;i++)
        {
            if(i+1>=n)
            {
                Clear(accents[i]);
                names[i].text="";
                locations[i].text="";
                continue;
            }
            VRCPlayerApi other=players[(current+1+i)%n];
            Vector3 point=other.GetPosition();
            Place(accents[i],point);
            Fit(names[i],(other.isLocal?"YOU / ":"")+NameOf(other),.0049f,11);
            Fit(locations[i],Where(point),.00425f,18);
        }
        // Do not retain player objects between samples. Only the live UI
        // and the selected instance ID survive until the next refresh.
        for(int i=0;i<loaded;i++)players[i]=null;
        loaded=0;
    }
}
