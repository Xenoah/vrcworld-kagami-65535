using UdonSharp;
using UnityEngine;

// Each visitor can experiment independently. These displays never gate the public trail.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class KagamiInstrument : UdonSharpBehaviour
{
    public int checkpoint;
    public int rangeMeters;
    public Transform actuator;
    public GameObject reveal;
    public TextMesh display;
    public AudioSource tone;
    public AudioClip direct;
    public AudioClip relay;
    public Transform pathLamp;
    private int phase;

    private void Start()
    {
        if (checkpoint==8) InteractionText="風向計を回して風上を探す";
        if (checkpoint==12) InteractionText="雲の高さを変えて峰を数える";
        if (checkpoint==20) InteractionText="遮光板を開閉して星を探す";
        if (checkpoint==24) InteractionText="直接受信と中継を切り替える";
        if (checkpoint==28) InteractionText="測量器の照準を合わせる";
        Apply(false);
    }
    public override void Interact() { phase=(phase+1)%6; Apply(true); }

    private void Apply(bool sound)
    {
        if (checkpoint==8)
        {
            actuator.localRotation=Quaternion.Euler(0,phase*60f,0);
            reveal.SetActive(phase==3);
            display.text=phase==3 ? "UPWIND   /   6 m/s" : "TURN TO WIND   " + (phase*60) + " deg";
        }
        if (checkpoint==12)
        {
            actuator.localPosition=new Vector3(3.65f,1.04f+.17f*phase,.94f);
            display.text="CLOUD BASE    " + (5-phase) + " PEAKS";
        }
        if (checkpoint==16)
        {
            int count=phase==0?2:phase==1?4:phase==2?8:phase==3?11:phase==4?7:4;
            actuator.localPosition=new Vector3(2.60f+.42f*phase,1.55f,.85f);
            reveal.SetActive(phase==2 || phase==3);
            display.text="TRAPPED AIR   "+(phase+1)+"/6    "+count+" BUBBLES";
            InteractionText="氷の模型 "+(phase+1)+"/6　気泡 "+count+" 個 ／ 次の層へ";
        }
        if (checkpoint==20)
        {
            bool dark=phase%2==1;
            actuator.localPosition=new Vector3(3.65f,dark?2.19f:1.07f,.58f);
            reveal.SetActive(dark);
            display.text=dark ? "SHADE CLOSED   /   7 + 1" : "CLOSE SHADE   /   7 STARS";
            InteractionText=dark ? "北斗七星の模型　ミザールの左上にアルコル ／ 遮光板を開く" :
                "北斗七星の模型　遮光板を閉じ、暗い星を探す";
        }
        if (checkpoint==24)
        {
            bool linked=phase%2==1;
            actuator.localRotation=Quaternion.Euler(0,0,linked?-40f:35f);
            reveal.SetActive(linked);
            if (pathLamp!=null) pathLamp.localPosition=new Vector3(5.404f,linked?1.32f:1.99f,.505f);
            display.text=linked ? "RELAY   /   TWO PULSES" : "DIRECT   /   WEAK";
            InteractionText=linked ? "模擬信号　中継局が受信して再送 ／ 直接に戻す" :
                "模擬信号　この実験では尾根の陰で直接の信号が弱い ／ 中継に切替";
            if (sound) tone.PlayOneShot(linked?relay:direct);
        }
        if (checkpoint==28)
        {
            actuator.localPosition=new Vector3(3.65f+(phase-3)*.06f,1.59f,.167f);
            reveal.SetActive(phase==3);
            display.text=phase==3 ? "SLOPE RANGE   " + rangeMeters + " m" : "ALIGN THE TWO SIGHTS";
        }
    }
}
