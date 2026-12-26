using UdonSharp;
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiControl : UdonSharpBehaviour
{
    public KagamiSignal signal;
    public KagamiHydro hydro;
    public KagamiClimate climate;
    public KagamiAtlas atlas;
    public KagamiLog crossing;
    public int camp;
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
        if (mode==7) InteractionText="前のキャンプを表示";
        if (mode==8) InteractionText="次のキャンプを表示";
        if (mode==9) InteractionText="選択した訪問済みキャンプへ移動";
        if (mode==11 || mode==12) InteractionText="氷の裂け目を渡る ／ 対岸の足場へ移動";
        if (mode==13) InteractionText="梯子を上る ／ 崖上の足場へ移動";
        if (mode==14) InteractionText="梯子を下りる ／ 崖下の足場へ移動";
        if (mode==15 || mode==16) InteractionText=(mode==15?"一段ずつ上る":"一段ずつ下る")+" ／ K・右握りで進む　L・右長握りで戻る";
        if (mode==10) InteractionText="自分の地形図を開閉 ／ J または左グリップを2回";
    }

    public override void Interact()
    {
        if (mode>=11 && mode<=14 && VRC.SDKBase.Utilities.IsValid(VRC.SDKBase.Networking.LocalPlayer) &&
            UnityEngine.Vector3.Distance(transform.position,VRC.SDKBase.Networking.LocalPlayer.GetPosition())<3.15f)
            crossing._Cross(mode-11);
        if ((mode==15 || mode==16) && VRC.SDKBase.Utilities.IsValid(VRC.SDKBase.Networking.LocalPlayer) &&
            UnityEngine.Vector3.Distance(transform.position,VRC.SDKBase.Networking.LocalPlayer.GetPosition())<3.15f)
            crossing._Board(mode-13);
        if (mode==0) signal._Horizontal();
        if (mode==1) signal._Vertical();
        if (mode==2) signal._Assist();
        if (mode==3) signal._Receive();
        if (mode==4) hydro._ChangeLoad();
        if (mode==5) climate._Snow();
        if (mode==6) climate._Vista();
        if (mode>=7 && mode<=10) atlas._Press(camp,mode,transform.position);
    }
}
