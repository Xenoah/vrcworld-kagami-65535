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
