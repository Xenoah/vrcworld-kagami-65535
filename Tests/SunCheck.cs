// Compile with KAGAMI_SUN_TEST to execute the exact editor rasterizer.
using System;
using System.IO;
using System.Text;
class SunCheck
{
    public static void Main(string[] args)
    {
        var r=new ushort[KagamiSun.Size*KagamiSun.Size];
        int tris=0;
        using(var f=new BinaryReader(File.OpenRead(args[0]))) {
            if(Encoding.ASCII.GetString(f.ReadBytes(4))!="KAG1")throw new Exception("Park header");
            while(f.BaseStream.Position<f.BaseStream.Length) {
                var key=Encoding.ASCII.GetString(f.ReadBytes(40)).TrimEnd('\0');
                f.ReadBytes(6);
                int n=f.ReadInt32(),t=f.ReadInt32();
                if(!KagamiSun.Casts(key)){f.BaseStream.Position+=12L*(n+t);continue;}
                var p=new KagamiSun.Point[n];
                for(int i=0;i<n;i++)p[i]=new KagamiSun.Point(f.ReadSingle(),f.ReadSingle(),f.ReadSingle());
                for(int j=0;j<t;j++)KagamiSun.Triangle(r,p[f.ReadInt32()],p[f.ReadInt32()],p[f.ReadInt32()]);
                tris+=t;
            }
        }
        if(tris<1000000)throw new Exception("Missing mountains");
        Console.WriteLine("Sun triangles "+tris);
        var bytes=new byte[r.Length*2];Buffer.BlockCopy(r,0,bytes,0,bytes.Length);
        File.WriteAllBytes(args[1],bytes);
    }
}
