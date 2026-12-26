using System;
using System.Collections.Generic;
using UnityEngine;
using UdonSharpEditor;

// Work from the actual two vertices on each lip, not a second list of
// coordinates. Both authored surfaces are retained as MeshColliders.
public static partial class KagamiLayout
{
    static void Crossings(Dictionary<string,Vector3[]> paths,Transform parent,KagamiLog log)
    {
        var anchors=new Transform[4];
        log.landings=anchors;
        var dark=Paint("193643");var color=Paint("BE581E");var tint=Paint("276D68");
        for(int n=0;n<4;n++)
        {
            bool bridge=n<2;
            bool exit=n%2==1;
            string id=(bridge?"Pass17":"Pass19")+(exit?"B":"A");
            var path=paths[id];
            int j=exit?0:path.Length-2;
            Vector3 lip=(path[j]+path[j+1])*.5f;
            Vector3 right=(path[j+1]-path[j]).normalized*(bridge?-1f:1f);
            Vector3 along=Vector3.Cross(right,Vector3.up);
            // Facing into the obstacle from either direction.
            var t=Node("Approach "+id,parent,lip).transform;
            t.rotation=Quaternion.LookRotation(along*(exit?-1f:1f));
            var pad=Node("Dismount "+id,t,t.TransformPoint(0,.12f,-2.71f)).transform;
            pad.rotation=Quaternion.LookRotation(t.forward*(-1f));
            anchors[n]=pad;
            string title=bridge?"D  CROSS":exit?"E  DOWN":"E  UP";
            var x=1.375f;
            LocalBox(t,"Ladder post",new Vector3(x,.52f,-.97f),new Vector3(.085f,1.04f,.085f),dark,true);
            var key=LocalBox(t,"Cross "+id,new Vector3(x,1.11f,-1.05f),new Vector3(.782f,.326f,.152f),bridge?tint:color,true);
            Label(key.transform,title,Vector3.back*.085f,.0135f);
            var action=key.AddUdonSharpComponent<KagamiControl>();
            action.mode=n+11;action.crossing=log;
            UdonSharpEditorUtility.CopyProxyToUdon(action);
            if (!bridge)
            {
                LocalBox(t,"Step post",new Vector3(-x,.52f,-.97f),new Vector3(.085f,1.04f,.085f),dark,true);
                var step=LocalBox(t,"Steps "+id,new Vector3(-x,1.11f,-1.05f),new Vector3(.864f,.392f,.152f),tint,true);
                Label(step.transform,exit?"24 STEP  v\nK / R GRIP":"24 STEP  ^\nK / R GRIP",Vector3.back*.085f,.0117f);
                var board=step.AddUdonSharpComponent<KagamiControl>();
                board.mode=n+13;board.crossing=log;
                UdonSharpEditorUtility.CopyProxyToUdon(board);
                if (!exit)
                {
                    var anchor=Node("Step datum",t,t.TransformPoint(0,0,-1.34f)).transform;
                    var carriage=Node("Local foothold",t,anchor.position).transform;
                    log.rungOrigin=anchor;log.foothold=carriage;
                    // One local support. Keep it outside the walkable scene at rest.
                    LocalBox(carriage,"Foot plate",new Vector3(0,-.035f,0),new Vector3(1.32f,.07f,1.32f),dark,true);
                    for (int side=-1;side<=1;side+=2)
                        LocalBox(carriage,"Plate trim",new Vector3(.633f*side,.002f,0),new Vector3(.042f,.004f,1.30f),color);
                    LocalBox(carriage,"Counter post",new Vector3(-.543f,.645f,.645f),new Vector3(.052f,1.29f,.056f),dark);
                    var meter=LocalBox(carriage,"Rung gauge",new Vector3(-.324f,1.385f,.765f),new Vector3(.54f,.252f,.026f),tint);
                    meter.transform.Rotate(0,-20,0);
                    log.rungDisplay=Label(meter.transform,"UP   1 / 24",Vector3.back*.019f,.0069f);
                    carriage.gameObject.SetActive(false);
                }
            }
            // Invisible physical guides match the visible hand ropes.
            if(bridge && !exit)
            {
                var v=paths["Pass17B"];
                float span=Vector3.Distance(lip,(v[0]+v[1])*.5f);
                if(Mathf.Abs(span-9.3f)>.004f)throw new InvalidOperationException("Span differs from ladder");
                var floor=Node("Ice crossing",t,t.TransformPoint(0,-.067f,span*.5f)).AddComponent<BoxCollider>();
                floor.size=new Vector3(1.55f,.134f,span);
                for(int side=-1;side<=1;side+=2)
                {
                    var rail=Node("Ice line",t,t.TransformPoint(.773f*side,.55f,span*.5f)).AddComponent<BoxCollider>();
                    rail.size=new Vector3(.084f,1.1f,span);
                }
            }
            if(!bridge && !exit)
            {
                var v=paths["Pass19B"];
                float rise=v[0].y-lip.y;
                if(Mathf.Abs(rise-7.2f)>.004f)throw new InvalidOperationException("Ladder rise");
                var wall=Node("Cliff face",t,t.TransformPoint(0,rise*.5f,-.215f)).AddComponent<BoxCollider>();
                wall.size=new Vector3(4.23f,rise,.43f);
                var back=Node("Cliff edge",t,t.TransformPoint(0,rise+.54f,.209f)).AddComponent<BoxCollider>();
                back.size=new Vector3(4.23f,1.08f,.32f);
            }
        }
    }
}
