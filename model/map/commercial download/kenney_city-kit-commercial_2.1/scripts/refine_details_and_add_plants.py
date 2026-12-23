import bpy, os, math, bmesh
from mathutils import Vector

root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene
details=bpy.data.collections.get('City Details | Accessories')
if details is None:
    details=bpy.data.collections.new('City Details | Accessories'); scene.collection.children.link(details)
old=bpy.data.collections.get('Details | Blank Cells and Trees')
if old:
    for o in list(old.objects):
        if o.name.startswith('Details | 3 Empty'):
            bpy.data.objects.remove(o,do_unlink=True)
    # Keep the existing tree objects; discard only the old container.
    for o in list(old.objects):
        if o.name.startswith('Low-Poly Tree'):
            details.objects.link(o)
            old.objects.unlink(o)

def subcol(name,parent):
    c=bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in parent.children: parent.children.link(c)
    return c

generated=subcol('Details | Generated Assets',details)
plants=subcol('Details | Non-Generated Planting',details)

def getmat(name,color):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=color
    return m
tile_mats=[getmat('Details Grid | A',(0.20,0.24,0.29,1)),getmat('Details Grid | B',(0.24,0.28,0.33,1))]
bark=getmat('Low Poly Tree | Bark',(0.34,0.22,0.13,1))
leaf=[getmat('Low Poly Tree | Leaf Green',(0.19,0.34,0.19,1)),getmat('Low Poly Tree | Leaf Light',(0.27,0.41,0.22,1)),getmat('Low Poly Tree | Leaf Shade',(0.14,0.27,0.17,1))]
soil=getmat('Low Poly Plant | Soil',(0.30,0.20,0.12,1))
stone=getmat('Low Poly Plant | Planter Stone',(0.43,0.43,0.39,1))

# Split the former 3-cell mesh into three individual one-cell objects/collections.
for i in range(3):
    name=f'Detail Blank Cell {i+1}'
    c=subcol(name,generated)
    for o in list(c.objects): bpy.data.objects.remove(o,do_unlink=True)
    me=bpy.data.meshes.new(name+' | 1m face')
    me.from_pydata([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[],[(0,1,2,3)])
    me.materials.append(tile_mats[i%2]); me.update()
    ob=bpy.data.objects.new(name,me); c.objects.link(ob)
    ob.location=(14+i*1.5,-45,-.01); ob['empty_cell']=True; ob['cell_size_m']='1 x 1'
    c['auto_generate']=True

# Keep both tree meshes, remove their merged grid faces, and scale to parasol-a height (0.45m).
tree_items=[]
for c in bpy.data.collections:
    for ob in c.objects:
        if ob.type=='MESH' and ob.name.startswith('Low-Poly Tree ') and 'Tree +' in ob.name:
            tree_items.append(ob)
for idx,ob in enumerate(tree_items):
    bm=bmesh.new(); bm.from_mesh(ob.data)
    remove=[]
    for face in bm.faces:
        mi=face.material_index
        slot=ob.data.materials[mi] if mi<len(ob.data.materials) else None
        if slot and slot.name.startswith('Details Grid | '): remove.append(face)
    bmesh.ops.delete(bm,geom=remove,context='FACES')
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    bpy.context.view_layer.update()
    dims=ob.dimensions.copy(); factor=.45/max(dims.z,1e-6)
    ob.data.transform(__import__('mathutils').Matrix.Scale(factor,4))
    ob.data.update(); ob.name=f'Low-Poly Tree {"A" if idx==0 else "B"}'
    # Move trees into the generated Details row and remove any obsolete grid metadata.
    for uc in list(ob.users_collection): uc.objects.unlink(ob)
    dest=subcol(f'Generated Tree {"A" if idx==0 else "B"}',generated); dest.objects.link(ob)
    ob.location=(19+idx*1.5,-45,0); ob['asset_type']='Low-Poly Tree'; ob['includes_bottom_grid']=False
    dest['auto_generate']=True

# Reposition existing detail props together in one catalog row, preserving each model and its own grid.
source_details=[c for c in bpy.data.collections if c.get('source_file') and c.name.startswith('detail-')]
x=0.0
for c in sorted(source_details,key=lambda q:q.name):
    objs=list(c.objects); points=[o.matrix_world@Vector(v) for o in objs if o.type=='MESH' for v in o.bound_box]
    if not points: continue
    cx=(min(p.x for p in points)+max(p.x for p in points))*.5
    cy=(min(p.y for p in points)+max(p.y for p in points))*.5
    minz=min(p.z for p in points)
    dx=max(p.x for p in points)-min(p.x for p in points)
    delta=Vector((x+dx*.5-cx,-45-cy,-.01-minz))
    for o in objs: o.location+=delta
    x+=dx+1.0

# Generate low-poly planting accessories at the scale of the existing parasol details.
def mat_assign(obj,mat): obj.data.materials.append(mat)
def primitive(kind,name,location,scale,mat,verts=8):
    if kind=='cone': bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=scale[0],radius2=scale[1],depth=scale[2],location=location)
    elif kind=='cylinder': bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=scale[0],depth=scale[1],location=location)
    elif kind=='ico': bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=location)
    elif kind=='cube': bpy.ops.mesh.primitive_cube_add(size=1,location=location)
    ob=bpy.context.object; ob.name=name
    if kind in ('ico','cube'): ob.scale=scale
    mat_assign(ob,mat)
    return ob

def make_asset(name,loc,builders,non_generated=True):
    c=subcol(name,plants if non_generated else generated)
    for o in list(c.objects): bpy.data.objects.remove(o,do_unlink=True)
    parts=builders()
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    if len(parts)>1: bpy.ops.object.join()
    ob=bpy.context.object; ob.name=name
    for uc in list(ob.users_collection):
        if uc!=c: uc.objects.unlink(ob)
    if ob.name not in c.objects: c.objects.link(ob)
    ob.location=loc
    ob['auto_generate']=False; c['auto_generate']=False
    return ob

def tree_parts(cx,cy,z,scale=1):
    parts=[]
    parts.append(primitive('cylinder','Trunk',(cx,cy,z+.10*scale),(.035*scale,.20*scale),bark,6))
    crown=primitive('ico','Foliage',(cx,cy,z+.31*scale),(.14*scale,.14*scale,.15*scale),leaf[0]); parts.append(crown)
    return parts

# Seated cylindrical planter with a centered tree.
def bench_ring():
    n=12; ro=.23; ri=.09; zb=.035; zt=.12
    verts=[]
    for radius,z in ((ro,zb),(ro,zt),(ri,zt),(ri,zb)):
        verts.extend([(radius*math.cos(2*math.pi*i/n),radius*math.sin(2*math.pi*i/n),z) for i in range(n)])
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.extend([(i,j,n+j,n+i),(n+i,n+j,2*n+j,2*n+i),(2*n+i,2*n+j,3*n+j,3*n+i),(3*n+i,3*n+j,j,i)])
    me=bpy.data.meshes.new('Low Poly Circular Seat Ring'); me.from_pydata(verts,[],faces); me.materials.append(stone); me.update()
    ob=bpy.data.objects.new('Circular Seat Ring',me); bpy.context.collection.objects.link(ob)
    return ob

def planter_build():
    p=[]
    p.append(bench_ring())
    p.append(primitive('cylinder','Soil Bed',(0,0,.055),(.085,.02),soil,10))
    p+=tree_parts(0,0,.14,.95)
    return p
make_asset('Planting | Seat Planter with Tree',(25,-50,0),planter_build)

def small_patch_build():
    p=[]; p.append(primitive('cube','Small Soil Patch',(0,0,.015),(.42,.42,.03),soil))
    p+=tree_parts(0,0,.03,1.05); return p
make_asset('Planting | Small Soil Patch Single Tree',(26.5,-50,0),small_patch_build)

def grove_build():
    p=[]; p.append(primitive('cube','Large Soil Patch',(0,0,.015),(.72,.72,.03),soil))
    p+=tree_parts(-.20,-.12,.03,.75); p+=tree_parts(.20,.12,.03,.82); p+=tree_parts(.18,-.22,.03,.68)
    return p
make_asset('Planting | Large Soil Patch Tree Cluster',(28,-50,0),grove_build)

# Five ornamental shrub forms: spherical, cylindrical, square, conical and clustered.
def shrub_builder(form):
    def build():
        if form=='Round': return [primitive('ico','Round Shrub',(0,0,.14),(.16,.16,.14),leaf[1])]
        if form=='Cylinder': return [primitive('cylinder','Cylindrical Shrub',(0,0,.13),(.15,.26),leaf[0],10)]
        if form=='Square': return [primitive('cube','Square Shrub',(0,0,.13),(.28,.28,.26),leaf[1])]
        if form=='Cone': return [primitive('cone','Conical Shrub',(0,0,.14),(.17,0,.28),leaf[0],7)]
        return [primitive('ico','Cluster Shrub A',(-.09,0,.13),(.12,.12,.12),leaf[0]),primitive('ico','Cluster Shrub B',(.08,0,.15),(.13,.13,.14),leaf[1]),primitive('ico','Cluster Shrub C',(0,.09,.13),(.12,.12,.12),leaf[2])]
    return build
for i,form in enumerate(['Round','Cylinder','Square','Cone','Cluster']):
    make_asset(f'Shrub | {form}',(25+i*1.25,-52,0),shrub_builder(form))

# Details remain available to the Details workflow but are excluded from district building fill.
details['auto_generate']=False; generated['auto_generate']=True; plants['auto_generate']=False
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_location=(15,-50,1)
            area.spaces.active.region_3d.view_distance=14
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Refined {len(tree_items)} trees, split three blank cells, arranged detail props, and created three planting assets plus five shrubs.')



