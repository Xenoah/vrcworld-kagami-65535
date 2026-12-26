using System;
using System.IO;
using UnityEngine;
using UnityEditor;
using UdonSharpEditor;

public static partial class KagamiLayout
{
    static AudioClip Clip(string name)
    {
        var clip=AssetDatabase.LoadAssetAtPath<AudioClip>("Assets/Kagami/Sound/"+name+".wav");
        if(!clip) throw new FileNotFoundException("Missing generated sound effect "+name);
        return clip;
    }

    static AudioSource Emitter(Transform parent,string label,AudioClip clip,float gain,bool loop)
    {
        var source=Node(label,parent,parent.position).AddComponent<AudioSource>();
        source.playOnAwake=false;
        source.clip=clip;
        source.loop=loop;
        source.volume=gain;
        source.spatialBlend=loop ? 0 : 1;
        source.rolloffMode=AudioRolloffMode.Linear;
        source.minDistance=1.5f;source.maxDistance=9;
        source.dopplerLevel=0;
        return source;
    }

    static void Museum(Transform[] pts,KagamiSignal signal)
    {
        var start=pts[0];
        var volume=LocalBox(start,"Local sound",new Vector3(3.04f,.687f,4.30f),new Vector3(1.46f,.36f,.22f),Paint("276D68"),true);
        var sound=volume.AddUdonSharpComponent<KagamiSound>();
        sound.stations=pts;
        sound.display=Label(volume.transform,"AUDIO   /   ON",Vector3.back*.121f,.020f);
        var names=new[]{"Lake","Falls","Meadow","Ice","Ridge"};
        sound.beds=new AudioSource[names.Length];
        for(int i=0;i<names.Length;i++)
            sound.beds[i]=Emitter(start,names[i],Clip(names[i]),0,true);
        sound.chime=Emitter(signal.transform,"Alignment cue",Clip("Align"),.14f,false);
        signal.chime=sound.chime;
        UdonSharpEditorUtility.CopyProxyToUdon(signal);
        var amber=Paint("FF991F",true);var blue=Paint("50C5EB",true);var white=Paint("F4F6F3",true);
        var titles=new[]{"WIND   /   TURN","CLOUDS   /   LIFT","ICE  /  SLIDE","SKY   /   SHADE","RADIO   /   LINK","SURVEY   /   AIM"};
        for(int index=0;index<6;index++)
        {
            int n=8+4*index;
            var t=pts[n];
            var boundary=Node("Instrument housing",t,t.TransformPoint(3.65f,1.22f,.95f)).AddComponent<BoxCollider>();
            boundary.size=new Vector3(3.21f,2.68f,1.67f);
            var key=LocalBox(t,titles[index],new Vector3(3.65f,.79f,-.055f),new Vector3(1.72f,.32f,.16f),Paint("3F5363"),true);
            Label(key.transform,titles[index],Vector3.back*.088f,.018f);
            var lab=key.AddUdonSharpComponent<KagamiInstrument>();
            lab.checkpoint=n;
            lab.rangeMeters=Mathf.RoundToInt(Vector3.Distance(t.position,pts[32].position));
            lab.display=Label(t,"OBSERVE",new Vector3(3.65f,2.51f,n==20?-.034f:1.56f),.021f);
            var p=Node("Actuator",t,t.position).transform;
            var reveal=Node("Finding",t,t.position).transform;
            lab.actuator=p;lab.reveal=reveal.gameObject;
            if (n==8)
            {
                p.localPosition=new Vector3(3.65f,1.43f,.94f);
                LocalBox(p,"Wind arrow",Vector3.zero,new Vector3(1.21f,.044f,.071f),amber);
                for(int dir=-1;dir<=1;dir+=2)
                    LocalBox(p,"Arrow tip",new Vector3(.49f,0,dir*.066f),new Vector3(.27f,.064f,.048f),white).transform.Rotate(0,dir*32,0);
                for(int j=0;j<3;j++) LocalBox(reveal,"Aligned pennant",new Vector3(4.37f+j*.29f,1.95f,1.47f),new Vector3(.19f,.105f,.028f),amber);
            }
            if(n==12) LocalBox(p,"Cloud shelf",Vector3.zero,new Vector3(2.83f,.054f,1.16f),white);
            if(n==16)
            {
                // Bracket the window from behind. Neither pointer crosses the sample.
                LocalBox(p,"Scanning beam",new Vector3(0,-.032f,.39f),new Vector3(.048f,.82f,.046f),Paint("193643"));
                for(int side=-1;side<=1;side+=2)
                {
                    LocalBox(p,"Scanner arm",new Vector3(0,side*.371f,0),new Vector3(.052f,.035f,.80f),amber);
                    LocalBox(p,"Sample limit",new Vector3(0,side*.371f,-.391f),new Vector3(.244f,.043f,.041f),amber);
                    LocalBox(p,"Sample tip",new Vector3(0,side*.324f,-.391f),new Vector3(.034f,.053f,.033f),white);
                }
                // Light both high-count windows together on the front edge.
                for(int j=0;j<2;j++)
                    LocalBox(reveal,"Air pair",new Vector3(3.44f+.42f*j,1.124f,.137f),new Vector3(.243f,.031f,.021f),blue);
            }
            if(n==20)
            {
                LocalBox(p,"Shade",Vector3.zero,new Vector3(2.77f,.19f,.85f),Paint("0F1C2B"));
                // Same projection as Generator/dipper.py. The CP origin is 12 cm above the deck.
                var ice=Paint("B1DDEE",true);
                LocalBox(reveal,"Alcor",new Vector3(2.79623f,1.81410f,1.327f),new Vector3(.007f,.007f,.003f),ice);
                LocalBox(reveal,"Alcor inset",new Vector3(4.57959f,1.72538f,1.327f),new Vector3(.034f,.034f,.003f),ice);
            }
            if(n==24)
            {
                p.localPosition=new Vector3(3.65f,1.39f,.647f);
                LocalBox(p,"Receiver needle",Vector3.up*.125f,new Vector3(.023f,.28f,.037f),amber);
                LocalBox(reveal,"Relay locked",new Vector3(3.65f,1.23f,.652f),new Vector3(.45f,.052f,.03f),blue);
                var board=Node("Signal diagram",t,t.TransformPoint(6.08f,1.175f,.63f)).AddComponent<BoxCollider>();
                board.size=new Vector3(1.60f,2.59f,.21f);
                lab.pathLamp=LocalBox(t,"Radio selection",new Vector3(5.404f,1.99f,.505f),
                    new Vector3(.092f,.097f,.036f),white).transform;
                lab.direct=Clip("Broken");lab.relay=Clip("Radio");
                lab.tone=Emitter(key.transform,"Receiver",lab.direct,.16f,false);
                sound.radio=lab.tone;
            }
            if(n==28)
            {
                LocalBox(p,"Adjustable",Vector3.zero,new Vector3(.023f,.285f,.01f),amber);
                LocalBox(t,"Target",new Vector3(3.65f,1.59f,.181f),new Vector3(.29f,.021f,.01f),white);
                LocalBox(reveal,"Survey lock",new Vector3(3.65f,1.59f,.143f),Vector3.one*.052f,blue);
            }
            reveal.gameObject.SetActive(false);
            UdonSharpEditorUtility.CopyProxyToUdon(lab);
        }
        UdonSharpEditorUtility.CopyProxyToUdon(sound);
    }
}
