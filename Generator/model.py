import bpy,struct,os,csv,math,mathutils
from pathlib import Path
from mathutils import Vector
os.chdir(Path(__file__).resolve().parent)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name="KAGAMI | 1 to 1"
scene.unit_settings.system='METRIC'
groups={}
for name in ['01  Trail | 32 sectors','02  Shoulders','03  Relief | study','04  Markers + mirrors','05  Stations | every 750 m','06  Map overlay | hide for true scale','07  Cameras']:
 coll=bpy.data.collections.new(name);scene.collection.children.link(coll);groups[int(name[1])]=coll
mats={}
def mat(col):
 if col not in mats:
  m=bpy.data.materials.new('Park '+col)
  c=[(int(col[k:k+2],16)/255.)**2.2 for k in (0,2,4)]+[1.]
  m.diffuse_color=c
  m.use_nodes=True
  m.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=c
  mats[col]=m
 return mats[col]
def mesh(name,col,v,t,g):
 data=bpy.data.meshes.new(name);data.from_pydata(v,[],t);data.update()
 data.materials.append(mat(col));o=bpy.data.objects.new(name,data);groups[g].objects.link(o);return o
f=open('Park.bin','rb'); assert f.read(4)==b'KAG1'
while h:=f.read(54):
 name,col,n,k=struct.unpack('<40s6sii',h)
 name=name.decode().rstrip('\0')
 v=[(x,z,y)for x,y,z in struct.iter_unpack('<fff',f.read(n*12))]
 t=[(a,c,b)for a,b,c in struct.iter_unpack('<iii',f.read(k*12))]
 g=1 if name.startswith('Deck') else 2 if name.startswith(('West','East')) else 3 if name.startswith(('Lake','Massif')) else 4
 o=mesh(name,col.decode(),v,t,g)
 if g==1:o['chainage_start_m']=int(name[-2:])*750
f.close()
P=[list(map(float,row))for row in list(csv.reader(open('Route.csv')))[1:]]
for i,p in enumerate(P[::300]):
 o=bpy.data.objects.new('CP%02d   %.1f m   %.2f km'%(i,p[4],p[0]*.001),None)
 groups[5].objects.link(o);o.location=(p[1],p[3],p[2]);o.empty_display_size=4;o.empty_display_type='ARROWS'
 o.rotation_euler[2]=-math.atan2(p[5],p[6]);o['altitude']=p[4];o['chainage']=p[0]
curve=bpy.data.curves.new("Plan trace","CURVE");curve.dimensions='3D';curve.bevel_depth=17;curve.bevel_resolution=2
sp=curve.splines.new('POLY');sp.points.add(len(P[::4])-1)
for point,p in zip(sp.points,P[::4]): point.co=(p[1],p[3],p[2]+40,1)
line=bpy.data.objects.new('Trace | diagram only',curve);groups[6].objects.link(line)
curve.materials.append(mat('FF7025'));line.show_in_front=True
for i,p in enumerate(P[::1200]):
 x,y,z=p[1],p[3],p[2]+40
 m=mesh('Hub %02d'%i,'FFDA77',[(x+a*77,y+b*77,z+c*85) for a,b,c in [(0,0,1),(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,-1)]],[(0,j,j%4+1)for j in range(1,5)]+[(5,j%4+1,j)for j in range(1,5)],6)
 m.show_in_front=True
groups[6].hide_render=True
def cam(name,loc,target,ortho=None):
 data=bpy.data.cameras.new(name);data.clip_end=60000
 o=bpy.data.objects.new(name,data);o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();groups[7].objects.link(o)
 if ortho:data.type='ORTHO';data.ortho_scale=ortho
 else:data.lens=21
 return o
scene.camera=cam('01 | Side overview',(15400,-5800,9200),(0,0,0),18800)
cam('02 | Base',(P[0][1],P[0][3]+2,P[0][2]+1.65),(P[0][1]-15,P[0][3]+50,P[0][2]+9))
cam('03 | Summit',(P[-1][1],P[-1][3]-2,P[-1][2]+1.65),(P[-1][1]+5,P[-1][3]-40,P[-1][2]-11))
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  s=a.spaces.active;s.clip_start=.20;s.clip_end=70000;s.overlay.show_floor=False;s.overlay.show_axis_x=False;s.overlay.show_axis_y=False
  s.shading.type='SOLID';s.shading.color_type='MATERIAL'
  s.region_3d.view_distance=11400;s.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion();s.region_3d.view_perspective='ORTHO'
scene['datum']='Altitude = Blender Z + 5649 m. Unity X,Y,Z = Blender X,Z,Y.'
scene['overlay']='Disable collection 06 to hide enlarged route trace. Trail widths in 01 are actual size.'
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'Kagami-6553p5.blend'),compress=True)
