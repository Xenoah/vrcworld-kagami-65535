using TMPro;
using System.Linq;
using System.IO;
using UnityEngine;
using UnityEditor;
using UdonSharpEditor;

public static partial class KagamiLayout
{
    static KagamiClimate Weather(Transform[] pts,Transform geo,Transform misc,Transform[] pads)
    {
        var root=Node("Personal weather",misc,Vector3.zero);
        var weather=root.AddUdonSharpComponent<KagamiClimate>();
        var obj=Node("Local flurries",misc,Vector3.zero);
        obj.SetActive(false);
        obj.transform.rotation=Quaternion.LookRotation(new Vector3(.27f,-1f,.06f),Vector3.forward);
        var ps=obj.AddComponent<ParticleSystem>();
        var main=ps.main;
        main.loop=true;main.playOnAwake=true;
        main.startLifetime=4.5f;main.maxParticles=220;main.startSpeed=new ParticleSystem.MinMaxCurve(1.52f,1.96f);
        main.startSize=new ParticleSystem.MinMaxCurve(.016f,.044f);
        main.simulationSpace=ParticleSystemSimulationSpace.World;
        var shape=ps.shape;shape.enabled=true;shape.shapeType=ParticleSystemShapeType.Box;
        shape.scale=new Vector3(17,17,1.8f);
        var emission=ps.emission;emission.enabled=true;emission.rateOverTime=46;
        var shader=Shader.Find("Kagami/Flurry");
        if(!shader)throw new InvalidDataException("Import the Flurry shader first");
        var snow=new Material(shader);
        AssetDatabase.CreateAsset(snow,dest+"/Flurry.mat");
        weather.flakes=obj.GetComponent<ParticleSystemRenderer>();
        weather.flakes.sharedMaterial=snow;
        weather.shelter=pts.Concat(pads).Select(p=>p.position).ToArray();
        weather.drift=obj;
        weather.optional=geo.GetComponentsInChildren<MeshRenderer>(true)
            .Where(x=>x.name.StartsWith("Crags")||x.name.StartsWith("Cloud"))
            .Select(x=>x.gameObject).ToArray();
        weather.notices=new TMP_Text[9];
        for(int i=0;i<9;i++)
        {
            var t=pts[i*4];
            var pos=new Vector3(-2.91f,1.06f,-2.91f);
            var plate=LocalBox(t,"Local preferences",pos,new Vector3(1.46f,.38f,.12f),Paint("183744"));
            weather.notices[i]=Label(plate.transform,"SNOW AUTO   /   FULL",Vector3.back*.072f,.016f);
            LocalBox(t,"Stand",pos-Vector3.up*.58f,new Vector3(.12f,1.21f,.12f),Paint("54422B"));
            for(int j=0;j<2;j++)
            {
                var key=LocalBox(t,j==0?"Weather":"Vista",pos+new Vector3(j==0?-.355f:.355f,-.305f,-.056f),new Vector3(.68f,.22f,.135f),Paint("92552B"),true);
                Label(key.transform,j==0?"SNOW":"VISTA",Vector3.back*.078f,.019f);
                var button=key.AddUdonSharpComponent<KagamiControl>();
                button.climate=weather;button.mode=j+5;
                UdonSharpEditorUtility.CopyProxyToUdon(button);
            }
        }
        return weather;
    }
}
