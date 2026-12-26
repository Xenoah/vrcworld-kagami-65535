using UdonSharp;
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiControl : UdonSharpBehaviour
{
    public KagamiSignal signal;
    public KagamiHydro hydro;
    public KagamiClimate climate;
    public int mode;
    private void Start()
    {
        if (mode==0) InteractionText="鏡の左右を調整";
        if (mode==1) InteractionText="鏡の上下を調整";
        if (mode==2) InteractionText="鏡湖に自動で照準を合わせる";
        if (mode==3) InteractionText="受光器を開く ／ 受信後に返信";
        if (mode==4) InteractionText="水力発電の負荷を切り替える";
        if (mode==5) InteractionText="自分の降雪表示を切り替える";
        if (mode==6) InteractionText="自分の遠景表示を切り替える";
    }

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
