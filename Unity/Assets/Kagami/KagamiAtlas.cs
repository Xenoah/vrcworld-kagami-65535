using TMPro;
using UnityEngine;
using UdonSharp;
using VRC.SDKBase;
using VRC.Udon.Common;

// Local route atlas. No ownership, persistence writes or automatic transfers.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiAtlas : UdonSharpBehaviour
{
    public KagamiLog log;
    public TMP_Text[] destination;
    public KagamiControl[] warpKeys;
    public GameObject[] available;
    public Transform[] targetPins;
    public GameObject pocket;
    public KagamiParty party;
    public MeshRenderer sheet;
    public GameObject partyHint;
    private float rightGrip=-1f;
    public Transform pointer;
    public Transform bearing;
    public TMP_Text reading;
    public TMP_Text guide;
    public TMP_Text descent;
    public GameObject forkBand;
    public TMP_Text forkLabel;
    public Vector3[] course;
    public float[] sideRemaining;
    public int[] sideCP;
    private int[] selected = new int[9];
    private int seen = -2;
    private int visits = -1;
    private float nextWarp;
    private float previousGrip = -1f;
    private Vector3 atOpen;
    private int atRung;

    private void Start()
    {
        CloseChart();
        for (int i=0;i<9;i++) selected[i]=(i+1)%9;
        _Pulse();
    }
    private string Code(int cp) { return cp<10 ? "CP0"+cp : "CP"+cp; }

    private string Altitude(float height)
    {
        int dm=Mathf.RoundToInt(height*10f);
        return (dm/10)+"."+(dm%10);
    }
    private void Sign(int i,int highest)
    {
        int cp=selected[i]*4;
        Vector3 point=log.stations[cp].position;
        bool canTravel=highest>=0 && cp!=i*4;
        bool visited=(visits & (1<<selected[i]))!=0;
        string state=highest<0 ? "LOADING" : cp==i*4 ? "HERE" :
            cp<=highest ? "DONE" : visited ? "VISIT" : "NEW";
        destination[i].text=Code(i*4)+"  >  "+Code(cp)+"   "+Altitude(point.y+5648.88f)+" m   /   "+state;
        if (warpKeys!=null && i<warpKeys.Length && Utilities.IsValid(warpKeys[i]))
            warpKeys[i]._Destination(cp,highest,visited);
        available[i].SetActive(canTravel);
        targetPins[i].localPosition=Pin(point,2.68f,-.043f);
        targetPins[i].gameObject.SetActive(cp!=i*4);
    }
    // Same projection as Generator/atlas.py. Northernmost points at right.
    private Vector3 Pin(Vector3 p,float w,float depth)
    {
        return new Vector3(p.z*w/13920f,(.035f-p.x/13920f)*w,depth);
    }
    public void _Press(int camp,int mode,Vector3 at)
    {
        VRCPlayerApi player=Networking.LocalPlayer;
        if (!Utilities.IsValid(player) || camp<0 || camp>8 || mode<7 || mode>10) return;
        if (!(Vector3.Distance(at,player.GetPosition())<=3.45f)) return;
        if (mode==10) { _Toggle(); return; }
        if (mode==7 || mode==8) selected[camp]=(selected[camp]+(mode==7?8:1))%9;
        if (mode==9)
        {
            int target=selected[camp];
            // Never queue a loading-screen input. Only the lit WARP key
            // moves the player. Absorb a repeated press during relocation.
            if (target==camp || Time.time<nextWarp || !available[camp].activeSelf ||
                !log._Travel(4*target)) return;
            nextWarp=Time.time+.35f;
            CloseChart();
            // Set up a return trip without taking it automatically.
            selected[target]=camp;
            visits=log._Visits();
            for(int i=0;i<9;i++) Sign(i,seen);
            return;
        }
        Sign(camp,seen);
    }
    public void _Pulse()
    {
        int highest=log._Highest();
        int stops=log._Visits();
        if (seen!=highest || visits!=stops)
        {
            seen=highest;
            visits=stops;
            for (int i=0;i<9;i++) Sign(i,highest);
        }
        if (pocket.activeSelf)
        {
            Locate();
            if (party.panel.activeSelf) party._Refresh(0);
        }
        SendCustomEventDelayedSeconds(nameof(_Pulse),.35f);
    }
    // Resolve to a local path tangent, never a straight bearing to a CP.
    // Distances in the chart do not grant checkpoint or portal credit.
    private int leg;
    private float fraction;
    private float error;
    private int branch;
    private Vector3 fixedAt;
    private bool located;

    private void Match(Vector3 p,int begin,int end,int path)
    {
        // The editor verifies all six vertices in a five-segment block
        // are within 31 m (main) or 39 m (side) of vertex 2. The ball
        // is convex, so it contains the complete segments. Pad by the
        // 6 m guidance threshold. Preserve segment order for tied hits.
        float reach=path<0?1369f:2025f;
        for(int first=begin;first<end;first+=5)
        {
            if((p-course[first+2]).sqrMagnitude>reach) continue;
            for(int i=first;i<first+5;i++)
            {
                if(path==4 && i==begin+27)continue;
                Vector3 start=course[i];
                Vector3 step=course[i+1]-start;
                float t=Mathf.Clamp01(Vector3.Dot(p-start,step)/step.sqrMagnitude);
                float d=(p-(start+step*t)).sqrMagnitude;
                if(d<error)
                {
                    leg=i;
                    fraction=t;
                    error=d;
                    branch=path;
                }
            }
        }
    }

    // North runs to the right of this chart. East is down. Keep the
    // paper steady and turn just the chevron, even when the user turns
    // their head independently of the avatar. Looking straight up or down
    // has no azimuth, so use body yaw for the same fallback as the text.
    private Vector3 Heading(VRCPlayerApi player)
    {
        Vector3 face=player.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).rotation*Vector3.forward;
        if(face.x*face.x+face.z*face.z<.01f)face=player.GetRotation()*Vector3.forward;
        face.y=0;
        return face;
    }

    private void Point(VRCPlayerApi player)
    {
        Vector3 d=Heading(player);
        if (d.sqrMagnitude<.0001f) return;
        bearing.localRotation=Quaternion.LookRotation(Vector3.forward,new Vector3(d.x,d.z,0));
    }

    private string DistanceLabel(float metres)
    {
        if(metres<5f)return "<5 m";
        return "~"+(10*Mathf.Max(1,Mathf.RoundToInt(metres*.1f)))+" m";
    }

    // A fork is connected along 22.5 m at each end. Offer a choice
    // from 60 m before that edge to 17.5 m into it. Leave 5 m of shared
    // edge unused at the far end. Directions refer to the named travel
    // direction, not to the way the visitor happens to hold the map.
    private void Fork(float unit)
    {
        for(int k=0;k<5;k++)
        {
            float local=unit-75*sideCP[k];
            bool up=local<37.5f;
            float ahead=(up?10f-local:local-65f)*10f;
            if (ahead>60f || ahead< -17.5f) continue;
            int main=75*sideCP[k]+(up?10:65);
            int loop=2401+56*k+(up?0:55);
            Vector3 outwards=course[loop]-course[main];
            Vector3 facing=course[main+(up?1:-1)]-course[main];
            bool right=facing.z*outwards.x>facing.x*outwards.z;
            string id=k==0?"A":k==1?"B":k==2?"C":k==3?"D ICE":"E LADDER";
            string range=ahead<=0f?"HERE":DistanceLabel(ahead);
            string label=(up?"FACING UP":"FACING DOWN")+"  /  "+id+(right?" RIGHT":" LEFT")+"  /  "+range;
            if(forkLabel.text!=label) forkLabel.text=label;
            if(!forkBand.activeSelf) forkBand.SetActive(true);
            return;
        }
        if(forkBand.activeSelf) forkBand.SetActive(false);
    }

    private void Guide(VRCPlayerApi player,Vector3 p,int cp)
    {
        // A turn of the head updates the direction without walking the
        // samples again. The chart is world anchored and closes after 3 m.
        if(!located || (fixedAt-p).sqrMagnitude>0f)
        {
            fixedAt=p;
            located=true;
            error=999999f;
            Match(p,Mathf.Max(0,(cp-1)*75),Mathf.Min(2400,(cp+1)*75),-1);
            for(int k=0;k<5;k++)
            {
                if(cp!=sideCP[k] && cp!=sideCP[k]+1)continue;
                int start=2401+56*k;
                Match(p,start,start+55,k);
            }
        }
        if(error>36f || branch>=0) { if(forkBand.activeSelf) forkBand.SetActive(false); }
        if(error>36f)
        {
            guide.text="CHECK MARKERS    /    NEAR "+Code(cp);
            descent.text="RETURN TO THE MARKED TRAIL";
            return;
        }
        string path="MAIN";
        int next;
        int previous;
        float metres;
        float back;
        if(branch<0)
        {
            float unit=leg+fraction;
            // Ignore the small vertical offset on a spawn pad when the
            // feet are centred on the station in plan. Offsets along the
            // walk must not advance either counter before its junction.
            Vector3 shift=p-course[75*cp];
            if(shift.x*shift.x+shift.z*shift.z<.0001f)unit=75*cp;
            Fork(unit);
            next=Mathf.FloorToInt((unit+.001f)/75f)+1;
            previous=Mathf.FloorToInt((unit-.001f)/75f);
            metres=(next*75-unit)*10f;
            back=(unit-previous*75)*10f;
        }
        else
        {
            path=branch==0?"A":branch==1?"B":branch==2?"C":branch==3?"D":"E";
            previous=sideCP[branch];
            next=previous+1;
            int j=leg-2401;
            metres=sideRemaining[j]+fraction*(sideRemaining[j+1]-sideRemaining[j]);
            // Reverse arc length from the split, including the connector
            // and the first 100 m of the main route. The two ends of E
            // share horizontal coordinates but have separate elevations.
            int first=56*branch;
            float start=100f+Vector3.Distance(course[2401+first],course[previous*75+10]);
            back=start+(sideRemaining[first]-metres);
            int lip=2401+first+27;
            if(branch>=3 && (Vector3.Distance(p,course[lip])<6f || Vector3.Distance(p,course[lip+1])<6f))
            {
                guide.text=branch==3?"D    /    ICE BRIDGE    /    USE AT LIP":"E    /    CLIFF LADDER    /    USE AT LIP";
                descent.text="DOWN   /   "+Code(previous)+" "+DistanceLabel(back);
                return;
            }
        }
        Vector3 face=Heading(player);
        Vector3 tangent=course[leg+1]-course[leg];
        float forward=face.x*tangent.x+face.z*tangent.z;
        float right=face.z*tangent.x-face.x*tangent.z;
        bool axial=Mathf.Abs(forward)>=Mathf.Abs(right);
        string dir=axial?(forward>=0?"AHEAD":"BEHIND"):(right>=0?"RIGHT":"LEFT");
        string down=axial?(forward>=0?"BEHIND":"AHEAD"):(right>=0?"LEFT":"RIGHT");
        guide.text=next>32?"SUMMIT    /    CP32    /    24 km":
            path+"   /   UP "+dir+"   /   "+Code(next)+" "+DistanceLabel(metres);
        descent.text=previous<0?"BASE CAMP    /    CP00    /    0 km":
            path+"   /   DOWN "+down+"   /   "+Code(previous)+" "+DistanceLabel(back);
    }
    private void Locate()
    {
        VRCPlayerApi player=Networking.LocalPlayer;
        if (!Utilities.IsValid(player)) { CloseChart(); return; }
        Vector3 p=player.GetPosition();
        if (atRung!=log._Flight() || Vector3.Distance(atOpen,p)>3f) { CloseChart(); return; }
        int cp=0;
        float best=1e10f;
        for (int i=0;i<33;i++)
        {
            float d=(log.stations[i].position-p).sqrMagnitude;
            if (d<best) { cp=i; best=d; }
        }
        pointer.localPosition=Pin(p,1.08f,-.009f);
        bearing.localPosition=Pin(p,1.08f,-.014f);
        Point(player);
        if (atRung==0) Guide(player,p,cp);
        else
        {
            if(forkBand.activeSelf) forkBand.SetActive(false);
            guide.text="E    /    "+(atRung>0?"UP "+atRung:"DOWN "+(-atRung))+" OF 24    /    K OR R GRIP";
            descent.text="RETURN   /   L OR HOLD R GRIP 0.8 s";
        }
        reading.text="NEAR "+Code(cp)+"    /    "+Altitude(p.y+5649f)+" m    /    "+(seen<0?"LOADING":"BEST "+Code(seen));
    }
    private void Relief(bool active)
    {
        sheet.enabled=!active;
        pointer.gameObject.SetActive(!active);
        bearing.gameObject.SetActive(!active);
        if (active) party._Show();
        else party._Hide();
    }
    private void CloseChart()
    {
        rightGrip=-1f;
        if (party.panel.activeSelf) Relief(false);
        pocket.SetActive(false);
    }
    public void _Toggle()
    {
        if (pocket.activeSelf) { CloseChart(); return; }
        VRCPlayerApi player=Networking.LocalPlayer;
        if (!Utilities.IsValid(player)) return;
        VRCPlayerApi.TrackingData view=player.GetTrackingData(VRCPlayerApi.TrackingDataType.Head);
        Vector3 ahead=Heading(player);
        if (ahead.sqrMagnitude<.0001f) return;
        Quaternion facing=Quaternion.LookRotation(ahead);
        // A world-anchored map avoids steering a viewer's head or hands.
        located=false;
        atOpen=player.GetPosition();
        atRung=log._Flight();
        // Draw a nearer, proportionally smaller chart at a rung, at
        // the same apparent angle, clear of the wall in a neutral stance.
        float scale=atRung==0?1f:.715f;
        pocket.transform.localScale=new Vector3(scale,scale,scale);
        pocket.transform.rotation=facing;
        pocket.transform.position=view.position+facing*(new Vector3(0,.018f,.82f)*scale);
        partyHint.SetActive(atRung==0);
        pocket.SetActive(true);
        Locate();
    }
    private void Update()
    {
        if (Input.GetKeyDown(KeyCode.J)) _Toggle();
        if (!pocket.activeSelf) return;
        VRCPlayerApi player=Networking.LocalPlayer;
        if (atRung==0 && log._Flight()==0)
        {
            if (Input.GetKeyDown(KeyCode.P)) Relief(!party.panel.activeSelf);
            else if (party.panel.activeSelf)
            {
                if (Input.GetKeyDown(KeyCode.N)) party._Refresh(1);
                else if (Input.GetKeyDown(KeyCode.B)) party._Refresh(4);
            }
        }
        if (Utilities.IsValid(player) && !party.panel.activeSelf) Point(player);
    }
    public override void InputGrab(bool value,UdonInputEventArgs args)
    {
        VRCPlayerApi player=Networking.LocalPlayer;
        if (!Utilities.IsValid(player) || !player.IsUserInVR()) return;
        float now=Time.time;
        if (args.handType==HandType.RIGHT)
        {
            // A ladder owns the entire right grip gesture until landing.
            if (!pocket.activeSelf || atRung!=0 || log._Flight()!=0) { rightGrip=-1f; return; }
            if (value) { if (rightGrip<0f) rightGrip=now; return; }
            if (rightGrip<0f) return;
            float hold=now-rightGrip;
            rightGrip=-1f;
            if (!party.panel.activeSelf) Relief(true);
            else if (hold>=1.1f) Relief(false);
            else party._Refresh(hold>=.5f?4:1);
            return;
        }
        if (!value || args.handType!=HandType.LEFT) return;
        if (previousGrip>=0 && now-previousGrip<.42f)
        {
            previousGrip=-1f;
            _Toggle();
        }
        else previousGrip=now;
    }
    public override void OnPlayerRespawn(VRCPlayerApi player)
    {
        if (player.isLocal) { CloseChart();previousGrip=-1f; }
    }
}
