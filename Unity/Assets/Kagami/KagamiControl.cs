using UdonSharp;
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiControl : UdonSharpBehaviour
{
    public KagamiSignal signal;
    public KagamiHydro hydro;
    public int mode;
    public override void Interact()
    {
        if (mode==0) signal._Horizontal();
        if (mode==1) signal._Vertical();
        if (mode==2) signal._Assist();
        if (mode==3) signal._Receive();
        if (mode==4) hydro._ChangeLoad();
    }
}
