"""Repeatable eye-height transect. The branch views read their foot positions from actual fork surfaces.
Blender renders only. Lighting is inherited from the saved study.
"""
import math, csv, os, sys
from pathlib import Path
import bpy
from mathutils import Vector

# Route sample, lateral offset, azimuth relative to ascent and pitch, in degrees.
# The projection is shared by all elevations and both study revisions.
poses={
    'junction':(3341,.73,32,1),
    'divide':(4241,-.83,-24,1),
    'ridgepath':(7541,.76,31,2),
    'join':(3556,1.2,151,0),
    'timber':(615,.1,-17,6),
    'lake':(3,-.4,164,3),
    'meadow':(2405,.18,-18,4),
    'heath':(2968,.3,10,10),
    'saddle':(3330,.12,-32,9),
    'tarn':(3660,.23,28,6),
    'snowline':(4011,0,-18,13),
    'scree':(4280,0,20,10),
    'icefall':(4807,.06,-11,11),
    'cirque':(5032,-.21,-15,11),
    'ridge':(6160,0,-37,10),
    'high':(7527,0,172,-9),
    'crest':(9170,0,156,-11),
    'peak':(9596,0,12,2),
    'rest':(2698,-.92,-29,0),
    'down':(5702,-.87,-149,0),
    'fork':(9598,-2.64,-49,1),
}
def setup():
    root=Path(__file__).resolve().parents[1]
    rows=list(csv.reader((root/'Generator/Route.csv').open()))[1:]
    scene=bpy.context.scene
    result={}
    for key,(index,x,yaw,pitch) in poses.items():
        p=list(map(float,rows[index]))
        view_name='Trail %05d m • %s'%(round(p[0]),key)
        angle=math.atan2(p[5],p[6])+math.radians(yaw)
        direction=Vector((math.sin(angle),math.cos(angle),math.tan(math.radians(pitch))))
        position=Vector((p[1]+p[6]*x,p[3]-p[5]*x,p[2]+1.6))
        assert abs(x)<p[7]-.5
        cam=scene.objects.get(view_name)
        if cam is None:
            data=bpy.data.cameras.new(view_name)
            data.lens=22;data.sensor_fit='HORIZONTAL';data.sensor_width=36
            data.clip_start=.05;data.clip_end=14500
            cam=bpy.data.objects.new(view_name,data)
            bpy.data.collections['Cameras'].objects.link(cam)
            cam.location=position
            cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
        assert (cam.location-position).length<.001
        result[key]=(cam,p)
    for name,cp,j,yaw in [('spur11',11,65,12),('spur14',14,119,-14),('spur25',25,123,156)]:
        # Read the current routes only. Read the exported vertices from the
        # actual open file. The eye sits over the middle of a cross-edge.
        meshes=[o.data for o in scene.objects if o.name.startswith('Byway%02d_'%cp)]
        if not meshes:continue
        mesh,=meshes
        def at(i):return (mesh.vertices[2*i].co+mesh.vertices[2*i+1].co)*.5
        point=at(j);v=at(j+1)-at(j-1)
        direction=math.atan2(v.x,v.y)+math.radians(yaw)
        look=Vector((math.sin(direction),math.cos(direction),.142 if yaw<90 else -.21))
        eye=point+Vector((0,0,1.6))
        cname='Branch CP%02d • %s'%(cp,name)
        cam=scene.objects.get(cname)
        if not cam:
            data=bpy.data.cameras.new(cname)
            data.lens=22;data.sensor_fit='HORIZONTAL';data.sensor_width=36
            data.clip_start=.05;data.clip_end=14500
            cam=bpy.data.objects.new(cname,data)
            bpy.data.collections['Cameras'].objects.link(cam)
            cam.location=eye
            cam.rotation_euler=look.to_track_quat('-Z','Y').to_euler()
        assert (cam.location-eye).length<.001
        result[name]=(cam,[(cp*300+40+j)*2.5,point.x,point.y,point.z,point.z+5649])
    return result

def shoot():
    scene=bpy.context.scene
    assert scene.render.engine=='CYCLES' and bpy.data.filepath
    dest=Path(__file__).resolve().parents[1]/'work'/os.getenv('SHOOT','transect')
    dest.mkdir(exist_ok=True)
    scene.render.use_persistent_data=True
    scene.render.resolution_x=int(os.getenv('WIDTH',1440))
    scene.render.resolution_y=scene.render.resolution_x*9//16
    scene.render.resolution_percentage=100
    scene.cycles.samples=int(os.getenv('SAMPLES',40))
    scene.cycles.seed=2026
    cams=setup()
    names=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(cams)
    prefix=os.getenv('SERIES','M15')
    for key in names:
        cam,p=cams[key]
        path=dest/('Kagami-'+prefix+'-'+key+'.png')
        if path.exists():raise FileExistsError(path)
        scene.camera=cam
        scene.render.filepath=str(path)
        print('SITE %s  route %.1f m  altitude %.1f m  eye 1.60 m'%(key,p[0],p[4]),flush=True)
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':shoot()
