"""Readability checks for the two saved views at each lab.
Run from Blender through visitors.py. Text bounds use Blender's built-in font.
"""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view


def readouts():
    scene=bpy.context.scene
    poses=['01 Arrival','02 Experiment']
    messages=[
        ['OPEN RECEIVER','HEAD 5 m','TURN TO WIND','CLOUD BASE','TRAPPED AIR','CLOSE SHADE','DIRECT   /','ALIGN THE TWO','ALIGN   X'],
        ['REPLY SENT','HEAD 5 m','UPWIND','CLOUD BASE','TRAPPED AIR','SHADE CLOSED','RELAY   /','SLOPE RANGE','BLUE  /']]
    layers=[bpy.data.collections[name] for name in poses]
    visibility=[c.hide_viewport for c in layers]
    for layer in layers:layer.hide_viewport=False
    bpy.context.view_layer.update()

    def nearby(objects,eye):
        # Cull with the world AABB. Entire meshes within range cast shadows
        # here, including transparent cut-outs, with no culling by face side.
        for o in objects:
            if o.type!='MESH':continue
            corners=[o.matrix_world@Vector(q)-eye for q in o.bound_box]
            if any(min(p[i] for p in corners)>10 or max(p[i] for p in corners)<-10 for i in range(3)):continue
            pts=[o.matrix_world@v.co for v in o.data.vertices]
            tree=BVHTree.FromPolygons(pts,[list(f.vertices) for f in o.data.polygons])
            yield o.name,tree
    # Collections 03-08 are portable and ladder examples on a separate layer.
    static=[o for o in scene.objects if not any(c.name[:2].isdigit() and 1<=int(c.name[:2])<=8 for c in o.users_collection)]
    count=0
    errors=[]
    line=1000
    for i in range(9):
        cam=scene.objects['%02d • Visitor'%(4*i)]
        common=list(nearby(static,cam.location))
        before=None
        for state,layer in enumerate(layers):
            header=messages[state][i]
            text,=[o for o in layer.objects if o.type=='FONT' and o.data.body.startswith(header)]
            if state==0:before=text.data.body
            else:assert text.data.body!=before
            lo=Vector([min(p[j] for p in text.bound_box) for j in range(3)])
            hi=Vector([max(p[j] for p in text.bound_box) for j in range(3)])
            assert hi.x>lo.x and hi.y>lo.y
            trees=common+list(nearby(layer.objects,cam.location))
            bad=[]
            for u in range(21):
                image=[]
                for v in range(7):
                    point=text.matrix_world@Vector((lo.x+(hi.x-lo.x)*u/20,lo.y+(hi.y-lo.y)*v/6,(lo.z+hi.z)*.5))
                    p=world_to_camera_view(scene,cam,point)
                    assert .01<p.x<.99 and .01<p.y<.99 and p.z>0,(i,header,p)
                    image.append(p.y)
                    vec=point-cam.location
                    assert vec.length<9
                    for name,tree in trees:
                        hit=tree.ray_cast(cam.location,vec.normalized(),vec.length-.003)
                        if hit[0] is not None:
                            bad.append((u,v,name,round(vec.length-hit[3],3)))
                            break
                    count+=1
                line=min(line,(max(image)-min(image))*810/len(text.data.body.splitlines()))
            if bad:errors.append((4*i,state,len(bad),bad[:3]))
    for layer,hide in zip(layers,visibility):layer.hide_viewport=hide
    bpy.context.view_layer.update()
    print('Blocked readout probes',errors)
    print('Minimum label height at 810p',round(line,2))
    assert not errors and line>12 and count==2646
    print('PASS 2646 rays to readout boxes at nine cameras in both states. Mesh geometry only. No Unity text or HMD test.')


if __name__=='__main__':
    readouts()
