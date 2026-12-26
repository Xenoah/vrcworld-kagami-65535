using UdonSharp;
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiControl : UdonSharpBehaviour
{
    public KagamiSignal signal;
    public KagamiHydro hydro;
    public KagamiClimate climate;
    public int mode;
    public override void Interact()
    {
        if (mode==0) signal._Horizontal();
        if (mode==1) signal._Vertical();
        if (mode==2) signal._Assist();
        if (mode==3) signal._Receive();
        if (mode==4) hydro._ChangeLoad();
        if (mode==5) climate._Snow();
        if (mode==6) climate._Vista();
    }
}
