import bpy, os, math
from mathutils import Vector

root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene
details=bpy.data.collections['City Details | Accessories']
generated=bpy.data.collections['Details | Generated Assets']
nonplants=bpy.data.collections['Details | Non-Generated Planting']

def collection(name,parent):
    c=bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in parent.children: parent.children.link(c)
    return c
def move_object(obj,dest):
    for c in list(obj.users_collection):
        if c!=dest: c.objects.unlink(obj)
    if obj.name not in dest.objects: dest.objects.link(obj)
def bbox(obj):
    p=[obj.matrix_world@Vector(v) for v in obj.bound_box]
    return (min(v.x for v in p),max(v.x for v in p),min(v.y for v in p),max(v.y for v in p),min(v.z for v in p),max(v.z for v in p))
def shift_group(objects,targetx,targety,targetz=-.01):
    points=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
    if not points:return
    cx=(min(v.x for v in points)+max(v.x for v in points))*.5
    cy=(min(v.y for v in points)+max(v.y for v in points))*.5
    z=min(v.z for v in points)
    d=Vector((targetx-cx,targety-cy,targetz-z))
    for o in objects:o.location+=d

grid_a=bpy.data.materials.get('Details Grid | A') or bpy.data.materials.new('Details Grid | A')
grid_b=bpy.data.materials.get('Details Grid | B') or bpy.data.materials.new('Details Grid | B')
grid_a.diffuse_color=(.20,.24,.29,1);grid_b.diffuse_color=(.24,.28,.33,1)
def grid_object(name,x,y):
    me=bpy.data.meshes.new(name+' | 1m face')
    me.from_pydata([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[],[(0,1,2,3)])
    me.materials.append(grid_a);me.materials.append(grid_b);me.update()
    ob=bpy.data.objects.new(name+' | Grid',me);ob.location=(x,y,-.01)
    ob['cell_size_m']='1 x 1';return ob

# Keep the three empty tiles as individual collection objects and merge their row
# with the six existing detail props using a common 1.5m center pitch.
blank_cols=[bpy.data.collections.get(f'Detail Blank Cell {i}') for i in range(1,4)]
for i,c in enumerate(blank_cols):
    if not c: continue
    for ob in c.objects:
        ob.location=(i*1.5,-48,-.01)
        ob['empty_cell']=True
prop_cols=sorted([c for c in bpy.data.collections if c.get('source_file') and c.name.startswith('detail-')],key=lambda c:c.name)
slots=[(i%3*1.5,-45-(i//3)*1.5) for i in range(len(prop_cols))]
for c,(x,y) in zip(prop_cols,slots):
    shift_group(list(c.objects),x,y,-.01)

# The two original trees and five shrub prototypes belong to the non-generated plant group.
tree_objs=[]
for c in list(bpy.data.collections):
    for ob in list(c.objects):
        if ob.type=='MESH' and ob.name in {'Low-Poly Tree A','Low-Poly Tree B'}:
            tree_objs.append(ob)
            move_object(ob,nonplants)
shrub_objs=sorted([o for o in nonplants.objects if o.type=='MESH' and o.name.startswith('Shrub |')],key=lambda o:o.name)
for i,o in enumerate(tree_objs+shrub_objs):
    move_object(o,nonplants)
    shift_group([o],(i%4)*1.5,-57-(i//4)*1.5,0)
    o['auto_generate']=False

# Convert two simple shrubs into small planted forms with trunks.
bark=bpy.data.materials.get('Low Poly Tree | Bark')
if bark is None:
    bark=bpy.data.materials.new('Low Poly Tree | Bark');bark.diffuse_color=(.34,.22,.13,1)
for shrub in [o for o in shrub_objs if any(k in o.name.lower() for k in ('round','square','cluster'))]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=.035,depth=.15,location=(0,0,0))
    stem=bpy.context.object;stem.name='Short shrub trunk';stem.data.materials.append(bark)
    # Join at origin, then restore the shrub placement.
    oldloc=shrub.location.copy();bpy.ops.object.select_all(action='DESELECT');shrub.select_set(True);stem.select_set(True);bpy.context.view_layer.objects.active=shrub
    bpy.ops.object.join();shrub.location=oldloc;shrub.name=shrub.name.replace('Shrub |','Planted Shrub |')

# Put the three planting designs in the generated catalog; each design gets a 1m cell.
plant_catalog=collection('Generated Planting | Source Assets',generated)
plant_sources=sorted([o for o in list(nonplants.objects) if o.name.startswith('Planting |')],key=lambda o:o.name)
for i,o in enumerate(plant_sources):
    move_object(o,plant_catalog);shift_group([o],i*1.5,-61,0)
    tile=grid_object(o.name+' | Source',i*1.5,-61);plant_catalog.objects.link(tile)
    o['auto_generate']=True
plant_catalog['auto_generate']=True

# Build a small heart-crowned tree asset at the parasol detail scale.
heartmat=bpy.data.materials.get('Low Poly Tree | Leaf Light')
if heartmat is None:
    heartmat=bpy.data.materials.new('Low Poly Tree | Leaf Light');heartmat.diffuse_color=(.27,.41,.22,1)
heart=bpy.data.collections.get('Generated Tree | Heart Crown') or bpy.data.collections.new('Generated Tree | Heart Crown')
if heart.name not in plant_catalog.children:plant_catalog.children.link(heart)
for o in list(heart.objects):bpy.data.objects.remove(o,do_unlink=True)
# Faceted heart silhouette extruded through a shallow depth.
outline=[(-.16,.22),(-.28,.34),(-.39,.31),(-.42,.22),(-.38,.13),(0,-.20),(.38,.13),(.42,.22),(.39,.31),(.28,.34),(.16,.22),(0,.12)]
verts=[]
for yy in (-.055,.055):
    verts.extend([(x,yy,z+.38) for x,z in outline])
n=len(outline);faces=[]
for i in range(1,n-1):faces.append((0,i,i+1));faces.append((n,n+i+1,n+i))
for i in range(n):j=(i+1)%n;faces.append((i,j,n+j,n+i))
me=bpy.data.meshes.new('Heart tree | faceted crown');me.from_pydata(verts,[],faces);me.materials.append(heartmat);me.update()
canopy=bpy.data.objects.new('Heart Crown',me);heart.objects.link(canopy)
bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=.035,depth=.32,location=(0,0,.16))
stem=bpy.context.object;stem.name='Heart Tree Trunk';stem.data.materials.append(bark);heart.objects.link(stem)
for c in list(stem.users_collection):
    if c!=heart:c.objects.unlink(stem)
bpy.ops.object.select_all(action='DESELECT');canopy.select_set(True);stem.select_set(True);bpy.context.view_layer.objects.active=canopy
bpy.ops.object.join();canopy=bpy.context.object;canopy.name='Heart Tree | Crown and Trunk'
for c in list(canopy.users_collection):
    if c!=heart:c.objects.unlink(canopy)
canopy.location=(4.5,-61,0)
heart.objects.link(grid_object('Heart Tree | Source',4.5,-61))
heart['auto_generate']=True

# Two generated samples per planting/shrub/tree type, each with its own separate bottom cell.
sample_root=collection('Generated Plant Examples | Two Each',generated)
source_types=[]
source_types.extend(plant_sources)
source_types.append(canopy)
source_types.extend(shrub_objs)
for ti,src in enumerate(source_types):
    for variant in range(2):
        idx=ti*2+variant; x=(idx%6)*1.5; y=-65-(idx//6)*1.5
        c=bpy.data.collections.new(f'Generated Sample | {src.name} | {variant+1}')
        sample_root.children.link(c)
        ob=src.copy();ob.data=src.data;c.objects.link(ob)
        shift_group([ob],x,y,0)
        tile=grid_object(f'{src.name} | Sample {variant+1}',x,y);c.objects.link(tile)
        c['asset_type']=src.name;c['variant']=variant+1;c['includes_bottom_grid']=True
        ob['generated_example']=True
sample_root['auto_generate']=False

# Generated detail assets occupy uniform cell centers throughout.
generated['layout']='1.5m center pitch; each sample has a separate 1m bottom grid'
details['auto_generate']=False
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_location=(4,-65,1)
            area.spaces.active.region_3d.view_distance=15
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Unified detail cell spacing; moved {len(tree_objs)} original trees to non-generated plants; created a heart tree and {len(source_types)*2} gridded plant examples.')



