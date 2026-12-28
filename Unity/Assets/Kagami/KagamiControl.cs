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
    private bool labelled;
    // Display only. Atlas checks range and input. Log checks restoration.
    // Apply before or after Start without replacing a live label at startup.
    public void _Destination(int cp,int highest,bool visited)
    {
        if (mode!=9 || cp<0 || cp>32 || cp%4!=0) return;
        string place=cp==0?"鏡湖":cp==4?"裏見の滝":cp==8?"風の草原":cp==12?"白雲デッキ":
            cp==16?"氷河の書庫":cp==20?"星見峠":cp==24?"雷鳥無線局":cp==28?"測量の鞍部":"鏡影岳山頂";
        string here=(cp<10?"CP0":"CP")+cp+" "+place;
        InteractionText=highest<0 ? "登山記録を読み込み中" : cp==4*camp ? here+" ／ 現在地" :
            cp<=highest ? here+" へ移動 ／ 到達済み" :
            here+" へ移動 ／ "+(visited?"今回訪問済み":"未訪問")+"・記録対象外";
        labelled=true;
    }
    public void _Optics(int phase)
    {
        if (mode<0 || mode>3) return;
        labelled=true;
        if (mode==3)
        {
            InteractionText=phase==6 ? "試験点灯 ／ 返信は不要です" :
                phase==5 ? "手動返信済み ／ 青点灯" :
                phase==3 || phase==4 ? "受信しました ／ 山頂へ手動返信" :
                phase==2 ? "信号を待っています ／ 到着後に返信" :
                phase==1 ? "受光器を開きました ／ 受信待ち" : "受光器を開く ／ 受信後に返信";
            return;
        }
        InteractionText=phase>=2 && phase<=5 ? "通信終了後に調整できます" :
            mode==0 ? "鏡の左右を調整" : mode==1 ? "鏡の上下を調整" : "鏡湖に自動で照準を合わせる";
    }

    private void Start()
    {
        if (mode>=0 && mode<=3 && !labelled) _Optics(0);
        if (mode==4) InteractionText="水力発電の負荷を切り替える";
        if (mode==5) InteractionText="自分の降雪表示を切り替える";
        if (mode==6) InteractionText="自分の遠景表示を切り替える";
        if (mode==7) InteractionText="前のキャンプを表示";
        if (mode==8) InteractionText="次のキャンプを表示";
        if (mode==9 && !labelled) InteractionText="登山記録を読み込み中";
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
