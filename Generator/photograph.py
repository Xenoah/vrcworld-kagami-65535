"""Build and photograph the exact exported Unity geometry in Blender Cycles."""
import bpy, math, sys, os, struct, csv
from mathutils import Vector
from pathlib import Path

root=Path(__file__).resolve().parents[1]
out=root/'work'/os.getenv('SHOOT','study38')
out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='鏡影岳  /  Summit 6553.5 m'
s.unit_settings.system='METRIC'
s.render.engine='CYCLES'
s.cycles.samples=int(os.getenv('SAMPLES','8'))
s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=2
s.cycles.use_denoising=False
s.render.resolution_x=int(os.getenv('WIDTH','960'));s.render.resolution_y=s.render.resolution_x*9//16
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=.02
s.render.film_transparent=False
coll={}
def link(o,group):
    if group not in coll:
        coll[group]=bpy.data.collections.new(group);s.collection.children.link(coll[group])
    coll[group].objects.link(o);return o
def rgb(col):
    return tuple((int(col[k:k+2],16)/255)**2.2 for k in (0,2,4))+(1.,)
def nodes(t):
    def add(typ,**attrs):
        node=t.nodes.new('ShaderNode'+typ)
        for k,v in attrs.items():setattr(node,k,v)
        return node
    def connect(o,idx,i,key):t.links.new(o.outputs[idx],i.inputs[key])
    return add,connect
world=bpy.data.worlds.new('Alpenglow')
world.use_nodes=True;s.world=world
add,wire=nodes(world.node_tree)
sky=add('TexSky');sky.sky_type='NISHITA';sky.sun_elevation=.31;sky.sun_rotation=2.55
sky.altitude=2000;sky.air_density=1.12;sky.dust_density=2.4;sky.sun_disc=False
bg=world.node_tree.nodes.get('Background')
bg.inputs[1].default_value=.31
# A pale, diffuse lower hemisphere fills the nadir of the analytic sky
# when looking downhill over a distant ridge from above the cloud deck.
sky_dir=add('TexCoord')
z=add('SeparateXYZ');wire(sky_dir,'Generated',z,'Vector')
fade=add('MapRange');wire(z,'Z',fade,'Value')
fade.inputs['From Min'].default_value=-.158
fade.inputs['From Max'].default_value=.006
veil=add('MixRGB');wire(fade,0,veil,0)
veil.inputs[1].default_value=(.67,1.08,1.55,1)
wire(sky,0,veil,2);wire(veil,0,bg,0)
sun=bpy.data.lights.new('West light','SUN');sun.energy=4.6;sun.angle=.065;sun.color=(1,.72,.46)
obj=link(bpy.data.objects.new('Sun',sun),'Light')
obj.rotation_euler=Vector((.35,.56,-.98)).to_track_quat('-Z','Y').to_euler()
def mountain(bs,add,wire,c,tread=False):
    """Mottled height zones, exposed rock on steep faces and distance haze."""
    g=add('NewGeometry')
    def op(mode,a,b):
        n=add('Math',operation=mode)
        for i,m in enumerate((a,b)):
            if isinstance(m,tuple):wire(*m,n,i)
            else:n.inputs[i].default_value=m
        return n,0
    def channel(key):
        n=add('SeparateXYZ');wire(g,key,n,0)
        return n,'Z'
    def grain(size,detail):
        n=add('TexNoise');wire(g,'Position',n,0)
        n.inputs['Scale'].default_value=size
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.648
        return n,0
    def color(source,levels):
        ramp=add('ValToRGB');r=ramp.color_ramp
        r.interpolation='EASE'
        r.elements.remove(r.elements[1])
        for i,(pos,col) in enumerate(levels):
            v=r.elements.new(pos) if i else r.elements[0]
            v.position=pos;v.color=col if isinstance(col,tuple) else rgb(col)
        wire(*source,ramp,0)
        return ramp,0
    def mix(f,a,b,method='MIX'):
        m=add('MixRGB',blend_type=method)
        for i,v in enumerate((f,a,b)):
            if isinstance(v,tuple) and len(v)==2:wire(*v,m,i)
            else:m.inputs[i].default_value=v
        return m,0
    broad=grain(.0047,5);middle=grain(.090,4);fine=grain(1.54,3)
    height=op('ADD',channel('Position'),2729)
    height=op('ADD',height,op('MULTIPLY',broad,666))
    height=op('ADD',height,op('MULTIPLY',middle,276))
    height=op('DIVIDE',height,4104.5)
    vegetation=color(height,[((h-2449)/4104.5,c) for h,c in (
        (2520,'173D35'),(2777,'254F42'),(3072,'637644'),(3219,'989D50'),
        (3405,'847445'),(3598,'645B4E'),(3828,'545C63'),(4034,'73949F'),
        (4168,'A4C5D2'),(4412,'DFEBF0'),(5496,'EFF8FD'))])
    grade=op('ADD',channel('Normal'),op('MULTIPLY',middle,.113))
    cover=color(grade,[(.444,'282828'),(.84,'FFFFFF')])
    base=mix(cover,rgb('3D4A5B'),vegetation)
    tint=mix(.069,base,c)
    shade=color(middle,[(.26,'565C63'),(.48,'C7CBD0'),(.71,'FFFFFF')])
    base=mix(.82,tint,shade,'MULTIPLY')
    mottled=color(fine,[(.26,'5F5348'),(.66,'FFFFFF')])
    base=mix(.58,base,mottled,'MULTIPLY')
    if tread:
        # The same three fields and edge weights as the Unity material.
        # Rebuild the C# layout's signed profile at every pair of walk vertices.
        import numpy as np
        image=bpy.data.images.new('KAGAMI • trail field',512,512,alpha=True)
        image.alpha_mode='CHANNEL_PACKED'
        image.colorspace_settings.name='Non-Color'
        raw=np.fromfile(root/'Unity/Assets/Kagami/Editor/Strata.bytes',np.uint8)
        assert len(raw)==512*512*4
        image.pixels.foreach_set(raw.astype('f')/255.)
        image.update();image.pack()
        stones=bpy.data.images.new('KAGAMI • gravel',512,512,alpha=True)
        stones.alpha_mode='CHANNEL_PACKED'
        stones.colorspace_settings.name='Non-Color'
        tile=raw.reshape(-1,4).copy()
        tile[:,1:3]=np.fromfile(root/'Unity/Assets/Kagami/Editor/Gravel.bytes',np.uint8).reshape(-1,2)
        stones.pixels.foreach_set(tile.astype('f').ravel()/255.)
        stones.update();stones.pack()

        def plus(a,b):return op('ADD',a,b)
        def times(a,b):return op('MULTIPLY',a,b)
        def axes(x,y,tex=image):
            v=add('CombineXYZ')
            wire(*x,v,0);wire(*y,v,1)
            tile=add('TexImage');tile.image=tex;tile.extension='REPEAT';tile.interpolation='Linear'
            wire(v,0,tile,0)
            sample=add('SeparateXYZ');wire(tile,'Color',sample,0)
            return (sample,0),(sample,1),(sample,2),(tile,'Alpha')
        def smooth(value,lo,hi):
            t=add('MapRange');t.interpolation_type='SMOOTHSTEP';t.clamp=True
            for i,v in enumerate((value,lo,hi)):
                if isinstance(v,tuple):wire(*v,t,i)
                else:t.inputs[i].default_value=v
            return t,'Result'
        def shift(source,factor):return times(plus(source,-.5),factor)

        coord=add('SeparateXYZ');wire(g,'Position',coord,0)
        x,z,y=(coord,0),(coord,1),(coord,2)
        a=times(plus(x,times(y,.191)),.073)
        b=times(plus(z,times(y,-.294)),.073)
        big,_,_,_=axes(times(a,.039),times(b,.039))
        spot,grey,_,veins=axes(times(plus(times(a,.72),times(b,-.69)),.226),
                         times(plus(times(b,.72),times(a,.69)),.226))
        red,grit,relief,lichen=axes(times(plus(x,times(y,.051)),.219),
                             times(plus(z,times(y,-.087)),.219),stones)
        uv=add('UVMap');uv.uv_map='Trail'
        profile=add('SeparateXYZ');wire(uv,0,profile,0)
        wear=(profile,1)
        edge=plus(plus(.43,times(wear,.34)),plus(shift(spot,.43),plus(shift(red,.31),shift(lichen,.14))))
        edge=op('MINIMUM',.83,op('MAXIMUM',.34,edge))
        side=op('ABSOLUTE',(profile,0),0)
        shoulder=smooth(side,plus(edge,-.17),plus(edge,.157))
        packed=times(op('SUBTRACT',1.,shoulder),plus(.69,times(.292,wear)))
        elevation=plus(plus(y,5649),plus(shift(big,176),shift(grey,59)))
        soil=rgb('7A5135')
        for lo,hi,paint in [(2600,3330,'A2815C'),(3350,3840,'5F5F5D'),(3930,4520,'78909A'),(4530,6400,'B4C8D6')]:
            soil=mix(smooth(elevation,lo,hi),soil,rgb(paint))
        def bounded(x,lo,hi):return op('MINIMUM',hi,op('MAXIMUM',lo,x))
        def opposite(x):return op('SUBTRACT',1.,x)
        drift=times(bounded(plus(shift(veins,.56),shift(spot,.19)),-.165,.165),opposite(wear))
        wide=bounded(plus(plus(.153,times(.25,wear)),plus(shift(spot,.12),shift(lichen,.105))),.14,.46)
        axis=op('ABSOLUTE',op('SUBTRACT',(profile,0),drift),0)
        trace=opposite(smooth(axis,plus(wide,-.098),plus(wide,.092)))
        bare=opposite(times(.64,smooth(elevation,4070,4950)))
        exposed=times(opposite(times(.37,trace)),bare)
        path=times(packed,opposite(times(.49,times(opposite(wear),opposite(trace)))))
        pebbles=plus(times(2.07,plus(grit,-.48)),times(.39,plus(relief,-.278)))
        dust=plus(plus(.976,shift(red,.32)),plus(shift(lichen,.16),times(-.09,trace)))
        tone=op('MAXIMUM',.14,plus(dust,times(exposed,pebbles)))
        base=mix(path,base,mix(1.,soil,tone,'MULTIPLY'))
        # The secondary UV is zero outside the two snow saddles.
        boots=add('UVMap');boots.uv_map='Boots'
        stamp=add('SeparateXYZ');wire(boots,0,stamp,0)
        stepno=(stamp,1)
        stride=plus(op('FRACT',stepno,0),-.5)
        side=plus(times(op('FLOOR',times(op('FRACT',times(stepno,.5),0),2.),0),2.),-1.)
        lateral=op('ABSOLUTE',op('SUBTRACT',(stamp,0),times(side,plus(.105,times(.039,stride)))),0)
        def capsule(scale,centre,axis):
            cross=times(lateral,scale)
            reach=times(plus(stride,centre),axis)
            return plus(times(cross,cross),times(reach,reach))
        toe=capsule(13.,-.078,6.65)
        heel=capsule(16.,.132,10.1)
        sole=op('SQRT',op('MINIMUM',toe,heel),0)
        instep=smooth(op('ABSOLUTE',plus(stride,.048),0),.009,.051)
        dent=opposite(smooth(sole,.72,1.09))
        berm=op('SUBTRACT',opposite(smooth(sole,1.06,1.42)),dent)
        span=times(smooth(stepno,53.,100.),opposite(smooth(stepno,1086.,1135.)))
        weather=smooth(plus(veins,shift(red,.22)),.31,.54)
        view=add('CameraData')
        reveal=times(span,times(weather,opposite(smooth((view,'View Distance'),9.,19.))))
        printmask=times(reveal,op('SUBTRACT',times(.092,berm),times(plus(.122,times(.195,instep)),dent)))
        base=mix(1.,base,plus(1.,printmask),'MULTIPLY')
        bs.inputs['Roughness'].default_value=.83
    wire(*base,bs,'Base Color')
    for field,distance,strength in [(middle,1.13,.43),(fine,.094,.66)]:
        b=add('Bump')
        b.inputs['Strength'].default_value=strength
        b.inputs['Distance'].default_value=distance
        wire(*field,b,'Height')
        if field==fine:wire(layer,0,b,'Normal')
        layer=b
    if tread:
        chip=add('Bump')
        chip.inputs['Distance'].default_value=.029;chip.inputs['Strength'].default_value=.55
        wire(*times(times(exposed,relief),packed),chip,'Height');wire(layer,0,chip,'Normal')
        compact=add('Bump')
        compact.inputs['Distance'].default_value=.057;compact.inputs['Strength'].default_value=.58
        wire(*printmask,compact,'Height');wire(chip,0,compact,'Normal')
        layer=compact
    wire(layer,0,bs,'Normal')
    cam=add('CameraData')
    mist=op('MINIMUM',op('MULTIPLY',(cam,'View Distance'),.000029),.29)
    bs.inputs['Emission Color'].default_value=rgb('BED9EC')
    wire(*mist,bs,'Emission Strength')

leafcolors={'123737','1F5141','1B4241','336047','284840','426A51','754225','D68A32'}
def fir_surface(bs,add,wire,color):
    import numpy as np
    image=bpy.data.images.get('KAGAMI • fir')
    if not image:
        data=np.fromfile(root/'Unity/Assets/Kagami/Editor/Bough.bytes',np.uint8)
        image=bpy.data.images.new('KAGAMI • fir',256,256,alpha=True)
        image.alpha_mode='CHANNEL_PACKED'
        image.colorspace_settings.name='Non-Color'
        image.pixels.foreach_set(data.astype('f')/255.)
        image.update();image.pack()
    uv=add('UVMap');uv.uv_map='Needles'
    tile=add('TexImage');tile.image=image;tile.extension='EXTEND';tile.interpolation='Linear'
    # Restore the full spray near the stem on each folded triangle.
    # Conventional linear UVs leave foliage cut off at the straight sides.
    axis=add('SeparateXYZ');wire(uv,0,axis,0)
    width=add('Math',operation='MULTIPLY_ADD')
    width.label='Branch width'
    wire(axis,1,width,0);width.inputs[1].default_value=.92;width.inputs[2].default_value=.08
    center=add('Math',operation='SUBTRACT')
    wire(axis,0,center,0);center.inputs[1].default_value=.5
    lateral=add('Math',operation='DIVIDE')
    wire(center,0,lateral,0);wire(width,0,lateral,1)
    restore=add('Math',operation='ADD')
    wire(lateral,0,restore,0);restore.inputs[1].default_value=.5
    corrected=add('CombineXYZ')
    wire(restore,0,corrected,0);wire(axis,1,corrected,1);wire(corrected,0,tile,0)
    sample=add('SeparateXYZ');wire(tile,'Color',sample,0)
    mask=add('Math',operation='GREATER_THAN')
    wire(tile,'Alpha',mask,0);mask.inputs[1].default_value=.4
    wire(mask,0,bs,'Alpha')
    light=add('Math',operation='MULTIPLY_ADD')
    wire(sample,0,light,0);light.inputs[1].default_value=1.16;light.inputs[2].default_value=.58
    base=add('VectorMath',operation='SCALE')
    base.inputs[0].default_value=color[:3];wire(light,0,base,'Scale')
    bud=add('VectorMath',operation='SCALE')
    bud.inputs[0].default_value=tuple(i*j for i,j in zip(color,(.48,.35,.12)))
    wire(sample,2,bud,'Scale')
    tint=add('VectorMath',operation='ADD')
    wire(base,0,tint,0);wire(bud,0,tint,1)
    bark=add('MixRGB');wire(sample,1,bark,0);wire(tint,0,bark,1)
    bark.inputs[2].default_value=rgb('523C2D')
    wire(bark,0,bs,'Base Color');wire(bark,0,bs,'Emission Color')
    bs.inputs['Emission Strength'].default_value=.065

def cloud_surface(tree,bs,add,wire):
    """Translucent perimeter and mottling from the same field as Kagami/Cloud."""
    import numpy as np
    image=bpy.data.images.get('KAGAMI • cloud field')
    if not image:
        data=np.fromfile(root/'Unity/Assets/Kagami/Editor/Strata.bytes',np.uint8)
        image=bpy.data.images.new('KAGAMI • cloud field',512,512,alpha=True)
        image.alpha_mode='CHANNEL_PACKED'
        image.colorspace_settings.name='Non-Color'
        image.pixels.foreach_set(data.astype('f')/255.)
        image.update();image.pack()
    def math2(kind,a,b):
        node=add('Math',operation=kind)
        for i,v in enumerate((a,b)):
            if isinstance(v,tuple):wire(*v,node,i)
            else:node.inputs[i].default_value=v
        return node,0
    def smooth(source,start,end):
        node=add('MapRange')
        node.interpolation_type='SMOOTHSTEP';node.clamp=True
        node.inputs['From Min'].default_value=start
        node.inputs['From Max'].default_value=end
        wire(*source,node,'Value')
        return node,0
    def sample(coords,frequency):
        scale=add('VectorMath',operation='SCALE')
        wire(coords,0,scale,0);scale.inputs['Scale'].default_value=frequency
        tile=add('TexImage');tile.image=image;tile.extension='REPEAT';tile.interpolation='Linear'
        wire(scale,0,tile,0)
        red=add('SeparateXYZ');wire(tile,0,red,0)
        return red,0
    g=add('NewGeometry');xyz=add('SeparateXYZ');wire(g,'Position',xyz,0)
    offset=add('CombineXYZ')
    for i,k in enumerate([.25,-.31]):
        wire(*math2('ADD',(xyz,i),math2('MULTIPLY',(xyz,2),k)),offset,i)
    low=sample(offset,.00052)
    high=sample(offset,.00163)
    uv=add('UVMap');uv.uv_map='Cloud rim'
    channels=add('SeparateXYZ');wire(uv,0,channels,0)
    edges=[math2('MINIMUM',(channels,i),math2('SUBTRACT',1.,(channels,i))) for i in range(2)]
    rim=math2('MINIMUM',*edges)
    cover=smooth(math2('ADD',rim,math2('MULTIPLY',math2('SUBTRACT',high,.5),.045)),.028,.18)
    mass=smooth(math2('ADD',math2('MULTIPLY',low,.66),math2('MULTIPLY',high,.34)),.065,.88)
    alpha=math2('MULTIPLY',cover,math2('ADD',.13,math2('MULTIPLY',mass,.68)))
    color=add('MixRGB')
    color.inputs[1].default_value=(.38,.50,.64,1)
    color.inputs[2].default_value=(.92,.97,1.,1)
    wire(*mass,color,0)
    light=add('Emission');wire(color,0,light,'Color')
    light.inputs['Strength'].default_value=1.32
    mix=add('MixShader');wire(*alpha,mix,0)
    wire(add('BsdfTransparent'),0,mix,1);wire(light,0,mix,2)
    wire(mix,0,tree.nodes.get('Material Output'),'Surface')
    tree.nodes.remove(bs)

def island(bs,add,wire,tone,scale):
    """Bank stone and lichen. Match the three shore reads in Landscape."""
    geom=add('NewGeometry')
    coord=add('SeparateXYZ');wire(geom,'Position',coord,0)
    norm=add('SeparateXYZ');wire(geom,'True Normal',norm,0)
    field=bpy.data.images['KAGAMI • trail field']
    def assign(node,*args):
        for i,arg in enumerate(args):
            if isinstance(arg,tuple):wire(*arg,node,i)
            else:node.inputs[i].default_value=arg
        return node,0
    def mul(a,b):return assign(add('Math',operation='MULTIPLY'),a,b)
    def plus(a,b):return assign(add('Math',operation='ADD'),a,b)
    def offset(a,strength):return mul(plus(a,-.5),strength)
    def ease(lo,hi,value):
        node=add('MapRange')
        node.interpolation_type='SMOOTHSTEP';node.clamp=True
        assign(node,value,lo,hi)
        return node,'Result'
    def sample(a,b):
        pos=add('CombineXYZ')
        assign(pos,a,b)
        tex=add('TexImage')
        tex.image=field;tex.extension='REPEAT';tex.interpolation='Linear'
        wire(pos,0,tex,0)
        ch=add('SeparateXYZ');wire(tex,0,ch,0)
        return [(ch,i) for i in range(3)]+[(tex,'Alpha')]
    x,z,y=[mul((coord,i),scale) for i in range(3)]
    a=plus(x,mul(.191,y));b=plus(z,mul(-.294,y))
    broad=sample(mul(.039,a),mul(.039,b))
    grain=sample(mul(.226,plus(mul(.72,a),mul(-.69,b))),mul(.226,plus(mul(.69,a),mul(.72,b))))
    vein=sample(mul(.062,plus(x,z)),plus(mul(.147,y),mul(.03,broad[0])))[2]
    split=ease(.56,.66,plus(vein,offset(grain[0],.16)))
    chips=ease(.72,.96,grain[1])
    above=plus(plus((coord,2),3201.45),plus(offset(grain[0],.32),offset(broad[0],.21)))
    dry=ease(.06,.76,above)
    flat=ease(.39,.87,(norm,2))
    growth=ease(.40,.67,plus(mul(.62,broad[3]),plus(mul(.29,grain[3]),mul(.09,grain[1]))))
    cover=add('MixRGB')
    wire(*mul(mul(.84,dry),mul(flat,growth)),cover,0)
    cover.inputs[1].default_value=tone
    cover.inputs[2].default_value=(.429**2.2,.494**2.2,.218**2.2,1.)
    bed=plus(.37,plus(plus(mul(.53,broad[0]),mul(.47,grain[1])),plus(mul(.48,split),mul(.18,chips))))
    shade=add('VectorMath',operation='SCALE')
    wire(cover,0,shade,0);wire(*mul(plus(.41,mul(.59,dry)),bed),shade,'Scale')
    wire(shade,0,bs,'Base Color')
    # Extra microrelief and roughness are Cycles-only. No displacement.
    bump=add('Bump')
    bump.inputs['Strength'].default_value=.53
    bump.inputs['Distance'].default_value=.042 if scale>1 else .74
    wire(*bed,bump,'Height');wire(bump,'Normal',bs,'Normal')
    wire(*plus(.24,mul(.59,dry)),bs,'Roughness')

def heath_surface(bs,add,wire):
    import numpy as np
    data=np.fromfile(root/'Unity/Assets/Kagami/Editor/Sedge.bytes',np.uint8).reshape(-1,4)
    image=bpy.data.images.new('KAGAMI • sedge',512,512,alpha=True)
    image.alpha_mode='CHANNEL_PACKED'
    image.colorspace_settings.name='Non-Color'
    image.pixels.foreach_set(data.astype('f').ravel()/255.)
    image.update();image.pack()
    uv=add('UVMap');uv.uv_map='Sedge'
    tile=add('TexImage');tile.image=image;tile.extension='EXTEND';tile.interpolation='Linear'
    wire(uv,0,tile,0)
    linear=add('Gamma');linear.inputs[1].default_value=2.2
    wire(tile,'Color',linear,0)
    wire(linear,0,bs,'Base Color')
    wire(linear,0,bs,'Emission Color')
    bs.inputs['Emission Strength'].default_value=.17
    cut=add('Math',operation='GREATER_THAN')
    wire(tile,'Alpha',cut,0);cut.inputs[1].default_value=.39
    wire(cut,0,bs,'Alpha')
    bs.inputs['Roughness'].default_value=.85

def ice_surface(bs,add,wire,tone):
    import numpy as np
    ice=bpy.data.images.get('KAGAMI • firn')
    if not ice:
        data=np.fromfile(root/'Unity/Assets/Kagami/Editor/Firn.bytes',np.uint8)
        ice=bpy.data.images.new('KAGAMI • firn',512,512,alpha=True)
        ice.alpha_mode='CHANNEL_PACKED'
        ice.colorspace_settings.name='Non-Color'
        ice.pixels.foreach_set(data.astype('f')/255.)
        ice.update();ice.pack()
    pos=add('NewGeometry')
    def layer(tag,u,v):
        pt=add('CombineXYZ')
        for index,(x,y,z) in enumerate((u,v)):
            axis=add('VectorMath',operation='DOT_PRODUCT')
            axis.inputs[1].default_value=(x,z,y)
            wire(pos,'Position',axis,0);wire(axis,'Value',pt,index)
        img=add('TexImage');img.image=ice;img.extension='REPEAT'
        img.label=tag;wire(pt,0,img,0)
        rgba=add('SeparateXYZ');wire(img,'Color',rgba,0)
        return (rgba,0),(rgba,1),(rgba,2),(img,'Alpha')
    deep=layer('Depth',(.093,.019,.063),(.004,.21,.007))
    seam=layer('Seam',(-.13,.031,.212),(-.015,.226,-.007))
    dust=layer('Dust',(.63,.057,-.34),(.38,.098,.61))
    def link(value,node,key):
        if isinstance(value,tuple) and len(value)==2:wire(*value,node,key)
        else:node.inputs[key].default_value=value
    def op(mode,a,b):
        n=add('Math',operation=mode)
        link(a,n,0);link(b,n,1)
        return n,0
    def sum3(a,b,c):return op('ADD',a,op('ADD',b,c))
    def mul(a,b):return op('MULTIPLY',a,b)
    def cap(x):return op('MINIMUM',1.,x)
    def mix(a,b,t):
        m=add('MixRGB');link(t,m,0);link(a,m,1);link(b,m,2)
        return m,0
    def smooth(a,b,t):
        blend=add('MapRange',interpolation_type='SMOOTHSTEP');link(t,blend,0)
        blend.inputs[1].default_value=a;blend.inputs[2].default_value=b
        return blend,0
    crack=cap(sum3(deep[0],mul(.77,seam[0]),mul(.32,dust[0])))
    lip=cap(sum3(deep[3],mul(.66,seam[3]),mul(.27,dust[3])))
    frost=smooth(.39,.87,sum3(mul(.55,seam[2]),mul(.32,deep[2]),mul(.13,dust[2])))
    normal=add('SeparateXYZ');wire(pos,'Normal',normal,0)
    slope=smooth(.27,.82,(normal,2))
    wash=sum3(mul(.26,frost),mul(.53,slope),mul(.38,lip))
    hue=mix(tone,(.90**2.2,.966**2.2,1.,1.),cap(wash))
    clr=mix(hue,(.126**2.2,.341**2.2,.47**2.2,1.),mul(.77,crack))
    gain=sum3(.41,sum3(mul(.46,deep[1]),mul(.39,seam[1]),mul(.22,dust[1])),mul(.36,lip))
    shade=add('VectorMath',operation='SCALE')
    wire(*clr,shade,0);wire(*gain,shade,'Scale')
    wire(shade,0,bs,'Base Color');wire(shade,0,bs,'Emission Color')
    bs.inputs['Emission Strength'].default_value=.065
    # Blender-only bump, transmission colour remains opaque as in Unity.
    ridge=add('Bump');ridge.inputs['Strength'].default_value=.64;ridge.inputs['Distance'].default_value=.072
    wire(*sum3(mul(.53,deep[1]),mul(.32,lip),mul(-.83,crack)),ridge,'Height')
    chips=add('Bump');chips.inputs['Strength'].default_value=.37;chips.inputs['Distance'].default_value=.014
    wire(*dust[1],chips,'Height');wire(ridge,0,chips,'Normal');wire(chips,0,bs,'Normal')
    wire(*op('ADD',.25,mul(.46,frost)),bs,'Roughness')

materials={}
def shader(col,name):
    kind='gravel' if name.startswith('Deck_') else 'meadow' if name.startswith('Meadow') else 'ice' if name.startswith(('Glacier','Lab16','IceCut')) and col not in ['CA873D','193643','884932','384853','FFCC7B','FF691D','F2F6F8'] else 'water' if name=='Lake' else 'wood' if col in ['9B6245','AC7953','A26B48','B27D55','955B3D','884932'] else 'relief' if name.startswith(('Massif','Skirt','Flora','Ridge')) else 'solid'
    alpine=name.startswith(('Ridge','Skirt','Massif','Berm','Byway','Pass','Rampart','Scarp','Crags','Backbank','Horizon')) or (name.startswith('Deck_') and col=='706E64')
    if alpine:kind='alpine'
    if name.startswith('Cloud'):kind,col='cloud','DCEAF6'
    if name.startswith(('Flora','BC_')) and col in leafcolors:kind='fir'
    if name.startswith('Flora') and col in ('435450','545B54','625D50','7493AE','BBD1DF','DAECF4'):kind='scree'
    if name.startswith('Flora') and col in ('42789E','64B7CF','98D6E5'):kind='ice'
    if name.startswith(('Deck_','Byway','Pass')):kind,col='tread','93603B'
    if name.startswith('Falls_') and col in ('87CEDE','9CCFDE','C3EBF5','DAF5FF'):kind='cascade'
    if name.startswith('Falls_') and col in ('354841','364143','2A4840','505C52','567643'):kind='relief'
    if name.startswith('BC_') and col in ('364C44','45584B','4D6150','3F5148'):kind='shore'
    if name.startswith('Foreshore') and col=='405A4E':kind='shore'
    if name.startswith('Flora') and col=='BFA153':kind='sedge'
    if name=='Locator':kind='locator'
    if name=='Sky pin' or name=='Lab20_B1DDEE':kind='starlight'
    if (kind,col) in materials:return materials[(kind,col)]
    c=rgb(col)
    ma=bpy.data.materials.new(kind+' '+col)
    materials[(kind,col)]=ma
    ma.diffuse_color=c;ma.use_nodes=True
    t=ma.node_tree;add,wire=nodes(t);bs=t.nodes.get('Principled BSDF')
    if kind in ('locator','starlight'):
        t.nodes.remove(bs)
        emitter=add('Emission')
        emitter.inputs['Color'].default_value=c
        wire(emitter,0,t.nodes.get('Material Output'),'Surface')
        return ma
    inp=bs.inputs;inp['Base Color'].default_value=c;inp['Roughness'].default_value=.69
    if col in ('CA873D','FFCC7B','A5F1FA','384853'):
        inp['Metallic'].default_value=.88;inp['Roughness'].default_value=.21 if col!='A5F1FA' else .064
    if col in ['FFDB88','FF691D','FB6929']:
        inp['Emission Color'].default_value=c;inp['Emission Strength'].default_value=3.8 if col=='FFDB88' else .19
    if kind=='cloud':
        cloud_surface(t,bs,add,wire)
        return ma
    if kind=='water':
        inp['Base Color'].default_value=(.014,.133,.137,1)
        inp['Metallic'].default_value=.36;inp['Roughness'].default_value=.113
    if kind=='cascade':
        inp['Roughness'].default_value=.26
        inp['Emission Color'].default_value=c;inp['Emission Strength'].default_value=.16
    if kind=='ice':
        inp['Roughness'].default_value=.32;inp['Metallic'].default_value=.085
        inp['Subsurface Weight'].default_value=.085
        if not name.startswith('Lab16') or col in ('2C627C','438AA9','5CABC5','6EC5D9','ACECF0','84CDD9','9AD5E3','BEE5EF','E7F6FC'):
            ice_surface(bs,add,wire,c)
            return ma
    if kind=='shore':island(bs,add,wire,c,.096 if name.startswith('Foreshore') else 1.72)
    if kind=='sedge':heath_surface(bs,add,wire)
    if kind=='fir':fir_surface(bs,add,wire,c)
    if kind in ('alpine','tread'):
        mountain(bs,add,wire,c,kind=='tread')
    if kind in ('wood','water','relief','meadow','gravel','ice','cascade','scree'):
        coords=add('TexCoord');scale=add('VectorMath',operation='MULTIPLY')
        scale.inputs[1].default_value={'scree':(1.21,1.36,4.38),'cascade':(3.6,3.6,.31),'wood':(1,17,11),'water':(.31,1.2,.4),'relief':(.055,.055,.06),'meadow':(.58,.55,.68),'gravel':(1.24,1.24,.77),'ice':(.73,.73,2.85)}[kind]
        wire(coords,'Object',scale,0)
        noise=add('TexNoise');wire(scale,0,noise,'Vector')
        noise.inputs['Scale'].default_value=2 if kind=='wood' else .75
        noise.inputs['Detail'].default_value=5;noise.inputs['Roughness'].default_value=.68
        bump=add('Bump')
        bump.inputs['Strength'].default_value=.43
        bump.inputs['Distance'].default_value={'scree':.048,'cascade':.075,'water':.16,'wood':.013,'relief':1.9,'meadow':.075,'gravel':.025,'ice':.079}[kind]
        wire(noise,0,bump,'Height');wire(bump,0,bs,'Normal')
        if kind!='water':
            ramp=add('ValToRGB');stops=ramp.color_ramp.elements
            for a,b,f in [(0,.24,.36),(1,.78,1.26)]:
                stops[a].position=b;stops[a].color=tuple(min(1,i*f)for i in c[:3])+(1,)
            wire(noise,0,ramp,0);wire(ramp,0,bs,'Base Color')
            if kind=='scree':
                # Thin inclusions of pale quartz, interrupted by fractured grains.
                for pos,gain in ((.53,.87),(.564,1.61),(.59,.81)):
                    vein=stops.new(pos)
                    vein.color=tuple(min(1,x*gain) for x in c[:3])+(1.,)
            if kind in ('gravel','ice','meadow','scree'):
                grain=add('TexNoise');wire(scale,0,grain,'Vector')
                grain.inputs['Scale'].default_value=23 if kind!='ice' else 8
                grain.inputs['Detail'].default_value=2
                chip=add('Bump')
                chip.inputs['Strength'].default_value=.38
                chip.inputs['Distance'].default_value=.009
                wire(grain,0,chip,'Height');wire(bump,0,chip,'Normal');wire(chip,0,bs,'Normal')
                if kind=='ice':
                    inp['Emission Color'].default_value=c
                    inp['Emission Strength'].default_value=.115
    return ma

def hill_normals(objects,outer=False):
    import numpy as np
    depth,west,south,step,count=(336,5800.,6600.,40.,10) if outer else (1131,1740.,6780.,12.,39)
    dem=np.full((depth,291),np.nan)
    samples=[]
    for obj in objects:
        mesh=obj.data
        pts=np.empty(3*len(mesh.vertices),dtype=np.float32)
        mesh.vertices.foreach_get('co',pts)
        x,z,y=pts.reshape(-1,3).T
        row=((z+south)/step).astype(int)
        col=((x+west)/step).astype(int)
        dem[row,col]=y
        samples.append((mesh,row,col))
    assert np.isfinite(dem).all() and len(samples)==count
    dz,dx=np.gradient(dem,step)
    normals=np.stack([-dx,-dz,np.ones_like(dem)],axis=2)
    normals/=np.linalg.norm(normals,axis=2,keepdims=True)
    for mesh,row,col in samples:
        target=normals[row,col]
        split_normals(mesh,target)


def split_normals(mesh,target):
    import numpy as np
    mesh.normals_split_custom_set_from_vertices(target.tolist())
    mesh.update()
    # Nearly parallel smooth fans can round to the default normal.
    # Split only their corner frames and feed the same DEM normal to
    # both sides. Positions, triangles and the lighting target are fixed.
    idx=np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get('vertex_index',idx)
    actual=np.empty(3*len(idx),dtype=np.float32)
    edges=np.empty(2*len(mesh.edges),dtype=np.int32)
    mesh.edges.foreach_get('vertices',edges)
    active=np.any(target[idx]!=0,axis=1)
    for _ in range(3):
        mesh.corner_normals.foreach_get('vector',actual)
        err=np.linalg.norm(actual.reshape(-1,3)-target[idx],axis=1)
        bad=idx[active & (err>.00238)]
        if not len(bad):break
        for i in np.flatnonzero(np.isin(edges.reshape(-1,2),bad).any(axis=1)):
            mesh.edges[int(i)].use_edge_sharp=True
        mesh.update()
        mesh.normals_split_custom_set_from_vertices(target.tolist())
        mesh.update()


def shoulder_normals():
    """Use the same angular bisector as the Unity importer at all 9,601 rows."""
    import numpy as np
    def points(mesh):
        p=np.empty(len(mesh.vertices)*3,np.float32)
        mesh.vertices.foreach_get('co',p)
        return p.reshape(-1,3)
    def unit(v):
        return v/np.linalg.norm(v,axis=-1,keepdims=True)
    deck=[bpy.data.meshes['Deck_%02d'%i] for i in range(32)]
    bank=[next(m for m in bpy.data.meshes if m.name.startswith('Skirt%02d_'%i)) for i in range(32)]
    centre=np.vstack([points(m)[:-2] for m in deck]+[points(deck[-1])[-2:]]).reshape(-1,2,3)
    along=np.gradient(centre,axis=0)
    across=centre[:,1:]-centre[:,:1]
    deck_up=unit(np.cross(across,along))
    for s,(trail,slope) in enumerate(zip(deck,bank)):
        sl=slice(300*s,300*s+301)
        bank_pts=points(slope).reshape(2,301,7,3).transpose(1,0,2,3)
        assert np.array_equal(centre[sl],bank_pts[:,:,0])
        assert np.array_equal(centre[sl].reshape(-1,3),points(trail))
        out=(bank_pts[:,:,1]-bank_pts[:,:,0])*np.array([-1.,1.],np.float32)[None,:,None]
        shared=unit(deck_up[sl]+unit(np.cross(out,along[sl])))
        assert shared[...,2].min()>.94
        split_normals(trail,shared.reshape(-1,3))
        # Zero selects Blender's automatic normal on the rest of the bank.
        target=np.zeros((2,301,7,3),np.float32)
        target[:,:,0]=shared.transpose(1,0,2)
        split_normals(slope,target.reshape(-1,3))


with (root/'Unity/Assets/Kagami/Editor/Park.bytes').open('rb') as f:
    assert f.read(4)==b'KAG1'
    while h:=f.read(54):
        name,col,n,k=struct.unpack('<40s6sii',h);name=name.decode().strip(chr(0));col=col.decode()
        verts=[(x,z,y) for x,y,z in struct.iter_unpack('<fff',f.read(12*n))]
        faces=[(a,c,b) for a,b,c in struct.iter_unpack('<iii',f.read(12*k))]
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces);mesh.update()
        mesh.materials.append(shader(col,name))
        if name.startswith('Cloud'):
            width,height=(125,37) if name.startswith('CloudBelt') else (20,55)
            assert n==height*width
            layer=mesh.uv_layers.new(name='Cloud rim')
            for loop in mesh.loops:
                i=loop.vertex_index
                layer.data[loop.index].uv=((i%width)/(width-1),(i//width)/(height-1))
        if name.startswith('Flora') and col=='BFA153':
            assert n%4==0
            layer=mesh.uv_layers.new(name='Sedge')
            for loop in mesh.loops:
                j=loop.vertex_index
                x,y=((0,0),(1,0),(1,1),(0,1))[j%4]
                layer.data[loop.index].uv=(((j//4%2)*256+255*x+.5)/512,((j//8%2)*256+255*y+.5)/512)
        if name.startswith(('Flora','BC_')) and col in leafcolors:
            assert len(verts)%4==0
            layer=mesh.uv_layers.new(name='Needles')
            for loop in mesh.loops:
                j=loop.vertex_index
                layer.data[loop.index].uv=((.5,0),(0,1),(.5,1),(1,1))[j%4]
        key=name.split('_')[0].rstrip('0123456789')
        if name.startswith(('Deck_','Byway','Pass')):
            # Keep one UV pair per loop; use only the vertex index to
            # determine which side of the trail it belongs to.
            normal=.76 if name.startswith('Deck_') and col!='706E64' else .14
            amount=[]
            for a,b in zip(verts[::2],verts[1::2]):
                half=.5*math.dist(a,b)
                u=min(1.,max(0.,(half-2.7)/1.9))
                amount.append(normal+(1.-normal)*u*u*(3.-2.*u))
            assert len(amount)*2==len(mesh.vertices)
            layer=mesh.uv_layers.new(name='Trail')
            for loop in mesh.loops:
                j=loop.vertex_index
                layer.data[loop.index].uv=(1 if j%2 else -1,amount[j//2])
            if name in ('Deck_27','Deck_28'):
                snow=mesh.uv_layers.new(name='Boots')
                cp=int(name[-2:])
                for loop in mesh.loops:
                    j=loop.vertex_index//2
                    half=.5*math.dist(verts[2*j],verts[2*j+1])
                    offset=.208*math.sin(j*.124+cp)+.102*math.sin(j*.316)
                    phase=j*3.96+.46*math.sin(j*.33)+.28*math.sin(j*.074+cp)
                    snow.data[loop.index].uv=((half if loop.vertex_index%2 else -half)-offset,phase)
            for poly in mesh.polygons:poly.use_smooth=True
        if key.startswith('Ridge'):key='Ridge'
        o=link(bpy.data.objects.new(name,mesh),key)
        if name.startswith('Cloud'):
            o.visible_shadow=False
            o.visible_diffuse=False
        if key in ('Massif','Lake','Skirt','Ridge','CloudBelt','Cloud','Crags','Horizon','Backbank','Berm','Byway'):
            for p in mesh.polygons:p.use_smooth=True
        if key in ('BC','Peak','Rotor','Falls') and col in ('CA873D','FFCC7B','193643','884932','384853'):
            b=o.modifiers.new('Fine edge','BEVEL');b.width=.009;b.segments=2;b.limit_method='ANGLE'
shoulder_normals()
hill_normals(coll['Ridge'].objects)
hill_normals(coll['Massif'].objects,True)
state=os.getenv('FIXTURES','none')
if state not in ('none','layout','active','both'):raise ValueError(state)
if state!='none':
    sys.path.insert(0,str(root/'Generator'))
    import fixtures
    for pose in (['layout','active'] if state=='both' else [state]):
        collection='01 Arrival' if pose=='layout' else '02 Experiment'
        fixtures.install(root/'work'/(pose+'.tsv'),link,shader,collection)
        if state=='both' and pose=='active':
            coll[collection].hide_viewport=True
            coll[collection].hide_render=True
    if state=='both':
        fixtures.install(root/'work/pocket.tsv',link,shader,'03 Field chart')
        coll['03 Field chart'].hide_viewport=coll['03 Field chart'].hide_render=True
        for table,title in [('step11','04 Rung 12'),('climbmap','05 Rung chart'),
                            ('pre14','06 Approaching CP14'),('post14','07 Leaving CP14'),('vrdown','08 VR return')]:
            fixtures.install(root/'work'/(table+'.tsv'),link,shader,title)
            coll[title].hide_viewport=coll[title].hide_render=True
if str(root/'Generator') not in sys.path:sys.path.insert(0,str(root/'Generator'))
from lettering import register
points=list(csv.reader((root/'Generator/Stations.csv').open()))[1:]
def camera(name,index,pos,target,lens):
    row=list(map(float,points[index]))
    def point(q):
        x,y,z=q
        return Vector((row[1]+x*row[6]+y*row[5],row[3]+y*row[6]-x*row[5],row[2]+z))
    data=bpy.data.cameras.new(name)
    data.lens=lens;data.clip_start=.035;data.clip_end=42000
    o=link(bpy.data.objects.new(name,data),'Cameras')
    o.location=point(pos);o.rotation_euler=(point(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o
views={'base':camera('00 • Mirror camp',0,(.2,-6.9,2.8),(-.8,14,7.75),18.5),
       'optics':camera('00 • Receiver',0,(3.42,6.5,1.62),(.66,13.8,1.85),28),
       'summit':camera('32 • Return',32,(-22.52,-33.23,2.11),(-21.25,-40.5,.31),22),
       'ledge':camera('32 • True sightline',32,(-22.25,-37.19,1.64),(-22.0,-57,-6.28),31),
       'access':camera('32 • Walk to the beacon',32,(-22.12,-16,1.72),(-22.2,-32,.43),23),
       'route':camera('29 • Wayfinding',29,(0,-2.0,1.58),(0,18,2.2),24),
       'water':camera('00 • Lake level',0,(18,-19,2.45),(-3,7,5.26),27),
       'ridge':camera('28 • White pass',28,(-3,-6.5,2.25),(0.5,5.1,2.3),24),
       'ice':camera('16 • Ice archive',16,(1.16,-4.4,1.63),(3.3,1.1,2.25),24),
       'grass':camera('08 • Wind',8,(-.22,1.9,1.55),(-3.36,6.1,2.41),18),
       'radio':camera('24 • Mountain relay',24,(-1.5,-12,2.08),(-2.1,5,5.5),19),
       'overlook':camera('32 • Looking back',32,(7,-21,49),(-65,-165,-91),21),
       'falls':camera('04 • Turbine',4,(.72,-6.5,1.61),(4.24,1,2.35),24)}
for i in range(0,33,4):
    x,y=register(i)
    views['cp%02d'%i]=camera('%02d • Trail register'%i,i,(x+.32,y-2.33,1.57),(x,y,1.52),32)
views['descent']=camera('19 • Descent',19,(-3.18,2.38,1.66),(-3.14,.08,1.51),32)
views['begin']=camera('00 • First waypoint',0,(-.58,-1.45,1.6),(-1.55,5.6,2.67),23)
# 60 degrees vertically at 16:9. Eye heights follow the floor after settling.
views['arrival']=camera('00 • Arrival',0,(0,0,1.65),(0,8,1.65),17.537)
views['seated']=camera('00 • Seated',0,(0,0,1.10),(-4,7,1.10),17.537)
views['ready']=camera('00 • Start panel',0,(2.87,1.72,1.57),(3.04,4.31,1.405),23)
views['cloud']=camera('12 • Cloud shelf',12,(.33,-4.07,1.58),(3.72,.79,1.9),27)
views['stars']=camera('20 • Stars',20,(3.35,-3.03,1.60),(3.65,.96,1.73),26)
for cp,eye,target,lens in [
    (0,(2.95,7.02,1.59),(2.85,10.85,1.45),26),
    (4,(.61,-5.82,1.62),(3.74,-1.95,1.56),23),
    (8,(1.02,-3.82,1.51),(2.31,1,1.76),25),
    (12,(2.49,-3.41,1.55),(3.63,.97,1.59),29),
    (16,(1.73,-3.42,1.65),(3.62,.87,1.68),27),
    (20,(3.02,-3.35,1.48),(3.65,.96,1.72),31),
    (24,(3.26,-3.71,1.58),(4.43,.84,1.63),25),
    (28,(1.57,-3.38,1.59),(3.52,.85,1.62),27),
    (32,(-20.01,-32.47,1.59),(-19.33,-35.74,1.37),21)]:
    views['lab%02d'%cp]=camera('%02d • Visitor'%cp,cp,eye,target,lens)
for key,cp,eye,target,lens in [
    ('relay',24,(5.71,-1.55,1.54),(6.05,.58,1.71),20),
    ('spray',4,(2.34,5.03,1.62),(8.54,.62,3.75),19),
    ('flume',4,(.59,-6.53,1.6),(4.28,-.48,1.79),22),
    ('cove',0,(-11.86,-6.35,1.60),(-21.26,-6.84,.34),24),
    ('banks',0,(11.84,-6.22,1.60),(22.04,-8.44,.08),23),
    ('cedar',0,(-11.18,13.39,1.62),(-26.3,8.8,4.87),22),
    ('terrace',32,(-23.48,-32.92,1.63),(-19.27,-35.88,1.28),23),
    ('breeze',8,(-4.92,1.03,1.48),(-8.77,8.95,2.88),24),
    ('windsock',8,(-1.44,-2.78,1.63),(-7.8,6.2,2.7),27),
    ('wildflower',8,(-5.89,2.02,1.12),(-10.1,7.8,1.34),27),
    ('grasspath',8,(.5,11.3,1.61),(.33,32.8,2.55),22),
    ('moraine',16,(.06,17,1.62),(-.23,41,6.29),22),
    ('blueice',16,(-.45,3.15,1.58),(-7.36,16.5,6.69),21)]:
    views[key]=camera('%02d • '%cp+key,cp,eye,target,lens)
def softbox(view,delta,target,size,watts,color):
    data=bpy.data.lights.new('Soft light '+view,'AREA')
    data.energy=watts;data.color=color;data.shape='DISK';data.size=size
    o=link(bpy.data.objects.new(data.name,data),'Light')
    o.location=views[view].location+Vector(delta)
    o.rotation_euler=Vector(target).to_track_quat('-Z','Y').to_euler()
softbox('base',(10,-2,12),(-9,11,-11),9,5200,(1,.65,.34))
softbox('falls',(6,-3,5),(-4,4,-6),5,1450,(1,.7,.42))
softbox('falls',(7,7,8),(-3,-3,-6),6,2700,(.63,.82,1.0))
softbox('ice',(2,1,6),(0,3,-6),4,1450,(.51,.85,1.))
softbox('ice',(-4,6,6),(2,0,-6),8,2600,(.22,.61,1.))
softbox('grass',(-1,-3,5),(0,6,-7),6,2150,(1,.71,.49))
if str(root/'Generator') not in sys.path:sys.path.insert(0,str(root/'Generator'))
import transect
transect.setup()
for cp in range(0,33,4):
    offset=6.12 if cp==32 else -3.68 if cp==0 else -3.59
    z=8.35 if cp==0 else 5.88
    views['portal%02d'%cp]=camera('%02d • Camp map'%cp,cp,(offset,z-2.35,1.60),(offset,z,1.517),19)
if state=='both':
    import crossings
    import numpy as np
    route=np.loadtxt(root/'Generator/Route.csv',delimiter=',',skiprows=1)
    for cp in (17,19):
        origin,r,f,parts=crossings.track(route,cp)
        for tag,d,x,y,pitch,lens in ([('bridge',-1,0,3.27,-.244,19),('return',1,.23,1.8,-.56,17)]
                                 if cp==17 else [('cliff',-1,-.39,6.48,.334,13.9),('lip',1,-.08,3.17,-.32,17),('steps',-1,-.1,3.64,-.18,19)]):
            w=0 if d==1 else -1
            base=sum(t[w] for t in parts[(d+1)//2])*.5
            eye=Vector(base+x*r+f*y*d)+Vector((0,0,1.6))
            dest=eye-Vector(f)*d+Vector((0,0,pitch))
            shot=views[tag]=camera('%02d • '%cp+tag,cp,(0,0,1.6),(0,1,1.6),lens)
            shot.location=eye;shot.rotation_euler=(dest-eye).to_track_quat('-Z','Y').to_euler()
        if cp==17:
            # Centred on the eleventh tread of the right-hand ladder.
            shot=views['midspan']=camera('17 • midspan',17,(0,0,1.6),(0,1,1.6),17.537)
            shot.location=Vector(origin+.322*r-1.395*f)+Vector((0,0,1.60))
            direction=Vector(f+.46*r)+Vector((0,0,-1.14))
            shot.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    # Place the visitor on the actual centre of the plate exported from C#.
    row=next(csv.reader((root/'work/step11.tsv').open(),delimiter='\t'))
    assert row[1]=='Foot plate'
    def axis(start):
        return Vector(tuple(float(row[start+n]) for n in (0,2,1)))
    x,up,forward=axis(5),axis(8),axis(11)
    eye=axis(2)+up*(1.60+.5*float(row[15]))
    for tag,direction,lens in [('rung',forward-.553*x-.41*up,16.9),('ahead',forward,17.537),
                               ('rungmap',x-.093*up,19.0),('rungout',-forward+.18*x-.219*up,23)]:
        shot=views[tag]=camera('19 • '+tag,19,(0,0,1.6),(0,1,1.6),lens)
        shot.location=eye;shot.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    shot=views['lowstep']=camera('19 • lowstep',19,(0,0,1.1),(0,1,1.1),17.537)
    shot.location=eye-.50*up;shot.rotation_euler=(forward+.32*up).to_track_quat('-Z','Y').to_euler()
    views['pocket']=camera('14 • Field chart',14,(0,0,1.6),(0,.82,1.524),19)
    # Two head poses. The paper stays where it was at the first press.
    for label,lead in [('pre14',-.10),('post14',.10)]:
        views[label]=camera('14 • '+label,14,(0,lead,1.60),(0,.72,1.51),15)
s.camera=views['begin']
s.view_settings.exposure=-.25
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type!='VIEW_3D':continue
        space=area.spaces.active
        space.clip_start=.05;space.clip_end=42000
        space.camera=s.camera
        space.region_3d.view_perspective='CAMERA'
        space.region_3d.view_camera_zoom=8
        space.region_3d.view_distance=11
        space.region_3d.view_location=s.camera.location+s.camera.rotation_euler.to_quaternion()@Vector((0,0,-11))
        space.shading.type='SOLID'
        space.shading.color_type='MATERIAL'
        space.shading.show_cavity=True
        space.shading.cavity_type='WORLD'
        space.overlay.show_overlays=False
s.use_nodes=True
t=s.node_tree;t.nodes.clear()
rl=t.nodes.new('CompositorNodeRLayers')
s.view_layers[0].use_pass_mist=True
world.mist_settings.start=18;world.mist_settings.depth=16000;world.mist_settings.falloff='LINEAR'
mix=t.nodes.new('CompositorNodeMixRGB');mix.inputs[2].default_value=(.64,.81,1.,1.)
curve=t.nodes.new('CompositorNodeValToRGB');ramp=curve.color_ramp
ramp.elements[0].color=(0,0,0,1);ramp.elements[1].color=(0,0,0,1)
for p,v in [(.015,.041),(.21,.16),(.88,.33),(.998,.38)]:
    e=ramp.elements.new(p);e.color=(v,v,v,1)
t.links.new(rl.outputs['Mist'],curve.inputs[0])
t.links.new(curve.outputs[0],mix.inputs[0]);t.links.new(rl.outputs[0],mix.inputs[1])
comp=t.nodes.new('CompositorNodeComposite');t.links.new(mix.outputs[0],comp.inputs[0])
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Kagami-6553p5.blend'),compress=True)
for name in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else views):
    s.camera=views[name];
    obj.rotation_euler=Vector((-.2,1,-.75) if name=='falls' else (.35,.56,-.98)).to_track_quat('-Z','Y').to_euler()
    s.view_settings.exposure=0 if name=='falls' else -.25
    s.render.filepath=str(out/('Kagami-'+name+'.png'))
    bpy.ops.render.render(write_still=True)
