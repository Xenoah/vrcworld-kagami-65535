"""Add the optional Mono scene dump to Blender for eye-level exhibit inspection.
Text uses Blender's built-in font and approximate metrics. No SDK assets are used.
"""
import bpy,csv
from mathutils import Matrix,Vector

def install(path,link,material,collection):
    if not path.exists():raise FileNotFoundError('First run Tests/SceneModel.cs for this build')
    def xyz(q):return Vector((float(q[0]),float(q[2]),float(q[1])))
    # There is no external font, linked asset, or reference back to the TSV.
    for row in csv.reader(path.open(encoding='utf-8'),delimiter='\t'):
        kind,name=row[:2]
        if kind=='trigger' or (kind!='text' and row[17]=='-'):continue
        x,y,z=xyz(row[5:8]),xyz(row[8:11]),xyz(row[11:14])
        pos=xyz(row[2:5])
        if kind=='text':
            data=bpy.data.curves.new('Readout','FONT')
            data.body=row[18].replace('|','\n')
            data.align_x='CENTER';data.align_y='CENTER'
            data.size=float(row[19])*7.15;data.space_line=1.1;data.resolution_u=4
            data.materials.append(material('FFDB88','Readout'))
            o=link(bpy.data.objects.new('Readout',data),collection)
            o.matrix_world=Matrix((x,y,-z)).transposed().to_4x4()
            o.location=pos
            continue
        size=list(map(float,row[14:17]))
        points=[]
        for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
            points.append(pos+.5*(x*(size[0]*a)+z*(size[2]*b)+y*(size[1]*c)))
        data=bpy.data.meshes.new(name)
        data.from_pydata(points,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        data.materials.append(material(row[17],'Fixture'))
        o=link(bpy.data.objects.new(name,data),collection)
        if min(size)>.08:
            b=o.modifiers.new('Machined rim','BEVEL');b.width=.012;b.segments=2
